import os
from functools import lru_cache

from dotenv import load_dotenv
from flagsmith import EventProcessorConfig, Flagsmith
from flagsmith.exceptions import FlagsmithFeatureDoesNotExistError

from app.config import BASE_DIR

load_dotenv(BASE_DIR / ".env")


class FlagsmithConfigurationError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_flagsmith_client():
    environment_key = os.getenv("FLAGSMITH_ENVIRONMENT_KEY")
    if not environment_key or environment_key == "YOUR_SERVER_SIDE_ENVIRONMENT_KEY":
        raise FlagsmithConfigurationError(
            "Set FLAGSMITH_ENVIRONMENT_KEY in backend/.env"
        )

    # The official SDK defaults to the hosted Flagsmith Edge API.
    # For a custom deployment, consult the installed SDK version's constructor
    # and configure its api_url parameter as appropriate.
    api_url = os.getenv("FLAGSMITH_API_URL")
    kwargs = {"environment_key": environment_key}
    if api_url:
        kwargs["api_url"] = api_url.rstrip("/") + "/"

    # Environments using v2 feature versioning are not served by the SDK's
    # /api/v1/flags/ endpoint, which only exposes legacy feature states.
    # A server-side key enables local evaluation from the environment document,
    # which does include v2-versioned features.
    server_key = os.getenv("FLAGSMITH_SERVER_KEY")
    if server_key:
        kwargs["environment_key"] = server_key
        kwargs["enable_local_evaluation"] = True

    # Experiment exposure and conversion events are buffered and flushed to the
    # Flagsmith events API. Without this, experiment results stay empty.
    events_enabled = os.getenv("FLAGSMITH_ENABLE_EVENTS", "true").lower() != "false"
    kwargs["enable_events"] = events_enabled
    if events_enabled:
        # A buffer of 1 drops events under any concurrency: the worker is still
        # sending the exposure when the conversion for the same identity is
        # buffered, and the oldest event is discarded ("Event buffer was full:
        # dropped the N oldest events"). Keep a real buffer and flush explicitly
        # after each tracked event instead, so nothing is lost.
        kwargs["event_processor_config"] = EventProcessorConfig(
            max_buffer_items=int(os.getenv("FLAGSMITH_EVENT_BUFFER_SIZE", "100")),
            flush_interval_seconds=float(
                os.getenv("FLAGSMITH_EVENT_FLUSH_INTERVAL", "1")
            ),
        )

    return Flagsmith(**kwargs)


def evaluate_experiment(identity: str, traits=None):
    """Resolve the flag and record an exposure event for the enrolled identity.

    Returns the same shape as evaluate_identity plus the variant key and the
    experiment enrolment flag, so the caller can report which arm the identity
    was assigned to.
    """
    client = get_flagsmith_client()
    try:
        flag = client.get_experiment_flag(
            feature_name="ai_decision_strategy",
            identifier=identity,
            traits=traits or {},
        )
    except FlagsmithFeatureDoesNotExistError:
        return {
            "enabled": False,
            "value": None,
            "missing": True,
            "variant": None,
            "in_experiment": False,
        }

    experiment = getattr(flag, "experiment", None)
    in_experiment = bool(getattr(experiment, "in_experiment", False))
    variant = getattr(flag, "variant", None)

    # The SDK only sends $flag_exposure when flag.variant is not None. With
    # multivariate options that have no `key`, the SDK resolves variant to None
    # for every arm except the control fallback, so those exposures are silently
    # dropped. Send the exposure ourselves using the flag value as the arm label.
    if in_experiment and variant is None and flag.value:
        try:
            client.track_exposure_event(
                feature_name="ai_decision_strategy",
                identifier=identity,
                value=flag.value,
                traits=traits or {},
                metadata={"experiment_id": getattr(experiment, "id", None)},
            )
            variant = flag.value
        except Exception:
            pass

    # The SDK buffers the exposure it sent above and only flushes on a timer.
    # Flush here so the exposure is delivered before this request returns and
    # cannot be dropped by a later event filling the buffer.
    if in_experiment:
        try:
            client.flush_events()
        except Exception:
            pass

    return {
        "enabled": bool(flag.enabled),
        "value": flag.value,
        "missing": False,
        "variant": variant,
        "in_experiment": in_experiment,
    }


# Event names must match the metric definitions in Flagsmith exactly, otherwise
# the warehouse receives the event but no experiment metric is incremented.
EVENT_RECOMMENDATION_ACCEPTED = "recommendation_accepted"
EVENT_DECISION_GENERATED = "strategy_decision_generated"
EVENT_DISRUPTION_DETECTED = "disruption_detected"

ALLOWED_EVENTS = frozenset(
    {EVENT_RECOMMENDATION_ACCEPTED, EVENT_DECISION_GENERATED, EVENT_DISRUPTION_DETECTED}
)


def track_conversion(identity: str, event: str, value=None, traits=None, metadata=None) -> None:
    """Record a conversion event against the identity used for the exposure.

    Only the three event names configured as experiment metrics are accepted, so
    arbitrary events cannot contaminate the experiment data.
    """
    if event not in ALLOWED_EVENTS:
        raise ValueError(
            f"Unsupported Flagsmith event {event!r}; expected one of "
            f"{sorted(ALLOWED_EVENTS)}"
        )

    client = get_flagsmith_client()
    client.track_event(
        event=event,
        identifier=identity,
        value=value,
        traits=traits or {},
        metadata=metadata or {},
    )
    client.flush_events()


def track_recommendation_accepted(identity: str, strategy=None, metadata=None) -> None:
    payload = dict(metadata or {})
    if strategy:
        payload["strategy"] = strategy
    track_conversion(
        identity=identity,
        event=EVENT_RECOMMENDATION_ACCEPTED,
        metadata=payload or None,
    )


def track_decision_generated(identity: str, duration_ms: float, strategy=None) -> None:
    metadata = {"strategy": strategy} if strategy else None
    track_conversion(
        identity=identity,
        event=EVENT_DECISION_GENERATED,
        value=float(duration_ms),
        metadata=metadata,
    )


def track_disruption_detected(identity: str, strategy=None, metadata=None) -> None:
    payload = dict(metadata or {})
    if strategy:
        payload["strategy"] = strategy
    track_conversion(
        identity=identity,
        event=EVENT_DISRUPTION_DETECTED,
        metadata=payload or None,
    )


def evaluate_identity(identity: str, traits=None):
    client = get_flagsmith_client()
    flags = client.get_identity_flags(
        identifier=identity,
        traits=traits or {},
    )

    try:
        enabled = flags.is_feature_enabled("ai_decision_strategy")
        value = flags.get_feature_value("ai_decision_strategy")
    except FlagsmithFeatureDoesNotExistError:
        return {"enabled": False, "value": None, "missing": True}

    return {"enabled": bool(enabled), "value": value, "missing": False}

import time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.integrations.flagsmith.client import (
    EVENT_RECOMMENDATION_ACCEPTED,
    FlagsmithConfigurationError,
    evaluate_experiment,
    track_conversion,
    track_decision_generated,
    track_disruption_detected,
)
from app.integrations.flagsmith.strategy import resolve_strategy

router = APIRouter(prefix="/api/flags", tags=["Flagsmith Integration"])

CONVERSION_EVENT = EVENT_RECOMMENDATION_ACCEPTED


class StrategyRequest(BaseModel):
    shipment_id: str = Field(min_length=1, max_length=128)
    supplier_reliability: float = Field(default=0.9, ge=0, le=1)
    inventory: int = Field(default=100, ge=0)
    demand: int = Field(default=80, ge=0)
    record_decision_time: bool = True


class ConversionRequest(BaseModel):
    shipment_id: str = Field(min_length=1, max_length=128)
    event: str = Field(default=CONVERSION_EVENT, min_length=1, max_length=128)
    strategy: str | None = Field(default=None, max_length=64)
    value: float | None = None


class DisruptionRequest(BaseModel):
    shipment_id: str = Field(min_length=1, max_length=128)
    strategy: str | None = Field(default=None, max_length=64)
    reason: str | None = Field(default=None, max_length=256)


@router.post("/strategy")
def get_strategy(data: StrategyRequest):
    identity = f"shipment-{data.shipment_id}"
    traits = {
        "supplier_reliability": data.supplier_reliability,
        "inventory": data.inventory,
        "demand": data.demand,
    }

    try:
        started = time.perf_counter()
        flag_result = evaluate_experiment(identity=identity, traits=traits)
        strategy = resolve_strategy(flag_result)
        feature_exists = not flag_result.get("missing", False)
        value = flag_result["value"]
        enabled = flag_result["enabled"]

        if not feature_exists:
            status = "missing"
        elif not enabled:
            status = "disabled"
        elif not value:
            status = "no_value"
        elif not flag_result.get("in_experiment", False):
            status = "not_enrolled"
        else:
            status = "active"

        decision_ms = round((time.perf_counter() - started) * 1000, 3)
        decision_recorded = False
        if status == "active" and data.record_decision_time:
            # Conversion events only count after the identity's first exposure,
            # which evaluate_experiment has just recorded.
            try:
                track_decision_generated(
                    identity=identity,
                    duration_ms=decision_ms,
                    strategy=strategy,
                )
                decision_recorded = True
            except Exception:
                decision_recorded = False

        response = {
            "success": True,
            "shipment_id": data.shipment_id,
            "identity": identity,
            "feature": "ai_decision_strategy",
            "feature_exists": feature_exists,
            "enabled": enabled,
            "feature_enabled": enabled,
            "value": value,
            "flagsmith_value": value,
            "variant": flag_result.get("variant"),
            "in_experiment": bool(flag_result.get("in_experiment", False)),
            "selected_strategy": strategy,
            "status": status,
            "source": "flagsmith" if status == "active" else "fallback",
            "exposure_recorded": bool(flag_result.get("in_experiment", False)),
            "decision_time_ms": decision_ms,
            "decision_time_recorded": decision_recorded,
        }
        if status == "missing":
            response["warning"] = (
                "The Flagsmith SDK does not return ai_decision_strategy for this environment. "
                "The feature exists and is enabled in the environment document, but this "
                "environment uses v2 feature versioning, which the SDK flags endpoint does not "
                "serve. Set FLAGSMITH_SERVER_KEY to enable local evaluation."
            )
        elif status == "not_enrolled":
            response["warning"] = (
                "The feature returned a strategy value, but this identity is not enrolled in "
                "the running experiment, so no exposure was recorded and no conversion can be "
                "attributed to an experiment arm."
            )
        return response
    except FlagsmithConfigurationError:
        return {
            "success": True,
            "shipment_id": data.shipment_id,
            "identity": identity,
            "feature": "ai_decision_strategy",
            "feature_exists": False,
            "enabled": False,
            "feature_enabled": False,
            "value": None,
            "flagsmith_value": None,
            "variant": None,
            "in_experiment": False,
            "selected_strategy": "rule_based",
            "status": "unconfigured",
            "source": "fallback",
            "exposure_recorded": False,
            "decision_time_ms": None,
            "decision_time_recorded": False,
            "warning": "Flagsmith is not configured; using the rule-based fallback.",
        }
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Flagsmith evaluation failed: {type(exc).__name__}: {exc}",
        ) from exc


@router.post("/conversion")
def record_conversion(data: ConversionRequest):
    identity = f"shipment-{data.shipment_id}"
    try:
        track_conversion(
            identity=identity,
            event=data.event,
            value=data.value,
            metadata={"strategy": data.strategy} if data.strategy else None,
        )
    except FlagsmithConfigurationError:
        return {
            "success": False,
            "identity": identity,
            "event": data.event,
            "recorded": False,
            "warning": "Flagsmith is not configured; conversion not recorded.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Flagsmith event tracking failed: {type(exc).__name__}: {exc}",
        ) from exc

    return {
        "success": True,
        "identity": identity,
        "event": data.event,
        "recorded": True,
    }


@router.post("/disruption")
def record_disruption(data: DisruptionRequest):
    identity = f"shipment-{data.shipment_id}"
    metadata = {}
    if data.strategy:
        metadata["strategy"] = data.strategy
    if data.reason:
        metadata["reason"] = data.reason

    try:
        track_disruption_detected(
            identity=identity,
            strategy=data.strategy,
            metadata=metadata or None,
        )
    except FlagsmithConfigurationError:
        return {
            "success": False,
            "identity": identity,
            "event": "disruption_detected",
            "recorded": False,
            "warning": "Flagsmith is not configured; disruption not recorded.",
        }
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Flagsmith event tracking failed: {type(exc).__name__}: {exc}",
        ) from exc

    return {
        "success": True,
        "identity": identity,
        "event": "disruption_detected",
        "recorded": True,
    }

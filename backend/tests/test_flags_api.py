from app.api import flags
from app.api.flags import StrategyRequest
from app.integrations.flagsmith.client import FlagsmithConfigurationError


def test_missing_flagsmith_key_uses_rule_based_fallback(monkeypatch):
    def missing_key(**_kwargs):
        raise FlagsmithConfigurationError(
            "Set FLAGSMITH_ENVIRONMENT_KEY in backend/.env"
        )

    monkeypatch.setattr(flags, "evaluate_experiment", missing_key)

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-1001"))

    assert response["success"] is True
    assert response["feature_enabled"] is False
    assert response["enabled"] is False
    assert response["selected_strategy"] == "rule_based"
    assert response["flagsmith_value"] is None
    assert response["status"] == "unconfigured"
    assert response["exposure_recorded"] is False
    assert "Flagsmith is not configured" in response["warning"]


def test_missing_feature_falls_back_with_warning(monkeypatch):
    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {"enabled": False, "value": None, "missing": True, "variant": None},
    )

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-77202"))

    assert response["selected_strategy"] == "rule_based"
    assert response["enabled"] is False
    assert response["feature_exists"] is False
    assert response["status"] == "missing"
    assert response["source"] == "fallback"
    assert response["exposure_recorded"] is False
    assert "v2 feature versioning" in response["warning"]


def test_enabled_flag_selects_multivariate_strategy(monkeypatch):
    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {
            "enabled": True,
            "value": "multi_agent",
            "missing": False,
            "variant": "Variant_3",
            "in_experiment": True,
        },
    )

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-77202"))

    assert response["enabled"] is True
    assert response["status"] == "active"
    assert response["source"] == "flagsmith"
    assert response["selected_strategy"] == "multi_agent"
    assert response["flagsmith_value"] == "multi_agent"
    assert response["variant"] == "Variant_3"
    assert response["exposure_recorded"] is True
    assert "warning" not in response


def test_enabled_flag_outside_experiment_is_not_enrolled(monkeypatch):
    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {
            "enabled": True,
            "value": "predictive_ai",
            "missing": False,
            "variant": None,
            "in_experiment": False,
        },
    )

    def fail(**_kwargs):
        raise AssertionError("decision time must not be tracked when not enrolled")

    monkeypatch.setattr(flags, "track_decision_generated", fail)

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-77202"))

    assert response["status"] == "not_enrolled"
    assert response["in_experiment"] is False
    assert response["exposure_recorded"] is False
    assert response["decision_time_recorded"] is False
    assert "not enrolled" in response["warning"]


def test_disabled_flag_reports_disabled_status(monkeypatch):
    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {
            "enabled": False,
            "value": "rule_based",
            "missing": False,
            "variant": "control",
        },
    )

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-77202"))

    assert response["feature_exists"] is True
    assert response["status"] == "disabled"
    assert response["source"] == "fallback"
    assert response["exposure_recorded"] is False


def test_unknown_flag_value_falls_back(monkeypatch):
    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {
            "enabled": True,
            "value": "not_a_strategy",
            "missing": False,
            "variant": "Variant_9",
        },
    )

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-77202"))

    assert response["selected_strategy"] == "rule_based"


def test_conversion_records_event(monkeypatch):
    calls = {}

    def fake_track(**kwargs):
        calls.update(kwargs)

    monkeypatch.setattr(flags, "track_conversion", fake_track)

    response = flags.record_conversion(
        flags.ConversionRequest(shipment_id="SHIP-77202", strategy="rule_based")
    )

    assert response["recorded"] is True
    assert response["event"] == "recommendation_accepted"
    assert response["identity"] == "shipment-SHIP-77202"
    assert calls["identity"] == "shipment-SHIP-77202"
    assert calls["event"] == "recommendation_accepted"
    assert calls["metadata"] == {"strategy": "rule_based"}


def test_conversion_without_flagsmith_is_not_recorded(monkeypatch):
    def missing_key(**_kwargs):
        raise FlagsmithConfigurationError("no key")

    monkeypatch.setattr(flags, "track_conversion", missing_key)

    response = flags.record_conversion(flags.ConversionRequest(shipment_id="SHIP-77202"))

    assert response["recorded"] is False
    assert "not configured" in response["warning"]


def test_strategy_records_decision_time(monkeypatch):
    calls = {}

    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {
            "enabled": True,
            "value": "predictive_ai",
            "missing": False,
            "variant": "predictive_ai",
            "in_experiment": True,
        },
    )

    def fake_decision(**kwargs):
        calls.update(kwargs)

    monkeypatch.setattr(flags, "track_decision_generated", fake_decision)

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-1001"))

    assert response["in_experiment"] is True
    assert response["decision_time_recorded"] is True
    assert response["decision_time_ms"] >= 0
    assert calls["identity"] == "shipment-SHIP-1001"
    assert calls["strategy"] == "predictive_ai"
    assert calls["duration_ms"] == response["decision_time_ms"]


def test_strategy_skips_decision_time_when_disabled(monkeypatch):
    monkeypatch.setattr(
        flags,
        "evaluate_experiment",
        lambda **_kwargs: {
            "enabled": False,
            "value": "rule_based",
            "missing": False,
            "variant": "control",
            "in_experiment": False,
        },
    )

    def fail(**_kwargs):
        raise AssertionError("decision time must not be tracked")

    monkeypatch.setattr(flags, "track_decision_generated", fail)

    response = flags.get_strategy(StrategyRequest(shipment_id="SHIP-77202"))

    assert response["decision_time_recorded"] is False


def test_disruption_records_event(monkeypatch):
    calls = {}

    def fake_disruption(**kwargs):
        calls.update(kwargs)

    monkeypatch.setattr(flags, "track_disruption_detected", fake_disruption)

    response = flags.record_disruption(
        flags.DisruptionRequest(
            shipment_id="SHIP-77203", strategy="multi_agent", reason="late_delivery"
        )
    )

    assert response["recorded"] is True
    assert response["event"] == "disruption_detected"
    assert response["identity"] == "shipment-SHIP-77203"
    assert calls["identity"] == "shipment-SHIP-77203"
    assert calls["strategy"] == "multi_agent"
    assert calls["metadata"] == {"strategy": "multi_agent", "reason": "late_delivery"}


def test_disruption_without_flagsmith_is_not_recorded(monkeypatch):
    def missing_key(**_kwargs):
        raise FlagsmithConfigurationError("no key")

    monkeypatch.setattr(flags, "track_disruption_detected", missing_key)

    response = flags.record_disruption(flags.DisruptionRequest(shipment_id="SHIP-77203"))

    assert response["recorded"] is False
    assert "not configured" in response["warning"]


def test_track_conversion_rejects_unknown_event(monkeypatch):
    from app.integrations.flagsmith import client as flagsmith_client

    def fail(**_kwargs):
        raise AssertionError("unknown events must not reach Flagsmith")

    monkeypatch.setattr(flagsmith_client, "get_flagsmith_client", fail)

    try:
        flagsmith_client.track_conversion(identity="shipment-SHIP-1", event="bogus")
    except ValueError as exc:
        assert "Unsupported Flagsmith event" in str(exc)
    else:
        raise AssertionError("expected ValueError for an unknown event name")

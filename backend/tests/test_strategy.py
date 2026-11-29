from app.integrations.flagsmith.strategy import resolve_strategy


def test_disabled_flag_falls_back_to_rules():
    assert resolve_strategy({"enabled": False, "value": "multi_agent"}) == "rule_based"


def test_valid_strategy_is_returned():
    assert resolve_strategy({"enabled": True, "value": "predictive_ai"}) == "predictive_ai"


def test_unknown_strategy_falls_back_to_rules():
    assert resolve_strategy({"enabled": True, "value": "unknown"}) == "rule_based"


def test_dictionary_strategy_value_is_supported():
    assert resolve_strategy({"enabled": True, "value": {"strategy": "multi_agent"}}) == "multi_agent"

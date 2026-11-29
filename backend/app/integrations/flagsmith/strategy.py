ALLOWED_STRATEGIES = {"rule_based", "predictive_ai", "multi_agent"}


def resolve_strategy(flag_result: dict) -> str:
    if not flag_result.get("enabled"):
        return "rule_based"

    value = flag_result.get("value")
    if isinstance(value, dict):
        value = value.get("strategy")

    if value not in ALLOWED_STRATEGIES:
        return "rule_based"

    return value

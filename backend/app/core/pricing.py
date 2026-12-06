"""Configurable, explicit pricing metadata. Governance cost figures are only
ever computed from this table — never invented. Prices are USD per 1M
tokens; update to match current provider pricing before relying on cost
figures in production."""

PRICING_PER_MILLION_TOKENS: dict[str, dict[str, float]] = {
    "claude-sonnet-5-5": {"input": 3.0, "output": 15.0},
    "claude-opus-5-5": {"input": 15.0, "output": 75.0},
    "claude-haiku-5-5": {"input": 0.8, "output": 4.0},
}


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    rates = PRICING_PER_MILLION_TOKENS.get(model)
    if rates is None:
        return None
    return (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000

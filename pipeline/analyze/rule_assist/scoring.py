"""重要性总分：维度分由 Agent 给出，公式固定可复算。"""

WEIGHTS = {
    "ai_agent": 0.30,
    "consumer_ai": 0.25,
    "cloud_phone": 0.20,
    "industry_heat": 0.15,
    "source_authority": 0.10,
}


def total_score(parts: dict) -> int:
    return round(sum(float(parts[k]) * w for k, w in WEIGHTS.items()))


def with_total(parts: dict) -> dict:
    out = dict(parts)
    out["total"] = total_score(parts)
    return out

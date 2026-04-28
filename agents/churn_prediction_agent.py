from llm_client import LLM_CLIENT
from retention_constants import HIGH_RISK, LOW_RISK, MEDIUM_RISK


class ChurnPredictionAgent:
    """LLM agent responsible for classifying renewal churn risk."""

    def predict(self, intent: str, sentiment: str, rating: int) -> str:
        result = LLM_CLIENT.generate_json(
            "You are a vehicle insurance churn prediction agent.\n"
            "Classify churn risk as exactly one of: LOW RISK, MEDIUM RISK, HIGH RISK.\n"
            "Follow these business rules strongly:\n"
            "- Negative sentiment + price concern/complaint/not renewing => HIGH RISK\n"
            "- Neutral sentiment or uncertainty => MEDIUM RISK\n"
            "- Positive sentiment + willing to renew => LOW RISK\n"
            "Return strict JSON only in this shape: {\"risk_level\":\"HIGH RISK\"}.\n\n"
            f"Intent: {intent}\n"
            f"Sentiment: {sentiment}\n"
            f"Rating: {rating}"
        )
        risk_level = str(result.get("risk_level", "")).upper().strip()
        valid = {LOW_RISK, MEDIUM_RISK, HIGH_RISK}
        if risk_level not in valid:
            raise RuntimeError(f"Churn agent returned invalid risk level: {risk_level}")
        return risk_level

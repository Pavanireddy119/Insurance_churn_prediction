from llm_client import GEMINI_CLIENT
from retention_constants import HIGH_RISK, LOW_RISK, MEDIUM_RISK


class ChurnPredictionAgent:
    """LLM agent responsible for classifying renewal churn risk."""

    def predict(self, intent: str, sentiment: str, rating: int) -> str:
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are a vehicle insurance churn prediction agent.\n"
                "Classify churn risk as exactly one of: LOW RISK, MEDIUM RISK, HIGH RISK.\n"
                "Follow these business rules strongly:\n"
                "- Negative sentiment plus low rating means HIGH RISK.\n"
                "- Neutral sentiment plus unsure intent means MEDIUM RISK.\n"
                "- Positive sentiment plus high rating means LOW RISK.\n"
                "Return only JSON like {\"risk_level\":\"HIGH RISK\"}.\n\n"
                f"Intent: {intent}\n"
                f"Sentiment: {sentiment}\n"
                f"Rating: {rating}"
            )
            risk_level = str(result.get("risk_level", "")).upper().strip()
            if risk_level in {LOW_RISK, MEDIUM_RISK, HIGH_RISK}:
                return risk_level
        except Exception:
            pass

        if sentiment == "negative" and rating <= 2:
            return HIGH_RISK
        if intent == "not renew" or (sentiment == "negative" and intent == "unsure"):
            return HIGH_RISK
        if sentiment == "neutral" and intent == "unsure":
            return MEDIUM_RISK
        if sentiment == "positive" and rating >= 4 and intent == "renew":
            return LOW_RISK
        if rating <= 3 or intent == "unsure":
            return MEDIUM_RISK
        return LOW_RISK

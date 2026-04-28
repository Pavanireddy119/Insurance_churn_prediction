from models import SurveyResponse
from llm_client import LLM_CLIENT


class IntentAnalysisAgent:
    """LLM agent responsible for understanding renewal intent."""

    def analyze(self, response: SurveyResponse) -> str:
        result = LLM_CLIENT.generate_json(
            "You are an insurance renewal intent analysis agent.\n"
            "Classify the customer's renewal intent as exactly one of: "
            "renew, unsure, not renew.\n"
            "Return strict JSON only in this shape: {\"intent\":\"renew\"}.\n\n"
            f"Survey selected intent: {response.intent}\n"
            f"Rating: {response.rating}\n"
            f"Feedback: {response.feedback_text}"
        )
        normalized = str(result.get("intent", "")).lower().strip()
        valid = {"renew", "unsure", "not renew"}
        if normalized not in valid:
            raise RuntimeError(f"Intent agent returned invalid intent: {normalized}")
        return normalized

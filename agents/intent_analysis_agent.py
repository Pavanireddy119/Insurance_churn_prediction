from models import SurveyResponse
from llm_client import GEMINI_CLIENT


class IntentAnalysisAgent:
    """LLM agent responsible for understanding renewal intent."""

    def analyze(self, response: SurveyResponse) -> str:
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are an insurance renewal intent analysis agent.\n"
                "Classify the customer's renewal intent as exactly one of: "
                "renew, unsure, not renew.\n"
                "Return only JSON like {\"intent\":\"unsure\"}.\n\n"
                f"Survey selected intent: {response.intent}\n"
                f"Rating: {response.rating}\n"
                f"Feedback: {response.feedback_text}"
            )
            intent = str(result.get("intent", "")).lower().strip()
            if intent in {"renew", "unsure", "not renew"}:
                return intent
        except Exception:
            pass

        text = f"{response.intent} {response.feedback_text}".lower()
        if any(
            phrase in text
            for phrase in ("not renew", "no renewal", "cancel", "switch")
        ):
            return "not renew"
        if any(phrase in text for phrase in ("unsure", "maybe", "thinking", "not sure")):
            return "unsure"
        if any(phrase in text for phrase in ("renew", "continue", "yes")):
            return "renew"
        return "unsure"

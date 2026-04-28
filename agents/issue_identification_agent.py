from models import SurveyResponse
from llm_client import LLM_CLIENT


class IssueIdentificationAgent:
    """LLM agent responsible for identifying key churn issues."""

    def analyze(self, response: SurveyResponse) -> list[str]:
        result = LLM_CLIENT.generate_json(
            "You are a churn issue extraction agent for vehicle insurance.\n"
            "Extract key issues from feedback using short labels "
            "such as price, service, claims, coverage, renewal process, competitor, "
            "or general renewal follow-up.\n"
            "Return strict JSON only in this shape: {\"issues\":[\"price\",\"claims\"]}.\n\n"
            f"Rating: {response.rating}\n"
            f"Intent: {response.intent}\n"
            f"Feedback: {response.feedback_text}"
        )
        issues = result.get("issues", [])
        if not isinstance(issues, list):
            raise RuntimeError("Issue agent returned invalid issues payload.")
        cleaned = [str(issue).strip().lower() for issue in issues if str(issue).strip()]
        return cleaned or ["general renewal follow-up"]

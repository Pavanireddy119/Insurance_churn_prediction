from models import SurveyResponse
from llm_client import GEMINI_CLIENT
from retention_constants import ISSUE_KEYWORDS


class IssueIdentificationAgent:
    """LLM agent responsible for identifying key churn issues."""

    def analyze(self, response: SurveyResponse) -> list[str]:
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are a churn issue extraction agent for vehicle insurance.\n"
                "Extract the customer's key issues from feedback. Use short issue labels "
                "such as price, service, claims, coverage, renewal process, competitor, "
                "or general renewal follow-up.\n"
                "Return only JSON like {\"issues\":[\"price\",\"claims\"]}.\n\n"
                f"Rating: {response.rating}\n"
                f"Intent: {response.intent}\n"
                f"Feedback: {response.feedback_text}"
            )
            issues = result.get("issues", [])
            if isinstance(issues, list):
                cleaned = [str(issue).strip().lower() for issue in issues if str(issue).strip()]
                if cleaned:
                    return cleaned
        except Exception:
            pass

        text = response.feedback_text.lower()
        issues = [
            issue
            for issue, keywords in ISSUE_KEYWORDS.items()
            if any(keyword in text for keyword in keywords)
        ]
        return issues or ["general renewal follow-up"]

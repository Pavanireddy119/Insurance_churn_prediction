from typing import Iterable

from llm_client import GEMINI_CLIENT
from retention_constants import HIGH_RISK, MEDIUM_RISK


class RecommendationAgent:
    """LLM agent responsible for choosing the retention action."""

    def recommend(self, risk_level: str, issues: Iterable[str]) -> str:
        issue_text = ", ".join(issues)
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are a vehicle insurance retention recommendation agent.\n"
                "Create one short recommendation for the company based on churn risk.\n"
                "For HIGH RISK include a 10-30% discount, benefits, and urgency.\n"
                "For MEDIUM RISK include reminder, benefits, and a small incentive.\n"
                "For LOW RISK include a simple renewal reminder.\n"
                "Return only JSON like {\"recommendation\":\"Offer a 20% renewal discount...\"}.\n\n"
                f"Risk level: {risk_level}\n"
                f"Key issues: {issue_text}"
            )
            recommendation = str(result.get("recommendation", "")).strip()
            if recommendation:
                return recommendation
        except Exception:
            pass

        if risk_level == HIGH_RISK:
            discount = "20%" if "price" in issue_text else "15%"
            return (
                f"Offer a {discount} renewal discount, highlight vehicle policy "
                "benefits, and create urgency before expiry."
            )
        if risk_level == MEDIUM_RISK:
            return "Send a renewal reminder with key vehicle insurance benefits and a small incentive."
        return "Send a simple vehicle insurance renewal reminder."

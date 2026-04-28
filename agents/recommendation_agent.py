from typing import Iterable

from retention_constants import HIGH_RISK, LOW_RISK, MEDIUM_RISK


class RecommendationAgent:
    """LLM agent responsible for choosing the retention action."""

    def recommend(self, risk_level: str, issues: Iterable[str], rating: int = 3) -> str:
        issue_set = {str(issue).strip().lower() for issue in issues if str(issue).strip()}

        if risk_level == HIGH_RISK:
            if "price" in issue_set:
                return "Offer a strong renewal discount and connect with a senior advisor within 24 hours."
            if "claims" in issue_set:
                return "Offer a renewal discount and fast claims support to retain the customer."
            if "service" in issue_set:
                return "Offer a renewal discount and priority service restoration."
            if "coverage" in issue_set:
                return "Offer a renewal discount plus a tailored coverage review."
            return "Offer a renewal discount with urgent retention support."

        if risk_level == MEDIUM_RISK:
            if "price" in issue_set:
                return "Offer loyalty review options and special renewal offers."
            if issue_set.intersection({"claims", "service"}):
                return "Offer targeted support options and service improvement offers."
            if "coverage" in issue_set:
                return "Offer a coverage review plus additional renewal offers."
            return "Offer renewal options and loyalty offers to keep the policy."

        if risk_level == LOW_RISK:
            return "Explain the renewal process and provide the digital renewal link."

        return "Explain the renewal process and provide the digital renewal link."

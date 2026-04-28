from typing import Iterable

from llm_client import LLM_CLIENT
from models import CustomerDetails
from retention_constants import HIGH_RISK, LOW_RISK, MEDIUM_RISK


class CommunicationAgent:
    """LLM agent responsible for customer and internal communication."""

    def customer_message(
        self,
        customer: CustomerDetails,
        risk_level: str,
        recommendation: str,
        rating: int = 3,
        issues: Iterable[str] = (),
    ) -> str:
        issue_set = {str(issue).strip().lower() for issue in issues if str(issue).strip()}
        recommendation_lower = recommendation.lower()

        if "price" in issue_set or "premium" in recommendation_lower or "25%" in recommendation:
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for your feedback on your {customer.policy}. We understand that premium value matters.\n\n"
                f"Based on your rating of {rating}/5, we're offering a 25% renewal discount and a premium review. "
                f"Our senior advisor will also reach out "
                f"within 24 hours to discuss how we can better meet your needs.\n\n"
                f"Your policy expires on {customer.expiry}. Please renew soon to maintain continuous coverage.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif "claims" in issue_set or "claim" in recommendation_lower:
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for telling us about your claims concern with your {customer.policy}. "
                f"We're sorry this experience did not meet your expectations.\n\n"
                f"Based on your rating of {rating}/5, we're assigning claim escalation support, waiving the processing fee, "
                f"and adding a 15% renewal discount. A claims specialist will contact you shortly.\n\n"
                f"Your policy expires on {customer.expiry}. We'll help resolve the issue before you make your renewal decision.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif "service" in issue_set or "priority support" in recommendation_lower or "service assurance" in recommendation_lower:
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for sharing your concerns about your {customer.policy}. We take service quality seriously and "
                f"want to make this right.\n\n"
                f"Based on your rating of {rating}/5, we're arranging a priority support callback, adding our Service Assurance "
                f"program, and offering a 15% renewal discount.\n\n"
                f"Your policy expires on {customer.expiry}. A specialist will contact you shortly.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif "coverage" in issue_set:
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for sharing your coverage feedback on your {customer.policy}. "
                f"We want your policy to fit your needs clearly.\n\n"
                f"Based on your rating of {rating}/5, we're offering a free coverage review, add-on consultation, "
                f"and a 12% renewal discount.\n\n"
                f"Your policy expires on {customer.expiry}. A specialist will help you compare your options before renewal.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif risk_level == HIGH_RISK:
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for your feedback on your {customer.policy}. We understand your renewal decision is important.\n\n"
                f"Based on your rating of {rating}/5, we're offering a renewal discount and priority support to help keep your coverage in place. "
                f"One of our advisors will contact you soon to review your options and make renewal easier.\n\n"
                f"Your policy expires on {customer.expiry}. Please reach out soon to take advantage of this offer.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        elif risk_level == MEDIUM_RISK:
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for responding to our survey about your {customer.policy}. We appreciate your feedback.\n\n"
                f"As a valued customer, we'd like to present you with special renewal offers tailored to your needs: {recommendation}. "
                f"This can help you get more value from your policy as you decide what to do next.\n\n"
                f"Your policy expires on {customer.expiry}. Let us know if you would like help choosing the best option.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        else:
            loyalty_line = "When you're ready, you can renew quickly through our digital renewal link."
            core_message = (
                f"Hi {customer.name},\n\n"
                f"Thank you for your positive feedback on your {customer.policy}! We're glad you're satisfied with your coverage.\n\n"
                f"Your policy expires on {customer.expiry}. {loyalty_line} "
                f"If you prefer, we can also walk you through the renewal process step by step.\n\n"
                f"Best regards,\nThe Insurance Team"
            )
        
        return core_message

    def internal_alert(
        self,
        customer: CustomerDetails,
        risk_level: str,
        intent: str,
        sentiment: str,
        issues: Iterable[str],
        recommendation: str,
    ) -> str:
        result = LLM_CLIENT.generate_json(
            "You are an internal insurance operations alert agent.\n"
            "Write a concise internal alert with customer name, risk level, reason, "
            "and suggested action.\n"
            "Return strict JSON only in this shape: {\"internal_alert\":\"...\"}.\n\n"
            f"Customer name: {customer.name}\n"
            f"Policy: {customer.policy}\n"
            f"Risk level: {risk_level}\n"
            f"Intent: {intent}\n"
            f"Sentiment: {sentiment}\n"
            f"Issues: {', '.join(issues)}\n"
            f"Recommendation: {recommendation}"
        )
        alert = str(result.get("internal_alert", "")).strip()
        if not alert:
            raise RuntimeError("Communication agent returned an empty internal alert.")
        return alert

from typing import Iterable

from llm_client import GEMINI_CLIENT
from models import CustomerDetails
from retention_constants import HIGH_RISK, MEDIUM_RISK


class CommunicationAgent:
    """LLM agent responsible for customer and internal communication."""

    def customer_message(
        self,
        customer: CustomerDetails,
        risk_level: str,
        recommendation: str,
    ) -> str:
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are a vehicle insurance customer communication agent.\n"
                "Write a short, friendly renewal follow-up email/SMS message.\n"
                "Personalize with customer name, policy, expiry, and offer if any.\n"
                "Keep it under 60 words. Return only JSON like "
                "{\"customer_message\":\"Hi ...\"}.\n\n"
                f"Customer name: {customer.name}\n"
                f"Policy: {customer.policy}\n"
                f"Premium: {customer.premium}\n"
                f"Expiry: {customer.expiry}\n"
                f"Risk level: {risk_level}\n"
                f"Recommendation: {recommendation}"
            )
            message = str(result.get("customer_message", "")).strip()
            if message:
                return message
        except Exception:
            pass

        if risk_level == HIGH_RISK:
            offer = "a special renewal discount"
            if "20%" in recommendation:
                offer = "a 20% renewal discount"
            elif "15%" in recommendation:
                offer = "a 15% renewal discount"
            return (
                f"Hi {customer.name}, your {customer.policy} expires on {customer.expiry}. "
                f"We value you and can help with {offer}. "
                "Please renew soon to keep your vehicle coverage active."
            )
        if risk_level == MEDIUM_RISK:
            return (
                f"Hi {customer.name}, your {customer.policy} renewal is coming up on "
                f"{customer.expiry}. Renew now to continue your vehicle insurance "
                "benefits, with a small incentive available for timely renewal."
            )
        return (
            f"Hi {customer.name}, your {customer.policy} expires on {customer.expiry}. "
            "Renew today to keep your vehicle protection active without interruption."
        )

    def internal_alert(
        self,
        customer: CustomerDetails,
        risk_level: str,
        intent: str,
        sentiment: str,
        issues: Iterable[str],
        recommendation: str,
    ) -> str:
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are an internal insurance operations alert agent.\n"
                "Write a concise internal alert with customer name, risk level, reason, "
                "and suggested action. Return only JSON like {\"internal_alert\":\"...\"}.\n\n"
                f"Customer name: {customer.name}\n"
                f"Policy: {customer.policy}\n"
                f"Risk level: {risk_level}\n"
                f"Intent: {intent}\n"
                f"Sentiment: {sentiment}\n"
                f"Issues: {', '.join(issues)}\n"
                f"Recommendation: {recommendation}"
            )
            alert = str(result.get("internal_alert", "")).strip()
            if alert:
                return alert
        except Exception:
            pass

        issue_text = ", ".join(issues)
        return (
            f"Customer: {customer.name} | Risk: {risk_level} | Reason: intent={intent}, "
            f"sentiment={sentiment}, issues={issue_text} | Suggested action: {recommendation}"
        )

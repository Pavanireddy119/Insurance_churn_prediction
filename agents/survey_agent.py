from models import CustomerDetails
from llm_client import LLM_CLIENT


class SurveyAgent:
    """Agent responsible for stage 1: survey message generation."""

    def generate_message(self, customer: CustomerDetails, survey_link: str) -> str:
        fallback_message = (
            f"Hi {customer.name},\n\n"
            f"Your {customer.policy} policy is approaching renewal. "
            "Please take a quick 1-minute survey to share your renewal intent or concerns:\n"
            f"{survey_link}\n\n"
            "Thank you for your time."
        )
        try:
            result = LLM_CLIENT.generate_json(
                "You are an insurance survey outreach agent.\n"
                "Create a short survey initiation message (1-2 lines), friendly and professional.\n"
                "Ask about renewal intent or concerns.\n"
                "Return strict JSON only in this shape: {\"survey_message\":\"...\"}.\n\n"
                f"Customer name: {customer.name}\n"
                f"Policy type: {customer.policy}\n"
                f"Policy expiry: {customer.expiry}\n"
                f"Survey link: {survey_link}"
            )
        except RuntimeError as error:
            print(f"SurveyAgent warning: using fallback survey message ({error})")
            return fallback_message

        message = str(result.get("survey_message", "")).strip()
        return message or fallback_message

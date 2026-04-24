from models import CustomerDetails


class SurveyAgent:
    """Agent responsible for stage 1: survey message generation."""

    def generate_message(self, customer: CustomerDetails, survey_link: str) -> str:
        return (
            f"Hi {customer.name}, your {customer.policy} policy is due for renewal on "
            f"{customer.expiry}. We would love to understand your renewal preference. "
            f"Please share quick feedback here: {survey_link}. Thank you!"
        )

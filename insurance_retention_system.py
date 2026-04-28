"""Coordinator for the agent-based vehicle insurance retention workflow."""

from __future__ import annotations

import json
from typing import Any, Dict, Iterable, Optional

from agents import (
    ChurnPredictionAgent,
    CommunicationAgent,
    IntentAnalysisAgent,
    IssueIdentificationAgent,
    RecommendationAgent,
    SentimentAnalysisAgent,
    SurveyAgent,
)
from models import AnalysisResult, CustomerDetails, SurveyResponse
from retention_constants import HIGH_RISK, LOW_RISK, MEDIUM_RISK


class InsuranceRetentionAgentSystem:
    """Coordinator that runs all retention agents in sequence."""

    def __init__(self) -> None:
        self.survey_agent = SurveyAgent()
        self.intent_agent = IntentAnalysisAgent()
        self.sentiment_agent = SentimentAnalysisAgent()
        self.issue_agent = IssueIdentificationAgent()
        self.churn_agent = ChurnPredictionAgent()
        self.recommendation_agent = RecommendationAgent()
        self.communication_agent = CommunicationAgent()

    def send_survey(self, customer: CustomerDetails, survey_link: str) -> Dict[str, str]:
        message = self.survey_agent.generate_message(customer, survey_link)
        return {
            "intent": "",
            "sentiment": "",
            "risk_level": "",
            "recommendation": "Send personalized vehicle insurance renewal survey.",
            "customer_message": message,
            "internal_alert": (
                f"Customer: {customer.name} | Risk: pending survey | "
                "Reason: no survey response received | Suggested action: send survey link"
            ),
        }

    def process_response(
        self,
        customer: CustomerDetails,
        response: SurveyResponse,
    ) -> Dict[str, str]:
        analysis = self.analyze_response(response)
        return {
            "intent": analysis.intent,
            "sentiment": analysis.sentiment,
            "risk_level": analysis.risk_level,
            "recommendation": analysis.recommendation,
            "customer_message": self.communication_agent.customer_message(
                customer,
                analysis.risk_level,
                analysis.recommendation,
                response.rating,
                analysis.issues,
            ),
            "internal_alert": self.communication_agent.internal_alert(
                customer,
                analysis.risk_level,
                analysis.intent,
                analysis.sentiment,
                analysis.issues,
                analysis.recommendation,
            ),
        }

    def analyze_response(self, response: SurveyResponse) -> AnalysisResult:
        intent = self.intent_agent.analyze(response)
        sentiment = self.sentiment_agent.analyze(response)
        issues = self.issue_agent.analyze(response)
        risk_level = self.churn_agent.predict(intent, sentiment, response.rating)
        recommendation = self.recommendation_agent.recommend(risk_level, issues, response.rating)
        return AnalysisResult(
            intent=intent,
            sentiment=sentiment,
            issues=issues,
            risk_level=risk_level,
            recommendation=recommendation,
        )


DEFAULT_AGENT_SYSTEM = InsuranceRetentionAgentSystem()


def generate_survey_message(customer: CustomerDetails, survey_link: str) -> str:
    """Compatibility wrapper that delegates to SurveyAgent."""
    return DEFAULT_AGENT_SYSTEM.survey_agent.generate_message(customer, survey_link)


def normalize_intent(intent: str, feedback_text: str = "") -> str:
    """Compatibility wrapper that delegates to IntentAnalysisAgent."""
    return DEFAULT_AGENT_SYSTEM.intent_agent.analyze(
        SurveyResponse(rating=3, intent=intent, feedback_text=feedback_text)
    )


def extract_sentiment(rating: int, feedback_text: str) -> str:
    """Compatibility wrapper that delegates to SentimentAnalysisAgent."""
    return DEFAULT_AGENT_SYSTEM.sentiment_agent.analyze(
        SurveyResponse(rating=rating, intent="", feedback_text=feedback_text)
    )


def identify_key_issues(feedback_text: str) -> list[str]:
    """Compatibility wrapper that delegates to IssueIdentificationAgent."""
    return DEFAULT_AGENT_SYSTEM.issue_agent.analyze(
        SurveyResponse(rating=3, intent="", feedback_text=feedback_text)
    )


def classify_risk(intent: str, sentiment: str, rating: int) -> str:
    """Compatibility wrapper that delegates to ChurnPredictionAgent."""
    return DEFAULT_AGENT_SYSTEM.churn_agent.predict(intent, sentiment, rating)


def build_recommendation(risk_level: str, issues: Iterable[str]) -> str:
    """Compatibility wrapper that delegates to RecommendationAgent."""
    return DEFAULT_AGENT_SYSTEM.recommendation_agent.recommend(risk_level, issues)


def build_customer_message(
    customer: CustomerDetails,
    risk_level: str,
    recommendation: str,
    rating: int = 3,
    issues: Iterable[str] = (),
) -> str:
    """Compatibility wrapper that delegates to CommunicationAgent."""
    return DEFAULT_AGENT_SYSTEM.communication_agent.customer_message(
        customer,
        risk_level,
        recommendation,
        rating,
        issues,
    )


def build_internal_alert(
    customer: CustomerDetails,
    risk_level: str,
    intent: str,
    sentiment: str,
    issues: Iterable[str],
    recommendation: str,
) -> str:
    """Compatibility wrapper that delegates to CommunicationAgent."""
    return DEFAULT_AGENT_SYSTEM.communication_agent.internal_alert(
        customer,
        risk_level,
        intent,
        sentiment,
        issues,
        recommendation,
    )


def process_survey_response(
    customer: CustomerDetails | Dict[str, Any],
    survey_response: SurveyResponse | Dict[str, Any],
) -> Dict[str, str]:
    """Process a completed survey response by using the agent system."""
    customer_details = _coerce_customer(customer)
    response = _coerce_response(survey_response)
    return DEFAULT_AGENT_SYSTEM.process_response(customer_details, response)


def run_retention_workflow(
    customer: CustomerDetails | Dict[str, Any],
    survey_response: Optional[SurveyResponse | Dict[str, Any]] = None,
    survey_link: str = "https://example.com/renewal-survey",
) -> Dict[str, str]:
    """Run survey sending or response processing, depending on response presence."""
    customer_details = _coerce_customer(customer)
    if survey_response is None:
        return DEFAULT_AGENT_SYSTEM.send_survey(customer_details, survey_link)

    return process_survey_response(customer_details, survey_response)


def to_json(result: Dict[str, str]) -> str:
    return json.dumps(result, indent=2)


def _coerce_customer(customer: CustomerDetails | Dict[str, Any]) -> CustomerDetails:
    if isinstance(customer, CustomerDetails):
        return customer
    return CustomerDetails(
        name=str(customer["name"]),
        policy=str(customer["policy"]),
        premium=float(customer["premium"]),
        expiry=str(customer["expiry"]),
    )


def _coerce_response(response: SurveyResponse | Dict[str, Any]) -> SurveyResponse:
    if isinstance(response, SurveyResponse):
        return response
    return SurveyResponse(
        rating=int(response["rating"]),
        intent=str(response["intent"]),
        feedback_text=str(response.get("feedback_text", "")),
    )


if __name__ == "__main__":
    sample_customer = CustomerDetails(
        name="Asha Rao",
        policy="Comprehensive Car Insurance",
        premium=18000,
        expiry="2026-05-31",
    )
    sample_response = SurveyResponse(
        rating=2,
        intent="unsure",
        feedback_text="The premium feels expensive and claims settlement was delayed.",
    )
    print(to_json(run_retention_workflow(sample_customer, sample_response)))

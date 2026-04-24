from dataclasses import dataclass


@dataclass(frozen=True)
class CustomerDetails:
    name: str
    policy: str
    premium: float
    expiry: str


@dataclass(frozen=True)
class SurveyResponse:
    rating: int
    intent: str
    feedback_text: str


@dataclass(frozen=True)
class AnalysisResult:
    intent: str
    sentiment: str
    issues: list[str]
    risk_level: str
    recommendation: str

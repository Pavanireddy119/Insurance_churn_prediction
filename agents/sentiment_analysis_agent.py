from models import SurveyResponse
from llm_client import LLM_CLIENT


class SentimentAnalysisAgent:
    """LLM agent responsible for extracting positive, neutral, or negative sentiment."""

    def analyze(self, response: SurveyResponse) -> str:
        result = LLM_CLIENT.generate_json(
            "You are a customer sentiment analysis agent for vehicle insurance.\n"
            "Classify sentiment as exactly one of: positive, neutral, negative.\n"
            "Use rating and feedback together.\n"
            "Return strict JSON only in this shape: {\"sentiment\":\"negative\"}.\n\n"
            f"Rating: {response.rating}\n"
            f"Intent: {response.intent}\n"
            f"Feedback: {response.feedback_text}"
        )
        sentiment = str(result.get("sentiment", "")).lower().strip()
        valid = {"positive", "neutral", "negative"}
        if sentiment not in valid:
            raise RuntimeError(f"Sentiment agent returned invalid sentiment: {sentiment}")
        return sentiment

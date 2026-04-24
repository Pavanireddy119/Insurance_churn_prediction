from models import SurveyResponse
from llm_client import GEMINI_CLIENT
from retention_constants import NEGATIVE_WORDS, POSITIVE_WORDS


class SentimentAnalysisAgent:
    """LLM agent responsible for extracting positive, neutral, or negative sentiment."""

    def analyze(self, response: SurveyResponse) -> str:
        try:
            result = GEMINI_CLIENT.generate_json(
                "You are a customer sentiment analysis agent for vehicle insurance.\n"
                "Classify sentiment as exactly one of: positive, neutral, negative.\n"
                "Use rating and feedback together. Return only JSON like "
                "{\"sentiment\":\"negative\"}.\n\n"
                f"Rating: {response.rating}\n"
                f"Intent: {response.intent}\n"
                f"Feedback: {response.feedback_text}"
            )
            sentiment = str(result.get("sentiment", "")).lower().strip()
            if sentiment in {"positive", "neutral", "negative"}:
                return sentiment
        except Exception:
            pass

        text = response.feedback_text.lower()
        positive_hits = _count_keyword_hits(text, POSITIVE_WORDS)
        negative_hits = _count_keyword_hits(text, NEGATIVE_WORDS)

        if response.rating <= 2 or negative_hits > positive_hits:
            return "negative"
        if response.rating >= 4 and positive_hits >= negative_hits:
            return "positive"
        return "neutral"


def _count_keyword_hits(text: str, keywords: set[str]) -> int:
    return sum(1 for keyword in keywords if keyword in text)

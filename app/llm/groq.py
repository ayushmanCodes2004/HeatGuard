from langchain_groq import ChatGroq

from app.core.config import Settings
from app.core.errors import SearchError


def create_chat_model(settings: Settings) -> ChatGroq:
    api_key = settings.groq_api_key
    if api_key is None or not api_key.get_secret_value():
        raise SearchError(
            "GROQ_API_KEY is not configured. Add it to Map/.env and restart the app.",
            503,
        )
    return ChatGroq(
        model=settings.groq_model,
        temperature=settings.groq_temperature,
        api_key=api_key.get_secret_value(),
        timeout=settings.groq_timeout_seconds,
        max_retries=settings.groq_max_retries,
    )


from config.settings import settings


def get_model(provider: str | None = None):
    """Create the configured Agno model."""

    provider = (
        provider or settings.llm_provider
    ).strip().lower()

    if provider == "groq":

        from agno.models.groq import Groq

        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is not configured."
            )

        return Groq(
            id=settings.groq_model,
            api_key=settings.groq_api_key,
        )

    if provider == "gemini":

        from agno.models.google import Gemini

        if not settings.google_api_key:
            raise ValueError(
                "GOOGLE_API_KEY is not configured."
            )

        return Gemini(
            id=settings.gemini_model,
            api_key=settings.google_api_key,
        )

    raise ValueError(
        f"Unsupported LLM provider: {provider}"
    )

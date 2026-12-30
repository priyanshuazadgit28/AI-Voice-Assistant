import os
from langchain_groq import ChatGroq

DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def get_llm(temperature: float = 0.3) -> ChatGroq:
    """Return a configured ChatGroq LLM instance using GROQ_API_KEY from env."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not set in environment / .env. "
            "Get a free key at https://console.groq.com/keys and add GROQ_API_KEY=... to .env."
        )
    return ChatGroq(
        model=os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL),
        api_key=api_key,
        temperature=temperature,
        max_retries=3,
    )

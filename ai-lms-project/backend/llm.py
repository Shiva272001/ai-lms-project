import os
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_groq import ChatGroq

load_dotenv()


def _build_provider_llm(provider: str, temperature: float):
    if provider == "groq":
        return ChatGroq(
            groq_api_key=os.getenv("GROQ_API_KEY"),
            model_name=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
            temperature=temperature,
            timeout=30,
            max_retries=2,
        )

    if provider == "openai":
        return ChatOpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            temperature=temperature,
            timeout=30,
            max_retries=2,
        )

    if provider in ["gemini", "google"]:
        return ChatGoogleGenerativeAI(
            google_api_key=os.getenv("GOOGLE_API_KEY"),
            model=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
            temperature=temperature,
            timeout=30,
            max_retries=2,
        )

    raise Exception(f"Unsupported AI_PROVIDER: {provider}")


def get_llm(temperature=0.4, provider=None):
    explicit_provider = provider is not None
    selected = (provider or os.getenv("AI_PROVIDER", "gemini")).lower()
    primary = _build_provider_llm(selected, temperature)

    # For general text calls, attach an automatic fallback in case the primary
    # provider is geo-blocked (e.g. Gemini on Render EU) or rate-limited.
    if not explicit_provider:
        fallbacks = []
        if selected in ["gemini", "google"] and os.getenv("GROQ_API_KEY"):
            fallbacks.append(_build_provider_llm("groq", temperature))
        elif selected == "groq" and os.getenv("GOOGLE_API_KEY"):
            fallbacks.append(_build_provider_llm("gemini", temperature))
        if fallbacks:
            return primary.with_fallbacks(fallbacks)

    return primary


def extract_text(response) -> str:
    """Normalize a LangChain response or content-block list into a plain string."""
    content = response.content if hasattr(response, "content") else response
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if "text" in block:
                    parts.append(str(block.get("text", "")))
            elif isinstance(block, str):
                parts.append(block)
        return "".join(parts).strip()
    return str(content).strip()


# Usage example:
llm = get_llm(provider="gemini")

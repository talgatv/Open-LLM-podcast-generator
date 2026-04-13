from openai import OpenAI
from django.conf import settings

# Default context window sizes for known models (in tokens)
MODEL_CONTEXT_WINDOWS = {
    "openai/gpt-4o": 128000,
    "openai/gpt-4o-mini": 128000,
    "openai/gpt-4.1": 1000000,
    "openai/gpt-4.1-mini": 1000000,
    "anthropic/claude-sonnet-4-20250514": 200000,
    "anthropic/claude-opus-4-20250514": 200000,
    "google/gemini-2.5-pro": 1000000,
    "meta-llama/llama-4-maverick": 1000000,
    "meta-llama/llama-4-scout": 512000,
    "deepseek/deepseek-chat-v3-0324": 128000,
}

DEFAULT_CONTEXT_WINDOW = 128000


def estimate_tokens(text):
    """Rough token estimate. ~1 token per 3 chars for mixed Russian/English text."""
    return len(text) // 3


def get_context_window(provider=None):
    """Get context window size for the given provider's model."""
    if provider and provider.model_name in MODEL_CONTEXT_WINDOWS:
        return MODEL_CONTEXT_WINDOWS[provider.model_name]
    return DEFAULT_CONTEXT_WINDOW


def get_llm_client(provider=None):
    """Return an OpenAI-compatible client configured for the given provider."""
    if provider:
        return OpenAI(
            api_key=provider.api_key,
            base_url=provider.api_base_url,
        )
    return OpenAI(
        api_key=settings.OPENROUTER_API_KEY,
        base_url=settings.OPENROUTER_BASE_URL,
    )


def llm_chat(messages, provider=None, model=None, temperature=0.8, max_tokens=4096):
    """Send a chat completion request and return the response text."""
    client = get_llm_client(provider)
    model_name = model or (provider.model_name if provider else "openai/gpt-4o")

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


def llm_chat_json(messages, provider=None, model=None, temperature=0.7, max_tokens=4096):
    """Send a chat completion request expecting JSON response."""
    client = get_llm_client(provider)
    model_name = model or (provider.model_name if provider else "openai/gpt-4o")

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content

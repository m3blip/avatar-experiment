"""Thin wrapper so both conditions call the exact same model with the same settings."""

import config


def chat_completion(provider: str, api_key: str, model: str, history: list[dict]) -> str:
    """history: list of {"role": "user"|"assistant", "content": str} (no system message)."""
    provider = provider.lower()

    if provider == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=model,
            temperature=config.TEMPERATURE,
            max_tokens=config.MAX_TOKENS,
            messages=[{"role": "system", "content": config.SYSTEM_PROMPT}, *history],
        )
        return resp.choices[0].message.content.strip()

    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=model,
            temperature=config.TEMPERATURE,
            max_tokens=config.MAX_TOKENS,
            system=config.SYSTEM_PROMPT,
            messages=history,
        )
        return "".join(b.text for b in resp.content if b.type == "text").strip()

    raise ValueError(f"Unknown LLM_PROVIDER: {provider!r} (use 'openai' or 'anthropic')")

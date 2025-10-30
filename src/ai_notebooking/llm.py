"""Small OpenAI wrapper that reads `OPENAI_API_KEY` from the environment.

This module intentionally does NOT accept keys from the chat. Set the environment
variable `OPENAI_API_KEY` before running code that calls the LLM.
"""
import os
from typing import Dict, Any, Optional

try:
    import openai
except Exception:  # pragma: no cover - runtime dependency
    openai = None


def has_key() -> bool:
    return bool(os.environ.get('OPENAI_API_KEY')) and openai is not None


def ensure_client():
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        raise RuntimeError('OPENAI_API_KEY not set in environment')
    if openai is None:
        raise RuntimeError('openai package not available; install requirements')
    openai.api_key = key
    return openai


def chat_completion(messages: list, model: str = 'gpt-3.5-turbo', max_tokens: int = 1024) -> Dict[str, Any]:
    """Call the OpenAI ChatCompletion API and return the response dict.

    Raises RuntimeError if the key is missing.
    """
    client = ensure_client()
    resp = client.ChatCompletion.create(model=model, messages=messages, max_tokens=max_tokens)
    return resp


def simple_feedback(prompt: str, model: str = 'gpt-3.5-turbo') -> Optional[str]:
    """Convenience wrapper: send a prompt and return assistant text if available.

    Returns None if the LLM is not configured.
    """
    if not has_key():
        return None
    messages = [
        {"role": "system", "content": "You are an expert VEX AI notebook grader. Provide concise, rubric-linked feedback."},
        {"role": "user", "content": prompt}
    ]
    resp = chat_completion(messages, model=model)
    # Extract assistant text safely
    try:
        return resp['choices'][0]['message']['content']
    except Exception:
        return None

"""Minimal OpenAI-compatible Chat Completions client (stdlib)."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from askt.llm.config import LLMConfig


class LLMClientError(RuntimeError):
    """Remote LLM call failed."""


def chat_completion(
    config: LLMConfig,
    messages: list[dict[str, str]],
    *,
    timeout: float = 60.0,
) -> str:
    url = f"{config.base_url.rstrip('/')}/chat/completions"
    body = json.dumps(
        {
            "model": config.model,
            "messages": messages,
            "temperature": 0,
        }
    ).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if config.api_key:
        headers["Authorization"] = f"Bearer {config.api_key}"
    req = urllib.request.Request(
        url,
        data=body,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise LLMClientError(
            f"LLM HTTP {exc.code} from {config.base_url}: {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise LLMClientError(f"LLM request failed: {exc}") from exc
    except TimeoutError as exc:
        raise LLMClientError("LLM request timed out") from exc

    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMClientError(f"Unexpected LLM response shape: {payload!r}") from exc
    if not isinstance(content, str) or not content.strip():
        raise LLMClientError("LLM returned empty content")
    return content

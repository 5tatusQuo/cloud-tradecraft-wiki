from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

import httpx


class LLMProvider(Protocol):
    def complete(self, prompt: str) -> str:
        """Return compiled Markdown for a wiki page."""


class LLMError(RuntimeError):
    """Raised when a provider cannot return usable generated content."""


@dataclass(frozen=True)
class DryRunProvider:
    """A deterministic provider used for tests and local validation."""

    def complete(self, prompt: str) -> str:
        return prompt


@dataclass(frozen=True)
class OpenAICompatibleProvider:
    api_key: str
    model: str
    base_url: str = "https://api.openai.com/v1"
    timeout: float = 60.0

    def complete(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a careful security wiki editor. Write concise Markdown, "
                        "preserve source citations exactly, and do not invent facts."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            response = httpx.post(
                f"{self.base_url.rstrip('/')}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM request failed: {exc}") from exc
        data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("LLM response did not include message content") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMError("LLM response content was empty")
        return content.strip() + "\n"


def provider_from_config(config: dict | None = None) -> LLMProvider:
    config = config or {}
    provider = str(config.get("provider", "dry-run"))
    if provider == "dry-run":
        return DryRunProvider()
    if provider in {"openai", "openai-compatible"}:
        api_key = config.get("api_key") or os.getenv(str(config.get("api_key_env", "OPENAI_API_KEY")))
        if not api_key:
            raise LLMError(
                "Missing LLM API key. Set compile.api_key or the configured compile.api_key_env."
            )
        return OpenAICompatibleProvider(
            api_key=str(api_key),
            model=str(config.get("model", "gpt-4.1-mini")),
            base_url=str(config.get("base_url", "https://api.openai.com/v1")),
            timeout=float(config.get("timeout", 60.0)),
        )
    raise ValueError(f"Unsupported LLM provider: {provider}")


def provider_from_name(name: str) -> LLMProvider:
    if name == "dry-run":
        return DryRunProvider()
    if name in {"openai", "openai-compatible"}:
        return provider_from_config({"provider": name})
    raise ValueError(f"Unsupported LLM provider: {name}")

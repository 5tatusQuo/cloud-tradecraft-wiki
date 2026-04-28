from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


class TavilyError(RuntimeError):
    """Raised when Tavily cannot return a usable response."""


@dataclass(frozen=True)
class TavilyClient:
    api_key: str
    base_url: str = "https://api.tavily.com"
    timeout: float = 30.0

    @classmethod
    def from_env(cls, env_name: str = "TAVILY_API_KEY") -> "TavilyClient":
        api_key = os.getenv(env_name)
        if not api_key:
            raise TavilyError(f"Missing Tavily API key in {env_name}")
        return cls(api_key=api_key)

    def search(
        self,
        query: str,
        *,
        max_results: int = 10,
        search_depth: str = "advanced",
    ) -> list[dict[str, Any]]:
        payload = {
            "query": query,
            "max_results": max_results,
            "search_depth": search_depth,
            "include_answer": False,
            "include_raw_content": False,
        }
        data = self._post("/search", payload)
        return list(data.get("results") or [])

    def extract(self, urls: list[str]) -> list[dict[str, Any]]:
        data = self._post("/extract", {"urls": urls})
        return list(data.get("results") or [])

    def map(self, url: str, *, max_depth: int = 2, limit: int = 50) -> list[str]:
        data = self._post("/map", {"url": url, "max_depth": max_depth, "limit": limit})
        return list(data.get("results") or [])

    def crawl(
        self,
        url: str,
        *,
        max_depth: int = 2,
        max_breadth: int = 20,
        limit: int = 50,
        instructions: str | None = None,
    ) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {
            "url": url,
            "max_depth": max_depth,
            "max_breadth": max_breadth,
            "limit": limit,
        }
        if instructions:
            payload["instructions"] = instructions
        data = self._post("/crawl", payload)
        return list(data.get("results") or [])

    def _post(self, endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        try:
            response = httpx.post(
                f"{self.base_url}{endpoint}",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise TavilyError(f"Tavily {endpoint} request failed: {exc}") from exc
        data = response.json()
        if not isinstance(data, dict):
            raise TavilyError(f"Tavily {endpoint} returned a non-object response")
        return data

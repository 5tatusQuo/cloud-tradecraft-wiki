from __future__ import annotations

from pathlib import Path

from tradewiki.discovery.scoring import score_result
from tradewiki.discovery.tavily import TavilyClient, TavilyError
from tradewiki.io import read_yaml, write_yaml


def merge_config(base: dict, override: dict) -> dict:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_config(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_discovery_config(config_path: Path, local_config_path: Path | None = None) -> dict:
    config = read_yaml(config_path)
    if local_config_path and local_config_path.exists():
        config = merge_config(config, read_yaml(local_config_path))
    return config


def tavily_client_from_config(provider_config: dict) -> TavilyClient:
    api_key = provider_config.get("api_key")
    if api_key:
        return TavilyClient(api_key=str(api_key))
    env_name = provider_config.get("api_key_env", "TAVILY_API_KEY")
    try:
        return TavilyClient.from_env(str(env_name))
    except TavilyError as exc:
        raise TavilyError(
            "Missing Tavily API key. Set providers.tavily.api_key in "
            "config/discovery.local.yaml or set the configured environment variable."
        ) from exc


def discover_with_tavily(
    *,
    config_path: Path,
    local_config_path: Path | None = None,
    candidates_path: Path,
    registry_path: Path,
    client: TavilyClient | None = None,
) -> list[dict]:
    config = load_discovery_config(config_path, local_config_path)
    provider_config = (config.get("providers") or {}).get("tavily") or {}
    if not provider_config.get("enabled", False):
        return []

    tavily = client or tavily_client_from_config(provider_config)
    registry = read_yaml(registry_path)
    candidates_doc = read_yaml(candidates_path)
    existing_urls = {source.get("url") for source in registry.get("sources") or [] if source.get("url")}
    existing_urls.update(
        candidate.get("url") for candidate in candidates_doc.get("candidates") or [] if candidate.get("url")
    )

    discovered: list[dict] = []
    for query in config.get("queries") or []:
        results = tavily.search(
            query["text"],
            max_results=int(provider_config.get("max_results", 10)),
            search_depth=str(provider_config.get("search_depth", "advanced")),
        )
        for result in results:
            candidate = score_result(
                result,
                query_id=query["id"],
                query_tags=list(query.get("tags") or []),
                allow_domains=list(config.get("allow_domains") or []),
                exclude_domains=list(config.get("exclude_domains") or []),
                existing_urls=existing_urls,
                weights=dict(config.get("scoring") or {}),
            )
            if candidate is None:
                continue
            minimum = float((config.get("scoring") or {}).get("minimum_review_score", 0.5))
            if candidate.score >= minimum:
                existing_urls.add(candidate.url)
                discovered.append(candidate.as_dict())

    merged = list(candidates_doc.get("candidates") or [])
    known_candidate_ids = {candidate.get("id") for candidate in merged}
    for candidate in discovered:
        if candidate["id"] not in known_candidate_ids:
            merged.append(candidate)

    write_yaml(candidates_path, {"candidates": merged})
    return discovered

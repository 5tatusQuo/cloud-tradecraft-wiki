from pathlib import Path

from tradewiki.discovery.runner import load_discovery_config, tavily_client_from_config
from tradewiki.io import write_yaml


def test_local_config_overrides_tavily_api_key(tmp_path: Path) -> None:
    base = tmp_path / "discovery.yaml"
    local = tmp_path / "discovery.local.yaml"

    write_yaml(
        base,
        {
            "providers": {
                "tavily": {
                    "enabled": True,
                    "api_key": None,
                    "api_key_env": "TAVILY_API_KEY",
                    "max_results": 10,
                }
            }
        },
    )
    write_yaml(local, {"providers": {"tavily": {"api_key": "tvly-test-key"}}})

    config = load_discovery_config(base, local)

    assert config["providers"]["tavily"]["api_key"] == "tvly-test-key"
    assert config["providers"]["tavily"]["max_results"] == 10


def test_tavily_client_uses_configured_api_key() -> None:
    client = tavily_client_from_config({"api_key": "tvly-test-key"})

    assert client.api_key == "tvly-test-key"

import json
from pathlib import Path

import pytest

from rpi_osc.config import ConfigError, load_config


def test_load_config_success(tmp_path: Path) -> None:
    config_data = {
        "default_destinations": [{"host": "192.168.0.56", "port": 8000}],
        "log_level": "debug",
        "profiles": [
            {
                "name": "keyboard",
                "match": {"type": "keyboard", "name": "Generic"},
                "mapping": {"KEY_A": "/Keyboard/a"},
            }
        ],
    }
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config_data))
    config = load_config(path)
    assert config.log_level == "DEBUG"
    assert len(config.profiles) == 1
    profile = config.profiles[0]
    assert profile.name == "keyboard"
    assert "KEY_A" in profile.mapping


def test_load_config_missing_defaults(tmp_path: Path) -> None:
    config_data = {
        "profiles": [
            {
                "name": "keyboard",
                "match": {"type": "keyboard"},
                "mapping": {"KEY_A": "/Keyboard/a"},
            }
        ]
    }
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config_data))
    with pytest.raises(ConfigError):
        load_config(path)

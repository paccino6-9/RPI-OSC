"""Configuration loading and validation utilities."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import json


@dataclass
class Destination:
    host: str
    port: int


@dataclass
class MappingRule:
    code: str
    address: str
    value: Optional[object] = None
    scale: Optional[float] = None
    offset: float = 0.0
    value_type: str = "auto"


@dataclass
class Profile:
    name: str
    match_type: Optional[str]
    match_name: Optional[str]
    device_path: Optional[str]
    destinations: List[Destination]
    mapping: Dict[str, MappingRule]


@dataclass
class AppConfig:
    profiles: List[Profile]
    default_destinations: List[Destination]
    log_level: str = "INFO"


class ConfigError(Exception):
    """Raised when configuration is invalid."""


def _load_destinations(entries: Any, *, context: str) -> List[Destination]:
    if not isinstance(entries, list) or not entries:
        raise ConfigError(f"{context} must be a non-empty list of destinations")
    destinations: List[Destination] = []
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ConfigError(f"{context}[{idx}] must be an object with host/port")
        host = entry.get("host")
        port = entry.get("port")
        if not isinstance(host, str) or not host:
            raise ConfigError(f"{context}[{idx}].host must be a non-empty string")
        if not isinstance(port, int) or port <= 0:
            raise ConfigError(f"{context}[{idx}].port must be a positive integer")
        destinations.append(Destination(host=host, port=port))
    return destinations


def _load_mapping(mapping: Any) -> Dict[str, MappingRule]:
    if not isinstance(mapping, dict) or not mapping:
        raise ConfigError("mapping must be a non-empty object")
    loaded: Dict[str, MappingRule] = {}
    for code, definition in mapping.items():
        if isinstance(definition, str):
            loaded[code] = MappingRule(code=code, address=definition)
            continue
        if not isinstance(definition, dict):
            raise ConfigError(f"mapping entry for {code} must be string or object")
        address = definition.get("address")
        if not isinstance(address, str) or not address:
            raise ConfigError(f"mapping entry for {code} missing address")
        value = definition.get("value")
        scale = definition.get("scale")
        offset = definition.get("offset", 0.0)
        value_type = definition.get("type", "auto")
        if value is not None and not isinstance(value, (int, float, bool, str)):
            raise ConfigError(f"mapping entry for {code} has invalid value")
        if scale is not None and not isinstance(scale, (int, float)):
            raise ConfigError(f"mapping entry for {code} has invalid scale")
        if not isinstance(offset, (int, float)):
            raise ConfigError(f"mapping entry for {code} has invalid offset")
        if value_type not in {"auto", "int", "float", "bool"}:
            raise ConfigError(f"mapping entry for {code} has invalid type {value_type}")
        loaded[code] = MappingRule(
            code=code,
            address=address,
            value=value,
            scale=float(scale) if isinstance(scale, int) else scale,
            offset=float(offset),
            value_type=value_type,
        )
    return loaded


def _load_profile(entry: Any, defaults: List[Destination]) -> Profile:
    if not isinstance(entry, dict):
        raise ConfigError("profile entries must be objects")
    name = entry.get("name")
    if not isinstance(name, str) or not name:
        raise ConfigError("profile missing non-empty name")
    match = entry.get("match", {})
    if match is None:
        match = {}
    if not isinstance(match, dict):
        raise ConfigError(f"profile {name} match must be an object")
    match_type = match.get("type")
    match_name = match.get("name")
    device_path = match.get("device_path")
    if match_type is not None and match_type not in {"keyboard", "joystick", "gamepad", "mouse"}:
        raise ConfigError(f"profile {name} has unsupported match.type {match_type}")
    if match_name is not None and not isinstance(match_name, str):
        raise ConfigError(f"profile {name} match.name must be string")
    if device_path is not None and not isinstance(device_path, str):
        raise ConfigError(f"profile {name} match.device_path must be string")
    destinations = entry.get("destinations")
    if destinations is None:
        destinations = [Destination(host=d.host, port=d.port) for d in defaults]
    else:
        destinations = _load_destinations(destinations, context=f"profile {name} destinations")
    mapping = _load_mapping(entry.get("mapping"))
    return Profile(
        name=name,
        match_type=match_type,
        match_name=match_name,
        device_path=device_path,
        destinations=destinations,
        mapping=mapping,
    )


def load_config(path: str | Path) -> AppConfig:
    """Load config from JSON file."""
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"config file {path} not found")
    try:
        with path.open("r", encoding="utf-8") as f:
            raw = json.load(f)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"config file {path} is not valid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("config root must be an object")

    defaults_raw = raw.get("default_destinations")
    if defaults_raw is None:
        raise ConfigError("config missing default_destinations")
    defaults = _load_destinations(defaults_raw, context="default_destinations")

    log_level = raw.get("log_level", "INFO")
    if not isinstance(log_level, str):
        raise ConfigError("log_level must be a string")

    profiles_raw = raw.get("profiles")
    if not isinstance(profiles_raw, list) or not profiles_raw:
        raise ConfigError("profiles must be a non-empty list")

    profiles = [_load_profile(entry, defaults) for entry in profiles_raw]

    return AppConfig(profiles=profiles, default_destinations=defaults, log_level=log_level.upper())

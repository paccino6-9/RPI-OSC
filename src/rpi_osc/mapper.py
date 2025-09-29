"""Event mapping logic."""
from __future__ import annotations

from typing import Optional, Tuple

import logging

from evdev import ecodes

from .config import MappingRule, Profile

LOGGER = logging.getLogger(__name__)


class EventMapper:
    """Map input events to OSC messages according to a profile."""

    def __init__(self, profile: Profile) -> None:
        self._profile = profile

    def map_event(self, event: dict) -> Optional[Tuple[str, object]]:
        code = event.get("code")
        if code is None:
            return None
        rule = self._profile.mapping.get(code)
        if rule is None:
            return None
        osc_value = self._transform_value(rule, event)
        if osc_value is None:
            LOGGER.debug("Ignoring event %s without value", code)
            return None
        return rule.address, osc_value

    def _transform_value(self, rule: MappingRule, event: dict) -> Optional[object]:
        event_value = event.get("value")
        event_type = event.get("type")
        if rule.value is not None:
            return rule.value
        if event_value is None:
            return None
        scaled = float(event_value)
        if rule.scale is not None:
            scaled *= rule.scale
        if rule.offset:
            scaled += rule.offset
        value_type = rule.value_type
        if value_type == "bool":
            return bool(scaled)
        if value_type == "int":
            return int(round(scaled))
        if value_type == "float":
            return float(scaled)
        # auto mode
        if event_type == ecodes.EV_KEY:
            return bool(event_value)
        if event_type == ecodes.EV_REL:
            return int(round(scaled))
        if event_type == ecodes.EV_ABS:
            if rule.scale is not None:
                return float(scaled)
            return int(round(scaled))
        return scaled

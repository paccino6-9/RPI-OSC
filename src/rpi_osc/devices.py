"""Device discovery and event streaming helpers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, List, Optional

import logging

from evdev import InputDevice, ecodes, list_devices

LOGGER = logging.getLogger(__name__)


_KEYBOARD_PROBE_KEYS = {
    ecodes.KEY_A,
    ecodes.KEY_Z,
    ecodes.KEY_Q,
    ecodes.KEY_W,
    ecodes.KEY_SPACE,
}

_GAMEPAD_BUTTONS = {
    ecodes.BTN_SOUTH,
    ecodes.BTN_EAST,
    ecodes.BTN_NORTH,
    ecodes.BTN_WEST,
    ecodes.BTN_TL,
    ecodes.BTN_TR,
    ecodes.BTN_THUMBL,
    ecodes.BTN_THUMBR,
    ecodes.BTN_START,
    ecodes.BTN_SELECT,
}

_JOYSTICK_AXES = {
    ecodes.ABS_X,
    ecodes.ABS_Y,
    ecodes.ABS_RX,
    ecodes.ABS_RY,
    ecodes.ABS_THROTTLE,
}


@dataclass
class DeviceInfo:
    path: str
    name: str
    phys: Optional[str]
    vendor: Optional[int]
    product: Optional[int]
    bustype: Optional[int]
    types: List[str]


def _classify_device(device: InputDevice) -> List[str]:
    caps = device.capabilities()
    device_types: List[str] = []
    keys = set(caps.get(ecodes.EV_KEY, []))
    if keys & _KEYBOARD_PROBE_KEYS:
        device_types.append("keyboard")
    if keys & _GAMEPAD_BUTTONS:
        device_types.append("gamepad")
    if ecodes.EV_ABS in caps:
        raw_axes = caps[ecodes.EV_ABS]
        axes = set()
        for entry in raw_axes:
            if isinstance(entry, (list, tuple)):
                axes.add(entry[0])
            else:
                axes.add(entry)
        if axes & _JOYSTICK_AXES:
            device_types.append("joystick")
    if not device_types and keys:
        device_types.append("keyboard")
    return device_types


def iter_devices() -> Iterator[DeviceInfo]:
    """Yield connected input devices."""
    for path in list_devices():
        dev = InputDevice(path)
        try:
            types = _classify_device(dev)
            info = DeviceInfo(
                path=path,
                name=dev.name or "Unknown",
                phys=dev.phys,
                vendor=getattr(dev.info, "vendor", None),
                product=getattr(dev.info, "product", None),
                bustype=getattr(dev.info, "bustype", None),
                types=types,
            )
            yield info
        finally:
            dev.close()


def matches_profile(info: DeviceInfo, *, match_type: Optional[str], match_name: Optional[str], device_path: Optional[str]) -> bool:
    if device_path and info.path != device_path:
        return False
    if match_type and match_type not in info.types:
        return False
    if match_name and match_name.lower() not in info.name.lower():
        return False
    return True


def open_device(path: str) -> InputDevice:
    LOGGER.info("Opening device %s", path)
    device = InputDevice(path)
    device.grab()
    return device


def event_loop(device: InputDevice) -> Iterator[dict[str, object]]:
    """Iterate over input events from the device."""
    for event in device.read_loop():
        if event.type not in (ecodes.EV_KEY, ecodes.EV_ABS, ecodes.EV_REL):
            continue
        if event.type == ecodes.EV_KEY:
            code_lookup = ecodes.KEY
        elif event.type == ecodes.EV_ABS:
            code_lookup = ecodes.ABS
        else:
            code_lookup = ecodes.REL
        code_name = code_lookup.get(event.code)
        if code_name is None:
            continue
        yield {
            "event": event,
            "code": code_name,
            "type": event.type,
            "value": event.value,
        }


def release_device(device: InputDevice) -> None:
    try:
        device.ungrab()
    finally:
        device.close()

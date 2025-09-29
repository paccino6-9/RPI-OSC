from rpi_osc.config import Destination, MappingRule, Profile
from rpi_osc.mapper import EventMapper


def build_profile() -> Profile:
    destinations = [Destination(host="192.168.0.56", port=8000)]
    mapping = {
        "KEY_A": MappingRule(code="KEY_A", address="/Keyboard/a"),
        "ABS_X": MappingRule(code="ABS_X", address="/Gamepad/X", scale=0.01, value_type="float"),
    }
    return Profile(
        name="test",
        match_type="keyboard",
        match_name="Generic",
        device_path=None,
        destinations=destinations,
        mapping=mapping,
    )


def test_key_event_bool_mapping():
    profile = build_profile()
    mapper = EventMapper(profile)
    event = {"code": "KEY_A", "type": 1, "value": 1}  # ecodes.EV_KEY == 1
    address, value = mapper.map_event(event)
    assert address == "/Keyboard/a"
    assert value is True


def test_abs_event_float_mapping():
    profile = build_profile()
    mapper = EventMapper(profile)
    event = {"code": "ABS_X", "type": 3, "value": 100}  # ecodes.EV_ABS == 3
    address, value = mapper.map_event(event)
    assert address == "/Gamepad/X"
    assert abs(value - 1.0) < 1e-6

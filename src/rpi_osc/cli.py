"""Command-line interface for the Raspberry Pi USB to OSC bridge."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from typing import Optional

from . import __version__
from .config import AppConfig, ConfigError, Profile, load_config
from .devices import event_loop, iter_devices, matches_profile, open_device, release_device
from .mapper import EventMapper
from .osc import OscBroadcaster

LOGGER = logging.getLogger(__name__)


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="[%(asctime)s] %(levelname)s %(name)s: %(message)s",
    )


def cmd_list_devices(_: argparse.Namespace) -> int:
    rows = []
    for info in iter_devices():
        rows.append(
            {
                "path": info.path,
                "name": info.name,
                "types": ",".join(info.types) or "unknown",
                "phys": info.phys or "n/a",
            }
        )
    if not rows:
        print("No input devices found")
        return 0
    print(json.dumps(rows, indent=2))
    return 0


def _select_profile(config: AppConfig, name: Optional[str]) -> Profile:
    if name:
        for profile in config.profiles:
            if profile.name == name:
                return profile
        raise ConfigError(f"profile {name} not found")
    if len(config.profiles) == 1:
        return config.profiles[0]
    profile_names = ", ".join(profile.name for profile in config.profiles)
    raise ConfigError(f"multiple profiles available, please specify one: {profile_names}")


def _resolve_device_path(profile: Profile) -> str:
    if profile.device_path:
        return profile.device_path
    for info in iter_devices():
        if matches_profile(info, match_type=profile.match_type, match_name=profile.match_name, device_path=None):
            LOGGER.info("Matched device %s (%s)", info.path, info.name)
            return info.path
    raise ConfigError(
        "No device matched profile "
        f"{profile.name}. Available devices: "
        + ", ".join(f"{info.path}:{info.name}" for info in iter_devices())
    )


def cmd_run(args: argparse.Namespace) -> int:
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    configure_logging(args.log_level or config.log_level)
    try:
        profile = _select_profile(config, args.profile)
        if args.device:
            device_path = args.device
        else:
            device_path = _resolve_device_path(profile)
    except ConfigError as exc:
        LOGGER.error("%s", exc)
        return 2

    broadcaster = OscBroadcaster(profile.destinations)
    mapper = EventMapper(profile)
    try:
        device = open_device(device_path)
    except PermissionError as exc:
        LOGGER.error("Could not access device %s: %s", device_path, exc)
        LOGGER.error("Try running with sudo or adjust udev permissions")
        return 1
    except FileNotFoundError:
        LOGGER.error("Device %s not found", device_path)
        return 1
    except OSError as exc:
        LOGGER.error("Could not grab device %s: %s", device_path, exc)
        LOGGER.error("Another process might be reading the device. Use --device to pick a different path or release the device.")
        return 1

    LOGGER.info("Listening for events on %s (profile %s)", device_path, profile.name)
    try:
        for event in event_loop(device):
            mapped = mapper.map_event(event)
            if not mapped:
                continue
            address, value = mapped
            LOGGER.debug("Sending %s -> %s", address, value)
            broadcaster.send(address, value)
    except KeyboardInterrupt:
        LOGGER.info("Stopping listener")
    finally:
        release_device(device)
        broadcaster.close()
    return 0


def _coerce_value(raw: str):
    lowered = raw.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    try:
        if "." in raw:
            return float(raw)
        return int(raw)
    except ValueError:
        return raw


def cmd_test_osc(args: argparse.Namespace) -> int:
    try:
        config = load_config(args.config)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    configure_logging(args.log_level or config.log_level)
    try:
        profile = _select_profile(config, args.profile)
    except ConfigError as exc:
        LOGGER.error("%s", exc)
        return 2
    broadcaster = OscBroadcaster(profile.destinations)
    value = _coerce_value(args.value)
    try:
        LOGGER.info("Sending test message %s -> %s", args.address, value)
        broadcaster.send(args.address, value)
    finally:
        broadcaster.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="USB to OSC bridge for Raspberry Pi")
    parser.add_argument("--config", default="config.json", help="Path to configuration file (default: config.json)")
    parser.add_argument("--log-level", help="Override log level (default from config)")
    sub = parser.add_subparsers(dest="command")

    list_parser = sub.add_parser("list", help="List detected input devices")
    list_parser.set_defaults(func=cmd_list_devices)

    run_parser = sub.add_parser("run", help="Run the event bridge")
    run_parser.add_argument("--profile", help="Profile name to use")
    run_parser.add_argument("--device", help="Explicit device path (overrides profile match)")
    run_parser.set_defaults(func=cmd_run)

    test_parser = sub.add_parser("test-osc", help="Send a test OSC message using profile destinations")
    test_parser.add_argument("--profile", help="Profile name to use")
    test_parser.add_argument("--address", default="/ping", help="OSC address to send")
    test_parser.add_argument("--value", default="1", help="Value payload for OSC message")
    test_parser.set_defaults(func=cmd_test_osc)

    parser.add_argument("--version", action="version", version=f"rpi-osc {__version__}")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

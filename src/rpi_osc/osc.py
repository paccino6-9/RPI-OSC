"""OSC client helpers."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Sequence, Tuple

from pythonosc.udp_client import SimpleUDPClient

from .config import Destination

LOGGER = logging.getLogger(__name__)


@dataclass
class _ClientWrapper:
    peer: Tuple[str, int]
    client: SimpleUDPClient


class OscBroadcaster:
    """Manage OSC UDP clients for multiple destinations."""

    def __init__(self, destinations: Sequence[Destination]) -> None:
        self._clients = [
            _ClientWrapper(peer=(dest.host, dest.port), client=SimpleUDPClient(dest.host, dest.port))
            for dest in destinations
        ]
        peers = ", ".join(f"{host}:{port}" for host, port in (wrapper.peer for wrapper in self._clients))
        LOGGER.info("OSC broadcaster initialized for %s", peers)

    def send(self, address: str, value) -> None:
        for wrapper in self._clients:
            host, port = wrapper.peer
            try:
                wrapper.client.send_message(address, value)
            except OSError as exc:
                LOGGER.error("Failed to send OSC message to %s:%s: %s", host, port, exc)

    def close(self) -> None:
        self._clients.clear()

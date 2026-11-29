"""Loopback-only local bridge between the UI/voice layer and the engine."""

from .server import BridgeApp, run_bridge

__all__ = ["BridgeApp", "run_bridge"]

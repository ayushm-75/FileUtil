"""
Simple synchronous publish-subscribe event bus.
Decouples backend modules from the UI layer.

Usage:
    bus = EventBus()
    bus.on("log", my_callback)
    bus.emit("log", {"level": "info", "msg": "hello"})
"""
from typing import Callable, Dict, List, Any


class EventBus:
    def __init__(self):
        self._listeners: Dict[str, List[Callable]] = {}

    def on(self, event_name: str, callback: Callable):
        """Register a listener for an event."""
        if event_name not in self._listeners:
            self._listeners[event_name] = []
        if callback not in self._listeners[event_name]:
            self._listeners[event_name].append(callback)

    def off(self, event_name: str, callback: Callable):
        """Remove a listener."""
        if event_name in self._listeners:
            self._listeners[event_name] = [
                cb for cb in self._listeners[event_name] if cb != callback
            ]

    def emit(self, event_name: str, data: Any = None):
        """Emit an event to all registered listeners."""
        for cb in self._listeners.get(event_name, []):
            try:
                cb(data)
            except Exception as e:
                print(f"[EventBus] Listener error on '{event_name}': {e}")

    def once(self, event_name: str, callback: Callable):
        """Register a one-time listener."""
        def wrapper(data):
            callback(data)
            self.off(event_name, wrapper)
        self.on(event_name, wrapper)
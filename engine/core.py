"""
Engine core: event dispatch, module loading, API exposure.
Modules communicate through events rather than direct dependencies.
"""

import threading
from engine.state import GameState


class ModuleBase:
    """Base class for all engine modules."""

    def __init__(self, name):
        self.name = name
        self.engine = None
        self.event_handlers = {}

    def register(self, event_name, callback):
        """Register an event handler."""
        if event_name not in self.event_handlers:
            self.event_handlers[event_name] = []
        self.event_handlers[event_name].append(callback)


class Engine:
    """
    Core engine responsible for state management, event dispatch,
    module loading, and API exposure.
    """

    def __init__(self):
        self.state = GameState()
        self.modules = {}
        self.event_handlers = {}
        self.lock = threading.Lock()

    def load_module(self, module):
        """Load and register a module."""
        with self.lock:
            self.modules[module.name] = module
            module.engine = self
            for event_name, callbacks in module.event_handlers.items():
                if event_name not in self.event_handlers:
                    self.event_handlers[event_name] = []
                self.event_handlers[event_name].extend(callbacks)
        print(f"[Engine] Module loaded: {module.name}")

    def unload_module(self, module_name):
        """Unload a module by name."""
        with self.lock:
            if module_name in self.modules:
                del self.modules[module_name]

    def on(self, event_name, callback):
        """Register a global event handler."""
        if event_name not in self.event_handlers:
            self.event_handlers[event_name] = []
        self.event_handlers[event_name].append(callback)

    def emit(self, event_name, data=None):
        """Dispatch an event to all registered handlers."""
        handlers = self.event_handlers.get(event_name, [])
        for callback in handlers:
            try:
                callback(data)
            except Exception as e:
                print(f"[Engine] Error in {event_name} handler: {e}")

    def get_state_dict(self):
        """Get current game state as dictionary."""
        return self.state.to_dict()

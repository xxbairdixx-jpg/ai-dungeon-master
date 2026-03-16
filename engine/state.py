"""
Global game state management for the VTT engine.
All gameplay information exists in a structured state object.
"""

import threading
import json
import os


class GameState:
    """Manages the authoritative representation of the game world."""

    def __init__(self):
        self.map_size = (20, 20)
        self.tokens = []
        self.initiative = []
        self.turn = ""
        self.combat_active = False
        self.lock = threading.Lock()

    def add_token(self, token):
        """Add a token to the game state."""
        with self.lock:
            self.tokens.append(token)

    def remove_token(self, token_id):
        """Remove a token by ID."""
        with self.lock:
            self.tokens = [t for t in self.tokens if t['id'] != token_id]

    def get_token(self, token_id):
        """Get a token by ID."""
        with self.lock:
            return next((t for t in self.tokens if t['id'] == token_id), None)

    def update_token(self, token_id, **kwargs):
        """Update token properties."""
        with self.lock:
            for token in self.tokens:
                if token['id'] == token_id:
                    token.update(kwargs)
                    break

    def to_dict(self):
        """Serialize state to dictionary."""
        return {
            "map_size": list(self.map_size),
            "tokens": [dict(t) for t in self.tokens],
            "initiative": list(self.initiative),
            "turn": self.turn,
            "combat_active": self.combat_active
        }

    def from_dict(self, data):
        """Load state from dictionary."""
        with self.lock:
            self.map_size = tuple(data.get('map_size', [20, 20]))
            self.tokens = data.get('tokens', [])
            self.initiative = data.get('initiative', [])
            self.turn = data.get('turn', "")
            self.combat_active = data.get('combat_active', False)

    def save(self, path):
        """Save state to JSON file."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)

    def load(self, path):
        """Load state from JSON file."""
        if not os.path.exists(path):
            return
        with open(path, 'r') as f:
            data = json.load(f)
        self.from_dict(data)

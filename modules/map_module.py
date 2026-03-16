"""
Map Module - Manages grid map properties and terrain.
Handles map boundaries, terrain types, and position validation.
"""

from engine.core import ModuleBase


TERRAIN_TYPES = ('floor', 'wall', 'water', 'lava', 'pit', 'difficult')

BLOCKED_TERRAIN = {'wall', 'lava', 'pit'}


class MapModule(ModuleBase):
    """
    Manages the VTT grid map.
    Listens for: token_moved, state_changed
    Emits: terrain_changed, map_resized
    """

    def __init__(self, width=20, height=20):
        super().__init__("map")
        self.width = width
        self.height = height
        # 2D grid: terrain[y][x]
        self.terrain = [['floor' for _ in range(width)] for _ in range(height)]

        self.register("token_moved", self._on_token_moved)

    def _on_token_moved(self, data):
        """Validate token movement against terrain."""
        if not data:
            return
        to_x, to_y = data.get('to', (0, 0))
        if not self.is_valid_position(to_x, to_y):
            return {"valid": False, "reason": "out of bounds"}
        if self.is_blocked(to_x, to_y):
            return {"valid": False, "reason": f"blocked by {self.get_terrain(to_x, to_y)}"}
        return {"valid": True}

    def resize(self, width, height):
        """Resize the map grid."""
        new_terrain = [['floor' for _ in range(width)] for _ in range(height)]
        # Copy over existing terrain that fits
        for y in range(min(height, self.height)):
            for x in range(min(width, self.width)):
                new_terrain[y][x] = self.terrain[y][x]
        self.terrain = new_terrain
        self.width = width
        self.height = height
        self.engine.emit("map_resized", {"width": width, "height": height})
        return {"success": True, "width": width, "height": height}

    def set_terrain(self, x, y, terrain_type):
        """Set terrain type at a position."""
        if terrain_type not in TERRAIN_TYPES:
            return {"success": False, "error": f"Unknown terrain type: {terrain_type}"}
        if not self.is_valid_position(x, y):
            return {"success": False, "error": "Position out of bounds"}

        self.terrain[y][x] = terrain_type
        self.engine.emit("terrain_changed", {"x": x, "y": y, "terrain": terrain_type})
        return {"success": True, "x": x, "y": y, "terrain": terrain_type}

    def get_terrain(self, x, y):
        """Get terrain type at position."""
        if not self.is_valid_position(x, y):
            return None
        return self.terrain[y][x]

    def is_blocked(self, x, y):
        """Check if position is blocked for movement."""
        terrain = self.get_terrain(x, y)
        return terrain in BLOCKED_TERRAIN

    def is_valid_position(self, x, y):
        """Check if position is within map bounds."""
        return 0 <= x < self.width and 0 <= y < self.height

    def get_map_data(self):
        """Get full map state."""
        return {
            "width": self.width,
            "height": self.height,
            "terrain": [row[:] for row in self.terrain]
        }

    def clear_map(self):
        """Reset all terrain to floor."""
        self.terrain = [['floor' for _ in range(self.width)] for _ in range(self.height)]
        self.engine.emit("map_cleared", {})
        return {"success": True}

    def fill_area(self, x1, y1, x2, y2, terrain_type):
        """Fill a rectangular area with terrain type."""
        if terrain_type not in TERRAIN_TYPES:
            return {"success": False, "error": f"Unknown terrain type: {terrain_type}"}

        for y in range(max(0, y1), min(self.height, y2 + 1)):
            for x in range(max(0, x1), min(self.width, x2 + 1)):
                self.terrain[y][x] = terrain_type

        self.engine.emit("terrain_changed", {"area": True, "terrain": terrain_type})
        return {"success": True, "terrain": terrain_type}

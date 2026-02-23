"""
Door and window placement tool for the PhysForm building modeler.

Allows placing doors and windows on existing walls.
"""

from typing import Optional, Tuple, List, Any, Dict
from .tool_base import BaseTool, Keys, Modifiers, MouseButton
import math


class OpeningTool(BaseTool):
    """
    Door and window placement tool.
    
    Place openings on existing walls by clicking.
    
    Features:
    - Automatic wall detection
    - Preview while hovering over walls
    - Width/height adjustment
    - Sill height for windows
    - Door swing direction
    """
    
    # Opening type presets
    PRESETS: Dict[str, Dict[str, Any]] = {
        # Doors
        "door_single": {
            "type": "door",
            "width": 0.9,
            "height": 2.1,
            "sill_height": 0.0,
            "material": "door_wood_solid"
        },
        "door_double": {
            "type": "door",
            "width": 1.8,
            "height": 2.1,
            "sill_height": 0.0,
            "material": "door_wood_double"
        },
        "door_sliding": {
            "type": "door",
            "width": 1.8,
            "height": 2.1,
            "sill_height": 0.0,
            "material": "door_glass_sliding"
        },
        
        # Windows
        "window_standard": {
            "type": "window",
            "width": 1.2,
            "height": 1.2,
            "sill_height": 0.9,
            "material": "glass_clear_double"
        },
        "window_large": {
            "type": "window",
            "width": 2.0,
            "height": 1.5,
            "sill_height": 0.8,
            "material": "glass_clear_double"
        },
        "window_small": {
            "type": "window",
            "width": 0.6,
            "height": 0.6,
            "sill_height": 1.5,
            "material": "glass_clear_double"
        },
        "window_floor_to_ceiling": {
            "type": "window",
            "width": 1.5,
            "height": 2.4,
            "sill_height": 0.1,
            "material": "glass_clear_double"
        },
    }
    
    def __init__(self, modeler: Any, opening_type: str = "door"):
        """
        Initialize the opening tool.
        
        Args:
            modeler: Reference to main modeler
            opening_type: "door" or "window"
        """
        super().__init__(modeler)
        
        # Opening parameters
        self._opening_type = opening_type
        self._width = 0.9 if opening_type == "door" else 1.2
        self._height = 2.1 if opening_type == "door" else 1.2
        self._sill_height = 0.0 if opening_type == "door" else 0.9
        self._material = "door_wood_solid" if opening_type == "door" else "glass_clear_double"
        
        # Door-specific
        self._swing_direction = "left"  # left, right
        self._swing_inward = True
        
        # State
        self._hover_wall: Optional[Any] = None
        self._hover_position: Optional[float] = None  # 0-1 along wall
        self._hover_world_pos: Optional[Tuple[float, float, float]] = None
        self._is_valid_placement = False
        
        # Current preset
        self._current_preset: Optional[str] = None
        self._preset_index = 0
    
    @property
    def opening_type(self) -> str:
        """Get opening type (door or window)."""
        return self._opening_type
    
    @opening_type.setter
    def opening_type(self, otype: str) -> None:
        """Set opening type and update defaults."""
        self._opening_type = otype
        if otype == "door":
            self._sill_height = 0.0
        # Keep other parameters as user has set them
    
    @property
    def width(self) -> float:
        """Get opening width."""
        return self._width
    
    @width.setter
    def width(self, w: float) -> None:
        """Set opening width."""
        self._width = max(0.3, min(5.0, w))
    
    @property
    def height(self) -> float:
        """Get opening height."""
        return self._height
    
    @height.setter
    def height(self, h: float) -> None:
        """Set opening height."""
        self._height = max(0.3, min(4.0, h))
    
    @property
    def sill_height(self) -> float:
        """Get sill height (bottom of opening from floor)."""
        return self._sill_height
    
    @sill_height.setter
    def sill_height(self, h: float) -> None:
        """Set sill height."""
        self._sill_height = max(0.0, h)
    
    def set_preset(self, preset_name: str) -> bool:
        """
        Apply a preset configuration.
        
        Args:
            preset_name: Name of preset to apply
            
        Returns:
            True if preset was applied, False if not found
        """
        if preset_name not in self.PRESETS:
            return False
        
        preset = self.PRESETS[preset_name]
        self._opening_type = preset["type"]
        self._width = preset["width"]
        self._height = preset["height"]
        self._sill_height = preset["sill_height"]
        self._material = preset["material"]
        self._current_preset = preset_name
        
        return True
    
    def on_activate(self) -> None:
        """Called when opening tool is activated."""
        self._active = True
        self._hover_wall = None
        self._hover_position = None
    
    def on_deactivate(self) -> None:
        """Called when opening tool is deactivated."""
        self._active = False
        self._hover_wall = None
        self._hover_position = None
        self.clear_preview()
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - place opening on wall."""
        if button == MouseButton.LEFT:
            if self._hover_wall and self._is_valid_placement:
                self._create_opening()
                return True
        
        elif button == MouseButton.RIGHT:
            # Cycle through presets
            self._cycle_preset()
            return True
        
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update preview."""
        world_pos = self.screen_to_world(x, y, plane_z=self._current_floor_z)
        if not world_pos:
            self._clear_hover()
            return False
        
        # Find wall under cursor
        wall = self._find_wall_at(world_pos)
        
        if wall:
            # Calculate position along wall
            position = self._calc_position_on_wall(wall, world_pos)
            
            # Snap position
            position = self._snap_opening_position(wall, position)
            
            # Update hover state
            self._hover_wall = wall
            self._hover_position = position
            self._hover_world_pos = self._position_to_world(wall, position)
            
            # Check if placement is valid
            self._is_valid_placement = self._validate_placement(wall, position)
            
            # Update preview
            self._update_preview()
        else:
            self._clear_hover()
        
        return True
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse release."""
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Handle key press."""
        if key == Keys.ESCAPE:
            self._clear_hover()
            return True
        
        elif key == ord('D'):
            # Toggle door/window
            self.opening_type = "window" if self._opening_type == "door" else "door"
            self._update_preview()
            return True
        
        elif key == ord('F'):
            # Flip swing direction (doors)
            if self._opening_type == "door":
                self._swing_direction = "right" if self._swing_direction == "left" else "left"
                self._update_preview()
            return True
        
        elif key == ord('I'):
            # Toggle inward/outward swing (doors)
            if self._opening_type == "door":
                self._swing_inward = not self._swing_inward
                self._update_preview()
            return True
        
        elif key == Keys.ARROW_UP:
            # Increase height
            self.height = self._height + 0.1
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_DOWN:
            # Decrease height
            self.height = self._height - 0.1
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_RIGHT:
            # Increase width
            self.width = self._width + 0.1
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_LEFT:
            # Decrease width
            self.width = self._width - 0.1
            self._update_preview()
            return True
        
        return False
    
    def _find_wall_at(self, world_pos: Tuple[float, float, float]) -> Optional[Any]:
        """Find the wall at the given world position."""
        if not self._modeler:
            return None
        
        walls = []
        if hasattr(self._modeler, 'get_walls'):
            walls = self._modeler.get_walls(floor=self._current_floor)
        
        # Find closest wall within threshold
        closest_wall = None
        closest_distance = float('inf')
        threshold = 0.5  # meters
        
        for wall in walls:
            if hasattr(wall, 'start_point') and hasattr(wall, 'end_point'):
                distance = self._distance_to_wall(world_pos, wall)
                if distance < threshold and distance < closest_distance:
                    closest_distance = distance
                    closest_wall = wall
        
        return closest_wall
    
    def _distance_to_wall(
        self,
        pos: Tuple[float, float, float],
        wall: Any
    ) -> float:
        """Calculate distance from point to wall."""
        start = wall.start_point
        end = wall.end_point
        
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        
        len_sq = dx * dx + dy * dy
        if len_sq < 1e-10:
            return self._distance_2d(pos, start)
        
        # Projection parameter (clamped to segment)
        t = max(0, min(1, (
            (pos[0] - start[0]) * dx + (pos[1] - start[1]) * dy
        ) / len_sq))
        
        # Closest point on wall
        closest = (start[0] + t * dx, start[1] + t * dy, pos[2])
        
        return self._distance_2d(pos, closest)
    
    def _calc_position_on_wall(
        self,
        wall: Any,
        world_pos: Tuple[float, float, float]
    ) -> float:
        """Calculate position along wall (0-1)."""
        start = wall.start_point
        end = wall.end_point
        
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        
        len_sq = dx * dx + dy * dy
        if len_sq < 1e-10:
            return 0.5
        
        t = (
            (world_pos[0] - start[0]) * dx + (world_pos[1] - start[1]) * dy
        ) / len_sq
        
        return max(0.0, min(1.0, t))
    
    def _snap_opening_position(
        self,
        wall: Any,
        position: float
    ) -> float:
        """Snap opening position along wall."""
        wall_length = self._get_wall_length(wall)
        half_width = self._width / 2
        
        # Calculate world position
        world_pos = position * wall_length
        
        # Snap to grid
        snapped_pos = round(world_pos / self._grid_size) * self._grid_size
        
        # Ensure opening fits within wall
        min_pos = half_width
        max_pos = wall_length - half_width
        
        snapped_pos = max(min_pos, min(max_pos, snapped_pos))
        
        return snapped_pos / wall_length
    
    def _position_to_world(
        self,
        wall: Any,
        position: float
    ) -> Tuple[float, float, float]:
        """Convert wall position (0-1) to world coordinates."""
        start = wall.start_point
        end = wall.end_point
        
        return (
            start[0] + (end[0] - start[0]) * position,
            start[1] + (end[1] - start[1]) * position,
            start[2]
        )
    
    def _get_wall_length(self, wall: Any) -> float:
        """Get wall length."""
        start = wall.start_point
        end = wall.end_point
        return self._distance_2d(start, end)
    
    def _validate_placement(
        self,
        wall: Any,
        position: float
    ) -> bool:
        """Validate that opening can be placed at this position."""
        wall_length = self._get_wall_length(wall)
        half_width = self._width / 2
        
        # Check if opening fits within wall
        opening_center = position * wall_length
        if opening_center - half_width < 0.05:  # 5cm from edge
            return False
        if opening_center + half_width > wall_length - 0.05:
            return False
        
        # Check wall height
        wall_height = getattr(wall, 'height', 3.0)
        if self._sill_height + self._height > wall_height:
            return False
        
        # Check for overlapping openings
        if hasattr(wall, 'openings'):
            for existing in wall.openings:
                if self._openings_overlap(
                    opening_center, self._width,
                    existing.position * wall_length, existing.width
                ):
                    return False
        
        return True
    
    def _openings_overlap(
        self,
        center1: float,
        width1: float,
        center2: float,
        width2: float
    ) -> bool:
        """Check if two openings overlap."""
        min_gap = 0.1  # 10cm minimum gap between openings
        
        half1 = width1 / 2
        half2 = width2 / 2
        
        left1 = center1 - half1
        right1 = center1 + half1
        left2 = center2 - half2
        right2 = center2 + half2
        
        return not (right1 + min_gap <= left2 or right2 + min_gap <= left1)
    
    def _create_opening(self) -> Optional[Any]:
        """Create the opening on the wall."""
        if not self._hover_wall or not self._modeler:
            return None
        
        opening_params = {
            'wall': self._hover_wall,
            'position': self._hover_position,
            'width': self._width,
            'height': self._height,
            'sill_height': self._sill_height,
            'opening_type': self._opening_type,
            'material': self._material,
            'floor': self._current_floor,
        }
        
        # Door-specific parameters
        if self._opening_type == "door":
            opening_params['swing_direction'] = self._swing_direction
            opening_params['swing_inward'] = self._swing_inward
        
        # Create opening through modeler
        if hasattr(self._modeler, 'create_opening'):
            opening = self._modeler.create_opening(**opening_params)
            return opening
        
        # Fallback - add opening to wall
        if hasattr(self._hover_wall, 'add_opening'):
            opening = self._hover_wall.add_opening(**opening_params)
            return opening
        
        return None
    
    def _update_preview(self) -> None:
        """Update opening preview."""
        self.clear_preview()
        
        if not self._preview_manager or not self._hover_wall:
            return
        
        wall = self._hover_wall
        
        # Create opening preview
        self._preview_manager.create_preview(
            self._opening_type,
            wall_start=wall.start_point,
            wall_end=wall.end_point,
            position=self._hover_position,
            width=self._width,
            height=self._height,
            sill_height=self._sill_height,
            valid=self._is_valid_placement
        )
    
    def _clear_hover(self) -> None:
        """Clear hover state."""
        self._hover_wall = None
        self._hover_position = None
        self._hover_world_pos = None
        self._is_valid_placement = False
        self.clear_preview()
    
    def _cycle_preset(self) -> None:
        """Cycle to next preset of same type."""
        presets = [
            name for name, data in self.PRESETS.items()
            if data["type"] == self._opening_type
        ]
        
        if not presets:
            return
        
        # Find current index
        if self._current_preset in presets:
            idx = presets.index(self._current_preset)
            idx = (idx + 1) % len(presets)
        else:
            idx = 0
        
        self.set_preset(presets[idx])
        self._update_preview()
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        type_name = self._opening_type.capitalize()
        
        if self._hover_wall:
            if self._is_valid_placement:
                return f"{type_name}: Click to place ({self._width:.2f}m x {self._height:.2f}m)"
            else:
                return f"{type_name}: Invalid placement"
        else:
            return f"{type_name}: Hover over a wall to place"
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return f"""{self._opening_type.capitalize()} Tool

Hover over a wall and click to place.

Keyboard:
- D: Toggle between door and window
- F: Flip swing direction (doors)
- I: Toggle inward/outward swing (doors)
- Arrow keys: Adjust width/height

Right-click: Cycle presets
Escape: Cancel

Opening snaps to grid (0.125m).
"""


class DoorTool(OpeningTool):
    """Door placement tool (convenience wrapper)."""
    
    def __init__(self, modeler: Any):
        super().__init__(modeler, opening_type="door")


class WindowTool(OpeningTool):
    """Window placement tool (convenience wrapper)."""
    
    def __init__(self, modeler: Any):
        super().__init__(modeler, opening_type="window")

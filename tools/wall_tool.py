"""
Wall drawing tool for the PhysForm building modeler.

Allows drawing walls by clicking start and end points.
"""

from typing import Optional, Tuple, List, Any
from .tool_base import BaseTool, Keys, Modifiers, MouseButton
import math


class WallTool(BaseTool):
    """
    Wall drawing tool.
    
    Draw walls by clicking to set start and end points.
    
    Features:
    - Click to set wall endpoints
    - Shift for orthogonal constraint
    - Chain mode to continue from last endpoint
    - Real-time preview while drawing
    - Right-click to cancel current wall
    - Double-click to end chain
    """
    
    # Default wall parameters
    DEFAULT_HEIGHT = 3.0  # meters
    DEFAULT_THICKNESS = 0.15  # meters
    DEFAULT_ASSEMBLY = "wall_2x4_insulated"
    
    def __init__(self, modeler: Any):
        """Initialize the wall tool."""
        super().__init__(modeler)
        
        # Wall parameters
        self._wall_height = self.DEFAULT_HEIGHT
        self._wall_thickness = self.DEFAULT_THICKNESS
        self._current_assembly = self.DEFAULT_ASSEMBLY
        
        # Drawing state
        self._start_point: Optional[Tuple[float, float, float]] = None
        self._current_end: Optional[Tuple[float, float, float]] = None
        
        # Chain mode - continue from last endpoint
        self._chain_mode = True
        self._chain_start: Optional[Tuple[float, float, float]] = None
        
        # Created walls in current session
        self._session_walls: List[Any] = []
        
        # Undo stack for current chain
        self._undo_stack: List[Any] = []
    
    @property
    def wall_height(self) -> float:
        """Get current wall height."""
        return self._wall_height
    
    @wall_height.setter
    def wall_height(self, height: float) -> None:
        """Set wall height."""
        self._wall_height = max(0.5, min(20.0, height))  # Clamp to reasonable range
    
    @property
    def wall_thickness(self) -> float:
        """Get current wall thickness."""
        return self._wall_thickness
    
    @wall_thickness.setter
    def wall_thickness(self, thickness: float) -> None:
        """Set wall thickness."""
        self._wall_thickness = max(0.05, min(1.0, thickness))
    
    @property
    def wall_assembly(self) -> str:
        """Get current wall assembly type."""
        return self._current_assembly
    
    @wall_assembly.setter
    def wall_assembly(self, assembly: str) -> None:
        """Set wall assembly type."""
        self._current_assembly = assembly
    
    @property
    def chain_mode(self) -> bool:
        """Get chain mode state."""
        return self._chain_mode
    
    @chain_mode.setter
    def chain_mode(self, enabled: bool) -> None:
        """Enable/disable chain mode."""
        self._chain_mode = enabled
    
    def on_activate(self) -> None:
        """Called when wall tool is activated."""
        self._active = True
        self._reset_state()
    
    def on_deactivate(self) -> None:
        """Called when wall tool is deactivated."""
        self._active = False
        self._cancel_current()
        self.clear_preview()
    
    def _reset_state(self) -> None:
        """Reset tool state."""
        self._start_point = None
        self._current_end = None
        self._chain_start = None
        self._session_walls.clear()
        self._undo_stack.clear()
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - set wall endpoints."""
        if button == MouseButton.LEFT:
            world_pos = self.screen_to_world(x, y, plane_z=self._current_floor_z)
            if not world_pos:
                return False
            
            # Snap to grid and nearby geometry
            snapped = self.snap_position(world_pos, self._get_nearby_walls())
            
            if self._start_point is None:
                # First click - set start point
                self._start_point = snapped
                
                # Create start point indicator
                if self._preview_manager:
                    self._preview_manager.create_preview(
                        "point",
                        position=snapped,
                        size=0.08,
                        color_key="highlight"
                    )
            else:
                # Second click - create wall
                # Apply orthogonal constraint if shift held
                if modifiers & Modifiers.SHIFT:
                    snapped = self.constrain_orthogonal(self._start_point, snapped)
                
                # Validate wall (minimum length)
                if self._validate_wall(self._start_point, snapped):
                    wall = self._create_wall(self._start_point, snapped)
                    
                    if wall:
                        self._session_walls.append(wall)
                        self._undo_stack.append(wall)
                        
                        if self._chain_mode:
                            # Continue chain from endpoint
                            self._start_point = snapped
                        else:
                            # Reset for new wall
                            self._start_point = None
                            self.clear_preview()
            
            return True
        
        elif button == MouseButton.RIGHT:
            # Cancel current wall or end chain
            if self._start_point is not None:
                if self._chain_mode and len(self._session_walls) > 0:
                    # End chain but keep walls
                    self._start_point = None
                    self.clear_preview()
                else:
                    # Cancel current wall
                    self._cancel_current()
                return True
        
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update preview."""
        if self._start_point is None:
            return False
        
        world_pos = self.screen_to_world(x, y, plane_z=self._current_floor_z)
        if not world_pos:
            return False
        
        # Snap position
        snapped = self.snap_position(world_pos, self._get_nearby_walls())
        
        # Apply orthogonal constraint if shift held
        if modifiers & Modifiers.SHIFT:
            snapped = self.constrain_orthogonal(self._start_point, snapped)
        
        self._current_end = snapped
        
        # Update preview
        self._update_wall_preview(self._start_point, snapped)
        
        return True
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse release."""
        # Wall tool uses click-click, not click-drag
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Handle key press."""
        if key == Keys.ESCAPE:
            # Cancel current wall
            self._cancel_current()
            return True
        
        elif key == Keys.ENTER:
            # End chain mode
            if self._start_point is not None and self._chain_mode:
                self._start_point = None
                self.clear_preview()
                return True
        
        elif key == Keys.BACKSPACE or key == Keys.DELETE:
            # Undo last wall in chain
            if self._undo_stack:
                last_wall = self._undo_stack.pop()
                self._delete_wall(last_wall)
                
                # Reset start point to previous endpoint
                if self._undo_stack:
                    self._start_point = self._undo_stack[-1].end_point
                else:
                    self._start_point = None
                    self.clear_preview()
                return True
        
        elif key == ord('C'):
            # Toggle chain mode
            self._chain_mode = not self._chain_mode
            return True
        
        elif key == ord('O'):
            # Force orthogonal (same as holding shift)
            if self._start_point and self._current_end:
                constrained = self.constrain_orthogonal(self._start_point, self._current_end)
                self._update_wall_preview(self._start_point, constrained)
            return True
        
        return False
    
    def _validate_wall(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float]
    ) -> bool:
        """Validate that wall parameters are acceptable."""
        # Check minimum length
        min_length = 0.25  # 25cm minimum
        length = self._distance_2d(start, end)
        
        if length < min_length:
            # Could show warning message
            return False
        
        # Check for duplicate wall
        for wall in self._session_walls:
            if hasattr(wall, 'start_point') and hasattr(wall, 'end_point'):
                if self._walls_overlap(
                    start, end,
                    wall.start_point, wall.end_point
                ):
                    return False
        
        return True
    
    def _walls_overlap(
        self,
        start1: Tuple[float, float, float],
        end1: Tuple[float, float, float],
        start2: Tuple[float, float, float],
        end2: Tuple[float, float, float]
    ) -> bool:
        """Check if two walls significantly overlap."""
        # Simplified check - walls are "same" if endpoints match
        tolerance = 0.01
        
        def points_match(p1, p2):
            return self._distance_2d(p1, p2) < tolerance
        
        return (
            (points_match(start1, start2) and points_match(end1, end2)) or
            (points_match(start1, end2) and points_match(end1, start2))
        )
    
    def _create_wall(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float]
    ) -> Optional[Any]:
        """Create a wall from start to end."""
        if not self._modeler:
            return None
        
        # Calculate wall properties
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.sqrt(dx * dx + dy * dy)
        angle = math.atan2(dy, dx)
        
        wall_params = {
            'start_point': start,
            'end_point': end,
            'height': self._wall_height,
            'thickness': self._wall_thickness,
            'assembly': self._current_assembly,
            'floor': self._current_floor,
            'length': length,
            'angle': angle,
        }
        
        # Create wall through modeler
        if hasattr(self._modeler, 'create_wall'):
            wall = self._modeler.create_wall(**wall_params)
            return wall
        
        # Fallback - create simple wall data object
        return type('Wall', (), wall_params)()
    
    def _delete_wall(self, wall: Any) -> None:
        """Delete a wall."""
        if wall in self._session_walls:
            self._session_walls.remove(wall)
        
        if self._modeler and hasattr(self._modeler, 'delete_wall'):
            self._modeler.delete_wall(wall)
        elif hasattr(wall, 'delete'):
            wall.delete()
    
    def _update_wall_preview(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float]
    ) -> None:
        """Update the wall preview visualization."""
        # Clear previous preview
        self.clear_preview()
        
        # Check if wall is valid
        valid = self._validate_wall(start, end)
        
        # Create new preview
        if self._preview_manager:
            self._preview_manager.create_preview(
                "wall",
                start=start,
                end=end,
                height=self._wall_height,
                thickness=self._wall_thickness,
                valid=valid
            )
            
            # Add endpoint marker
            self._preview_manager.create_preview(
                "point",
                position=end,
                size=0.06,
                color_key="highlight" if valid else "invalid"
            )
        
        # Show length dimension
        length = self._distance_2d(start, end)
        self._show_dimension(start, end, length)
    
    def _show_dimension(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float],
        length: float
    ) -> None:
        """Show dimension text for wall length."""
        # This would create a text overlay showing the wall length
        # Implementation depends on viewport overlay system
        pass
    
    def _cancel_current(self) -> None:
        """Cancel the current wall."""
        self._start_point = None
        self._current_end = None
        self.clear_preview()
    
    def _get_nearby_walls(self) -> List[Any]:
        """Get nearby walls for snapping."""
        if self._modeler and hasattr(self._modeler, 'get_walls'):
            return self._modeler.get_walls(floor=self._current_floor)
        return self._session_walls
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        if self._start_point is None:
            return "Wall: Click to set start point"
        else:
            length = 0.0
            if self._current_end:
                length = self._distance_2d(self._start_point, self._current_end)
            
            chain_status = " [Chain Mode]" if self._chain_mode else ""
            return f"Wall: Click to set end point | Length: {length:.2f}m{chain_status}"
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return """Wall Tool

Click: Set wall start point
Click again: Set end point and create wall

Modifiers:
- Shift: Constrain to orthogonal (horizontal/vertical)
- C: Toggle chain mode (continue from last endpoint)

Right-click: Cancel current wall / end chain
Backspace: Undo last wall in chain
Enter: End chain mode
Escape: Cancel current wall

Wall snaps to:
- Grid (0.125m)
- Wall endpoints
- Wall midpoints
- Perpendicular intersections
"""
    
    def set_wall_parameters(
        self,
        height: Optional[float] = None,
        thickness: Optional[float] = None,
        assembly: Optional[str] = None
    ) -> None:
        """Set wall parameters for new walls."""
        if height is not None:
            self.wall_height = height
        if thickness is not None:
            self.wall_thickness = thickness
        if assembly is not None:
            self.wall_assembly = assembly

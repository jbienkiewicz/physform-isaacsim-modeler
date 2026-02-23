"""
Room/polygon drawing tool for the PhysForm building modeler.

Allows drawing rooms by clicking polygon vertices.
"""

from typing import Optional, Tuple, List, Any
from .tool_base import BaseTool, Keys, Modifiers, MouseButton
import math


class RoomTool(BaseTool):
    """
    Room drawing tool.
    
    Draw rooms by clicking vertices to form a polygon.
    Automatically creates walls, and optionally floor/ceiling.
    
    Features:
    - Click to add polygon vertices
    - Click near first vertex or press Enter to close
    - Right-click to remove last vertex
    - Automatic wall generation
    - Optional floor and ceiling creation
    - Room type specification
    """
    
    # Close threshold - how close to first vertex to auto-close
    CLOSE_THRESHOLD = 0.3  # meters
    
    # Minimum polygon area
    MIN_AREA = 0.5  # square meters
    
    def __init__(self, modeler: Any):
        """Initialize the room tool."""
        super().__init__(modeler)
        
        # Room parameters
        self._room_type = "office"
        self._room_height = 3.0  # meters
        self._wall_assembly = "wall_2x4_insulated"
        self._wall_thickness = 0.15
        
        # Auto-create floor and ceiling
        self._auto_floor = True
        self._auto_ceiling = True
        self._floor_assembly = "floor_concrete_on_deck"
        self._ceiling_assembly = "ceiling_gypsum"
        
        # Drawing state
        self._vertices: List[Tuple[float, float, float]] = []
        self._current_vertex: Optional[Tuple[float, float, float]] = None
        self._is_near_close = False
    
    @property
    def room_type(self) -> str:
        """Get room type."""
        return self._room_type
    
    @room_type.setter
    def room_type(self, rtype: str) -> None:
        """Set room type."""
        self._room_type = rtype
    
    @property
    def room_height(self) -> float:
        """Get room height."""
        return self._room_height
    
    @room_height.setter
    def room_height(self, height: float) -> None:
        """Set room height."""
        self._room_height = max(2.0, min(10.0, height))
    
    @property
    def auto_floor(self) -> bool:
        """Get auto-floor setting."""
        return self._auto_floor
    
    @auto_floor.setter
    def auto_floor(self, enabled: bool) -> None:
        """Set auto-floor creation."""
        self._auto_floor = enabled
    
    @property
    def auto_ceiling(self) -> bool:
        """Get auto-ceiling setting."""
        return self._auto_ceiling
    
    @auto_ceiling.setter
    def auto_ceiling(self, enabled: bool) -> None:
        """Set auto-ceiling creation."""
        self._auto_ceiling = enabled
    
    @property
    def vertex_count(self) -> int:
        """Get number of vertices placed."""
        return len(self._vertices)
    
    def on_activate(self) -> None:
        """Called when room tool is activated."""
        self._active = True
        self._reset_state()
    
    def on_deactivate(self) -> None:
        """Called when room tool is deactivated."""
        self._active = False
        self._cancel()
        self.clear_preview()
    
    def _reset_state(self) -> None:
        """Reset tool state."""
        self._vertices.clear()
        self._current_vertex = None
        self._is_near_close = False
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - add vertex or close polygon."""
        if button == MouseButton.LEFT:
            world_pos = self.screen_to_world(x, y, plane_z=self._current_floor_z)
            if not world_pos:
                return False
            
            # Snap position
            snapped = self.snap_position(world_pos, self._get_existing_geometry())
            
            # Apply orthogonal constraint if shift held and we have vertices
            if (modifiers & Modifiers.SHIFT) and len(self._vertices) > 0:
                snapped = self.constrain_orthogonal(self._vertices[-1], snapped)
            
            # Check if closing the polygon
            if len(self._vertices) >= 3:
                if self._is_near_first_vertex(snapped):
                    self._close_room()
                    return True
            
            # Check for valid vertex (not too close to last)
            if len(self._vertices) > 0:
                if self._distance_2d(snapped, self._vertices[-1]) < 0.1:
                    return True  # Too close, ignore
            
            # Add vertex
            self._vertices.append(snapped)
            self._update_preview()
            
            return True
        
        elif button == MouseButton.RIGHT:
            # Remove last vertex or cancel
            if len(self._vertices) > 0:
                self._vertices.pop()
                self._update_preview()
            else:
                self._cancel()
            return True
        
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update preview."""
        world_pos = self.screen_to_world(x, y, plane_z=self._current_floor_z)
        if not world_pos:
            return False
        
        # Snap position
        snapped = self.snap_position(world_pos, self._get_existing_geometry())
        
        # Apply orthogonal constraint if shift held
        if (modifiers & Modifiers.SHIFT) and len(self._vertices) > 0:
            snapped = self.constrain_orthogonal(self._vertices[-1], snapped)
        
        self._current_vertex = snapped
        
        # Check if near first vertex (for closing)
        self._is_near_close = False
        if len(self._vertices) >= 3:
            self._is_near_close = self._is_near_first_vertex(snapped)
        
        # Update preview
        self._update_preview()
        
        return True
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse release."""
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Handle key press."""
        if key == Keys.ESCAPE:
            self._cancel()
            return True
        
        elif key == Keys.ENTER:
            # Close polygon if we have enough vertices
            if len(self._vertices) >= 3:
                self._close_room()
                return True
        
        elif key == Keys.BACKSPACE or key == Keys.DELETE:
            # Remove last vertex
            if len(self._vertices) > 0:
                self._vertices.pop()
                self._update_preview()
                return True
        
        elif key == ord('F'):
            # Toggle auto-floor
            self._auto_floor = not self._auto_floor
            return True
        
        elif key == ord('C'):
            # Toggle auto-ceiling
            self._auto_ceiling = not self._auto_ceiling
            return True
        
        return False
    
    def _is_near_first_vertex(self, pos: Tuple[float, float, float]) -> bool:
        """Check if position is near the first vertex."""
        if len(self._vertices) < 3:
            return False
        
        return self._distance_2d(pos, self._vertices[0]) < self.CLOSE_THRESHOLD
    
    def _close_room(self) -> None:
        """Close the polygon and create the room."""
        if len(self._vertices) < 3:
            return
        
        # Validate polygon
        if not self._validate_polygon():
            # Could show error message
            return
        
        # Create the room
        room = self._create_room()
        
        if room:
            # Reset for next room
            self._reset_state()
            self.clear_preview()
    
    def _validate_polygon(self) -> bool:
        """Validate that the polygon is acceptable."""
        if len(self._vertices) < 3:
            return False
        
        # Check minimum area
        area = self._calculate_polygon_area()
        if area < self.MIN_AREA:
            return False
        
        # Check for self-intersection (simplified check)
        if self._has_self_intersection():
            return False
        
        return True
    
    def _calculate_polygon_area(self) -> float:
        """Calculate polygon area using shoelace formula."""
        n = len(self._vertices)
        if n < 3:
            return 0.0
        
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            area += self._vertices[i][0] * self._vertices[j][1]
            area -= self._vertices[j][0] * self._vertices[i][1]
        
        return abs(area) / 2.0
    
    def _has_self_intersection(self) -> bool:
        """Check if polygon has self-intersecting edges."""
        n = len(self._vertices)
        if n < 4:
            return False
        
        for i in range(n):
            for j in range(i + 2, n):
                # Skip adjacent edges
                if j == (i + n - 1) % n:
                    continue
                
                p1 = self._vertices[i]
                p2 = self._vertices[(i + 1) % n]
                p3 = self._vertices[j]
                p4 = self._vertices[(j + 1) % n]
                
                if self._segments_intersect(p1, p2, p3, p4):
                    return True
        
        return False
    
    def _segments_intersect(
        self,
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float],
        p3: Tuple[float, float, float],
        p4: Tuple[float, float, float]
    ) -> bool:
        """Check if two line segments intersect."""
        def ccw(a, b, c):
            return (c[1] - a[1]) * (b[0] - a[0]) > (b[1] - a[1]) * (c[0] - a[0])
        
        return (
            ccw(p1, p3, p4) != ccw(p2, p3, p4) and
            ccw(p1, p2, p3) != ccw(p1, p2, p4)
        )
    
    def _create_room(self) -> Optional[Any]:
        """Create a room from the polygon."""
        if not self._modeler:
            return None
        
        # Ensure vertices are in counter-clockwise order
        vertices = self._ensure_ccw(self._vertices)
        
        room_params = {
            'vertices': vertices,
            'height': self._room_height,
            'room_type': self._room_type,
            'wall_assembly': self._wall_assembly,
            'wall_thickness': self._wall_thickness,
            'floor': self._current_floor,
            'create_floor': self._auto_floor,
            'create_ceiling': self._auto_ceiling,
            'floor_assembly': self._floor_assembly,
            'ceiling_assembly': self._ceiling_assembly,
        }
        
        # Create room through modeler
        if hasattr(self._modeler, 'create_room'):
            return self._modeler.create_room(**room_params)
        
        # Fallback - create walls individually
        walls = []
        for i in range(len(vertices)):
            start = vertices[i]
            end = vertices[(i + 1) % len(vertices)]
            
            if hasattr(self._modeler, 'create_wall'):
                wall = self._modeler.create_wall(
                    start_point=start,
                    end_point=end,
                    height=self._room_height,
                    thickness=self._wall_thickness,
                    assembly=self._wall_assembly,
                    floor=self._current_floor
                )
                if wall:
                    walls.append(wall)
        
        # Create floor if enabled
        if self._auto_floor and hasattr(self._modeler, 'create_floor'):
            self._modeler.create_floor(
                vertices=vertices,
                assembly=self._floor_assembly,
                floor_level=self._current_floor
            )
        
        # Create ceiling if enabled
        if self._auto_ceiling and hasattr(self._modeler, 'create_ceiling'):
            self._modeler.create_ceiling(
                vertices=vertices,
                assembly=self._ceiling_assembly,
                floor_level=self._current_floor,
                height=self._room_height
            )
        
        return type('Room', (), {
            'vertices': vertices,
            'walls': walls,
            **room_params
        })()
    
    def _ensure_ccw(
        self,
        vertices: List[Tuple[float, float, float]]
    ) -> List[Tuple[float, float, float]]:
        """Ensure vertices are in counter-clockwise order."""
        # Calculate signed area
        signed_area = 0.0
        n = len(vertices)
        
        for i in range(n):
            j = (i + 1) % n
            signed_area += vertices[i][0] * vertices[j][1]
            signed_area -= vertices[j][0] * vertices[i][1]
        
        # If signed area is negative, polygon is clockwise
        if signed_area < 0:
            return list(reversed(vertices))
        
        return vertices
    
    def _update_preview(self) -> None:
        """Update room preview."""
        self.clear_preview()
        
        if not self._preview_manager:
            return
        
        # Get preview vertices (including current cursor position)
        preview_vertices = self._vertices.copy()
        if self._current_vertex and len(self._vertices) > 0:
            preview_vertices.append(self._current_vertex)
        
        if len(preview_vertices) < 2:
            # Just show point for first vertex
            if len(preview_vertices) == 1:
                self._preview_manager.create_preview(
                    "point",
                    position=preview_vertices[0],
                    size=0.1,
                    color_key="highlight"
                )
            return
        
        # Check if polygon is valid
        valid = len(self._vertices) < 3 or self._validate_polygon_preview(preview_vertices)
        
        # Create room outline preview
        self._preview_manager.create_preview(
            "room",
            vertices=preview_vertices,
            height=self._room_height,
            closed=self._is_near_close or (len(preview_vertices) >= 3 and self._current_vertex is None),
            valid=valid
        )
        
        # Highlight first vertex if we can close
        if self._is_near_close:
            self._preview_manager.create_preview(
                "point",
                position=self._vertices[0],
                size=0.15,
                color_key="highlight"
            )
        
        # Show vertex points
        for vertex in self._vertices:
            self._preview_manager.create_preview(
                "point",
                position=vertex,
                size=0.06,
                color_key="room"
            )
        
        # Show area
        if len(self._vertices) >= 3:
            area = self._calculate_polygon_area()
            self._show_area_label(area)
    
    def _validate_polygon_preview(
        self,
        vertices: List[Tuple[float, float, float]]
    ) -> bool:
        """Validate polygon for preview (less strict)."""
        if len(vertices) < 3:
            return True
        
        # Check for self-intersection
        n = len(vertices)
        for i in range(n - 2):  # Don't check the last edge (to cursor)
            for j in range(i + 2, n - 1):
                p1 = vertices[i]
                p2 = vertices[i + 1]
                p3 = vertices[j]
                p4 = vertices[j + 1]
                
                if self._segments_intersect(p1, p2, p3, p4):
                    return False
        
        return True
    
    def _show_area_label(self, area: float) -> None:
        """Show area label in the viewport."""
        # Implementation depends on viewport overlay system
        pass
    
    def _cancel(self) -> None:
        """Cancel room drawing."""
        self._reset_state()
        self.clear_preview()
    
    def _get_existing_geometry(self) -> List[Any]:
        """Get existing geometry for snapping."""
        geometry = []
        
        if self._modeler:
            if hasattr(self._modeler, 'get_walls'):
                geometry.extend(self._modeler.get_walls(floor=self._current_floor))
            if hasattr(self._modeler, 'get_rooms'):
                geometry.extend(self._modeler.get_rooms(floor=self._current_floor))
        
        return geometry
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        n = len(self._vertices)
        
        if n == 0:
            return "Room: Click to place first vertex"
        elif n < 3:
            return f"Room: Click to add vertices ({n}/3 minimum)"
        else:
            area = self._calculate_polygon_area()
            close_hint = " - Click near first vertex or press Enter to close" if not self._is_near_close else " - Click to close"
            return f"Room: {n} vertices, {area:.2f}m²{close_hint}"
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return """Room Tool

Click: Add vertex
Click near first vertex: Close polygon and create room

Modifiers:
- Shift: Constrain to orthogonal from last vertex
- F: Toggle auto-floor creation
- C: Toggle auto-ceiling creation

Right-click: Remove last vertex
Backspace: Remove last vertex
Enter: Close polygon (if 3+ vertices)
Escape: Cancel room

Room automatically creates:
- Walls around perimeter
- Floor slab (if enabled)
- Ceiling (if enabled)
"""
    
    def set_room_parameters(
        self,
        room_type: Optional[str] = None,
        height: Optional[float] = None,
        wall_assembly: Optional[str] = None,
        auto_floor: Optional[bool] = None,
        auto_ceiling: Optional[bool] = None
    ) -> None:
        """Set room parameters for new rooms."""
        if room_type is not None:
            self.room_type = room_type
        if height is not None:
            self.room_height = height
        if wall_assembly is not None:
            self._wall_assembly = wall_assembly
        if auto_floor is not None:
            self.auto_floor = auto_floor
        if auto_ceiling is not None:
            self.auto_ceiling = auto_ceiling

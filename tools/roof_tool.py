"""
Roof drawing tool for the PhysForm building modeler.

Allows drawing various roof types: flat, gable, hip, shed, etc.
"""

from typing import Optional, Tuple, List, Any, Dict
from .tool_base import BaseTool, Keys, Modifiers, MouseButton
import math


class RoofTool(BaseTool):
    """
    Roof drawing tool.
    
    Draw roofs by defining footprint and specifying type/slope.
    
    Features:
    - Multiple roof types (flat, gable, hip, shed)
    - Adjustable slope
    - Overhang specification
    - Ridge direction control
    - Material assignment
    """
    
    # Roof type definitions
    ROOF_TYPES: Dict[str, Dict[str, Any]] = {
        'flat': {
            'description': 'Flat roof',
            'has_slope': False,
            'default_slope': 2.0,  # Slight pitch for drainage
        },
        'gable': {
            'description': 'Gable roof (two slopes)',
            'has_slope': True,
            'default_slope': 30.0,
        },
        'hip': {
            'description': 'Hip roof (four slopes)',
            'has_slope': True,
            'default_slope': 30.0,
        },
        'shed': {
            'description': 'Shed roof (single slope)',
            'has_slope': True,
            'default_slope': 15.0,
        },
        'mansard': {
            'description': 'Mansard roof (double slope)',
            'has_slope': True,
            'default_slope': 60.0,  # Lower slope
        },
        'gambrel': {
            'description': 'Gambrel roof (barn style)',
            'has_slope': True,
            'default_slope': 60.0,  # Lower slope
        },
    }
    
    # Typical roofing materials
    MATERIALS = {
        'shingle_asphalt': 'Asphalt shingles',
        'shingle_wood': 'Wood shingles',
        'metal_standing_seam': 'Standing seam metal',
        'metal_corrugated': 'Corrugated metal',
        'tile_clay': 'Clay tiles',
        'tile_concrete': 'Concrete tiles',
        'membrane_tpo': 'TPO membrane',
        'membrane_epdm': 'EPDM membrane',
        'green_roof': 'Green roof',
    }
    
    def __init__(self, modeler: Any):
        """Initialize the roof tool."""
        super().__init__(modeler)
        
        # Roof parameters
        self._roof_type = "gable"
        self._slope = 30.0  # degrees
        self._overhang = 0.3  # meters
        self._material = "shingle_asphalt"
        self._thickness = 0.2  # Roof assembly thickness
        
        # Ridge direction (for gable/shed)
        self._ridge_direction = 0.0  # degrees from X axis
        
        # Drawing state
        self._vertices: List[Tuple[float, float, float]] = []
        self._current_vertex: Optional[Tuple[float, float, float]] = None
        self._is_near_close = False
        
        # Roof elevation (top of walls)
        self._base_elevation = 0.0
    
    @property
    def roof_type(self) -> str:
        """Get roof type."""
        return self._roof_type
    
    @roof_type.setter
    def roof_type(self, rtype: str) -> None:
        """Set roof type and update default slope."""
        if rtype in self.ROOF_TYPES:
            self._roof_type = rtype
            self._slope = self.ROOF_TYPES[rtype]['default_slope']
    
    @property
    def slope(self) -> float:
        """Get roof slope in degrees."""
        return self._slope
    
    @slope.setter
    def slope(self, s: float) -> None:
        """Set roof slope."""
        self._slope = max(0.0, min(85.0, s))  # 0-85 degrees
    
    @property
    def overhang(self) -> float:
        """Get roof overhang."""
        return self._overhang
    
    @overhang.setter
    def overhang(self, o: float) -> None:
        """Set roof overhang."""
        self._overhang = max(0.0, min(2.0, o))
    
    @property
    def ridge_direction(self) -> float:
        """Get ridge direction in degrees."""
        return self._ridge_direction
    
    @ridge_direction.setter
    def ridge_direction(self, d: float) -> None:
        """Set ridge direction."""
        self._ridge_direction = d % 360.0
    
    def on_activate(self) -> None:
        """Called when roof tool is activated."""
        self._active = True
        self._reset_state()
        
        # Set base elevation to top of current floor
        self._base_elevation = (self._current_floor + 1) * self._floor_height
    
    def on_deactivate(self) -> None:
        """Called when roof tool is deactivated."""
        self._active = False
        self._reset_state()
        self.clear_preview()
    
    def _reset_state(self) -> None:
        """Reset tool state."""
        self._vertices.clear()
        self._current_vertex = None
        self._is_near_close = False
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - add vertex or close polygon."""
        if button == MouseButton.LEFT:
            world_pos = self.screen_to_world(x, y, plane_z=self._base_elevation)
            if not world_pos:
                return False
            
            snapped = self.snap_to_grid(world_pos)
            
            # Apply orthogonal constraint
            if (modifiers & Modifiers.SHIFT) and len(self._vertices) > 0:
                snapped = self.constrain_orthogonal(self._vertices[-1], snapped)
            
            # Check if closing
            if len(self._vertices) >= 3:
                if self._is_near_first_vertex(snapped):
                    self._close_roof()
                    return True
            
            # Check valid vertex
            if len(self._vertices) > 0:
                if self._distance_2d(snapped, self._vertices[-1]) < 0.1:
                    return True
            
            self._vertices.append(snapped)
            self._update_preview()
            
            return True
        
        elif button == MouseButton.RIGHT:
            if len(self._vertices) > 0:
                self._vertices.pop()
                self._update_preview()
            else:
                self._reset_state()
                self.clear_preview()
            return True
        
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update preview."""
        world_pos = self.screen_to_world(x, y, plane_z=self._base_elevation)
        if not world_pos:
            return False
        
        snapped = self.snap_to_grid(world_pos)
        
        if (modifiers & Modifiers.SHIFT) and len(self._vertices) > 0:
            snapped = self.constrain_orthogonal(self._vertices[-1], snapped)
        
        self._current_vertex = snapped
        
        if len(self._vertices) >= 3:
            self._is_near_close = self._is_near_first_vertex(snapped)
        else:
            self._is_near_close = False
        
        self._update_preview()
        
        return True
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse release."""
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Handle key press."""
        if key == Keys.ESCAPE:
            self._reset_state()
            self.clear_preview()
            return True
        
        elif key == Keys.ENTER:
            if len(self._vertices) >= 3:
                self._close_roof()
            return True
        
        elif key == Keys.BACKSPACE or key == Keys.DELETE:
            if len(self._vertices) > 0:
                self._vertices.pop()
                self._update_preview()
            return True
        
        elif key == ord('T'):
            # Cycle roof type
            types = list(self.ROOF_TYPES.keys())
            idx = types.index(self._roof_type)
            self._roof_type = types[(idx + 1) % len(types)]
            self._slope = self.ROOF_TYPES[self._roof_type]['default_slope']
            self._update_preview()
            return True
        
        elif key == ord('R'):
            # Rotate ridge direction
            self._ridge_direction = (self._ridge_direction + 90) % 360
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_UP:
            # Increase slope
            self.slope = self._slope + 5
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_DOWN:
            # Decrease slope
            self.slope = self._slope - 5
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_RIGHT:
            # Increase overhang
            self.overhang = self._overhang + 0.1
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_LEFT:
            # Decrease overhang
            self.overhang = self._overhang - 0.1
            self._update_preview()
            return True
        
        return False
    
    def _is_near_first_vertex(self, pos: Tuple[float, float, float]) -> bool:
        """Check if position is near first vertex."""
        if len(self._vertices) < 3:
            return False
        return self._distance_2d(pos, self._vertices[0]) < 0.3
    
    def _close_roof(self) -> None:
        """Close polygon and create roof."""
        if len(self._vertices) < 3:
            return
        
        # Validate
        if not self._validate_polygon():
            return
        
        # Calculate ridge line
        ridge = self._calculate_ridge()
        
        # Create roof
        roof = self._create_roof(ridge)
        
        if roof:
            self._reset_state()
            self.clear_preview()
    
    def _validate_polygon(self) -> bool:
        """Validate roof polygon."""
        if len(self._vertices) < 3:
            return False
        
        area = self._calculate_polygon_area()
        if area < 1.0:  # Minimum 1 square meter
            return False
        
        return True
    
    def _calculate_polygon_area(self) -> float:
        """Calculate polygon area."""
        n = len(self._vertices)
        if n < 3:
            return 0.0
        
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            area += self._vertices[i][0] * self._vertices[j][1]
            area -= self._vertices[j][0] * self._vertices[i][1]
        
        return abs(area) / 2.0
    
    def _calculate_ridge(self) -> Optional[Tuple[Tuple[float, float, float], Tuple[float, float, float]]]:
        """Calculate ridge line based on roof type and footprint."""
        if self._roof_type == "flat":
            return None
        
        # Calculate bounding box center and extents
        min_x = min(v[0] for v in self._vertices)
        max_x = max(v[0] for v in self._vertices)
        min_y = min(v[1] for v in self._vertices)
        max_y = max(v[1] for v in self._vertices)
        
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        width_x = max_x - min_x
        width_y = max_y - min_y
        
        # Calculate ridge height
        if self._roof_type == "gable" or self._roof_type == "gambrel":
            # Ridge runs along the longer direction
            ridge_angle = math.radians(self._ridge_direction)
            
            # Determine span (perpendicular to ridge)
            if abs(math.cos(ridge_angle)) > abs(math.sin(ridge_angle)):
                span = width_y
                ridge_length = width_x
            else:
                span = width_x
                ridge_length = width_y
            
            ridge_height = (span / 2) * math.tan(math.radians(self._slope))
            
            # Ridge endpoints
            dx = (ridge_length / 2) * math.cos(ridge_angle)
            dy = (ridge_length / 2) * math.sin(ridge_angle)
            
            ridge_z = self._base_elevation + ridge_height
            
            return (
                (center_x - dx, center_y - dy, ridge_z),
                (center_x + dx, center_y + dy, ridge_z)
            )
        
        elif self._roof_type == "hip":
            # Ridge is shorter, set back from edges
            ridge_height = (min(width_x, width_y) / 2) * math.tan(math.radians(self._slope))
            
            if width_x > width_y:
                # Ridge along X
                inset = width_y / 2 * math.tan(math.radians(self._slope)) / math.tan(math.radians(self._slope))
                ridge_z = self._base_elevation + ridge_height
                return (
                    (min_x + inset, center_y, ridge_z),
                    (max_x - inset, center_y, ridge_z)
                )
            else:
                # Ridge along Y
                inset = width_x / 2
                ridge_z = self._base_elevation + ridge_height
                return (
                    (center_x, min_y + inset, ridge_z),
                    (center_x, max_y - inset, ridge_z)
                )
        
        elif self._roof_type == "shed":
            # Single slope - no ridge, highest edge
            ridge_height = max(width_x, width_y) * math.tan(math.radians(self._slope))
            ridge_angle = math.radians(self._ridge_direction)
            
            # High edge
            if abs(math.cos(ridge_angle)) > abs(math.sin(ridge_angle)):
                # High edge is along Y
                high_x = max_x if math.cos(ridge_angle) > 0 else min_x
                ridge_z = self._base_elevation + ridge_height
                return (
                    (high_x, min_y, ridge_z),
                    (high_x, max_y, ridge_z)
                )
            else:
                # High edge is along X
                high_y = max_y if math.sin(ridge_angle) > 0 else min_y
                ridge_z = self._base_elevation + ridge_height
                return (
                    (min_x, high_y, ridge_z),
                    (max_x, high_y, ridge_z)
                )
        
        return None
    
    def _create_roof(self, ridge: Optional[Tuple]) -> Optional[Any]:
        """Create the roof."""
        if not self._modeler:
            return None
        
        # Ensure CCW winding
        vertices = self._ensure_ccw(self._vertices)
        
        roof_params = {
            'vertices': vertices,
            'roof_type': self._roof_type,
            'slope': self._slope,
            'overhang': self._overhang,
            'ridge': ridge,
            'ridge_direction': self._ridge_direction,
            'base_elevation': self._base_elevation,
            'material': self._material,
            'thickness': self._thickness,
            'floor_level': self._current_floor,
        }
        
        if hasattr(self._modeler, 'create_roof'):
            return self._modeler.create_roof(**roof_params)
        
        return type('Roof', (), roof_params)()
    
    def _ensure_ccw(
        self,
        vertices: List[Tuple[float, float, float]]
    ) -> List[Tuple[float, float, float]]:
        """Ensure vertices are counter-clockwise."""
        signed_area = 0.0
        n = len(vertices)
        
        for i in range(n):
            j = (i + 1) % n
            signed_area += vertices[i][0] * vertices[j][1]
            signed_area -= vertices[j][0] * vertices[i][1]
        
        if signed_area < 0:
            return list(reversed(vertices))
        return vertices
    
    def _update_preview(self) -> None:
        """Update roof preview."""
        self.clear_preview()
        
        if not self._preview_manager:
            return
        
        if len(self._vertices) >= 2:
            preview_vertices = self._vertices.copy()
            if self._current_vertex:
                preview_vertices.append(self._current_vertex)
            
            self._preview_manager.create_preview(
                "roof",
                vertices=preview_vertices,
                roof_type=self._roof_type,
                slope=self._slope,
                valid=True
            )
        
        # Show vertices
        for vertex in self._vertices:
            self._preview_manager.create_preview(
                "point",
                position=vertex,
                size=0.06,
                color_key="roof"
            )
        
        # Highlight close
        if self._is_near_close and self._vertices:
            self._preview_manager.create_preview(
                "point",
                position=self._vertices[0],
                size=0.12,
                color_key="highlight"
            )
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        type_info = self.ROOF_TYPES.get(self._roof_type, {})
        type_desc = type_info.get('description', self._roof_type)
        
        n = len(self._vertices)
        if n == 0:
            return f"Roof ({type_desc}): Click to place first vertex"
        elif n < 3:
            return f"Roof ({type_desc}): Click to add vertices ({n}/3 minimum)"
        else:
            area = self._calculate_polygon_area()
            return f"Roof: {type_desc}, {self._slope:.0f}°, {area:.1f}m² - click to close"
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return """Roof Tool

Click: Add vertex
Click near first vertex: Close and create roof

Keyboard:
- Shift: Constrain to orthogonal
- T: Cycle roof type (flat, gable, hip, shed, etc.)
- R: Rotate ridge direction 90°
- Up/Down arrows: Adjust slope
- Left/Right arrows: Adjust overhang

Right-click: Remove last vertex
Backspace: Remove last vertex
Enter: Close polygon
Escape: Cancel
"""

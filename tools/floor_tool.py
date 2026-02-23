"""
Floor and ceiling slab drawing tool for the PhysForm building modeler.

Allows drawing floor and ceiling slabs by clicking polygon vertices.
"""

from typing import Optional, Tuple, List, Any
from .tool_base import BaseTool, Keys, Modifiers, MouseButton
import math


class FloorTool(BaseTool):
    """
    Floor/ceiling slab drawing tool.
    
    Draw slabs by clicking vertices to form a polygon.
    
    Features:
    - Polygon-based slab definition
    - Multiple assembly types
    - Thickness adjustment
    - Optional hole/cutout support
    - Level assignment
    """
    
    # Default slab parameters
    DEFAULT_THICKNESS = 0.15  # meters
    MIN_THICKNESS = 0.05
    MAX_THICKNESS = 0.5
    
    # Assembly types
    ASSEMBLIES = {
        'floor_concrete_on_deck': {
            'description': 'Concrete on metal deck',
            'thickness': 0.15,
            'structural': True
        },
        'floor_wood_joist': {
            'description': 'Wood joist floor',
            'thickness': 0.30,
            'structural': True
        },
        'floor_concrete_slab': {
            'description': 'Concrete slab on grade',
            'thickness': 0.10,
            'structural': True
        },
        'ceiling_gypsum': {
            'description': 'Gypsum ceiling',
            'thickness': 0.015,
            'structural': False
        },
        'ceiling_suspended': {
            'description': 'Suspended ceiling',
            'thickness': 0.10,
            'structural': False
        },
    }
    
    def __init__(self, modeler: Any, slab_type: str = "floor"):
        """
        Initialize the floor tool.
        
        Args:
            modeler: Reference to main modeler
            slab_type: "floor" or "ceiling"
        """
        super().__init__(modeler)
        
        # Slab parameters
        self._slab_type = slab_type
        self._thickness = self.DEFAULT_THICKNESS
        self._assembly = "floor_concrete_on_deck" if slab_type == "floor" else "ceiling_gypsum"
        
        # Drawing state
        self._vertices: List[Tuple[float, float, float]] = []
        self._current_vertex: Optional[Tuple[float, float, float]] = None
        self._is_near_close = False
        
        # Elevation
        self._elevation = 0.0  # Z position
        
        # Holes/cutouts
        self._holes: List[List[Tuple[float, float, float]]] = []
        self._drawing_hole = False
        self._hole_vertices: List[Tuple[float, float, float]] = []
    
    @property
    def slab_type(self) -> str:
        """Get slab type."""
        return self._slab_type
    
    @slab_type.setter
    def slab_type(self, stype: str) -> None:
        """Set slab type."""
        self._slab_type = stype
    
    @property
    def thickness(self) -> float:
        """Get slab thickness."""
        return self._thickness
    
    @thickness.setter
    def thickness(self, t: float) -> None:
        """Set slab thickness."""
        self._thickness = max(self.MIN_THICKNESS, min(self.MAX_THICKNESS, t))
    
    @property
    def assembly(self) -> str:
        """Get slab assembly type."""
        return self._assembly
    
    @assembly.setter
    def assembly(self, asm: str) -> None:
        """Set slab assembly."""
        if asm in self.ASSEMBLIES:
            self._assembly = asm
            self._thickness = self.ASSEMBLIES[asm]['thickness']
    
    @property
    def elevation(self) -> float:
        """Get slab elevation."""
        return self._elevation
    
    @elevation.setter
    def elevation(self, z: float) -> None:
        """Set slab elevation."""
        self._elevation = z
    
    def on_activate(self) -> None:
        """Called when floor tool is activated."""
        self._active = True
        self._reset_state()
        
        # Set elevation based on current floor
        if self._slab_type == "floor":
            self._elevation = self._current_floor * self._floor_height
        else:  # ceiling
            self._elevation = (self._current_floor + 1) * self._floor_height
    
    def on_deactivate(self) -> None:
        """Called when floor tool is deactivated."""
        self._active = False
        self._reset_state()
        self.clear_preview()
    
    def _reset_state(self) -> None:
        """Reset tool state."""
        self._vertices.clear()
        self._current_vertex = None
        self._is_near_close = False
        self._holes.clear()
        self._drawing_hole = False
        self._hole_vertices.clear()
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - add vertex or close polygon."""
        if button == MouseButton.LEFT:
            world_pos = self.screen_to_world(x, y, plane_z=self._elevation)
            if not world_pos:
                return False
            
            snapped = self.snap_to_grid(world_pos)
            
            # Apply orthogonal constraint if shift held
            vertices = self._hole_vertices if self._drawing_hole else self._vertices
            if (modifiers & Modifiers.SHIFT) and len(vertices) > 0:
                snapped = self.constrain_orthogonal(vertices[-1], snapped)
            
            if self._drawing_hole:
                return self._handle_hole_click(snapped)
            else:
                return self._handle_slab_click(snapped)
        
        elif button == MouseButton.RIGHT:
            if self._drawing_hole:
                # Cancel hole
                self._drawing_hole = False
                self._hole_vertices.clear()
            elif len(self._vertices) > 0:
                # Remove last vertex
                self._vertices.pop()
            else:
                # Cancel
                self._reset_state()
            
            self._update_preview()
            return True
        
        return False
    
    def _handle_slab_click(self, pos: Tuple[float, float, float]) -> bool:
        """Handle click for main slab polygon."""
        # Check if closing the polygon
        if len(self._vertices) >= 3 and self._is_near_first_vertex(pos, self._vertices):
            self._close_slab()
            return True
        
        # Check for valid vertex
        if len(self._vertices) > 0:
            if self._distance_2d(pos, self._vertices[-1]) < 0.1:
                return True  # Too close, ignore
        
        # Add vertex
        self._vertices.append(pos)
        self._update_preview()
        
        return True
    
    def _handle_hole_click(self, pos: Tuple[float, float, float]) -> bool:
        """Handle click for hole polygon."""
        # Check if closing the hole
        if len(self._hole_vertices) >= 3 and self._is_near_first_vertex(pos, self._hole_vertices):
            self._close_hole()
            return True
        
        # Add vertex
        self._hole_vertices.append(pos)
        self._update_preview()
        
        return True
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update preview."""
        world_pos = self.screen_to_world(x, y, plane_z=self._elevation)
        if not world_pos:
            return False
        
        snapped = self.snap_to_grid(world_pos)
        
        # Apply orthogonal constraint
        vertices = self._hole_vertices if self._drawing_hole else self._vertices
        if (modifiers & Modifiers.SHIFT) and len(vertices) > 0:
            snapped = self.constrain_orthogonal(vertices[-1], snapped)
        
        self._current_vertex = snapped
        
        # Check if near first vertex
        if len(vertices) >= 3:
            self._is_near_close = self._is_near_first_vertex(snapped, vertices)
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
            if self._drawing_hole:
                self._drawing_hole = False
                self._hole_vertices.clear()
            else:
                self._reset_state()
            self.clear_preview()
            return True
        
        elif key == Keys.ENTER:
            if self._drawing_hole and len(self._hole_vertices) >= 3:
                self._close_hole()
            elif len(self._vertices) >= 3:
                self._close_slab()
            return True
        
        elif key == Keys.BACKSPACE or key == Keys.DELETE:
            if self._drawing_hole and len(self._hole_vertices) > 0:
                self._hole_vertices.pop()
            elif len(self._vertices) > 0:
                self._vertices.pop()
            self._update_preview()
            return True
        
        elif key == ord('H'):
            # Start drawing a hole
            if len(self._vertices) >= 3 and not self._drawing_hole:
                self._drawing_hole = True
                self._hole_vertices.clear()
            return True
        
        elif key == ord('T'):
            # Toggle floor/ceiling
            self._slab_type = "ceiling" if self._slab_type == "floor" else "floor"
            return True
        
        elif key == Keys.ARROW_UP:
            # Increase thickness
            self.thickness = self._thickness + 0.01
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_DOWN:
            # Decrease thickness
            self.thickness = self._thickness - 0.01
            self._update_preview()
            return True
        
        return False
    
    def _is_near_first_vertex(
        self,
        pos: Tuple[float, float, float],
        vertices: List[Tuple[float, float, float]]
    ) -> bool:
        """Check if position is near the first vertex."""
        if len(vertices) < 3:
            return False
        return self._distance_2d(pos, vertices[0]) < 0.3
    
    def _close_slab(self) -> None:
        """Close polygon and create slab."""
        if len(self._vertices) < 3:
            return
        
        # Validate polygon
        if not self._validate_polygon(self._vertices):
            return
        
        # Create slab
        slab = self._create_slab()
        
        if slab:
            self._reset_state()
            self.clear_preview()
    
    def _close_hole(self) -> None:
        """Close hole polygon and add to holes list."""
        if len(self._hole_vertices) < 3:
            return
        
        # Validate hole
        if not self._validate_polygon(self._hole_vertices):
            return
        
        # Check hole is inside slab
        if not self._is_inside_slab(self._hole_vertices):
            return
        
        # Add hole
        self._holes.append(self._hole_vertices.copy())
        self._hole_vertices.clear()
        self._drawing_hole = False
        
        self._update_preview()
    
    def _validate_polygon(self, vertices: List[Tuple[float, float, float]]) -> bool:
        """Validate polygon."""
        if len(vertices) < 3:
            return False
        
        # Check minimum area
        area = self._calculate_polygon_area(vertices)
        if area < 0.1:  # Minimum 0.1 square meters
            return False
        
        return True
    
    def _calculate_polygon_area(self, vertices: List[Tuple[float, float, float]]) -> float:
        """Calculate polygon area."""
        n = len(vertices)
        if n < 3:
            return 0.0
        
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            area += vertices[i][0] * vertices[j][1]
            area -= vertices[j][0] * vertices[i][1]
        
        return abs(area) / 2.0
    
    def _is_inside_slab(self, hole_vertices: List[Tuple[float, float, float]]) -> bool:
        """Check if hole polygon is inside slab polygon."""
        # Check that all hole vertices are inside slab
        for vertex in hole_vertices:
            if not self._point_in_polygon(vertex, self._vertices):
                return False
        return True
    
    def _point_in_polygon(
        self,
        point: Tuple[float, float, float],
        polygon: List[Tuple[float, float, float]]
    ) -> bool:
        """Check if point is inside polygon (ray casting)."""
        n = len(polygon)
        inside = False
        
        j = n - 1
        for i in range(n):
            if (
                (polygon[i][1] > point[1]) != (polygon[j][1] > point[1]) and
                point[0] < (polygon[j][0] - polygon[i][0]) * (point[1] - polygon[i][1]) /
                (polygon[j][1] - polygon[i][1]) + polygon[i][0]
            ):
                inside = not inside
            j = i
        
        return inside
    
    def _create_slab(self) -> Optional[Any]:
        """Create the slab."""
        if not self._modeler:
            return None
        
        # Ensure CCW winding
        vertices = self._ensure_ccw(self._vertices)
        
        # Ensure holes are CW (opposite winding)
        holes = [self._ensure_cw(hole) for hole in self._holes]
        
        slab_params = {
            'vertices': vertices,
            'holes': holes,
            'thickness': self._thickness,
            'elevation': self._elevation,
            'slab_type': self._slab_type,
            'assembly': self._assembly,
            'floor_level': self._current_floor,
        }
        
        # Create slab through modeler
        if hasattr(self._modeler, 'create_slab'):
            return self._modeler.create_slab(**slab_params)
        
        return type('Slab', (), slab_params)()
    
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
    
    def _ensure_cw(
        self,
        vertices: List[Tuple[float, float, float]]
    ) -> List[Tuple[float, float, float]]:
        """Ensure vertices are clockwise."""
        signed_area = 0.0
        n = len(vertices)
        
        for i in range(n):
            j = (i + 1) % n
            signed_area += vertices[i][0] * vertices[j][1]
            signed_area -= vertices[j][0] * vertices[i][1]
        
        if signed_area > 0:
            return list(reversed(vertices))
        return vertices
    
    def _update_preview(self) -> None:
        """Update slab preview."""
        self.clear_preview()
        
        if not self._preview_manager:
            return
        
        # Preview main slab
        if len(self._vertices) >= 2:
            preview_vertices = self._vertices.copy()
            if self._current_vertex and not self._drawing_hole:
                preview_vertices.append(self._current_vertex)
            
            self._preview_manager.create_preview(
                self._slab_type,
                vertices=preview_vertices,
                thickness=self._thickness,
                valid=True
            )
        
        # Preview holes
        for hole in self._holes:
            self._preview_manager.create_preview(
                "line",
                start=hole[-1],
                end=hole[0],
                color_key="invalid"
            )
        
        # Preview current hole
        if self._drawing_hole and len(self._hole_vertices) >= 2:
            preview_hole = self._hole_vertices.copy()
            if self._current_vertex:
                preview_hole.append(self._current_vertex)
            
            for i in range(len(preview_hole) - 1):
                self._preview_manager.create_preview(
                    "line",
                    start=preview_hole[i],
                    end=preview_hole[i + 1],
                    color_key="invalid"
                )
        
        # Show vertex markers
        for vertex in self._vertices:
            self._preview_manager.create_preview(
                "point",
                position=vertex,
                size=0.06,
                color_key=self._slab_type
            )
        
        # Highlight close point
        if self._is_near_close:
            vertices = self._hole_vertices if self._drawing_hole else self._vertices
            if vertices:
                self._preview_manager.create_preview(
                    "point",
                    position=vertices[0],
                    size=0.12,
                    color_key="highlight"
                )
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        type_name = self._slab_type.capitalize()
        
        if self._drawing_hole:
            n = len(self._hole_vertices)
            return f"{type_name} Hole: {n} vertices - click to add, Enter to close"
        
        n = len(self._vertices)
        if n == 0:
            return f"{type_name}: Click to place first vertex"
        elif n < 3:
            return f"{type_name}: Click to add vertices ({n}/3 minimum)"
        else:
            area = self._calculate_polygon_area(self._vertices)
            return f"{type_name}: {n} vertices, {area:.2f}m² - click near first to close, H for hole"
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return f"""{self._slab_type.capitalize()} Tool

Click: Add vertex
Click near first vertex: Close and create {self._slab_type}

Keyboard:
- Shift: Constrain to orthogonal
- H: Add hole (after 3+ vertices)
- T: Toggle floor/ceiling
- Up/Down arrows: Adjust thickness

Right-click: Remove last vertex
Backspace: Remove last vertex
Enter: Close polygon
Escape: Cancel
"""


class CeilingTool(FloorTool):
    """Ceiling slab tool (convenience wrapper)."""
    
    def __init__(self, modeler: Any):
        super().__init__(modeler, slab_type="ceiling")

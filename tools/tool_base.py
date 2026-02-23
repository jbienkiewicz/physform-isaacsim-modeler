"""
Base class for all viewport interaction tools.

Provides common functionality for screen-to-world conversion, grid snapping,
preview geometry management, and input handling.
"""

from abc import ABC, abstractmethod
from typing import Optional, Tuple, List, Any
import math

try:
    import omni.kit.viewport.utility as viewport_util
    from pxr import Gf, UsdGeom
    OMNIVERSE_AVAILABLE = True
except ImportError:
    OMNIVERSE_AVAILABLE = False

# Key and modifier constants
class Keys:
    """Keyboard key codes"""
    ESCAPE = 256
    ENTER = 257
    TAB = 258
    BACKSPACE = 259
    DELETE = 261
    ARROW_RIGHT = 262
    ARROW_LEFT = 263
    ARROW_DOWN = 264
    ARROW_UP = 265
    
class Modifiers:
    """Keyboard modifier flags"""
    SHIFT = 0x0001
    CTRL = 0x0002
    ALT = 0x0004
    SUPER = 0x0008

class MouseButton:
    """Mouse button codes"""
    LEFT = 0
    RIGHT = 1
    MIDDLE = 2


class BaseTool(ABC):
    """
    Base class for viewport interaction tools.
    
    All drawing and manipulation tools inherit from this class.
    Provides common functionality for:
    - Screen to world coordinate conversion
    - Grid snapping
    - Preview geometry management
    - Input event handling
    """
    
    def __init__(self, modeler: Any):
        """
        Initialize the base tool.
        
        Args:
            modeler: Reference to the main PhysForm modeler instance
        """
        self._modeler = modeler
        self._active = False
        self._preview_prim = None
        self._preview_manager = None
        self._snap_manager = None
        
        # Floor tracking for multi-story buildings
        self._current_floor = 0
        self._current_floor_z = 0.0
        self._floor_height = 3.0  # meters
        
        # Grid settings
        self._grid_size = 0.125  # PhysForm standard voxel resolution
        self._grid_enabled = True
        
        # Cursor state
        self._cursor_world_pos: Optional[Tuple[float, float, float]] = None
        
    @property
    def modeler(self) -> Any:
        """Get the modeler reference"""
        return self._modeler
    
    @property
    def stage(self):
        """Get the current USD stage"""
        return self._modeler.stage if self._modeler else None
    
    @property
    def is_active(self) -> bool:
        """Check if this tool is currently active"""
        return self._active
    
    @property
    def current_floor(self) -> int:
        """Get the current floor level"""
        return self._current_floor
    
    @current_floor.setter
    def current_floor(self, floor: int):
        """Set the current floor level"""
        self._current_floor = floor
        self._current_floor_z = floor * self._floor_height
    
    def set_preview_manager(self, manager):
        """Set the preview manager for this tool"""
        self._preview_manager = manager
    
    def set_snap_manager(self, manager):
        """Set the snap manager for this tool"""
        self._snap_manager = manager
    
    @abstractmethod
    def on_activate(self) -> None:
        """
        Called when this tool is selected/activated.
        
        Subclasses should initialize any tool-specific state and
        set up any necessary viewport overlays or cursors.
        """
        pass
    
    @abstractmethod
    def on_deactivate(self) -> None:
        """
        Called when this tool is deselected/deactivated.
        
        Subclasses should clean up any preview geometry, reset state,
        and remove any viewport overlays.
        """
        pass
    
    @abstractmethod
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """
        Handle mouse press event.
        
        Args:
            x: Screen X coordinate
            y: Screen Y coordinate
            button: Mouse button (0=left, 1=right, 2=middle)
            modifiers: Modifier key flags (shift, ctrl, alt)
            
        Returns:
            True if the event was handled, False to pass through
        """
        pass
    
    @abstractmethod
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """
        Handle mouse move event.
        
        Args:
            x: Screen X coordinate
            y: Screen Y coordinate
            modifiers: Modifier key flags
            
        Returns:
            True if the event was handled, False to pass through
        """
        pass
    
    @abstractmethod
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """
        Handle mouse release event.
        
        Args:
            x: Screen X coordinate
            y: Screen Y coordinate
            button: Mouse button
            modifiers: Modifier key flags
            
        Returns:
            True if the event was handled, False to pass through
        """
        pass
    
    @abstractmethod
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """
        Handle key press event.
        
        Args:
            key: Key code
            modifiers: Modifier key flags
            
        Returns:
            True if the event was handled, False to pass through
        """
        pass
    
    def on_key_released(self, key: int, modifiers: int) -> bool:
        """
        Handle key release event.
        
        Override in subclasses if needed. Default does nothing.
        
        Args:
            key: Key code
            modifiers: Modifier key flags
            
        Returns:
            True if the event was handled, False to pass through
        """
        return False
    
    def on_mouse_wheel(self, x: int, y: int, delta: float, modifiers: int) -> bool:
        """
        Handle mouse wheel event.
        
        Override in subclasses if needed. Default does nothing.
        
        Args:
            x: Screen X coordinate
            y: Screen Y coordinate
            delta: Wheel delta (positive = up/forward)
            modifiers: Modifier key flags
            
        Returns:
            True if the event was handled, False to pass through
        """
        return False
    
    def screen_to_world(
        self, 
        x: int, 
        y: int, 
        plane_z: Optional[float] = None
    ) -> Optional[Tuple[float, float, float]]:
        """
        Convert screen coordinates to world coordinates on a horizontal plane.
        
        Casts a ray from the screen position and intersects it with a 
        horizontal plane at the specified Z height.
        
        Args:
            x: Screen X coordinate
            y: Screen Y coordinate
            plane_z: Z height of the intersection plane. If None, uses current floor Z.
            
        Returns:
            World position (x, y, z) tuple, or None if conversion failed
        """
        if plane_z is None:
            plane_z = self._current_floor_z
            
        if not OMNIVERSE_AVAILABLE:
            # Fallback for testing outside Omniverse
            # Simple projection assuming orthographic-ish view
            return (float(x) * 0.01, float(y) * 0.01, plane_z)
        
        try:
            # Get the active viewport
            viewport_api = viewport_util.get_active_viewport()
            if not viewport_api:
                return None
            
            # Get viewport dimensions
            resolution = viewport_api.resolution
            
            # Normalize screen coordinates to [-1, 1]
            ndc_x = (2.0 * x / resolution[0]) - 1.0
            ndc_y = 1.0 - (2.0 * y / resolution[1])
            
            # Get camera matrices
            view_matrix = viewport_api.view
            proj_matrix = viewport_api.projection
            
            # Calculate inverse view-projection matrix
            view_proj = proj_matrix * view_matrix
            inv_view_proj = view_proj.GetInverse()
            
            # Create ray in world space
            near_point = Gf.Vec4d(ndc_x, ndc_y, -1.0, 1.0)
            far_point = Gf.Vec4d(ndc_x, ndc_y, 1.0, 1.0)
            
            near_world = inv_view_proj.Transform(near_point)
            far_world = inv_view_proj.Transform(far_point)
            
            # Dehomogenize
            near_pos = Gf.Vec3d(
                near_world[0] / near_world[3],
                near_world[1] / near_world[3],
                near_world[2] / near_world[3]
            )
            far_pos = Gf.Vec3d(
                far_world[0] / far_world[3],
                far_world[1] / far_world[3],
                far_world[2] / far_world[3]
            )
            
            # Ray direction
            ray_dir = (far_pos - near_pos).GetNormalized()
            
            # Intersect with horizontal plane at plane_z
            # Plane equation: z = plane_z
            if abs(ray_dir[2]) < 1e-6:
                # Ray is parallel to plane
                return None
            
            t = (plane_z - near_pos[2]) / ray_dir[2]
            if t < 0:
                # Intersection is behind camera
                return None
            
            intersection = near_pos + ray_dir * t
            return (intersection[0], intersection[1], intersection[2])
            
        except Exception as e:
            print(f"screen_to_world error: {e}")
            return None
    
    def snap_to_grid(
        self, 
        pos: Tuple[float, float, float], 
        grid_size: Optional[float] = None
    ) -> Tuple[float, float, float]:
        """
        Snap a position to the nearest grid point.
        
        Args:
            pos: World position (x, y, z)
            grid_size: Grid spacing in meters. If None, uses default (0.125m).
            
        Returns:
            Snapped position (x, y, z)
        """
        if not self._grid_enabled:
            return pos
            
        if grid_size is None:
            grid_size = self._grid_size
        
        return (
            round(pos[0] / grid_size) * grid_size,
            round(pos[1] / grid_size) * grid_size,
            round(pos[2] / grid_size) * grid_size
        )
    
    def snap_position(
        self,
        pos: Tuple[float, float, float],
        nearby_geometry: Optional[List[Any]] = None
    ) -> Tuple[float, float, float]:
        """
        Snap position using the snap manager (supports object snaps).
        
        Falls back to grid snap if no snap manager is set.
        
        Args:
            pos: World position to snap
            nearby_geometry: Optional list of nearby geometry for object snapping
            
        Returns:
            Snapped position
        """
        if self._snap_manager:
            return self._snap_manager.snap(pos, nearby_geometry)
        return self.snap_to_grid(pos)
    
    def constrain_orthogonal(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float]
    ) -> Tuple[float, float, float]:
        """
        Constrain the end point to be orthogonal (axis-aligned) from start.
        
        The result will be along the X or Y axis, whichever has the 
        larger distance component.
        
        Args:
            start: Starting point
            end: Unconstrained end point
            
        Returns:
            End point constrained to be orthogonal from start
        """
        dx = abs(end[0] - start[0])
        dy = abs(end[1] - start[1])
        
        if dx >= dy:
            # Constrain to X axis
            return (end[0], start[1], end[2])
        else:
            # Constrain to Y axis
            return (start[0], end[1], end[2])
    
    def constrain_angle(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float],
        angle_snap: float = 45.0
    ) -> Tuple[float, float, float]:
        """
        Constrain the end point to snap to specific angles from start.
        
        Args:
            start: Starting point
            end: Unconstrained end point
            angle_snap: Angle increment to snap to (degrees)
            
        Returns:
            End point constrained to snapped angle
        """
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return end
        
        # Current angle
        angle = math.atan2(dy, dx)
        angle_deg = math.degrees(angle)
        
        # Snap to nearest angle increment
        snapped_angle_deg = round(angle_deg / angle_snap) * angle_snap
        snapped_angle = math.radians(snapped_angle_deg)
        
        # Calculate distance
        distance = math.sqrt(dx * dx + dy * dy)
        
        # New end point at snapped angle
        return (
            start[0] + distance * math.cos(snapped_angle),
            start[1] + distance * math.sin(snapped_angle),
            end[2]
        )
    
    def create_preview(self, geometry_type: str, **kwargs) -> Optional[str]:
        """
        Create or update preview geometry.
        
        Args:
            geometry_type: Type of preview ("wall", "room", "opening", etc.)
            **kwargs: Geometry-specific parameters
            
        Returns:
            Path to the preview prim, or None if failed
        """
        if self._preview_manager:
            return self._preview_manager.create_preview(geometry_type, **kwargs)
        return None
    
    def update_preview(self, **kwargs) -> None:
        """
        Update the current preview geometry.
        
        Args:
            **kwargs: Updated geometry parameters
        """
        if self._preview_manager:
            self._preview_manager.update_preview(**kwargs)
    
    def clear_preview(self) -> None:
        """Remove all preview geometry created by this tool."""
        if self._preview_manager:
            self._preview_manager.clear_all()
        self._preview_prim = None
    
    def get_tool_name(self) -> str:
        """Get the display name of this tool."""
        return self.__class__.__name__.replace("Tool", "")
    
    def get_status_text(self) -> str:
        """
        Get status text to display in the UI.
        
        Override in subclasses to provide tool-specific status.
        
        Returns:
            Status text string
        """
        return f"{self.get_tool_name()} Tool"
    
    def get_help_text(self) -> str:
        """
        Get help text for this tool.
        
        Override in subclasses to provide tool-specific help.
        
        Returns:
            Help text string
        """
        return "No help available for this tool."
    
    def _distance_2d(
        self,
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float]
    ) -> float:
        """Calculate 2D distance between two points (ignoring Z)."""
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        return math.sqrt(dx * dx + dy * dy)
    
    def _distance_3d(
        self,
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float]
    ) -> float:
        """Calculate 3D distance between two points."""
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        dz = p2[2] - p1[2]
        return math.sqrt(dx * dx + dy * dy + dz * dz)

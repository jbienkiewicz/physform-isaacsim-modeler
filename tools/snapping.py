"""
Snapping utilities for the PhysForm building modeler.

Provides grid snapping and object snapping (endpoints, midpoints, perpendicular)
for precise building element placement.
"""

from typing import Optional, Tuple, List, Dict, Any
from dataclasses import dataclass
from enum import Enum, auto
import math


class SnapMode(Enum):
    """Available snap modes"""
    GRID = auto()
    ENDPOINT = auto()
    MIDPOINT = auto()
    PERPENDICULAR = auto()
    INTERSECTION = auto()
    NEAREST = auto()
    CENTER = auto()


@dataclass
class SnapResult:
    """Result of a snap operation"""
    position: Tuple[float, float, float]
    snapped: bool
    snap_mode: Optional[SnapMode]
    snap_target: Optional[Any]  # The geometry element we snapped to
    distance: float  # Distance to snap point


@dataclass
class SnapPoint:
    """A potential snap point"""
    position: Tuple[float, float, float]
    mode: SnapMode
    source: Optional[Any]  # The geometry this snap point comes from
    priority: int = 0  # Higher priority snaps are preferred


class SnapManager:
    """
    Manages grid and object snapping for the building modeler.
    
    Supports multiple snap modes:
    - Grid: Snap to regular grid (default 0.125m = PhysForm voxel resolution)
    - Endpoint: Snap to wall/element endpoints
    - Midpoint: Snap to wall/element midpoints
    - Perpendicular: Snap to create perpendicular connections
    - Intersection: Snap to wall intersections
    - Nearest: Snap to nearest point on geometry
    - Center: Snap to element centers
    """
    
    def __init__(self):
        """Initialize the snap manager with default settings."""
        # Grid settings
        self.grid_enabled = True
        self.grid_size = 0.125  # meters (matches PhysForm voxel resolution)
        self.grid_subdivisions = 8  # For finer snapping when zoomed in
        
        # Object snapping
        self.object_snap_enabled = True
        self.snap_radius = 0.25  # meters - how close cursor must be to snap
        self.snap_radius_screen = 15  # pixels - screen-space snap radius
        
        # Active snap modes
        self._active_modes: Dict[SnapMode, bool] = {
            SnapMode.GRID: True,
            SnapMode.ENDPOINT: True,
            SnapMode.MIDPOINT: True,
            SnapMode.PERPENDICULAR: True,
            SnapMode.INTERSECTION: True,
            SnapMode.NEAREST: False,  # Off by default (can be slow)
            SnapMode.CENTER: True,
        }
        
        # Snap priorities (higher = checked first)
        self._mode_priorities: Dict[SnapMode, int] = {
            SnapMode.ENDPOINT: 100,
            SnapMode.INTERSECTION: 90,
            SnapMode.MIDPOINT: 80,
            SnapMode.PERPENDICULAR: 70,
            SnapMode.CENTER: 60,
            SnapMode.NEAREST: 50,
            SnapMode.GRID: 10,  # Grid is fallback
        }
        
        # Cached snap points for performance
        self._cached_snap_points: List[SnapPoint] = []
        self._cache_valid = False
        
        # Reference geometry (walls, elements, etc.)
        self._reference_geometry: List[Any] = []
    
    @property
    def snap_modes(self) -> List[str]:
        """Get list of active snap mode names."""
        return [mode.name.lower() for mode, active in self._active_modes.items() if active]
    
    def set_mode(self, mode: SnapMode, enabled: bool) -> None:
        """Enable or disable a snap mode."""
        self._active_modes[mode] = enabled
        self._cache_valid = False
    
    def toggle_mode(self, mode: SnapMode) -> bool:
        """Toggle a snap mode and return new state."""
        self._active_modes[mode] = not self._active_modes.get(mode, False)
        self._cache_valid = False
        return self._active_modes[mode]
    
    def is_mode_enabled(self, mode: SnapMode) -> bool:
        """Check if a snap mode is enabled."""
        return self._active_modes.get(mode, False)
    
    def set_grid_size(self, size: float) -> None:
        """Set the grid size in meters."""
        self.grid_size = max(0.001, size)  # Minimum 1mm
        self._cache_valid = False
    
    def set_snap_radius(self, radius: float) -> None:
        """Set the object snap radius in meters."""
        self.snap_radius = max(0.01, radius)
    
    def update_reference_geometry(self, geometry: List[Any]) -> None:
        """
        Update the reference geometry for object snapping.
        
        Call this when walls, elements, or other geometry changes.
        
        Args:
            geometry: List of geometry elements (walls, rooms, etc.)
        """
        self._reference_geometry = geometry
        self._cache_valid = False
    
    def add_geometry(self, element: Any) -> None:
        """Add a single geometry element for snapping."""
        self._reference_geometry.append(element)
        self._cache_valid = False
    
    def remove_geometry(self, element: Any) -> None:
        """Remove a geometry element from snapping."""
        if element in self._reference_geometry:
            self._reference_geometry.remove(element)
            self._cache_valid = False
    
    def clear_geometry(self) -> None:
        """Clear all reference geometry."""
        self._reference_geometry.clear()
        self._cache_valid = False
    
    def snap(
        self,
        pos: Tuple[float, float, float],
        nearby_geometry: Optional[List[Any]] = None,
        exclude: Optional[List[Any]] = None,
        constraint_line: Optional[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = None
    ) -> SnapResult:
        """
        Snap a position to the nearest valid snap point.
        
        Tries object snaps first (based on priority), then falls back to grid.
        
        Args:
            pos: World position to snap
            nearby_geometry: Optional specific geometry to consider (overrides cached)
            exclude: Geometry elements to exclude from snapping
            constraint_line: Optional line to constrain snapping to (start, end)
            
        Returns:
            SnapResult with the snapped position and metadata
        """
        geometry = nearby_geometry if nearby_geometry is not None else self._reference_geometry
        exclude = exclude or []
        
        best_result: Optional[SnapResult] = None
        
        # Try object snaps if enabled
        if self.object_snap_enabled and geometry:
            snap_points = self._find_snap_points(pos, geometry, exclude)
            
            for point in snap_points:
                if not self._active_modes.get(point.mode, False):
                    continue
                
                # Apply constraint if specified
                if constraint_line:
                    point_pos = self._constrain_to_line(point.position, constraint_line)
                else:
                    point_pos = point.position
                
                distance = self._distance_3d(pos, point_pos)
                
                if distance <= self.snap_radius:
                    if best_result is None or distance < best_result.distance:
                        best_result = SnapResult(
                            position=point_pos,
                            snapped=True,
                            snap_mode=point.mode,
                            snap_target=point.source,
                            distance=distance
                        )
        
        # Return object snap if found
        if best_result is not None:
            return best_result
        
        # Fall back to grid snap
        if self.grid_enabled and self._active_modes.get(SnapMode.GRID, True):
            grid_pos = self._snap_to_grid(pos)
            
            # Apply constraint if specified
            if constraint_line:
                grid_pos = self._constrain_to_line(grid_pos, constraint_line)
            
            return SnapResult(
                position=grid_pos,
                snapped=True,
                snap_mode=SnapMode.GRID,
                snap_target=None,
                distance=self._distance_3d(pos, grid_pos)
            )
        
        # No snapping - return original position
        return SnapResult(
            position=pos,
            snapped=False,
            snap_mode=None,
            snap_target=None,
            distance=0.0
        )
    
    def snap_to_grid_only(self, pos: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """Simple grid-only snap. Use when object snaps aren't needed."""
        return self._snap_to_grid(pos)
    
    def _snap_to_grid(self, pos: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """Internal grid snapping."""
        return (
            round(pos[0] / self.grid_size) * self.grid_size,
            round(pos[1] / self.grid_size) * self.grid_size,
            round(pos[2] / self.grid_size) * self.grid_size
        )
    
    def _find_snap_points(
        self,
        pos: Tuple[float, float, float],
        geometry: List[Any],
        exclude: List[Any]
    ) -> List[SnapPoint]:
        """
        Find all potential snap points near the given position.
        
        Returns points sorted by priority (highest first).
        """
        snap_points: List[SnapPoint] = []
        
        for element in geometry:
            if element in exclude:
                continue
            
            # Get snap points from element
            element_snaps = self._get_element_snap_points(element, pos)
            snap_points.extend(element_snaps)
        
        # Sort by priority (highest first), then by distance
        snap_points.sort(
            key=lambda p: (-self._mode_priorities.get(p.mode, 0), 
                          self._distance_3d(pos, p.position))
        )
        
        return snap_points
    
    def _get_element_snap_points(
        self,
        element: Any,
        reference_pos: Tuple[float, float, float]
    ) -> List[SnapPoint]:
        """
        Get snap points from a geometry element.
        
        Handles different element types (Wall, Room, Opening, etc.)
        """
        snap_points: List[SnapPoint] = []
        
        # Check if element has standard geometry attributes
        # This works with Wall, Room, and other building elements
        
        # Endpoint snaps
        if hasattr(element, 'start_point') and hasattr(element, 'end_point'):
            start = element.start_point
            end = element.end_point
            
            if start:
                snap_points.append(SnapPoint(
                    position=start,
                    mode=SnapMode.ENDPOINT,
                    source=element,
                    priority=self._mode_priorities[SnapMode.ENDPOINT]
                ))
            
            if end:
                snap_points.append(SnapPoint(
                    position=end,
                    mode=SnapMode.ENDPOINT,
                    source=element,
                    priority=self._mode_priorities[SnapMode.ENDPOINT]
                ))
            
            # Midpoint snap
            if start and end:
                midpoint = (
                    (start[0] + end[0]) / 2,
                    (start[1] + end[1]) / 2,
                    (start[2] + end[2]) / 2
                )
                snap_points.append(SnapPoint(
                    position=midpoint,
                    mode=SnapMode.MIDPOINT,
                    source=element,
                    priority=self._mode_priorities[SnapMode.MIDPOINT]
                ))
        
        # Polygon-based elements (rooms, floors)
        if hasattr(element, 'vertices'):
            vertices = element.vertices
            for i, vertex in enumerate(vertices):
                # Endpoints (vertices)
                snap_points.append(SnapPoint(
                    position=vertex,
                    mode=SnapMode.ENDPOINT,
                    source=element,
                    priority=self._mode_priorities[SnapMode.ENDPOINT]
                ))
                
                # Midpoints of edges
                next_vertex = vertices[(i + 1) % len(vertices)]
                midpoint = (
                    (vertex[0] + next_vertex[0]) / 2,
                    (vertex[1] + next_vertex[1]) / 2,
                    (vertex[2] + next_vertex[2]) / 2
                )
                snap_points.append(SnapPoint(
                    position=midpoint,
                    mode=SnapMode.MIDPOINT,
                    source=element,
                    priority=self._mode_priorities[SnapMode.MIDPOINT]
                ))
        
        # Center snap
        if hasattr(element, 'center'):
            snap_points.append(SnapPoint(
                position=element.center,
                mode=SnapMode.CENTER,
                source=element,
                priority=self._mode_priorities[SnapMode.CENTER]
            ))
        
        # Perpendicular snap (requires reference position)
        if hasattr(element, 'start_point') and hasattr(element, 'end_point'):
            start = element.start_point
            end = element.end_point
            if start and end:
                perp_point = self._find_perpendicular_point(reference_pos, start, end)
                if perp_point:
                    snap_points.append(SnapPoint(
                        position=perp_point,
                        mode=SnapMode.PERPENDICULAR,
                        source=element,
                        priority=self._mode_priorities[SnapMode.PERPENDICULAR]
                    ))
        
        return snap_points
    
    def _find_perpendicular_point(
        self,
        point: Tuple[float, float, float],
        line_start: Tuple[float, float, float],
        line_end: Tuple[float, float, float]
    ) -> Optional[Tuple[float, float, float]]:
        """
        Find the perpendicular projection of a point onto a line segment.
        
        Returns None if the projection falls outside the segment.
        """
        # Vector from start to end
        dx = line_end[0] - line_start[0]
        dy = line_end[1] - line_start[1]
        
        # Length squared
        len_sq = dx * dx + dy * dy
        if len_sq < 1e-10:
            return None
        
        # Vector from start to point
        px = point[0] - line_start[0]
        py = point[1] - line_start[1]
        
        # Projection parameter
        t = (px * dx + py * dy) / len_sq
        
        # Check if projection is within segment
        if t < 0 or t > 1:
            return None
        
        # Calculate projection point
        return (
            line_start[0] + t * dx,
            line_start[1] + t * dy,
            line_start[2]  # Use Z from line start
        )
    
    def _constrain_to_line(
        self,
        point: Tuple[float, float, float],
        line: Tuple[Tuple[float, float, float], Tuple[float, float, float]]
    ) -> Tuple[float, float, float]:
        """Constrain a point to lie on a line (infinite extension)."""
        start, end = line
        
        # Direction vector
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        dz = end[2] - start[2]
        
        len_sq = dx * dx + dy * dy + dz * dz
        if len_sq < 1e-10:
            return start
        
        # Vector from start to point
        px = point[0] - start[0]
        py = point[1] - start[1]
        pz = point[2] - start[2]
        
        # Projection parameter (not clamped - infinite line)
        t = (px * dx + py * dy + pz * dz) / len_sq
        
        return (
            start[0] + t * dx,
            start[1] + t * dy,
            start[2] + t * dz
        )
    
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
    
    def get_snap_indicator(self, result: SnapResult) -> Dict[str, Any]:
        """
        Get visual indicator info for a snap result.
        
        Used by the UI to show snap feedback.
        
        Returns:
            Dict with 'position', 'type', 'color', 'size'
        """
        if not result.snapped:
            return None
        
        # Colors for different snap modes
        colors = {
            SnapMode.GRID: (0.5, 0.5, 0.5),  # Gray
            SnapMode.ENDPOINT: (0.0, 1.0, 0.0),  # Green
            SnapMode.MIDPOINT: (0.0, 0.5, 1.0),  # Blue
            SnapMode.PERPENDICULAR: (1.0, 0.5, 0.0),  # Orange
            SnapMode.INTERSECTION: (1.0, 1.0, 0.0),  # Yellow
            SnapMode.NEAREST: (1.0, 0.0, 1.0),  # Magenta
            SnapMode.CENTER: (0.0, 1.0, 1.0),  # Cyan
        }
        
        # Icons/shapes for different snap modes
        shapes = {
            SnapMode.GRID: "cross",
            SnapMode.ENDPOINT: "square",
            SnapMode.MIDPOINT: "triangle",
            SnapMode.PERPENDICULAR: "perpendicular",
            SnapMode.INTERSECTION: "x",
            SnapMode.NEAREST: "circle",
            SnapMode.CENTER: "circle",
        }
        
        return {
            'position': result.position,
            'type': result.snap_mode.name.lower() if result.snap_mode else 'none',
            'color': colors.get(result.snap_mode, (1.0, 1.0, 1.0)),
            'shape': shapes.get(result.snap_mode, 'cross'),
            'size': 0.1 if result.snap_mode != SnapMode.GRID else 0.05
        }


class SnapOverlay:
    """
    Visual overlay for snap indicators in the viewport.
    
    Shows snap points and active snap feedback.
    """
    
    def __init__(self, stage=None):
        """Initialize the snap overlay."""
        self._stage = stage
        self._indicator_prim = None
        self._snap_points_visible = False
    
    def show_snap_indicator(self, indicator_info: Dict[str, Any]) -> None:
        """Show a snap indicator at the given position."""
        if not indicator_info:
            self.hide_snap_indicator()
            return
        
        # Create or update indicator geometry
        # Implementation depends on viewport overlay system
        pass
    
    def hide_snap_indicator(self) -> None:
        """Hide the snap indicator."""
        if self._indicator_prim:
            # Hide or remove indicator
            pass
    
    def show_snap_points(self, snap_manager: SnapManager) -> None:
        """Show all available snap points (debugging/visualization)."""
        self._snap_points_visible = True
        # Implementation depends on viewport overlay system
    
    def hide_snap_points(self) -> None:
        """Hide snap point visualization."""
        self._snap_points_visible = False

"""
Preview geometry management for the PhysForm building modeler.

Creates and manages translucent preview geometry shown during drawing operations.
"""

from typing import Optional, Tuple, List, Dict, Any
from dataclasses import dataclass
import math

try:
    from pxr import Usd, UsdGeom, Gf, Sdf
    OMNIVERSE_AVAILABLE = True
except ImportError:
    OMNIVERSE_AVAILABLE = False


@dataclass
class PreviewGeometry:
    """Represents a preview geometry instance"""
    prim_path: str
    geometry_type: str
    parameters: Dict[str, Any]


class PreviewManager:
    """
    Manages preview/guide geometry during drawing operations.
    
    Creates translucent preview geometry that shows what will be created
    before the user commits the operation. Supports:
    - Wall previews
    - Room/polygon previews
    - Opening previews (doors, windows)
    - Stair previews
    - Floor/ceiling slab previews
    """
    
    # Preview colors (RGBA)
    COLORS = {
        'wall': (0.2, 0.6, 1.0, 0.4),      # Blue
        'room': (0.2, 0.8, 0.4, 0.3),       # Green
        'door': (0.8, 0.4, 0.2, 0.5),       # Orange
        'window': (0.4, 0.8, 1.0, 0.5),     # Cyan
        'floor': (0.6, 0.6, 0.6, 0.3),      # Gray
        'ceiling': (0.8, 0.8, 0.8, 0.3),    # Light gray
        'stair': (0.8, 0.6, 0.2, 0.4),      # Brown
        'roof': (0.6, 0.3, 0.2, 0.4),       # Dark red
        'invalid': (1.0, 0.2, 0.2, 0.5),    # Red (for invalid placements)
        'highlight': (1.0, 1.0, 0.0, 0.6),  # Yellow (for highlights)
    }
    
    PREVIEW_ROOT = "/PhysForm/Previews"
    
    def __init__(self, stage=None):
        """
        Initialize the preview manager.
        
        Args:
            stage: USD stage to create preview geometry in
        """
        self._stage = stage
        self._preview_prims: List[PreviewGeometry] = []
        self._prim_counter = 0
        self._visible = True
        
        # Ensure preview root exists
        if self._stage and OMNIVERSE_AVAILABLE:
            self._ensure_preview_root()
    
    def set_stage(self, stage) -> None:
        """Set or update the USD stage."""
        self._stage = stage
        if self._stage and OMNIVERSE_AVAILABLE:
            self._ensure_preview_root()
    
    def _ensure_preview_root(self) -> None:
        """Ensure the preview root prim exists."""
        if not self._stage:
            return
            
        root_prim = self._stage.GetPrimAtPath(self.PREVIEW_ROOT)
        if not root_prim.IsValid():
            UsdGeom.Xform.Define(self._stage, self.PREVIEW_ROOT)
    
    def _get_next_path(self, prefix: str = "preview") -> str:
        """Generate a unique prim path for a preview."""
        self._prim_counter += 1
        return f"{self.PREVIEW_ROOT}/{prefix}_{self._prim_counter}"
    
    def create_preview(self, geometry_type: str, **kwargs) -> Optional[str]:
        """
        Create preview geometry.
        
        Args:
            geometry_type: Type of geometry ("wall", "room", "door", etc.)
            **kwargs: Geometry-specific parameters
            
        Returns:
            Path to the created preview prim, or None if failed
        """
        if not self._stage or not OMNIVERSE_AVAILABLE:
            return None
        
        prim_path = None
        
        if geometry_type == "wall":
            prim_path = self._create_wall_preview(**kwargs)
        elif geometry_type == "room":
            prim_path = self._create_room_preview(**kwargs)
        elif geometry_type == "door" or geometry_type == "window":
            prim_path = self._create_opening_preview(geometry_type, **kwargs)
        elif geometry_type == "floor" or geometry_type == "ceiling":
            prim_path = self._create_slab_preview(geometry_type, **kwargs)
        elif geometry_type == "stair":
            prim_path = self._create_stair_preview(**kwargs)
        elif geometry_type == "roof":
            prim_path = self._create_roof_preview(**kwargs)
        elif geometry_type == "point":
            prim_path = self._create_point_preview(**kwargs)
        elif geometry_type == "line":
            prim_path = self._create_line_preview(**kwargs)
        
        if prim_path:
            self._preview_prims.append(PreviewGeometry(
                prim_path=prim_path,
                geometry_type=geometry_type,
                parameters=kwargs
            ))
        
        return prim_path
    
    def _create_wall_preview(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float],
        height: float = 3.0,
        thickness: float = 0.15,
        valid: bool = True,
        **kwargs
    ) -> Optional[str]:
        """Create a translucent wall box preview."""
        prim_path = self._get_next_path("wall_preview")
        
        # Calculate wall geometry
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = math.sqrt(dx * dx + dy * dy)
        
        if length < 0.01:
            return None
        
        angle = math.atan2(dy, dx)
        center_x = (start[0] + end[0]) / 2
        center_y = (start[1] + end[1]) / 2
        center_z = start[2] + height / 2
        
        # Create cube geometry
        cube = UsdGeom.Cube.Define(self._stage, prim_path)
        
        # Set size (scale)
        cube.AddScaleOp().Set(Gf.Vec3f(length / 2, thickness / 2, height / 2))
        
        # Set rotation
        cube.AddRotateZOp().Set(math.degrees(angle))
        
        # Set position
        cube.AddTranslateOp().Set(Gf.Vec3d(center_x, center_y, center_z))
        
        # Set color
        color = self.COLORS['wall'] if valid else self.COLORS['invalid']
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _create_room_preview(
        self,
        vertices: List[Tuple[float, float, float]],
        height: float = 3.0,
        closed: bool = False,
        valid: bool = True,
        **kwargs
    ) -> Optional[str]:
        """Create a translucent room outline preview."""
        if len(vertices) < 2:
            return None
        
        prim_path = self._get_next_path("room_preview")
        xform = UsdGeom.Xform.Define(self._stage, prim_path)
        
        # Create wall segments for each edge
        points = vertices + ([vertices[0]] if closed and len(vertices) >= 3 else [])
        
        for i in range(len(points) - 1):
            wall_path = f"{prim_path}/wall_{i}"
            start = points[i]
            end = points[i + 1]
            
            dx = end[0] - start[0]
            dy = end[1] - start[1]
            length = math.sqrt(dx * dx + dy * dy)
            
            if length < 0.01:
                continue
            
            angle = math.atan2(dy, dx)
            center_x = (start[0] + end[0]) / 2
            center_y = (start[1] + end[1]) / 2
            center_z = start[2] + height / 2
            
            cube = UsdGeom.Cube.Define(self._stage, wall_path)
            cube.AddScaleOp().Set(Gf.Vec3f(length / 2, 0.075, height / 2))
            cube.AddRotateZOp().Set(math.degrees(angle))
            cube.AddTranslateOp().Set(Gf.Vec3d(center_x, center_y, center_z))
        
        # Set color for the whole group
        color = self.COLORS['room'] if valid else self.COLORS['invalid']
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _create_opening_preview(
        self,
        opening_type: str,
        wall_start: Tuple[float, float, float],
        wall_end: Tuple[float, float, float],
        position: float,  # 0-1 along wall
        width: float,
        height: float,
        sill_height: float = 0.0,
        valid: bool = True,
        **kwargs
    ) -> Optional[str]:
        """Create a door or window preview on a wall."""
        prim_path = self._get_next_path(f"{opening_type}_preview")
        
        # Calculate wall direction
        dx = wall_end[0] - wall_start[0]
        dy = wall_end[1] - wall_start[1]
        wall_length = math.sqrt(dx * dx + dy * dy)
        
        if wall_length < 0.01:
            return None
        
        angle = math.atan2(dy, dx)
        
        # Position along wall
        center_x = wall_start[0] + dx * position
        center_y = wall_start[1] + dy * position
        center_z = wall_start[2] + sill_height + height / 2
        
        # Create box for opening
        cube = UsdGeom.Cube.Define(self._stage, prim_path)
        cube.AddScaleOp().Set(Gf.Vec3f(width / 2, 0.1, height / 2))
        cube.AddRotateZOp().Set(math.degrees(angle))
        cube.AddTranslateOp().Set(Gf.Vec3d(center_x, center_y, center_z))
        
        # Set color
        color = self.COLORS[opening_type] if valid else self.COLORS['invalid']
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _create_slab_preview(
        self,
        slab_type: str,
        vertices: List[Tuple[float, float, float]],
        thickness: float = 0.15,
        valid: bool = True,
        **kwargs
    ) -> Optional[str]:
        """Create a floor or ceiling slab preview."""
        if len(vertices) < 3:
            return None
        
        prim_path = self._get_next_path(f"{slab_type}_preview")
        
        # Calculate bounding box for simple preview
        min_x = min(v[0] for v in vertices)
        max_x = max(v[0] for v in vertices)
        min_y = min(v[1] for v in vertices)
        max_y = max(v[1] for v in vertices)
        z = vertices[0][2]
        
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        center_z = z + (thickness / 2 if slab_type == "floor" else -thickness / 2)
        
        width = max_x - min_x
        depth = max_y - min_y
        
        # Create box
        cube = UsdGeom.Cube.Define(self._stage, prim_path)
        cube.AddScaleOp().Set(Gf.Vec3f(width / 2, depth / 2, thickness / 2))
        cube.AddTranslateOp().Set(Gf.Vec3d(center_x, center_y, center_z))
        
        # Set color
        color = self.COLORS[slab_type] if valid else self.COLORS['invalid']
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _create_stair_preview(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float],
        width: float = 1.0,
        start_z: float = 0.0,
        end_z: float = 3.0,
        valid: bool = True,
        **kwargs
    ) -> Optional[str]:
        """Create a stair preview."""
        prim_path = self._get_next_path("stair_preview")
        
        # Calculate stair geometry
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        run = math.sqrt(dx * dx + dy * dy)
        rise = end_z - start_z
        
        if run < 0.01:
            return None
        
        angle_horizontal = math.atan2(dy, dx)
        angle_slope = math.atan2(rise, run)
        stair_length = math.sqrt(run * run + rise * rise)
        
        center_x = (start[0] + end[0]) / 2
        center_y = (start[1] + end[1]) / 2
        center_z = (start_z + end_z) / 2
        
        # Create angled box for stairs
        cube = UsdGeom.Cube.Define(self._stage, prim_path)
        cube.AddScaleOp().Set(Gf.Vec3f(stair_length / 2, width / 2, 0.15))
        cube.AddRotateYOp().Set(-math.degrees(angle_slope))
        cube.AddRotateZOp().Set(math.degrees(angle_horizontal))
        cube.AddTranslateOp().Set(Gf.Vec3d(center_x, center_y, center_z))
        
        # Set color
        color = self.COLORS['stair'] if valid else self.COLORS['invalid']
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _create_roof_preview(
        self,
        vertices: List[Tuple[float, float, float]],
        roof_type: str = "flat",
        slope: float = 0.0,
        valid: bool = True,
        **kwargs
    ) -> Optional[str]:
        """Create a roof preview."""
        if len(vertices) < 3:
            return None
        
        prim_path = self._get_next_path("roof_preview")
        
        # For now, simple flat box (TODO: proper roof shapes)
        return self._create_slab_preview(
            "ceiling",
            vertices,
            thickness=0.2,
            valid=valid,
            **kwargs
        )
    
    def _create_point_preview(
        self,
        position: Tuple[float, float, float],
        size: float = 0.1,
        color_key: str = "highlight",
        **kwargs
    ) -> Optional[str]:
        """Create a point marker preview."""
        prim_path = self._get_next_path("point_preview")
        
        sphere = UsdGeom.Sphere.Define(self._stage, prim_path)
        sphere.GetRadiusAttr().Set(size)
        sphere.AddTranslateOp().Set(Gf.Vec3d(*position))
        
        color = self.COLORS.get(color_key, self.COLORS['highlight'])
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _create_line_preview(
        self,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float],
        thickness: float = 0.02,
        color_key: str = "highlight",
        **kwargs
    ) -> Optional[str]:
        """Create a line preview."""
        prim_path = self._get_next_path("line_preview")
        
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        dz = end[2] - start[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        
        if length < 0.001:
            return None
        
        # Create cylinder for line
        cylinder = UsdGeom.Cylinder.Define(self._stage, prim_path)
        cylinder.GetRadiusAttr().Set(thickness)
        cylinder.GetHeightAttr().Set(length)
        
        center = (
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2,
            (start[2] + end[2]) / 2
        )
        
        # Calculate rotation to align with line direction
        # Default cylinder is along Y axis
        angle_z = math.atan2(dy, dx)
        horizontal_dist = math.sqrt(dx * dx + dy * dy)
        angle_x = -math.atan2(dz, horizontal_dist)
        
        cylinder.AddRotateXOp().Set(math.degrees(angle_x))
        cylinder.AddRotateZOp().Set(math.degrees(angle_z))
        cylinder.AddTranslateOp().Set(Gf.Vec3d(*center))
        
        color = self.COLORS.get(color_key, self.COLORS['highlight'])
        self._set_preview_material(prim_path, color)
        
        return prim_path
    
    def _set_preview_material(self, prim_path: str, color: Tuple[float, float, float, float]) -> None:
        """Set translucent material on preview geometry."""
        if not self._stage:
            return
        
        prim = self._stage.GetPrimAtPath(prim_path)
        if not prim.IsValid():
            return
        
        # Set display color
        if prim.IsA(UsdGeom.Gprim):
            gprim = UsdGeom.Gprim(prim)
            gprim.GetDisplayColorAttr().Set([Gf.Vec3f(color[0], color[1], color[2])])
            gprim.GetDisplayOpacityAttr().Set([color[3]])
        
        # Also set on children
        for child in prim.GetChildren():
            self._set_preview_material(str(child.GetPath()), color)
    
    def update_preview(
        self,
        prim_path: Optional[str] = None,
        **kwargs
    ) -> None:
        """
        Update existing preview geometry.
        
        Args:
            prim_path: Path to update. If None, updates the last created preview.
            **kwargs: Updated geometry parameters
        """
        if not self._preview_prims:
            return
        
        if prim_path is None:
            # Update the last preview
            preview = self._preview_prims[-1]
        else:
            # Find specific preview
            preview = next((p for p in self._preview_prims if p.prim_path == prim_path), None)
            if not preview:
                return
        
        # Remove old preview and create new one with updated params
        self.remove_preview(preview.prim_path)
        updated_params = {**preview.parameters, **kwargs}
        self.create_preview(preview.geometry_type, **updated_params)
    
    def remove_preview(self, prim_path: str) -> bool:
        """
        Remove a specific preview geometry.
        
        Args:
            prim_path: Path to the preview to remove
            
        Returns:
            True if removed, False if not found
        """
        # Remove from tracking list
        self._preview_prims = [p for p in self._preview_prims if p.prim_path != prim_path]
        
        # Remove from stage
        if self._stage and OMNIVERSE_AVAILABLE:
            prim = self._stage.GetPrimAtPath(prim_path)
            if prim.IsValid():
                self._stage.RemovePrim(prim_path)
                return True
        
        return False
    
    def clear_all(self) -> None:
        """Remove all preview geometry."""
        if self._stage and OMNIVERSE_AVAILABLE:
            for preview in self._preview_prims:
                prim = self._stage.GetPrimAtPath(preview.prim_path)
                if prim.IsValid():
                    self._stage.RemovePrim(preview.prim_path)
        
        self._preview_prims.clear()
    
    def set_visible(self, visible: bool) -> None:
        """Show or hide all preview geometry."""
        self._visible = visible
        
        if not self._stage or not OMNIVERSE_AVAILABLE:
            return
        
        for preview in self._preview_prims:
            prim = self._stage.GetPrimAtPath(preview.prim_path)
            if prim.IsValid():
                imageable = UsdGeom.Imageable(prim)
                if visible:
                    imageable.MakeVisible()
                else:
                    imageable.MakeInvisible()
    
    def is_visible(self) -> bool:
        """Check if previews are visible."""
        return self._visible
    
    def get_preview_count(self) -> int:
        """Get number of active previews."""
        return len(self._preview_prims)
    
    def set_valid(self, prim_path: str, valid: bool) -> None:
        """Mark a preview as valid or invalid (changes color)."""
        preview = next((p for p in self._preview_prims if p.prim_path == prim_path), None)
        if preview:
            color_key = preview.geometry_type if valid else 'invalid'
            color = self.COLORS.get(color_key, self.COLORS['wall'])
            self._set_preview_material(prim_path, color)

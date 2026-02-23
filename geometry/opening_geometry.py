"""
Door and window opening geometry generation for PhysForm.

Generates opening geometry including frames, panels, glass, and wall cutouts.
All dimensions in METERS.
"""

from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from enum import Enum
import math

from .triangulation import Point3D


class OpeningType(Enum):
    """Types of openings"""
    DOOR_SINGLE = "door_single"
    DOOR_DOUBLE = "door_double"
    DOOR_SLIDING = "door_sliding"
    WINDOW_FIXED = "window_fixed"
    WINDOW_CASEMENT = "window_casement"
    WINDOW_DOUBLE_HUNG = "window_double_hung"
    WINDOW_SLIDING = "window_sliding"


@dataclass
class OpeningGeometryResult:
    """Result of opening geometry generation"""
    vertices: List[Tuple[float, float, float]]
    face_vertex_counts: List[int]
    face_vertex_indices: List[int]
    normals: List[Tuple[float, float, float]]
    uvs: List[Tuple[float, float]]


@dataclass
class OpeningDimensions:
    """Dimensions for an opening"""
    width: float        # Opening width in meters
    height: float       # Opening height in meters
    sill_height: float  # Height from floor to bottom of opening
    frame_width: float  # Frame member width
    frame_depth: float  # Frame depth (into wall)


class OpeningGeometryGenerator:
    """Generates door and window geometry"""
    
    def __init__(self, uv_scale: float = 1.0):
        self._uv_scale = uv_scale
    
    def generate_door_frame(
        self,
        position: Point3D,
        direction: Point3D,
        dimensions: OpeningDimensions
    ) -> OpeningGeometryResult:
        """
        Generate door frame geometry (jambs and header).
        
        Args:
            position: Center bottom of door opening
            direction: Wall direction (frame faces perpendicular to this)
            dimensions: Opening dimensions
        
        Returns:
            OpeningGeometryResult with frame mesh
        """
        width = dimensions.width
        height = dimensions.height
        frame_w = dimensions.frame_width
        frame_d = dimensions.frame_depth
        
        # Calculate coordinate system
        dir_norm = direction.normalized()
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)  # Frame faces this direction
        
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        vertex_offset = 0
        
        # Left jamb
        left_result = self._generate_frame_member(
            Point3D(position.x - width/2 - frame_w/2, position.y, position.z),
            dir_norm, perp, frame_w, height + frame_w, frame_d, vertical=True
        )
        self._merge_geometry(left_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        vertex_offset += len(left_result.vertices)
        
        # Right jamb
        right_result = self._generate_frame_member(
            Point3D(position.x + width/2 + frame_w/2, position.y, position.z),
            dir_norm, perp, frame_w, height + frame_w, frame_d, vertical=True
        )
        self._merge_geometry(right_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        vertex_offset += len(right_result.vertices)
        
        # Header (top)
        header_result = self._generate_frame_member(
            Point3D(position.x, position.y, position.z + height + frame_w/2),
            dir_norm, perp, width + 2*frame_w, frame_w, frame_d, vertical=False
        )
        self._merge_geometry(header_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        
        return OpeningGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_door_panel(
        self,
        position: Point3D,
        direction: Point3D,
        width: float,
        height: float,
        thickness: float = 0.044,  # Standard door thickness ~1.75"
        open_angle: float = 0.0,   # 0 = closed, 90 = fully open
        hinge_side: str = 'left'
    ) -> OpeningGeometryResult:
        """
        Generate door panel geometry.
        
        Args:
            position: Center bottom of door opening
            direction: Wall direction
            width: Door width
            height: Door height
            thickness: Door panel thickness
            open_angle: Opening angle in degrees (0 = closed)
            hinge_side: 'left' or 'right'
        
        Returns:
            OpeningGeometryResult with door panel mesh
        """
        dir_norm = direction.normalized()
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)
        
        # Calculate rotation for open door
        angle_rad = math.radians(open_angle)
        
        if hinge_side == 'left':
            hinge_x = position.x - width/2
            swing_dir = 1  # Opens toward +perp
        else:
            hinge_x = position.x + width/2
            swing_dir = -1
        
        # Generate rotated door panel
        vertices = []
        
        # Door panel corners (relative to hinge)
        half_t = thickness / 2
        
        if hinge_side == 'left':
            # Door extends to the right from hinge
            dx_inner = 0
            dx_outer = width
        else:
            # Door extends to the left from hinge
            dx_inner = 0
            dx_outer = -width
        
        # Calculate rotated positions
        cos_a = math.cos(angle_rad * swing_dir)
        sin_a = math.sin(angle_rad * swing_dir)
        
        def rotate_point(dx: float, dy: float) -> Tuple[float, float]:
            """Rotate point around hinge"""
            rx = dx * cos_a - dy * sin_a
            ry = dx * sin_a + dy * cos_a
            return rx, ry
        
        # 8 vertices for door panel box
        panel_verts = []
        for dz in [0, height]:  # Bottom and top
            for dy in [-half_t, half_t]:  # Front and back
                for dx in [dx_inner, dx_outer]:  # Hinge and swing edge
                    rx, ry = rotate_point(dx, dy)
                    panel_verts.append(Point3D(
                        hinge_x + rx * dir_norm.x + ry * perp.x,
                        hinge_x + rx * dir_norm.y + ry * perp.y if hinge_side == 'left' else position.y + ry,
                        position.z + dz
                    ))
        
        # Proper calculation with wall coordinate system
        panel_verts = []
        for dz in [0, height]:
            for dy in [-half_t, half_t]:
                for is_swing_edge in [False, True]:
                    dx = dx_outer if is_swing_edge else dx_inner
                    rx, ry = rotate_point(dx, dy)
                    
                    vx = hinge_x + rx * dir_norm.x - ry * perp.x
                    vy = position.y + rx * dir_norm.y - ry * perp.y
                    vz = position.z + dz
                    
                    panel_verts.append(Point3D(vx, vy, vz))
        
        vertices = [v.to_tuple() for v in panel_verts]
        
        # Generate faces for door box
        # Vertex order: [bottom-front-hinge, bottom-front-swing, bottom-back-hinge, bottom-back-swing,
        #                top-front-hinge, top-front-swing, top-back-hinge, top-back-swing]
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 1, 5, 4,  # Front face
            2, 6, 7, 3,  # Back face
            0, 4, 6, 2,  # Hinge edge
            1, 3, 7, 5,  # Swing edge
            0, 2, 3, 1,  # Bottom
            4, 5, 7, 6,  # Top
        ]
        
        # Calculate normals based on rotation
        front_normal = (-perp.x * cos_a, -perp.y * cos_a + swing_dir * sin_a, 0)
        back_normal = (perp.x * cos_a, perp.y * cos_a - swing_dir * sin_a, 0)
        
        normals = [
            front_normal, front_normal, front_normal, front_normal,
            back_normal, back_normal, back_normal, back_normal,
            (-dir_norm.x, -dir_norm.y, 0)] * 4 + [
            (dir_norm.x, dir_norm.y, 0)] * 4 + [
            (0, 0, -1)] * 4 + [
            (0, 0, 1)] * 4
        ]
        
        # Simplified normals for door panel
        normals = []
        for _ in range(6):  # 6 faces
            normals.extend([(0, 0, 1)] * 4)  # Placeholder - proper normals calculated above
        
        # Simple UVs
        uvs = []
        uvs.extend([(0, 0), (width/self._uv_scale, 0), 
                    (width/self._uv_scale, height/self._uv_scale), (0, height/self._uv_scale)])  # Front
        uvs.extend([(0, 0), (0, height/self._uv_scale),
                    (width/self._uv_scale, height/self._uv_scale), (width/self._uv_scale, 0)])  # Back
        uvs.extend([(0, 0), (0, height/self._uv_scale),
                    (thickness/self._uv_scale, height/self._uv_scale), (thickness/self._uv_scale, 0)])  # Hinge
        uvs.extend([(0, 0), (thickness/self._uv_scale, 0),
                    (thickness/self._uv_scale, height/self._uv_scale), (0, height/self._uv_scale)])  # Swing
        uvs.extend([(0, 0), (thickness/self._uv_scale, 0),
                    (thickness/self._uv_scale, width/self._uv_scale), (0, width/self._uv_scale)])  # Bottom
        uvs.extend([(0, 0), (width/self._uv_scale, 0),
                    (width/self._uv_scale, thickness/self._uv_scale), (0, thickness/self._uv_scale)])  # Top
        
        return OpeningGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_window_frame(
        self,
        position: Point3D,
        direction: Point3D,
        dimensions: OpeningDimensions
    ) -> OpeningGeometryResult:
        """
        Generate window frame geometry (all four sides).
        
        Args:
            position: Center bottom of window opening
            direction: Wall direction
            dimensions: Opening dimensions
        
        Returns:
            OpeningGeometryResult with frame mesh
        """
        width = dimensions.width
        height = dimensions.height
        frame_w = dimensions.frame_width
        frame_d = dimensions.frame_depth
        sill_height = dimensions.sill_height
        
        dir_norm = direction.normalized()
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)
        
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        vertex_offset = 0
        
        # Adjust position for sill height
        frame_base = Point3D(position.x, position.y, position.z + sill_height)
        
        # Left jamb
        left_result = self._generate_frame_member(
            Point3D(frame_base.x - width/2 - frame_w/2, frame_base.y, frame_base.z),
            dir_norm, perp, frame_w, height, frame_d, vertical=True
        )
        self._merge_geometry(left_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        vertex_offset += len(left_result.vertices)
        
        # Right jamb
        right_result = self._generate_frame_member(
            Point3D(frame_base.x + width/2 + frame_w/2, frame_base.y, frame_base.z),
            dir_norm, perp, frame_w, height, frame_d, vertical=True
        )
        self._merge_geometry(right_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        vertex_offset += len(right_result.vertices)
        
        # Sill (bottom)
        sill_result = self._generate_frame_member(
            Point3D(frame_base.x, frame_base.y, frame_base.z - frame_w/2),
            dir_norm, perp, width + 2*frame_w, frame_w, frame_d, vertical=False
        )
        self._merge_geometry(sill_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        vertex_offset += len(sill_result.vertices)
        
        # Header (top)
        header_result = self._generate_frame_member(
            Point3D(frame_base.x, frame_base.y, frame_base.z + height + frame_w/2),
            dir_norm, perp, width + 2*frame_w, frame_w, frame_d, vertical=False
        )
        self._merge_geometry(header_result, vertex_offset, vertices, face_vertex_counts,
                            face_vertex_indices, normals, uvs)
        
        return OpeningGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_window_glass(
        self,
        position: Point3D,
        direction: Point3D,
        width: float,
        height: float,
        sill_height: float,
        glass_thickness: float = 0.006  # 6mm glass
    ) -> OpeningGeometryResult:
        """
        Generate window glass pane geometry.
        
        Args:
            position: Center bottom of window opening (at floor level)
            direction: Wall direction
            width: Glass width
            height: Glass height
            sill_height: Height from floor to bottom of glass
            glass_thickness: Glass thickness
        
        Returns:
            OpeningGeometryResult with glass mesh
        """
        dir_norm = direction.normalized()
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)
        
        half_w = width / 2
        half_t = glass_thickness / 2
        glass_z = position.z + sill_height
        
        # 8 vertices for thin glass panel
        vertices = [
            # Front face (toward -perp)
            (position.x - half_w * dir_norm.x - half_t * perp.x,
             position.y - half_w * dir_norm.y - half_t * perp.y,
             glass_z),
            (position.x + half_w * dir_norm.x - half_t * perp.x,
             position.y + half_w * dir_norm.y - half_t * perp.y,
             glass_z),
            (position.x + half_w * dir_norm.x - half_t * perp.x,
             position.y + half_w * dir_norm.y - half_t * perp.y,
             glass_z + height),
            (position.x - half_w * dir_norm.x - half_t * perp.x,
             position.y - half_w * dir_norm.y - half_t * perp.y,
             glass_z + height),
            # Back face (toward +perp)
            (position.x - half_w * dir_norm.x + half_t * perp.x,
             position.y - half_w * dir_norm.y + half_t * perp.y,
             glass_z),
            (position.x + half_w * dir_norm.x + half_t * perp.x,
             position.y + half_w * dir_norm.y + half_t * perp.y,
             glass_z),
            (position.x + half_w * dir_norm.x + half_t * perp.x,
             position.y + half_w * dir_norm.y + half_t * perp.y,
             glass_z + height),
            (position.x - half_w * dir_norm.x + half_t * perp.x,
             position.y - half_w * dir_norm.y + half_t * perp.y,
             glass_z + height),
        ]
        
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 1, 2, 3,  # Front
            5, 4, 7, 6,  # Back
            0, 3, 7, 4,  # Left edge
            1, 5, 6, 2,  # Right edge
            0, 4, 5, 1,  # Bottom edge
            3, 2, 6, 7,  # Top edge
        ]
        
        front_n = (-perp.x, -perp.y, 0)
        back_n = (perp.x, perp.y, 0)
        left_n = (-dir_norm.x, -dir_norm.y, 0)
        right_n = (dir_norm.x, dir_norm.y, 0)
        
        normals = [
            front_n, front_n, front_n, front_n,
            back_n, back_n, back_n, back_n,
            left_n, left_n, left_n, left_n,
            right_n, right_n, right_n, right_n,
            (0, 0, -1), (0, 0, -1), (0, 0, -1), (0, 0, -1),
            (0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1),
        ]
        
        # UVs
        w_uv = width / self._uv_scale
        h_uv = height / self._uv_scale
        t_uv = glass_thickness / self._uv_scale
        
        uvs = [
            (0, 0), (w_uv, 0), (w_uv, h_uv), (0, h_uv),  # Front
            (0, 0), (w_uv, 0), (w_uv, h_uv), (0, h_uv),  # Back
            (0, 0), (0, h_uv), (t_uv, h_uv), (t_uv, 0),  # Left
            (0, 0), (t_uv, 0), (t_uv, h_uv), (0, h_uv),  # Right
            (0, 0), (t_uv, 0), (t_uv, w_uv), (0, w_uv),  # Bottom
            (0, 0), (w_uv, 0), (w_uv, t_uv), (0, t_uv),  # Top
        ]
        
        return OpeningGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _generate_frame_member(
        self,
        center: Point3D,
        wall_dir: Point3D,
        perp: Point3D,
        width: float,
        height: float,
        depth: float,
        vertical: bool
    ) -> OpeningGeometryResult:
        """Generate a single frame member (box shape)"""
        half_w = width / 2
        half_d = depth / 2
        
        if vertical:
            # Jamb - extends in Z direction
            vertices = [
                # Bottom face vertices
                (center.x - wall_dir.x * half_w - perp.x * half_d,
                 center.y - wall_dir.y * half_w - perp.y * half_d,
                 center.z),
                (center.x + wall_dir.x * half_w - perp.x * half_d,
                 center.y + wall_dir.y * half_w - perp.y * half_d,
                 center.z),
                (center.x + wall_dir.x * half_w + perp.x * half_d,
                 center.y + wall_dir.y * half_w + perp.y * half_d,
                 center.z),
                (center.x - wall_dir.x * half_w + perp.x * half_d,
                 center.y - wall_dir.y * half_w + perp.y * half_d,
                 center.z),
                # Top face vertices
                (center.x - wall_dir.x * half_w - perp.x * half_d,
                 center.y - wall_dir.y * half_w - perp.y * half_d,
                 center.z + height),
                (center.x + wall_dir.x * half_w - perp.x * half_d,
                 center.y + wall_dir.y * half_w - perp.y * half_d,
                 center.z + height),
                (center.x + wall_dir.x * half_w + perp.x * half_d,
                 center.y + wall_dir.y * half_w + perp.y * half_d,
                 center.z + height),
                (center.x - wall_dir.x * half_w + perp.x * half_d,
                 center.y - wall_dir.y * half_w + perp.y * half_d,
                 center.z + height),
            ]
        else:
            # Header/sill - extends in wall direction
            half_h = height / 2
            vertices = [
                # Vertices for horizontal member
                (center.x - wall_dir.x * half_w - perp.x * half_d,
                 center.y - wall_dir.y * half_w - perp.y * half_d,
                 center.z - half_h),
                (center.x + wall_dir.x * half_w - perp.x * half_d,
                 center.y + wall_dir.y * half_w - perp.y * half_d,
                 center.z - half_h),
                (center.x + wall_dir.x * half_w + perp.x * half_d,
                 center.y + wall_dir.y * half_w + perp.y * half_d,
                 center.z - half_h),
                (center.x - wall_dir.x * half_w + perp.x * half_d,
                 center.y - wall_dir.y * half_w + perp.y * half_d,
                 center.z - half_h),
                (center.x - wall_dir.x * half_w - perp.x * half_d,
                 center.y - wall_dir.y * half_w - perp.y * half_d,
                 center.z + half_h),
                (center.x + wall_dir.x * half_w - perp.x * half_d,
                 center.y + wall_dir.y * half_w - perp.y * half_d,
                 center.z + half_h),
                (center.x + wall_dir.x * half_w + perp.x * half_d,
                 center.y + wall_dir.y * half_w + perp.y * half_d,
                 center.z + half_h),
                (center.x - wall_dir.x * half_w + perp.x * half_d,
                 center.y - wall_dir.y * half_w + perp.y * half_d,
                 center.z + half_h),
            ]
        
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 3, 2, 1,  # Bottom
            4, 5, 6, 7,  # Top
            0, 1, 5, 4,  # Front
            2, 3, 7, 6,  # Back
            0, 4, 7, 3,  # Left
            1, 2, 6, 5,  # Right
        ]
        
        normals = [
            (0, 0, -1)] * 4 + [
            (0, 0, 1)] * 4 + [
            (-perp.x, -perp.y, 0)] * 4 + [
            (perp.x, perp.y, 0)] * 4 + [
            (-wall_dir.x, -wall_dir.y, 0)] * 4 + [
            (wall_dir.x, wall_dir.y, 0)] * 4
        ]
        
        # Simple UVs
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] * 6
        
        return OpeningGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _merge_geometry(
        self,
        source: OpeningGeometryResult,
        vertex_offset: int,
        vertices: List,
        face_vertex_counts: List,
        face_vertex_indices: List,
        normals: List,
        uvs: List
    ):
        """Merge source geometry into accumulated lists"""
        vertices.extend(source.vertices)
        face_vertex_counts.extend(source.face_vertex_counts)
        face_vertex_indices.extend([i + vertex_offset for i in source.face_vertex_indices])
        normals.extend(source.normals)
        uvs.extend(source.uvs)

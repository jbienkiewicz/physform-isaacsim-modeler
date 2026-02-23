"""
Wall mesh geometry generation for PhysForm.

Generates wall meshes with proper vertices, faces, normals, and UVs.
All dimensions in METERS.
"""

from typing import List, Tuple, Dict, Optional, Any
from dataclasses import dataclass
import math

from .triangulation import Point3D, triangulate_polygon_with_holes


@dataclass
class WallOpening:
    """Represents a door or window opening in a wall"""
    offset_along_wall: float  # Distance from wall start to opening center
    width: float              # Opening width
    height: float             # Opening height
    sill_height: float        # Height from floor to bottom of opening (0 for doors)
    opening_type: str         # 'door' or 'window'


@dataclass
class WallGeometryResult:
    """Result of wall geometry generation"""
    vertices: List[Tuple[float, float, float]]
    face_vertex_counts: List[int]
    face_vertex_indices: List[int]
    normals: List[Tuple[float, float, float]]
    uvs: List[Tuple[float, float]]


class WallGeometryGenerator:
    """Generates wall mesh geometry"""
    
    def __init__(self, default_uv_scale: float = 1.0):
        """
        Args:
            default_uv_scale: UV scale factor (1.0 = 1 meter per UV unit)
        """
        self._uv_scale = default_uv_scale
    
    def generate_simple_wall(
        self,
        start: Point3D,
        end: Point3D,
        height: float,
        thickness: float
    ) -> WallGeometryResult:
        """
        Generate a simple rectangular wall without openings.
        
        Args:
            start: Start point of wall centerline at floor level
            end: End point of wall centerline at floor level
            height: Wall height in meters
            thickness: Wall thickness in meters
        
        Returns:
            WallGeometryResult with mesh data
        """
        # Calculate wall direction and perpendicular
        direction = Point3D(end.x - start.x, end.y - start.y, 0)
        wall_length = direction.length()
        
        if wall_length < 1e-6:
            raise ValueError("Wall length too small")
        
        # Normalize direction
        dir_norm = direction.normalized()
        
        # Perpendicular in XY plane (rotate 90 degrees)
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)
        half_thick = thickness / 2.0
        
        # Calculate 8 vertices for the wall box
        # Bottom vertices (z = start.z)
        v0 = Point3D(start.x - perp.x * half_thick, start.y - perp.y * half_thick, start.z)
        v1 = Point3D(start.x + perp.x * half_thick, start.y + perp.y * half_thick, start.z)
        v2 = Point3D(end.x + perp.x * half_thick, end.y + perp.y * half_thick, end.z)
        v3 = Point3D(end.x - perp.x * half_thick, end.y - perp.y * half_thick, end.z)
        
        # Top vertices (z = start.z + height)
        top_z = start.z + height
        v4 = Point3D(v0.x, v0.y, top_z)
        v5 = Point3D(v1.x, v1.y, top_z)
        v6 = Point3D(v2.x, v2.y, top_z)
        v7 = Point3D(v3.x, v3.y, top_z)
        
        vertices = [v.to_tuple() for v in [v0, v1, v2, v3, v4, v5, v6, v7]]
        
        # Generate faces (6 faces for a box, each with 4 vertices)
        # Using quads (4 vertices per face)
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        
        # Face indices (CCW winding for outward-facing normals)
        face_vertex_indices = [
            # Bottom face (looking down at it from above)
            0, 3, 2, 1,
            # Top face (looking up at it from below)  
            4, 5, 6, 7,
            # Front face (exterior side, -perp direction)
            0, 4, 7, 3,
            # Back face (interior side, +perp direction)
            1, 2, 6, 5,
            # Left end cap (start of wall)
            0, 1, 5, 4,
            # Right end cap (end of wall)
            3, 7, 6, 2,
        ]
        
        # Calculate normals for each face
        down = (0, 0, -1)
        up = (0, 0, 1)
        front = (-perp.x, -perp.y, 0)  # Exterior normal
        back = (perp.x, perp.y, 0)     # Interior normal
        left = (-dir_norm.x, -dir_norm.y, 0)
        right = (dir_norm.x, dir_norm.y, 0)
        
        # One normal per face vertex (24 total for 6 faces * 4 verts)
        normals = [
            down, down, down, down,      # Bottom
            up, up, up, up,              # Top
            front, front, front, front,  # Front
            back, back, back, back,      # Back
            left, left, left, left,      # Left
            right, right, right, right,  # Right
        ]
        
        # Calculate UVs
        uvs = self._calculate_box_uvs(wall_length, height, thickness)
        
        return WallGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_wall_with_openings(
        self,
        start: Point3D,
        end: Point3D,
        height: float,
        thickness: float,
        openings: List[WallOpening]
    ) -> WallGeometryResult:
        """
        Generate wall geometry with door/window cutouts.
        
        This creates a more complex mesh with proper geometry around openings.
        
        Args:
            start: Start point of wall centerline at floor level
            end: End point of wall centerline at floor level
            height: Wall height in meters
            thickness: Wall thickness in meters
            openings: List of WallOpening objects
        
        Returns:
            WallGeometryResult with mesh data
        """
        if not openings:
            return self.generate_simple_wall(start, end, height, thickness)
        
        # Calculate wall direction and perpendicular
        direction = Point3D(end.x - start.x, end.y - start.y, 0)
        wall_length = direction.length()
        dir_norm = direction.normalized()
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)
        half_thick = thickness / 2.0
        
        # Sort openings by position along wall
        sorted_openings = sorted(openings, key=lambda o: o.offset_along_wall)
        
        # Validate openings don't overlap
        for i in range(len(sorted_openings) - 1):
            curr = sorted_openings[i]
            next_op = sorted_openings[i + 1]
            curr_end = curr.offset_along_wall + curr.width / 2
            next_start = next_op.offset_along_wall - next_op.width / 2
            if curr_end > next_start:
                raise ValueError(f"Openings overlap at position {curr_end}")
        
        # Build wall as series of segments with openings
        all_vertices = []
        all_face_counts = []
        all_face_indices = []
        all_normals = []
        all_uvs = []
        
        # Track current position along wall
        current_pos = 0.0
        vertex_offset = 0
        
        for opening in sorted_openings:
            opening_start = opening.offset_along_wall - opening.width / 2
            opening_end = opening.offset_along_wall + opening.width / 2
            opening_bottom = opening.sill_height
            opening_top = opening.sill_height + opening.height
            
            # Section before opening (full height)
            if opening_start > current_pos:
                section = self._generate_wall_section(
                    start, dir_norm, perp, half_thick,
                    current_pos, opening_start, 0, height
                )
                self._append_section(
                    section, vertex_offset,
                    all_vertices, all_face_counts, all_face_indices, 
                    all_normals, all_uvs
                )
                vertex_offset += len(section.vertices)
            
            # Section below opening (if window with sill)
            if opening_bottom > 0:
                section = self._generate_wall_section(
                    start, dir_norm, perp, half_thick,
                    opening_start, opening_end, 0, opening_bottom
                )
                self._append_section(
                    section, vertex_offset,
                    all_vertices, all_face_counts, all_face_indices,
                    all_normals, all_uvs
                )
                vertex_offset += len(section.vertices)
            
            # Section above opening (lintel)
            if opening_top < height:
                section = self._generate_wall_section(
                    start, dir_norm, perp, half_thick,
                    opening_start, opening_end, opening_top, height
                )
                self._append_section(
                    section, vertex_offset,
                    all_vertices, all_face_counts, all_face_indices,
                    all_normals, all_uvs
                )
                vertex_offset += len(section.vertices)
            
            # Opening reveal (sides, top, bottom of opening)
            reveal = self._generate_opening_reveal(
                start, dir_norm, perp, half_thick,
                opening_start, opening_end, opening_bottom, opening_top
            )
            self._append_section(
                reveal, vertex_offset,
                all_vertices, all_face_counts, all_face_indices,
                all_normals, all_uvs
            )
            vertex_offset += len(reveal.vertices)
            
            current_pos = opening_end
        
        # Final section after last opening
        if current_pos < wall_length:
            section = self._generate_wall_section(
                start, dir_norm, perp, half_thick,
                current_pos, wall_length, 0, height
            )
            self._append_section(
                section, vertex_offset,
                all_vertices, all_face_counts, all_face_indices,
                all_normals, all_uvs
            )
        
        return WallGeometryResult(
            vertices=all_vertices,
            face_vertex_counts=all_face_counts,
            face_vertex_indices=all_face_indices,
            normals=all_normals,
            uvs=all_uvs
        )
    
    def _generate_wall_section(
        self,
        wall_start: Point3D,
        dir_norm: Point3D,
        perp: Point3D,
        half_thick: float,
        start_along: float,
        end_along: float,
        bottom_z: float,
        top_z: float
    ) -> WallGeometryResult:
        """Generate a rectangular section of wall"""
        # Calculate corner positions
        base_start = Point3D(
            wall_start.x + dir_norm.x * start_along,
            wall_start.y + dir_norm.y * start_along,
            wall_start.z
        )
        base_end = Point3D(
            wall_start.x + dir_norm.x * end_along,
            wall_start.y + dir_norm.y * end_along,
            wall_start.z
        )
        
        # 8 vertices for box section
        v0 = Point3D(base_start.x - perp.x * half_thick, base_start.y - perp.y * half_thick, bottom_z)
        v1 = Point3D(base_start.x + perp.x * half_thick, base_start.y + perp.y * half_thick, bottom_z)
        v2 = Point3D(base_end.x + perp.x * half_thick, base_end.y + perp.y * half_thick, bottom_z)
        v3 = Point3D(base_end.x - perp.x * half_thick, base_end.y - perp.y * half_thick, bottom_z)
        v4 = Point3D(v0.x, v0.y, top_z)
        v5 = Point3D(v1.x, v1.y, top_z)
        v6 = Point3D(v2.x, v2.y, top_z)
        v7 = Point3D(v3.x, v3.y, top_z)
        
        vertices = [v.to_tuple() for v in [v0, v1, v2, v3, v4, v5, v6, v7]]
        
        section_length = end_along - start_along
        section_height = top_z - bottom_z
        
        # 6 faces
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 3, 2, 1,  # Bottom
            4, 5, 6, 7,  # Top
            0, 4, 7, 3,  # Front (exterior)
            1, 2, 6, 5,  # Back (interior)
            0, 1, 5, 4,  # Left
            3, 7, 6, 2,  # Right
        ]
        
        # Normals
        down = (0, 0, -1)
        up = (0, 0, 1)
        front = (-perp.x, -perp.y, 0)
        back = (perp.x, perp.y, 0)
        left = (-dir_norm.x, -dir_norm.y, 0)
        right = (dir_norm.x, dir_norm.y, 0)
        
        normals = [
            down, down, down, down,
            up, up, up, up,
            front, front, front, front,
            back, back, back, back,
            left, left, left, left,
            right, right, right, right,
        ]
        
        uvs = self._calculate_box_uvs(section_length, section_height, half_thick * 2)
        
        return WallGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _generate_opening_reveal(
        self,
        wall_start: Point3D,
        dir_norm: Point3D,
        perp: Point3D,
        half_thick: float,
        opening_start: float,
        opening_end: float,
        bottom_z: float,
        top_z: float
    ) -> WallGeometryResult:
        """Generate the reveal faces (sides of opening through wall thickness)"""
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        thickness = half_thick * 2
        opening_width = opening_end - opening_start
        opening_height = top_z - bottom_z
        
        # Calculate corner positions at opening edges
        def get_point(along: float, perp_offset: float, z: float) -> Point3D:
            return Point3D(
                wall_start.x + dir_norm.x * along + perp.x * perp_offset,
                wall_start.y + dir_norm.y * along + perp.y * perp_offset,
                z
            )
        
        vertex_idx = 0
        
        # Left reveal (at opening_start)
        left_verts = [
            get_point(opening_start, -half_thick, bottom_z),
            get_point(opening_start, half_thick, bottom_z),
            get_point(opening_start, half_thick, top_z),
            get_point(opening_start, -half_thick, top_z),
        ]
        vertices.extend([v.to_tuple() for v in left_verts])
        face_vertex_counts.append(4)
        face_vertex_indices.extend([vertex_idx, vertex_idx + 1, vertex_idx + 2, vertex_idx + 3])
        left_normal = (dir_norm.x, dir_norm.y, 0)  # Points into opening
        normals.extend([left_normal] * 4)
        uvs.extend([
            (0, 0), (thickness / self._uv_scale, 0),
            (thickness / self._uv_scale, opening_height / self._uv_scale), (0, opening_height / self._uv_scale)
        ])
        vertex_idx += 4
        
        # Right reveal (at opening_end)
        right_verts = [
            get_point(opening_end, half_thick, bottom_z),
            get_point(opening_end, -half_thick, bottom_z),
            get_point(opening_end, -half_thick, top_z),
            get_point(opening_end, half_thick, top_z),
        ]
        vertices.extend([v.to_tuple() for v in right_verts])
        face_vertex_counts.append(4)
        face_vertex_indices.extend([vertex_idx, vertex_idx + 1, vertex_idx + 2, vertex_idx + 3])
        right_normal = (-dir_norm.x, -dir_norm.y, 0)  # Points into opening
        normals.extend([right_normal] * 4)
        uvs.extend([
            (0, 0), (thickness / self._uv_scale, 0),
            (thickness / self._uv_scale, opening_height / self._uv_scale), (0, opening_height / self._uv_scale)
        ])
        vertex_idx += 4
        
        # Top reveal (header/lintel soffit)
        top_verts = [
            get_point(opening_start, -half_thick, top_z),
            get_point(opening_start, half_thick, top_z),
            get_point(opening_end, half_thick, top_z),
            get_point(opening_end, -half_thick, top_z),
        ]
        vertices.extend([v.to_tuple() for v in top_verts])
        face_vertex_counts.append(4)
        face_vertex_indices.extend([vertex_idx, vertex_idx + 1, vertex_idx + 2, vertex_idx + 3])
        top_normal = (0, 0, -1)  # Points down into opening
        normals.extend([top_normal] * 4)
        uvs.extend([
            (0, 0), (thickness / self._uv_scale, 0),
            (thickness / self._uv_scale, opening_width / self._uv_scale), (0, opening_width / self._uv_scale)
        ])
        vertex_idx += 4
        
        # Bottom reveal (sill) - only if not a door (bottom_z > 0)
        if bottom_z > 0.01:  # Small epsilon for doors at ground level
            bottom_verts = [
                get_point(opening_start, half_thick, bottom_z),
                get_point(opening_start, -half_thick, bottom_z),
                get_point(opening_end, -half_thick, bottom_z),
                get_point(opening_end, half_thick, bottom_z),
            ]
            vertices.extend([v.to_tuple() for v in bottom_verts])
            face_vertex_counts.append(4)
            face_vertex_indices.extend([vertex_idx, vertex_idx + 1, vertex_idx + 2, vertex_idx + 3])
            bottom_normal = (0, 0, 1)  # Points up into opening
            normals.extend([bottom_normal] * 4)
            uvs.extend([
                (0, 0), (thickness / self._uv_scale, 0),
                (thickness / self._uv_scale, opening_width / self._uv_scale), (0, opening_width / self._uv_scale)
            ])
        
        return WallGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _calculate_box_uvs(
        self,
        length: float,
        height: float,
        thickness: float
    ) -> List[Tuple[float, float]]:
        """Calculate UVs for a wall box (6 faces, 4 verts each)"""
        scale = self._uv_scale
        l = length / scale
        h = height / scale
        t = thickness / scale
        
        return [
            # Bottom face
            (0, 0), (l, 0), (l, t), (0, t),
            # Top face
            (0, 0), (l, 0), (l, t), (0, t),
            # Front face (main wall face)
            (0, 0), (0, h), (l, h), (l, 0),
            # Back face
            (0, 0), (l, 0), (l, h), (0, h),
            # Left cap
            (0, 0), (t, 0), (t, h), (0, h),
            # Right cap
            (0, 0), (t, 0), (t, h), (0, h),
        ]
    
    def _append_section(
        self,
        section: WallGeometryResult,
        vertex_offset: int,
        all_vertices: List,
        all_face_counts: List,
        all_face_indices: List,
        all_normals: List,
        all_uvs: List
    ):
        """Append a section's geometry to accumulated lists"""
        all_vertices.extend(section.vertices)
        all_face_counts.extend(section.face_vertex_counts)
        all_face_indices.extend([idx + vertex_offset for idx in section.face_vertex_indices])
        all_normals.extend(section.normals)
        all_uvs.extend(section.uvs)


def generate_multi_layer_wall(
    start: Point3D,
    end: Point3D,
    height: float,
    layers: List[Dict[str, Any]]
) -> List[WallGeometryResult]:
    """
    Generate a multi-layer wall (e.g., drywall + insulation + sheathing + siding).
    
    Args:
        start: Start point of wall centerline
        end: End point of wall centerline  
        height: Wall height
        layers: List of layer dicts with 'thickness' and 'material'
    
    Returns:
        List of WallGeometryResult, one per layer
    """
    generator = WallGeometryGenerator()
    results = []
    
    # Calculate total thickness
    total_thickness = sum(layer['thickness'] for layer in layers)
    
    # Calculate wall direction and perpendicular
    direction = Point3D(end.x - start.x, end.y - start.y, 0)
    dir_norm = direction.normalized()
    perp = Point3D(-dir_norm.y, dir_norm.x, 0)
    
    # Start from exterior side
    current_offset = -total_thickness / 2.0
    
    for layer in layers:
        thickness = layer['thickness']
        layer_center_offset = current_offset + thickness / 2.0
        
        # Offset start and end points for this layer
        layer_start = Point3D(
            start.x + perp.x * layer_center_offset,
            start.y + perp.y * layer_center_offset,
            start.z
        )
        layer_end = Point3D(
            end.x + perp.x * layer_center_offset,
            end.y + perp.y * layer_center_offset,
            end.z
        )
        
        result = generator.generate_simple_wall(layer_start, layer_end, height, thickness)
        results.append(result)
        
        current_offset += thickness
    
    return results

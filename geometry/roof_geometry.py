"""
Roof geometry generation for PhysForm.

Generates various roof types: flat, gable, hip, etc.
All dimensions in METERS.
"""

from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from enum import Enum
import math

from .triangulation import Point3D, triangulate_polygon


class RoofType(Enum):
    """Types of roofs"""
    FLAT = "flat"
    GABLE = "gable"
    HIP = "hip"
    SHED = "shed"
    MANSARD = "mansard"


@dataclass
class RoofGeometryResult:
    """Result of roof geometry generation"""
    vertices: List[Tuple[float, float, float]]
    face_vertex_counts: List[int]
    face_vertex_indices: List[int]
    normals: List[Tuple[float, float, float]]
    uvs: List[Tuple[float, float]]


class RoofGeometryGenerator:
    """Generates roof geometry"""
    
    def __init__(self, uv_scale: float = 1.0):
        self._uv_scale = uv_scale
    
    def generate_flat_roof(
        self,
        polygon: List[Point3D],
        z_height: float,
        thickness: float = 0.3,
        parapet_height: float = 0.0,
        parapet_thickness: float = 0.2
    ) -> RoofGeometryResult:
        """
        Generate flat roof with optional parapet.
        
        Args:
            polygon: Building footprint polygon
            z_height: Z height of roof bottom surface
            thickness: Roof slab thickness
            parapet_height: Height of parapet (0 for no parapet)
            parapet_thickness: Thickness of parapet wall
        
        Returns:
            RoofGeometryResult with mesh data
        """
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        vertex_offset = 0
        
        # Generate roof slab
        n = len(polygon)
        roof_top_z = z_height + thickness
        
        # Top and bottom vertices
        top_verts = [Point3D(p.x, p.y, roof_top_z) for p in polygon]
        bottom_verts = [Point3D(p.x, p.y, z_height) for p in polygon]
        
        for v in top_verts:
            vertices.append(v.to_tuple())
        for v in bottom_verts:
            vertices.append(v.to_tuple())
        
        # Triangulate top and bottom faces
        top_triangles = triangulate_polygon(top_verts, plane='xy')
        
        # Top face
        for tri in top_triangles:
            face_vertex_counts.append(3)
            face_vertex_indices.extend([tri[0], tri[1], tri[2]])
            normals.extend([(0, 0, 1)] * 3)
            for idx in tri:
                uvs.append((top_verts[idx].x / self._uv_scale,
                           top_verts[idx].y / self._uv_scale))
        
        # Bottom face (reversed winding)
        for tri in top_triangles:
            face_vertex_counts.append(3)
            face_vertex_indices.extend([tri[0] + n, tri[2] + n, tri[1] + n])
            normals.extend([(0, 0, -1)] * 3)
            for idx in [tri[0], tri[2], tri[1]]:
                uvs.append((bottom_verts[idx].x / self._uv_scale,
                           bottom_verts[idx].y / self._uv_scale))
        
        # Edge faces
        for i in range(n):
            next_i = (i + 1) % n
            
            face_vertex_counts.append(4)
            face_vertex_indices.extend([i, next_i, next_i + n, i + n])
            
            # Calculate edge normal
            edge = Point3D(
                polygon[next_i].x - polygon[i].x,
                polygon[next_i].y - polygon[i].y,
                0
            )
            normal = Point3D(edge.y, -edge.x, 0).normalized()
            normals.extend([normal.to_tuple()] * 4)
            
            edge_length = edge.length()
            uvs.extend([
                (0, thickness / self._uv_scale),
                (edge_length / self._uv_scale, thickness / self._uv_scale),
                (edge_length / self._uv_scale, 0),
                (0, 0),
            ])
        
        vertex_offset = len(vertices)
        
        # Generate parapet if specified
        if parapet_height > 0:
            parapet_result = self._generate_parapet(
                polygon, roof_top_z, parapet_height, parapet_thickness
            )
            self._merge_geometry(parapet_result, vertex_offset, vertices,
                               face_vertex_counts, face_vertex_indices, normals, uvs)
        
        return RoofGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_gable_roof(
        self,
        polygon: List[Point3D],
        z_height: float,
        slope: float,
        ridge_direction: str = 'x',
        overhang: float = 0.0
    ) -> RoofGeometryResult:
        """
        Generate gable roof (two sloped surfaces meeting at ridge).
        
        Args:
            polygon: Building footprint (should be rectangular)
            z_height: Z height of eaves
            slope: Roof slope (rise/run ratio, e.g., 0.5 = 6:12 pitch)
            ridge_direction: Direction of ridge line ('x' or 'y')
            overhang: Eave overhang beyond walls
        
        Returns:
            RoofGeometryResult with mesh data
        """
        if len(polygon) != 4:
            raise ValueError("Gable roof requires rectangular footprint (4 vertices)")
        
        # Calculate bounding box
        min_x = min(p.x for p in polygon)
        max_x = max(p.x for p in polygon)
        min_y = min(p.y for p in polygon)
        max_y = max(p.y for p in polygon)
        
        width_x = max_x - min_x
        width_y = max_y - min_y
        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2
        
        # Calculate ridge height
        if ridge_direction == 'x':
            half_span = width_y / 2
            ridge_height = z_height + half_span * slope
        else:
            half_span = width_x / 2
            ridge_height = z_height + half_span * slope
        
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        # Apply overhang
        min_x -= overhang
        max_x += overhang
        min_y -= overhang
        max_y += overhang
        
        if ridge_direction == 'x':
            # Ridge runs along X axis
            # Eave vertices (4 corners at eave height)
            vertices.extend([
                (min_x, min_y, z_height),  # 0: SW eave
                (max_x, min_y, z_height),  # 1: SE eave
                (max_x, max_y, z_height),  # 2: NE eave
                (min_x, max_y, z_height),  # 3: NW eave
            ])
            # Ridge vertices (2 points along ridge)
            vertices.extend([
                (min_x, center_y, ridge_height),  # 4: West ridge
                (max_x, center_y, ridge_height),  # 5: East ridge
            ])
            
            # South slope face
            face_vertex_counts.append(4)
            face_vertex_indices.extend([0, 1, 5, 4])
            slope_angle = math.atan(slope)
            south_normal = (0, -math.cos(slope_angle), math.sin(slope_angle))
            normals.extend([south_normal] * 4)
            
            # North slope face
            face_vertex_counts.append(4)
            face_vertex_indices.extend([2, 3, 4, 5])
            north_normal = (0, math.cos(slope_angle), math.sin(slope_angle))
            normals.extend([north_normal] * 4)
            
            # West gable end (triangle)
            face_vertex_counts.append(3)
            face_vertex_indices.extend([0, 4, 3])
            normals.extend([(-1, 0, 0)] * 3)
            
            # East gable end (triangle)
            face_vertex_counts.append(3)
            face_vertex_indices.extend([1, 2, 5])
            normals.extend([(1, 0, 0)] * 3)
            
        else:
            # Ridge runs along Y axis
            vertices.extend([
                (min_x, min_y, z_height),  # 0: SW eave
                (max_x, min_y, z_height),  # 1: SE eave
                (max_x, max_y, z_height),  # 2: NE eave
                (min_x, max_y, z_height),  # 3: NW eave
            ])
            vertices.extend([
                (center_x, min_y, ridge_height),  # 4: South ridge
                (center_x, max_y, ridge_height),  # 5: North ridge
            ])
            
            # West slope face
            face_vertex_counts.append(4)
            face_vertex_indices.extend([0, 3, 5, 4])
            slope_angle = math.atan(slope)
            west_normal = (-math.cos(slope_angle), 0, math.sin(slope_angle))
            normals.extend([west_normal] * 4)
            
            # East slope face
            face_vertex_counts.append(4)
            face_vertex_indices.extend([1, 4, 5, 2])
            east_normal = (math.cos(slope_angle), 0, math.sin(slope_angle))
            normals.extend([east_normal] * 4)
            
            # South gable end
            face_vertex_counts.append(3)
            face_vertex_indices.extend([0, 4, 1])
            normals.extend([(0, -1, 0)] * 3)
            
            # North gable end
            face_vertex_counts.append(3)
            face_vertex_indices.extend([3, 2, 5])
            normals.extend([(0, 1, 0)] * 3)
        
        # Simple UVs based on position
        for v in vertices:
            uvs.append((v[0] / self._uv_scale, v[1] / self._uv_scale))
        
        # Extend UVs to match normals count
        while len(uvs) < len(normals):
            uvs.append((0, 0))
        
        return RoofGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_hip_roof(
        self,
        polygon: List[Point3D],
        z_height: float,
        slope: float,
        overhang: float = 0.0
    )
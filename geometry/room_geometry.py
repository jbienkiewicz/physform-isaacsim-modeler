"""
Room geometry generation for PhysForm.

Generates room geometry including floor slabs, ceiling slabs, and walls from polygons.
All dimensions in METERS.
"""

from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
import math

from .triangulation import Point3D, triangulate_polygon, Point2D


@dataclass
class SlabGeometryResult:
    """Result of slab geometry generation"""
    vertices: List[Tuple[float, float, float]]
    face_vertex_counts: List[int]
    face_vertex_indices: List[int]
    normals: List[Tuple[float, float, float]]
    uvs: List[Tuple[float, float]]


@dataclass
class RoomWallDef:
    """Definition for a wall segment generated from room polygon"""
    start: Point3D
    end: Point3D
    height: float
    thickness: float
    wall_index: int


class RoomGeometryGenerator:
    """Generates room geometry from polygon definitions"""
    
    def __init__(self, uv_scale: float = 1.0):
        """
        Args:
            uv_scale: UV scale factor (1.0 = 1 meter per UV unit)
        """
        self._uv_scale = uv_scale
    
    def generate_floor_slab(
        self,
        polygon: List[Point3D],
        thickness: float,
        z_offset: float = 0.0
    ) -> SlabGeometryResult:
        """
        Generate floor slab from room polygon.
        
        The slab is extruded downward from the polygon plane.
        
        Args:
            polygon: List of vertices defining the room outline (at floor level)
            thickness: Slab thickness in meters (extruded downward)
            z_offset: Z offset for the top surface (default 0)
        
        Returns:
            SlabGeometryResult with mesh data
        """
        if len(polygon) < 3:
            raise ValueError("Polygon must have at least 3 vertices")
        
        n = len(polygon)
        top_z = polygon[0].z + z_offset
        bottom_z = top_z - thickness
        
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        # Create top and bottom vertices
        top_vertices = []
        bottom_vertices = []
        
        for p in polygon:
            top_vertices.append(Point3D(p.x, p.y, top_z))
            bottom_vertices.append(Point3D(p.x, p.y, bottom_z))
        
        # Add all vertices (top first, then bottom)
        for v in top_vertices:
            vertices.append(v.to_tuple())
        for v in bottom_vertices:
            vertices.append(v.to_tuple())
        
        # Triangulate top face
        top_triangles = triangulate_polygon(top_vertices, plane='xy')
        
        # Top face (normal pointing up)
        for tri in top_triangles:
            face_vertex_counts.append(3)
            # CCW winding for upward normal
            face_vertex_indices.extend([tri[0], tri[1], tri[2]])
            normals.extend([(0, 0, 1)] * 3)
            # UVs based on XY position
            for idx in tri:
                uvs.append((top_vertices[idx].x / self._uv_scale, 
                           top_vertices[idx].y / self._uv_scale))
        
        # Bottom face (normal pointing down) - same triangles but reversed
        for tri in top_triangles:
            face_vertex_counts.append(3)
            # Reverse winding + offset to bottom vertices
            face_vertex_indices.extend([tri[0] + n, tri[2] + n, tri[1] + n])
            normals.extend([(0, 0, -1)] * 3)
            for idx in [tri[0], tri[2], tri[1]]:
                uvs.append((bottom_vertices[idx].x / self._uv_scale,
                           bottom_vertices[idx].y / self._uv_scale))
        
        # Side faces (edge of slab)
        for i in range(n):
            next_i = (i + 1) % n
            
            # Four vertices for this side quad
            # Top edge: i, next_i (top vertices)
            # Bottom edge: i+n, next_i+n (bottom vertices)
            
            # Quad as two triangles
            face_vertex_counts.append(4)
            face_vertex_indices.extend([i, next_i, next_i + n, i + n])
            
            # Calculate outward normal for this edge
            edge = Point3D(
                polygon[next_i].x - polygon[i].x,
                polygon[next_i].y - polygon[i].y,
                0
            )
            # Rotate 90 degrees for outward normal (depends on winding)
            # For CCW polygon, outward is to the right of edge direction
            normal = Point3D(edge.y, -edge.x, 0).normalized()
            normal_tuple = normal.to_tuple()
            normals.extend([normal_tuple] * 4)
            
            # UVs for side face
            edge_length = edge.length()
            uvs.extend([
                (0, thickness / self._uv_scale),
                (edge_length / self._uv_scale, thickness / self._uv_scale),
                (edge_length / self._uv_scale, 0),
                (0, 0),
            ])
        
        return SlabGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_ceiling_slab(
        self,
        polygon: List[Point3D],
        z_height: float,
        thickness: float
    ) -> SlabGeometryResult:
        """
        Generate ceiling slab at specified height.
        
        The slab is extruded upward from the specified height.
        
        Args:
            polygon: List of vertices defining the room outline (XY only matters)
            z_height: Z height of ceiling bottom surface
            thickness: Slab thickness in meters (extruded upward)
        
        Returns:
            SlabGeometryResult with mesh data
        """
        if len(polygon) < 3:
            raise ValueError("Polygon must have at least 3 vertices")
        
        n = len(polygon)
        bottom_z = z_height
        top_z = z_height + thickness
        
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        # Create bottom and top vertices
        bottom_vertices = []
        top_vertices = []
        
        for p in polygon:
            bottom_vertices.append(Point3D(p.x, p.y, bottom_z))
            top_vertices.append(Point3D(p.x, p.y, top_z))
        
        # Add all vertices (bottom first, then top)
        for v in bottom_vertices:
            vertices.append(v.to_tuple())
        for v in top_vertices:
            vertices.append(v.to_tuple())
        
        # Triangulate bottom face
        bottom_triangles = triangulate_polygon(bottom_vertices, plane='xy')
        
        # Bottom face (normal pointing down - visible from inside room)
        for tri in bottom_triangles:
            face_vertex_counts.append(3)
            # Reverse winding for downward normal (visible from below)
            face_vertex_indices.extend([tri[0], tri[2], tri[1]])
            normals.extend([(0, 0, -1)] * 3)
            for idx in [tri[0], tri[2], tri[1]]:
                uvs.append((bottom_vertices[idx].x / self._uv_scale,
                           bottom_vertices[idx].y / self._uv_scale))
        
        # Top face (normal pointing up)
        for tri in bottom_triangles:
            face_vertex_counts.append(3)
            face_vertex_indices.extend([tri[0] + n, tri[1] + n, tri[2] + n])
            normals.extend([(0, 0, 1)] * 3)
            for idx in tri:
                uvs.append((top_vertices[idx].x / self._uv_scale,
                           top_vertices[idx].y / self._uv_scale))
        
        # Side faces
        for i in range(n):
            next_i = (i + 1) % n
            
            face_vertex_counts.append(4)
            # Winding for outward-facing sides
            face_vertex_indices.extend([i, i + n, next_i + n, next_i])
            
            # Calculate outward normal
            edge = Point3D(
                polygon[next_i].x - polygon[i].x,
                polygon[next_i].y - polygon[i].y,
                0
            )
            normal = Point3D(edge.y, -edge.x, 0).normalized()
            normal_tuple = normal.to_tuple()
            normals.extend([normal_tuple] * 4)
            
            edge_length = edge.length()
            uvs.extend([
                (0, 0),
                (0, thickness / self._uv_scale),
                (edge_length / self._uv_scale, thickness / self._uv_scale),
                (edge_length / self._uv_scale, 0),
            ])
        
        return SlabGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_walls_from_polygon(
        self,
        polygon: List[Point3D],
        height: float,
        thickness: float,
        wall_offset: str = 'center'
    ) -> List[RoomWallDef]:
        """
        Generate wall definitions from room polygon.
        
        Args:
            polygon: List of vertices defining room outline
            height: Wall height in meters
            thickness: Wall thickness in meters
            wall_offset: Where wall sits relative to polygon edge:
                        'center' - wall centerline on polygon edge
                        'interior' - wall inside polygon
                        'exterior' - wall outside polygon
        
        Returns:
            List of RoomWallDef objects
        """
        walls = []
        n = len(polygon)
        
        # Calculate polygon centroid for interior/exterior offset
        centroid_x = sum(p.x for p in polygon) / n
        centroid_y = sum(p.y for p in polygon) / n
        
        for i in range(n):
            start = polygon[i]
            end = polygon[(i + 1) % n]
            
            # Calculate edge direction and perpendicular
            edge = Point3D(end.x - start.x, end.y - start.y, 0)
            edge_norm = edge.normalized()
            
            # Perpendicular (90 degrees CCW)
            perp = Point3D(-edge_norm.y, edge_norm.x, 0)
            
            # Determine offset direction
            offset = 0.0
            if wall_offset == 'interior':
                # Check which side is interior (toward centroid)
                mid_x = (start.x + end.x) / 2
                mid_y = (start.y + end.y) / 2
                to_centroid = Point3D(centroid_x - mid_x, centroid_y - mid_y, 0)
                
                # Dot product to see if perp points toward centroid
                if perp.x * to_centroid.x + perp.y * to_centroid.y > 0:
                    offset = thickness / 2
                else:
                    offset = -thickness / 2
            elif wall_offset == 'exterior':
                mid_x = (start.x + end.x) / 2
                mid_y = (start.y + end.y) / 2
                to_centroid = Point3D(centroid_x - mid_x, centroid_y - mid_y, 0)
                
                if perp.x * to_centroid.x + perp.y * to_centroid.y > 0:
                    offset = -thickness / 2
                else:
                    offset = thickness / 2
            
            # Apply offset to start and end
            wall_start = Point3D(
                start.x + perp.x * offset,
                start.y + perp.y * offset,
                start.z
            )
            wall_end = Point3D(
                end.x + perp.x * offset,
                end.y + perp.y * offset,
                end.z
            )
            
            walls.append(RoomWallDef(
                start=wall_start,
                end=wall_end,
                height=height,
                thickness=thickness,
                wall_index=i
            ))
        
        return walls
    
    def generate_slab_with_hole(
        self,
        outer_polygon: List[Point3D],
        hole_polygon: List[Point3D],
        thickness: float,
        is_floor: bool = True
    ) -> SlabGeometryResult:
        """
        Generate a floor or ceiling slab with a hole (e.g., for stairwell).
        
        Args:
            outer_polygon: Outer boundary of slab
            hole_polygon: Inner hole boundary (will be cut out)
            thickness: Slab thickness
            is_floor: True for floor slab (extrude down), False for ceiling (extrude up)
        
        Returns:
            SlabGeometryResult with mesh data
        """
        from .triangulation import triangulate_polygon_with_holes
        
        if len(outer_polygon) < 3 or len(hole_polygon) < 3:
            raise ValueError("Polygons must have at least 3 vertices")
        
        # Get Z levels
        base_z = outer_polygon[0].z
        if is_floor:
            top_z = base_z
            bottom_z = base_z - thickness
        else:
            bottom_z = base_z
            top_z = base_z + thickness
        
        # Triangulate polygon with hole
        merged_verts, triangles = triangulate_polygon_with_holes(
            outer_polygon, [hole_polygon], plane='xy'
        )
        
        n = len(merged_verts)
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        # Create top and bottom vertices
        for v in merged_verts:
            vertices.append((v.x, v.y, top_z))
        for v in merged_verts:
            vertices.append((v.x, v.y, bottom_z))
        
        # Top face triangles
        for tri in triangles:
            if is_floor:
                face_vertex_counts.append(3)
                face_vertex_indices.extend([tri[0], tri[1], tri[2]])
                normals.extend([(0, 0, 1)] * 3)
            else:
                face_vertex_counts.append(3)
                face_vertex_indices.extend([tri[0], tri[1], tri[2]])
                normals.extend([(0, 0, 1)] * 3)
            
            for idx in tri:
                uvs.append((merged_verts[idx].x / self._uv_scale,
                           merged_verts[idx].y / self._uv_scale))
        
        # Bottom face triangles (reversed)
        for tri in triangles:
            face_vertex_counts.append(3)
            face_vertex_indices.extend([tri[0] + n, tri[2] + n, tri[1] + n])
            normals.extend([(0, 0, -1)] * 3)
            for idx in [tri[0], tri[2], tri[1]]:
                uvs.append((merged_verts[idx].x / self._uv_scale,
                           merged_verts[idx].y / self._uv_scale))
        
        # Outer edge side faces
        n_outer = len(outer_polygon)
        for i in range(n_outer):
            next_i = (i + 1) % n_outer
            
            face_vertex_counts.append(4)
            face_vertex_indices.extend([i, next_i, next_i + n, i + n])
            
            edge = Point3D(
                outer_polygon[next_i].x - outer_polygon[i].x,
                outer_polygon[next_i].y - outer_polygon[i].y,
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
        
        # Inner hole edge side faces (normals point inward toward hole)
        # Note: hole vertices are after outer vertices in merged_verts
        hole_start_idx = n_outer  # Approximate - depends on bridge insertion
        n_hole = len(hole_polygon)
        
        # For hole edges, normals should point toward the hole (inward)
        for i in range(n_hole):
            # Find actual indices in merged vertices
            # This is approximate - proper implementation would track indices
            outer_idx = n_outer + i + 1  # +1 for bridge vertex
            next_outer_idx = n_outer + ((i + 1) % n_hole) + 1
            
            if outer_idx < n and next_outer_idx < n:
                face_vertex_counts.append(4)
                # Reversed winding for inward-facing normals
                face_vertex_indices.extend([
                    outer_idx, outer_idx + n, 
                    next_outer_idx + n, next_outer_idx
                ])
                
                edge = Point3D(
                    hole_polygon[(i + 1) % n_hole].x - hole_polygon[i].x,
                    hole_polygon[(i + 1) % n_hole].y - hole_polygon[i].y,
                    0
                )
                # Inward normal (opposite direction)
                normal = Point3D(-edge.y, edge.x, 0).normalized()
                normals.extend([normal.to_tuple()] * 4)
                
                edge_length = edge.length()
                uvs.extend([
                    (0, thickness / self._uv_scale),
                    (0, 0),
                    (edge_length / self._uv_scale, 0),
                    (edge_length / self._uv_scale, thickness / self._uv_scale),
                ])
        
        return SlabGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )


def calculate_room_area(polygon: List[Point3D]) -> float:
    """Calculate the area of a room polygon in square meters"""
    n = len(polygon)
    if n < 3:
        return 0.0
    
    # Shoelace formula
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        area += polygon[i].x * polygon[j].y
        area -= polygon[j].x * polygon[i].y
    
    return abs(area) / 2.0


def calculate_room_perimeter(polygon: List[Point3D]) -> float:
    """Calculate the perimeter of a room polygon in meters"""
    n = len(polygon)
    if n < 2:
        return 0.0
    
    perimeter = 0.0
    for i in range(n):
        j = (i + 1) % n
        dx = polygon[j].x - polygon[i].x
        dy = polygon[j].y - polygon[i].y
        perimeter += math.sqrt(dx * dx + dy * dy)
    
    return perimeter


def offset_polygon(polygon: List[Point3D], offset: float) -> List[Point3D]:
    """
    Offset a polygon inward (negative) or outward (positive).
    
    Simple implementation - does not handle self-intersections.
    
    Args:
        polygon: Original polygon vertices
        offset: Offset distance (positive = outward, negative = inward)
    
    Returns:
        Offset polygon vertices
    """
    n = len(polygon)
    if n < 3:
        return polygon
    
    result = []
    
    for i in range(n):
        prev_i = (i - 1) % n
        next_i = (i + 1) % n
        
        # Calculate edge vectors
        edge1 = Point3D(
            polygon[i].x - polygon[prev_i].x,
            polygon[i].y - polygon[prev_i].y,
            0
        ).normalized()
        edge2 = Point3D(
            polygon[next_i].x - polygon[i].x,
            polygon[next_i].y - polygon[i].y,
            0
        ).normalized()
        
        # Calculate perpendiculars (pointing outward for CCW polygon)
        perp1 = Point3D(-edge1.y, edge1.x, 0)
        perp2 = Point3D(-edge2.y, edge2.x, 0)
        
        # Average perpendicular for corner
        avg_perp = Point3D(
            (perp1.x + perp2.x) / 2,
            (perp1.y + perp2.y) / 2,
            0
        )
        
        # Normalize and handle sharp corners
        length = avg_perp.length()
        if length < 0.001:
            avg_perp = perp1
        else:
            # Scale to maintain proper offset at corners
            scale = 1.0 / max(length, 0.5)  # Limit scale for very sharp corners
            avg_perp = Point3D(avg_perp.x * scale, avg_perp.y * scale, 0)
        
        # Apply offset
        result.append(Point3D(
            polygon[i].x + avg_perp.x * offset,
            polygon[i].y + avg_perp.y * offset,
            polygon[i].z
        ))
    
    return result

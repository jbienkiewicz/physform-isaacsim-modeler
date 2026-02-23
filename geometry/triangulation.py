"""
Polygon triangulation algorithms for PhysForm geometry generation.

Implements ear clipping for simple polygons and handles polygons with holes.
All coordinates in METERS.
"""

from typing import List, Tuple, Optional
from dataclasses import dataclass
import math


@dataclass
class Point2D:
    """2D point for triangulation calculations"""
    x: float
    y: float
    
    def __sub__(self, other: 'Point2D') -> 'Point2D':
        return Point2D(self.x - other.x, self.y - other.y)
    
    def __add__(self, other: 'Point2D') -> 'Point2D':
        return Point2D(self.x + other.x, self.y + other.y)


@dataclass
class Point3D:
    """3D point for geometry generation"""
    x: float
    y: float
    z: float
    
    def to_2d(self, plane: str = 'xy') -> Point2D:
        """Project to 2D plane"""
        if plane == 'xy':
            return Point2D(self.x, self.y)
        elif plane == 'xz':
            return Point2D(self.x, self.z)
        elif plane == 'yz':
            return Point2D(self.y, self.z)
        raise ValueError(f"Unknown plane: {plane}")
    
    def __sub__(self, other: 'Point3D') -> 'Point3D':
        return Point3D(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __add__(self, other: 'Point3D') -> 'Point3D':
        return Point3D(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def cross(self, other: 'Point3D') -> 'Point3D':
        """Cross product"""
        return Point3D(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )
    
    def dot(self, other: 'Point3D') -> float:
        """Dot product"""
        return self.x * other.x + self.y * other.y + self.z * other.z
    
    def length(self) -> float:
        """Vector length"""
        return math.sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)
    
    def normalized(self) -> 'Point3D':
        """Return normalized vector"""
        length = self.length()
        if length < 1e-10:
            return Point3D(0, 0, 0)
        return Point3D(self.x / length, self.y / length, self.z / length)
    
    def scale(self, factor: float) -> 'Point3D':
        """Scale vector"""
        return Point3D(self.x * factor, self.y * factor, self.z * factor)
    
    def to_tuple(self) -> Tuple[float, float, float]:
        """Convert to tuple for USD"""
        return (self.x, self.y, self.z)


def cross_2d(o: Point2D, a: Point2D, b: Point2D) -> float:
    """
    2D cross product of vectors OA and OB.
    Positive if counter-clockwise, negative if clockwise.
    """
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)


def is_convex(prev: Point2D, curr: Point2D, next: Point2D, ccw: bool = True) -> bool:
    """Check if vertex at curr is convex (exterior angle < 180)"""
    cross = cross_2d(prev, curr, next)
    return cross > 0 if ccw else cross < 0


def point_in_triangle(p: Point2D, a: Point2D, b: Point2D, c: Point2D) -> bool:
    """Check if point p is inside triangle ABC using barycentric coordinates"""
    def sign(p1: Point2D, p2: Point2D, p3: Point2D) -> float:
        return (p1.x - p3.x) * (p2.y - p3.y) - (p2.x - p3.x) * (p1.y - p3.y)
    
    d1 = sign(p, a, b)
    d2 = sign(p, b, c)
    d3 = sign(p, c, a)
    
    has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    
    return not (has_neg and has_pos)


def polygon_area_2d(vertices: List[Point2D]) -> float:
    """Calculate signed area of polygon (positive = CCW, negative = CW)"""
    n = len(vertices)
    if n < 3:
        return 0.0
    
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        area += vertices[i].x * vertices[j].y
        area -= vertices[j].x * vertices[i].y
    
    return area / 2.0


def is_ccw(vertices: List[Point2D]) -> bool:
    """Check if polygon vertices are in counter-clockwise order"""
    return polygon_area_2d(vertices) > 0


def ensure_ccw(vertices: List[Point2D]) -> List[Point2D]:
    """Ensure polygon is in counter-clockwise order"""
    if is_ccw(vertices):
        return vertices
    return list(reversed(vertices))


def is_ear(vertices: List[Point2D], prev_idx: int, curr_idx: int, next_idx: int, 
           reflex_vertices: set, ccw: bool = True) -> bool:
    """
    Check if vertex at curr_idx forms an ear.
    An ear is a convex vertex where no reflex vertices are inside the triangle.
    """
    prev = vertices[prev_idx]
    curr = vertices[curr_idx]
    next = vertices[next_idx]
    
    # Must be convex
    if not is_convex(prev, curr, next, ccw):
        return False
    
    # Check that no reflex vertices are inside this triangle
    for idx in reflex_vertices:
        if idx in (prev_idx, curr_idx, next_idx):
            continue
        if point_in_triangle(vertices[idx], prev, curr, next):
            return False
    
    return True


def triangulate_polygon(vertices: List[Point3D], plane: str = 'xy') -> List[Tuple[int, int, int]]:
    """
    Triangulate a simple polygon using ear clipping algorithm.
    
    Args:
        vertices: List of 3D vertices defining the polygon (in order)
        plane: Projection plane for triangulation ('xy', 'xz', 'yz')
    
    Returns:
        List of triangle indices (tuples of 3 vertex indices)
    """
    if len(vertices) < 3:
        return []
    
    if len(vertices) == 3:
        return [(0, 1, 2)]
    
    # Project to 2D for triangulation
    vertices_2d = [v.to_2d(plane) for v in vertices]
    
    # Ensure CCW winding
    ccw = is_ccw(vertices_2d)
    
    # Build index list (we'll remove ears as we go)
    indices = list(range(len(vertices_2d)))
    triangles = []
    
    # Find initial reflex vertices
    reflex_vertices = set()
    for i in range(len(indices)):
        prev_idx = indices[i - 1]
        curr_idx = indices[i]
        next_idx = indices[(i + 1) % len(indices)]
        
        if not is_convex(vertices_2d[prev_idx], vertices_2d[curr_idx], 
                         vertices_2d[next_idx], ccw):
            reflex_vertices.add(curr_idx)
    
    # Ear clipping loop
    safety_counter = len(vertices) * len(vertices)  # Prevent infinite loop
    
    while len(indices) > 3 and safety_counter > 0:
        safety_counter -= 1
        ear_found = False
        
        for i in range(len(indices)):
            prev_i = i - 1
            next_i = (i + 1) % len(indices)
            
            prev_idx = indices[prev_i]
            curr_idx = indices[i]
            next_idx = indices[next_i]
            
            if is_ear(vertices_2d, prev_idx, curr_idx, next_idx, reflex_vertices, ccw):
                # Add triangle
                triangles.append((prev_idx, curr_idx, next_idx))
                
                # Remove ear vertex
                indices.pop(i)
                reflex_vertices.discard(curr_idx)
                
                # Update reflex status of neighbors
                if len(indices) >= 3:
                    # Check previous vertex
                    new_prev_i = (prev_i) % len(indices)
                    if new_prev_i < 0:
                        new_prev_i += len(indices)
                    new_prev_idx = indices[new_prev_i]
                    new_prev_prev_idx = indices[new_prev_i - 1]
                    new_prev_next_idx = indices[(new_prev_i + 1) % len(indices)]
                    
                    if is_convex(vertices_2d[new_prev_prev_idx], vertices_2d[new_prev_idx],
                                 vertices_2d[new_prev_next_idx], ccw):
                        reflex_vertices.discard(new_prev_idx)
                    else:
                        reflex_vertices.add(new_prev_idx)
                
                ear_found = True
                break
        
        if not ear_found:
            # Degenerate polygon - fall back to fan triangulation
            break
    
    # Handle remaining triangle
    if len(indices) == 3:
        triangles.append((indices[0], indices[1], indices[2]))
    elif len(indices) > 3:
        # Fallback: simple fan triangulation for remaining vertices
        for i in range(1, len(indices) - 1):
            triangles.append((indices[0], indices[i], indices[i + 1]))
    
    return triangles


def triangulate_polygon_with_holes(
    outer: List[Point3D], 
    holes: List[List[Point3D]],
    plane: str = 'xy'
) -> Tuple[List[Point3D], List[Tuple[int, int, int]]]:
    """
    Triangulate a polygon with holes.
    
    Uses bridge edge technique to convert polygon with holes into simple polygon.
    
    Args:
        outer: Outer boundary vertices (CCW)
        holes: List of hole boundaries (each CW)
        plane: Projection plane
    
    Returns:
        Tuple of (merged vertices list, triangle indices)
    """
    if not holes:
        return (outer, triangulate_polygon(outer, plane))
    
    # Project to 2D
    outer_2d = [v.to_2d(plane) for v in outer]
    holes_2d = [[v.to_2d(plane) for v in hole] for hole in holes]
    
    # Ensure correct winding
    if not is_ccw(outer_2d):
        outer = list(reversed(outer))
        outer_2d = list(reversed(outer_2d))
    
    # Process holes - ensure CW winding (opposite to outer)
    for i, hole_2d in enumerate(holes_2d):
        if is_ccw(hole_2d):
            holes[i] = list(reversed(holes[i]))
            holes_2d[i] = list(reversed(holes_2d[i]))
    
    # Sort holes by rightmost x-coordinate (descending)
    hole_data = []
    for i, hole_2d in enumerate(holes_2d):
        rightmost_idx = max(range(len(hole_2d)), key=lambda j: hole_2d[j].x)
        hole_data.append({
            'index': i,
            'vertices_3d': holes[i],
            'vertices_2d': hole_2d,
            'rightmost_idx': rightmost_idx,
            'rightmost_x': hole_2d[rightmost_idx].x
        })
    
    hole_data.sort(key=lambda h: -h['rightmost_x'])
    
    # Merge holes into outer polygon one by one
    merged_vertices_3d = list(outer)
    merged_vertices_2d = list(outer_2d)
    
    for hole in hole_data:
        # Find the rightmost point of the hole
        hole_point_idx = hole['rightmost_idx']
        hole_point = hole['vertices_2d'][hole_point_idx]
        
        # Find visible vertex on merged polygon
        best_outer_idx = None
        best_dist = float('inf')
        
        for i, outer_pt in enumerate(merged_vertices_2d):
            # Check if this outer vertex is visible from hole point
            if outer_pt.x >= hole_point.x:
                dist = math.sqrt((outer_pt.x - hole_point.x) ** 2 + 
                                 (outer_pt.y - hole_point.y) ** 2)
                if dist < best_dist:
                    # Simple visibility check (can be improved)
                    best_dist = dist
                    best_outer_idx = i
        
        if best_outer_idx is None:
            # Fallback to closest vertex
            best_outer_idx = min(range(len(merged_vertices_2d)),
                                 key=lambda i: math.sqrt(
                                     (merged_vertices_2d[i].x - hole_point.x) ** 2 +
                                     (merged_vertices_2d[i].y - hole_point.y) ** 2))
        
        # Create bridge: insert hole vertices into merged polygon
        # Order: outer[0:best+1] + hole[rightmost:] + hole[:rightmost+1] + outer[best:]
        hole_3d = hole['vertices_3d']
        hole_2d = hole['vertices_2d']
        n_hole = len(hole_3d)
        
        # Reorder hole to start from rightmost
        reordered_hole_3d = hole_3d[hole_point_idx:] + hole_3d[:hole_point_idx + 1]
        reordered_hole_2d = hole_2d[hole_point_idx:] + hole_2d[:hole_point_idx + 1]
        
        # Insert into merged polygon
        new_merged_3d = (merged_vertices_3d[:best_outer_idx + 1] + 
                         reordered_hole_3d +
                         merged_vertices_3d[best_outer_idx:])
        new_merged_2d = (merged_vertices_2d[:best_outer_idx + 1] +
                         reordered_hole_2d +
                         merged_vertices_2d[best_outer_idx:])
        
        merged_vertices_3d = new_merged_3d
        merged_vertices_2d = new_merged_2d
    
    # Triangulate merged simple polygon
    triangles = triangulate_polygon(merged_vertices_3d, plane)
    
    return (merged_vertices_3d, triangles)


def triangulate_quad(v0: int, v1: int, v2: int, v3: int) -> List[Tuple[int, int, int]]:
    """
    Triangulate a quad into two triangles.
    Vertices should be in order (either CW or CCW).
    """
    return [(v0, v1, v2), (v0, v2, v3)]


def create_box_triangulation() -> List[Tuple[int, int, int]]:
    """
    Returns triangle indices for a unit box (8 vertices).
    
    Vertex order:
    0: (-0.5, -0.5, 0)    4: (-0.5, -0.5, 1)
    1: ( 0.5, -0.5, 0)    5: ( 0.5, -0.5, 1)
    2: ( 0.5,  0.5, 0)    6: ( 0.5,  0.5, 1)
    3: (-0.5,  0.5, 0)    7: (-0.5,  0.5, 1)
    """
    triangles = []
    
    # Bottom face (Z = 0)
    triangles.extend([(0, 2, 1), (0, 3, 2)])
    
    # Top face (Z = 1)
    triangles.extend([(4, 5, 6), (4, 6, 7)])
    
    # Front face (Y = -0.5)
    triangles.extend([(0, 1, 5), (0, 5, 4)])
    
    # Back face (Y = 0.5)
    triangles.extend([(2, 3, 7), (2, 7, 6)])
    
    # Left face (X = -0.5)
    triangles.extend([(0, 4, 7), (0, 7, 3)])
    
    # Right face (X = 0.5)
    triangles.extend([(1, 2, 6), (1, 6, 5)])
    
    return triangles

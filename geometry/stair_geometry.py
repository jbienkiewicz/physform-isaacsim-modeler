"""
Stair geometry generation for PhysForm.

Generates stair geometry with treads, risers, and stringers.
All dimensions in METERS.
"""

from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from enum import Enum
import math

from .triangulation import Point3D


class StairType(Enum):
    """Types of stairs"""
    STRAIGHT = "straight"
    L_SHAPED = "l_shaped"
    U_SHAPED = "u_shaped"
    SPIRAL = "spiral"


@dataclass
class StairGeometryResult:
    """Result of stair geometry generation"""
    vertices: List[Tuple[float, float, float]]
    face_vertex_counts: List[int]
    face_vertex_indices: List[int]
    normals: List[Tuple[float, float, float]]
    uvs: List[Tuple[float, float]]


@dataclass
class StairParameters:
    """Parameters for stair generation"""
    width: float = 1.0           # Stair width
    floor_height: float = 3.0    # Total rise
    tread_depth: float = 0.28    # Going (horizontal depth)
    riser_height: float = 0.18   # Rise (vertical height)
    nosing: float = 0.025        # Tread overhang
    stringer_width: float = 0.05  # Side stringer width
    include_stringers: bool = True
    include_risers: bool = True


class StairGeometryGenerator:
    """Generates stair geometry"""
    
    def __init__(self, uv_scale: float = 1.0):
        self._uv_scale = uv_scale
    
    def generate_straight_stair(
        self,
        start: Point3D,
        direction: Point3D,
        params: StairParameters
    ) -> StairGeometryResult:
        """
        Generate straight stair with treads and risers.
        
        Args:
            start: Bottom starting point (front edge of first tread)
            direction: Direction stair ascends (normalized)
            params: Stair parameters
        
        Returns:
            StairGeometryResult with mesh data
        """
        # Calculate number of risers
        num_risers = max(1, round(params.floor_height / params.riser_height))
        actual_riser = params.floor_height / num_risers
        num_treads = num_risers  # Same number of treads (landing at top)
        
        dir_norm = direction.normalized()
        perp = Point3D(-dir_norm.y, dir_norm.x, 0)
        half_width = params.width / 2
        
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        vertex_offset = 0
        
        # Generate each step
        for i in range(num_treads):
            step_z = start.z + i * actual_riser
            step_start_x = start.x + i * params.tread_depth * dir_norm.x
            step_start_y = start.y + i * params.tread_depth * dir_norm.y
            
            # Generate tread
            tread_result = self._generate_tread(
                Point3D(step_start_x, step_start_y, step_z + actual_riser),
                dir_norm, perp, params.width, params.tread_depth, 
                params.nosing, 0.04  # 4cm tread thickness
            )
            self._merge_geometry(tread_result, vertex_offset, vertices, 
                               face_vertex_counts, face_vertex_indices, normals, uvs)
            vertex_offset += len(tread_result.vertices)
            
            # Generate riser
            if params.include_risers:
                riser_result = self._generate_riser(
                    Point3D(step_start_x, step_start_y, step_z),
                    dir_norm, perp, params.width, actual_riser, 0.02  # 2cm riser thickness
                )
                self._merge_geometry(riser_result, vertex_offset, vertices,
                                   face_vertex_counts, face_vertex_indices, normals, uvs)
                vertex_offset += len(riser_result.vertices)
        
        # Generate stringers
        if params.include_stringers:
            # Left stringer
            left_stringer = self._generate_stringer(
                Point3D(start.x - perp.x * half_width, 
                       start.y - perp.y * half_width, start.z),
                dir_norm, perp, params, num_risers, actual_riser, side='left'
            )
            self._merge_geometry(left_stringer, vertex_offset, vertices,
                               face_vertex_counts, face_vertex_indices, normals, uvs)
            vertex_offset += len(left_stringer.vertices)
            
            # Right stringer
            right_stringer = self._generate_stringer(
                Point3D(start.x + perp.x * half_width,
                       start.y + perp.y * half_width, start.z),
                dir_norm, perp, params, num_risers, actual_riser, side='right'
            )
            self._merge_geometry(right_stringer, vertex_offset, vertices,
                               face_vertex_counts, face_vertex_indices, normals, uvs)
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_l_stair(
        self,
        start: Point3D,
        landing: Point3D,
        end: Point3D,
        params: StairParameters
    ) -> StairGeometryResult:
        """
        Generate L-shaped stair with landing.
        
        Args:
            start: Bottom starting point
            landing: Landing platform position (corner)
            end: Top ending point
            params: Stair parameters
        
        Returns:
            StairGeometryResult with mesh data
        """
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        vertex_offset = 0
        
        # Calculate heights for each run
        landing_height = (landing.z - start.z) if landing.z > start.z else params.floor_height / 2
        upper_height = params.floor_height - landing_height
        
        # First run direction
        dir1 = Point3D(landing.x - start.x, landing.y - start.y, 0).normalized()
        
        # Second run direction  
        dir2 = Point3D(end.x - landing.x, end.y - landing.y, 0).normalized()
        
        # Generate first flight
        params1 = StairParameters(
            width=params.width,
            floor_height=landing_height,
            tread_depth=params.tread_depth,
            riser_height=params.riser_height,
            nosing=params.nosing,
            stringer_width=params.stringer_width,
            include_stringers=params.include_stringers,
            include_risers=params.include_risers
        )
        
        flight1 = self.generate_straight_stair(start, dir1, params1)
        self._merge_geometry(flight1, vertex_offset, vertices,
                           face_vertex_counts, face_vertex_indices, normals, uvs)
        vertex_offset += len(flight1.vertices)
        
        # Generate landing platform
        landing_platform = self._generate_landing(
            landing, dir1, dir2, params.width, params.width, 0.1  # 10cm thick landing
        )
        self._merge_geometry(landing_platform, vertex_offset, vertices,
                           face_vertex_counts, face_vertex_indices, normals, uvs)
        vertex_offset += len(landing_platform.vertices)
        
        # Adjust landing position for second flight start
        landing_start = Point3D(
            landing.x + dir2.x * params.width,
            landing.y + dir2.y * params.width,
            start.z + landing_height
        )
        
        # Generate second flight
        params2 = StairParameters(
            width=params.width,
            floor_height=upper_height,
            tread_depth=params.tread_depth,
            riser_height=params.riser_height,
            nosing=params.nosing,
            stringer_width=params.stringer_width,
            include_stringers=params.include_stringers,
            include_risers=params.include_risers
        )
        
        flight2 = self.generate_straight_stair(landing_start, dir2, params2)
        self._merge_geometry(flight2, vertex_offset, vertices,
                           face_vertex_counts, face_vertex_indices, normals, uvs)
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def generate_u_stair(
        self,
        start: Point3D,
        end: Point3D,
        params: StairParameters,
        landing_depth: float = 1.0
    ) -> StairGeometryResult:
        """
        Generate U-shaped stair with landing (180-degree turn).
        
        Args:
            start: Bottom starting point
            end: Top ending point (usually directly above start)
            params: Stair parameters
            landing_depth: Depth of the landing platform
        
        Returns:
            StairGeometryResult with mesh data
        """
        vertices = []
        face_vertex_counts = []
        face_vertex_indices = []
        normals = []
        uvs = []
        
        vertex_offset = 0
        
        # Direction from start toward where landing will be
        main_dir = Point3D(end.x - start.x, end.y - start.y, 0)
        if main_dir.length() < 0.01:
            main_dir = Point3D(1, 0, 0)  # Default direction
        main_dir = main_dir.normalized()
        perp = Point3D(-main_dir.y, main_dir.x, 0)
        
        # Calculate run lengths and landing position
        half_height = params.floor_height / 2
        num_risers_per_flight = max(1, round(half_height / params.riser_height))
        run_length = num_risers_per_flight * params.tread_depth
        
        # First flight: goes in +perp direction
        flight1_start = start
        flight1_dir = perp
        
        # Landing position
        landing_pos = Point3D(
            start.x + perp.x * run_length,
            start.y + perp.y * run_length,
            start.z + half_height
        )
        
        # Second flight: goes in -perp direction (back toward start side)
        flight2_start = Point3D(
            landing_pos.x + main_dir.x * (params.width + landing_depth),
            landing_pos.y + main_dir.y * (params.width + landing_depth),
            start.z + half_height
        )
        flight2_dir = Point3D(-perp.x, -perp.y, 0)
        
        # Generate first flight
        params1 = StairParameters(
            width=params.width,
            floor_height=half_height,
            tread_depth=params.tread_depth,
            riser_height=params.riser_height,
            nosing=params.nosing,
            stringer_width=params.stringer_width,
            include_stringers=params.include_stringers,
            include_risers=params.include_risers
        )
        
        flight1 = self.generate_straight_stair(flight1_start, flight1_dir, params1)
        self._merge_geometry(flight1, vertex_offset, vertices,
                           face_vertex_counts, face_vertex_indices, normals, uvs)
        vertex_offset += len(flight1.vertices)
        
        # Generate landing
        landing_width = params.width * 2 + landing_depth
        landing_platform = self._generate_landing(
            landing_pos, flight1_dir, main_dir, 
            params.width, landing_width, 0.1
        )
        self._merge_geometry(landing_platform, vertex_offset, vertices,
                           face_vertex_counts, face_vertex_indices, normals, uvs)
        vertex_offset += len(landing_platform.vertices)
        
        # Generate second flight
        params2 = StairParameters(
            width=params.width,
            floor_height=params.floor_height - half_height,
            tread_depth=params.tread_depth,
            riser_height=params.riser_height,
            nosing=params.nosing,
            stringer_width=params.stringer_width,
            include_stringers=params.include_stringers,
            include_risers=params.include_risers
        )
        
        flight2 = self.generate_straight_stair(flight2_start, flight2_dir, params2)
        self._merge_geometry(flight2, vertex_offset, vertices,
                           face_vertex_counts, face_vertex_indices, normals, uvs)
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _generate_tread(
        self,
        position: Point3D,
        direction: Point3D,
        perp: Point3D,
        width: float,
        depth: float,
        nosing: float,
        thickness: float
    ) -> StairGeometryResult:
        """Generate a single tread"""
        half_w = width / 2
        total_depth = depth + nosing
        
        # 8 vertices for tread box
        vertices = []
        
        # Top surface
        for dz in [0, -thickness]:
            z = position.z + dz
            # Front edge (with nosing)
            vertices.append((
                position.x - nosing * direction.x - half_w * perp.x,
                position.y - nosing * direction.y - half_w * perp.y,
                z
            ))
            vertices.append((
                position.x - nosing * direction.x + half_w * perp.x,
                position.y - nosing * direction.y + half_w * perp.y,
                z
            ))
            # Back edge
            vertices.append((
                position.x + depth * direction.x + half_w * perp.x,
                position.y + depth * direction.y + half_w * perp.y,
                z
            ))
            vertices.append((
                position.x + depth * direction.x - half_w * perp.x,
                position.y + depth * direction.y - half_w * perp.y,
                z
            ))
        
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 1, 2, 3,  # Top
            4, 7, 6, 5,  # Bottom
            0, 4, 5, 1,  # Front
            2, 6, 7, 3,  # Back
            0, 3, 7, 4,  # Left
            1, 5, 6, 2,  # Right
        ]
        
        normals = [
            (0, 0, 1)] * 4 + [
            (0, 0, -1)] * 4 + [
            (-direction.x, -direction.y, 0)] * 4 + [
            (direction.x, direction.y, 0)] * 4 + [
            (-perp.x, -perp.y, 0)] * 4 + [
            (perp.x, perp.y, 0)] * 4
        ]
        
        # Simple UVs
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] * 6
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _generate_riser(
        self,
        position: Point3D,
        direction: Point3D,
        perp: Point3D,
        width: float,
        height: float,
        thickness: float
    ) -> StairGeometryResult:
        """Generate a single riser"""
        half_w = width / 2
        half_t = thickness / 2
        
        vertices = []
        for dz in [0, height]:
            z = position.z + dz
            for dt in [-half_t, half_t]:
                vertices.append((
                    position.x + dt * direction.x - half_w * perp.x,
                    position.y + dt * direction.y - half_w * perp.y,
                    z
                ))
                vertices.append((
                    position.x + dt * direction.x + half_w * perp.x,
                    position.y + dt * direction.y + half_w * perp.y,
                    z
                ))
        
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 1, 3, 2,  # Front
            4, 6, 7, 5,  # Back
            0, 2, 6, 4,  # Left
            1, 5, 7, 3,  # Right
            0, 4, 5, 1,  # Bottom
            2, 3, 7, 6,  # Top
        ]
        
        normals = [
            (-direction.x, -direction.y, 0)] * 4 + [
            (direction.x, direction.y, 0)] * 4 + [
            (-perp.x, -perp.y, 0)] * 4 + [
            (perp.x, perp.y, 0)] * 4 + [
            (0, 0, -1)] * 4 + [
            (0, 0, 1)] * 4
        ]
        
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] * 6
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _generate_stringer(
        self,
        start: Point3D,
        direction: Point3D,
        perp: Point3D,
        params: StairParameters,
        num_risers: int,
        actual_riser: float,
        side: str
    ) -> StairGeometryResult:
        """Generate a side stringer (simplified as angled box)"""
        total_run = num_risers * params.tread_depth
        total_rise = num_risers * actual_riser
        
        # Stringer is a parallelogram shape
        stringer_w = params.stringer_width
        stringer_depth = 0.2  # 20cm deep stringer
        
        # Calculate angle
        angle = math.atan2(total_rise, total_run)
        
        # Generate simplified box stringer
        vertices = []
        
        # Bottom corners
        vertices.append((start.x, start.y, start.z))
        vertices.append((start.x + total_run * direction.x, 
                        start.y + total_run * direction.y,
                        start.z + total_rise))
        
        # Offset for width
        offset_dir = perp if side == 'left' else Point3D(-perp.x, -perp.y, 0)
        
        for i in range(len(vertices)):
            v = vertices[i]
            vertices.append((
                v[0] + offset_dir.x * stringer_w,
                v[1] + offset_dir.y * stringer_w,
                v[2]
            ))
        
        # Add bottom depth
        for i in range(4):
            v = vertices[i]
            vertices.append((v[0], v[1], v[2] - stringer_depth))
        
        # Simple box faces (approximate)
        face_vertex_counts = [4, 4, 4, 4]
        face_vertex_indices = [
            0, 1, 3, 2,  # Outer face
            4, 6, 7, 5,  # Inner face
            0, 2, 6, 4,  # End
            1, 5, 7, 3,  # End
        ]
        
        normals = [(0, 0, 1)] * 16
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] * 4
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _generate_landing(
        self,
        position: Point3D,
        incoming_dir: Point3D,
        outgoing_dir: Point3D,
        width: float,
        depth: float,
        thickness: float
    ) -> StairGeometryResult:
        """Generate a landing platform"""
        half_w = width / 2
        half_d = depth / 2
        
        # Simple rectangular platform
        perp = Point3D(-incoming_dir.y, incoming_dir.x, 0)
        
        vertices = []
        # Top surface
        vertices.extend([
            (position.x - half_d * incoming_dir.x - half_w * perp.x,
             position.y - half_d * incoming_dir.y - half_w * perp.y,
             position.z),
            (position.x - half_d * incoming_dir.x + half_w * perp.x,
             position.y - half_d * incoming_dir.y + half_w * perp.y,
             position.z),
            (position.x + half_d * incoming_dir.x + half_w * perp.x,
             position.y + half_d * incoming_dir.y + half_w * perp.y,
             position.z),
            (position.x + half_d * incoming_dir.x - half_w * perp.x,
             position.y + half_d * incoming_dir.y - half_w * perp.y,
             position.z),
        ])
        
        # Bottom surface
        for v in vertices[:4]:
            vertices.append((v[0], v[1], v[2] - thickness))
        
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            0, 1, 2, 3,  # Top
            4, 7, 6, 5,  # Bottom
            0, 4, 5, 1,  # Side 1
            1, 5, 6, 2,  # Side 2
            2, 6, 7, 3,  # Side 3
            3, 7, 4, 0,  # Side 4
        ]
        
        normals = [
            (0, 0, 1)] * 4 + [
            (0, 0, -1)] * 4 + [
            (0, 0, 0)] * 16  # Simplified
        ]
        
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] * 6
        
        return StairGeometryResult(
            vertices=vertices,
            face_vertex_counts=face_vertex_counts,
            face_vertex_indices=face_vertex_indices,
            normals=normals,
            uvs=uvs
        )
    
    def _merge_geometry(
        self,
        source: StairGeometryResult,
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

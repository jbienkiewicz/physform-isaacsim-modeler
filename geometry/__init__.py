"""
PhysForm Building Modeler - Geometry Generation

USD prim creation and physics attribute management.
"""

from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass
import math

from ..core import (
    Point3D, BoundingBox, Wall, Room, Slab, Opening, Stair, Roof, Floor, Building,
    PhysicsProperties, Assembly
)


# Physics attribute namespace for PhysForm properties
PHYSFORM_NS = "physform"


@dataclass
class MeshData:
    """Mesh geometry data"""
    points: List[Tuple[float, float, float]]
    face_vertex_counts: List[int]
    face_vertex_indices: List[int]
    normals: Optional[List[Tuple[float, float, float]]] = None
    uvs: Optional[List[Tuple[float, float]]] = None


class GeometryGenerator:
    """Generates mesh geometry for building elements"""
    
    @staticmethod
    def generate_wall_mesh(wall: Wall) -> MeshData:
        """Generate mesh for a wall with openings cut out"""
        # Wall dimensions
        length = wall.length
        height = wall.height
        thickness = wall.thickness
        
        # Wall direction and normal
        dx = (wall.end.x - wall.start.x) / length if length > 0 else 1
        dy = (wall.end.y - wall.start.y) / length if length > 0 else 0
        nx, ny = -dy, dx  # Normal
        
        half_t = thickness / 2
        
        # Base points (8 corners of wall box without openings)
        # We'll build this with openings subtracted
        
        if not wall.openings:
            # Simple box
            return GeometryGenerator._generate_box(
                wall.start.x - nx * half_t, wall.start.y - ny * half_t, wall.start.z,
                length, thickness, height, dx, dy
            )
        
        # Complex wall with openings - generate with cutouts
        # For simplicity, generate front and back faces with holes
        points = []
        face_vertex_counts = []
        face_vertex_indices = []
        
        # Sort openings by position
        sorted_openings = sorted(wall.openings, key=lambda o: o.position)
        
        # Generate wall segments between openings
        # This is a simplified approach - full implementation would use CSG
        
        # For now, generate solid sections
        current_pos = 0.0
        sections = []
        
        for opening in sorted_openings:
            # Section before opening
            open_start = opening.position * length - opening.width / 2
            open_end = opening.position * length + opening.width / 2
            
            if open_start > current_pos:
                # Solid section
                sections.append((current_pos, open_start, 0, height))
            
            # Section below opening
            if opening.sill_height > 0:
                sections.append((open_start, open_end, 0, opening.sill_height))
            
            # Section above opening
            opening_top = opening.sill_height + opening.height
            if opening_top < height:
                sections.append((open_start, open_end, opening_top, height))
            
            current_pos = open_end
        
        # Final section after last opening
        if current_pos < length:
            sections.append((current_pos, length, 0, height))
        
        # Generate mesh for each section
        idx_offset = 0
        for start_x, end_x, start_z, end_z in sections:
            section_length = end_x - start_x
            section_height = end_z - start_z
            
            # Calculate world position
            sx = wall.start.x + dx * start_x - nx * half_t
            sy = wall.start.y + dy * start_x - ny * half_t
            sz = wall.start.z + start_z
            
            box = GeometryGenerator._generate_box(
                sx, sy, sz,
                section_length, thickness, section_height,
                dx, dy
            )
            
            # Offset indices
            for count in box.face_vertex_counts:
                face_vertex_counts.append(count)
            for idx in box.face_vertex_indices:
                face_vertex_indices.append(idx + idx_offset)
            
            points.extend(box.points)
            idx_offset += len(box.points)
        
        return MeshData(points, face_vertex_counts, face_vertex_indices)
    
    @staticmethod
    def _generate_box(x: float, y: float, z: float,
                      length: float, width: float, height: float,
                      dx: float = 1.0, dy: float = 0.0) -> MeshData:
        """Generate a box mesh with orientation"""
        # Normal perpendicular to direction
        nx, ny = -dy, dx
        
        # 8 corners
        points = [
            # Bottom face
            (x, y, z),
            (x + dx * length, y + dy * length, z),
            (x + dx * length + nx * width, y + dy * length + ny * width, z),
            (x + nx * width, y + ny * width, z),
            # Top face
            (x, y, z + height),
            (x + dx * length, y + dy * length, z + height),
            (x + dx * length + nx * width, y + dy * length + ny * width, z + height),
            (x + nx * width, y + ny * width, z + height),
        ]
        
        # 6 faces, each with 4 vertices
        face_vertex_counts = [4, 4, 4, 4, 4, 4]
        face_vertex_indices = [
            # Bottom
            0, 3, 2, 1,
            # Top
            4, 5, 6, 7,
            # Front
            0, 1, 5, 4,
            # Back
            2, 3, 7, 6,
            # Left
            0, 4, 7, 3,
            # Right
            1, 2, 6, 5,
        ]
        
        return MeshData(points, face_vertex_counts, face_vertex_indices)
    
    @staticmethod
    def generate_slab_mesh(slab: Slab) -> MeshData:
        """Generate mesh for a floor/ceiling slab"""
        if len(slab.polygon) < 3:
            return MeshData([], [], [])
        
        # Triangulate polygon using ear clipping (simplified)
        points = []
        face_vertex_counts = []
        face_vertex_indices = []
        
        # Add top and bottom faces
        n = len(slab.polygon)
        z_bottom = slab.z_offset
        z_top = slab.z_offset + slab.thickness
        
        # Bottom vertices
        for p in slab.polygon:
            points.append((p.x, p.y, z_bottom))
        
        # Top vertices
        for p in slab.polygon:
            points.append((p.x, p.y, z_top))
        
        # Triangulate top and bottom (simple fan triangulation)
        for i in range(1, n - 1):
            # Bottom face (reversed winding)
            face_vertex_counts.append(3)
            face_vertex_indices.extend([0, i + 1, i])
            
            # Top face
            face_vertex_counts.append(3)
            face_vertex_indices.extend([n, n + i, n + i + 1])
        
        # Side faces
        for i in range(n):
            next_i = (i + 1) % n
            face_vertex_counts.append(4)
            face_vertex_indices.extend([
                i, next_i, n + next_i, n + i
            ])
        
        return MeshData(points, face_vertex_counts, face_vertex_indices)
    
    @staticmethod
    def generate_stair_mesh(stair: Stair) -> MeshData:
        """Generate mesh for a staircase"""
        points = []
        face_vertex_counts = []
        face_vertex_indices = []
        
        num_steps = stair.num_steps
        
        # Direction from start to end (horizontal projection)
        dx = stair.end.x - stair.start.x
        dy = stair.end.y - stair.start.y
        horizontal_dist = math.sqrt(dx*dx + dy*dy)
        
        if horizontal_dist > 0:
            dx /= horizontal_dist
            dy /= horizontal_dist
        else:
            dx, dy = 1.0, 0.0
        
        # Perpendicular for width
        px, py = -dy, dx
        half_width = stair.width / 2
        
        idx_offset = 0
        
        for step in range(num_steps):
            # Step geometry
            step_x = stair.start.x + dx * step * stair.run
            step_y = stair.start.y + dy * step * stair.run
            step_z = stair.start.z + step * stair.rise
            
            # Tread box
            tread = GeometryGenerator._generate_box(
                step_x - px * half_width,
                step_y - py * half_width,
                step_z,
                stair.run, stair.width, 0.03,  # 3cm tread thickness
                dx, dy
            )
            
            for count in tread.face_vertex_counts:
                face_vertex_counts.append(count)
            for idx in tread.face_vertex_indices:
                face_vertex_indices.append(idx + idx_offset)
            points.extend(tread.points)
            idx_offset += len(tread.points)
            
            # Riser box
            riser = GeometryGenerator._generate_box(
                step_x - px * half_width,
                step_y - py * half_width,
                step_z - stair.rise,
                0.02, stair.width, stair.rise,  # 2cm riser thickness
                dx, dy
            )
            
            for count in riser.face_vertex_counts:
                face_vertex_counts.append(count)
            for idx in riser.face_vertex_indices:
                face_vertex_indices.append(idx + idx_offset)
            points.extend(riser.points)
            idx_offset += len(riser.points)
        
        return MeshData(points, face_vertex_counts, face_vertex_indices)
    
    @staticmethod
    def generate_opening_mesh(opening: Opening, wall: Wall) -> MeshData:
        """Generate mesh for a door or window frame"""
        # Frame dimensions
        frame_thickness = 0.05
        frame_depth = wall.thickness
        
        pos = opening.position * wall.length
        width = opening.width
        height = opening.height
        sill = opening.sill_height
        
        # Wall direction
        dx = wall.direction.x
        dy = wall.direction.y
        nx, ny = -dy, dx
        
        # Opening center
        cx = wall.start.x + dx * pos
        cy = wall.start.y + dy * pos
        cz = wall.start.z + sill
        
        # For now, return empty - frame is complex geometry
        # Full implementation would generate frame profile
        return MeshData([], [], [])


class PhysicsAttributeManager:
    """Manages physics attributes on USD prims"""
    
    # Attribute names for the 11 physics channels
    PHYSICS_ATTRS = [
        "relative_permittivity",
        "conductivity",
        "rf_absorption_db_per_m",
        "thermal_conductivity",
        "specific_heat",
        "thermal_mass",
        "sound_absorption_coeff",
        "sound_transmission_class",
        "density",
        "youngs_modulus",
        "poissons_ratio",
    ]
    
    @staticmethod
    def apply_physics_to_prim(prim, physics: PhysicsProperties):
        """Apply physics properties to a USD prim as custom attributes"""
        # In actual USD, would use: prim.CreateAttribute(...)
        # This is the interface definition
        attrs = {
            "relative_permittivity": physics.relative_permittivity,
            "conductivity": physics.conductivity,
            "rf_absorption_db_per_m": physics.rf_absorption_db_per_m,
            "thermal_conductivity": physics.thermal_conductivity,
            "specific_heat": physics.specific_heat,
            "thermal_mass": physics.thermal_mass,
            "sound_absorption_coeff": physics.sound_absorption_coeff,
            "sound_transmission_class": physics.sound_transmission_class,
            "density": physics.density,
            "youngs_modulus": physics.youngs_modulus,
            "poissons_ratio": physics.poissons_ratio,
        }
        return attrs
    
    @staticmethod
    def apply_assembly_to_prim(prim, assembly: Assembly):
        """Apply assembly info including all layer physics"""
        # Store effective (weighted) physics
        effective = assembly.get_effective_physics()
        attrs = PhysicsAttributeManager.apply_physics_to_prim(prim, effective)
        
        # Also store layer info
        attrs["assembly_name"] = assembly.name
        attrs["assembly_thickness"] = assembly.total_thickness
        attrs["layer_count"] = len(assembly.layers)
        
        return attrs
    
    @staticmethod
    def get_physics_from_prim(prim) -> Optional[PhysicsProperties]:
        """Read physics properties from a USD prim"""
        # Would read from prim attributes
        # Stub for interface
        return None


class PrimFactory:
    """Factory for creating USD prims with geometry and physics"""
    
    def __init__(self, stage=None):
        """Initialize with optional USD stage"""
        self._stage = stage
        self._geometry_gen = GeometryGenerator()
        self._physics_mgr = PhysicsAttributeManager()
    
    def set_stage(self, stage):
        """Set the USD stage"""
        self._stage = stage
    
    def create_building_hierarchy(self, building: Building, root_path: str = "/World/Building") -> str:
        """Create USD hierarchy for a building"""
        # Would create:
        # /World/Building
        #   /Floor_0
        #     /Rooms
        #       /Room_0
        #         /Walls
        #           /Wall_0
        #           /Wall_1
        #         /Floor
        #         /Ceiling
        #     /Stairs
        #   /Floor_1
        #   ...
        
        building.prim_path = root_path
        
        for floor in building.floors:
            floor_path = f"{root_path}/Floor_{floor.level}"
            floor.prim_path = floor_path
            
            for i, room in enumerate(floor.rooms):
                room_path = f"{floor_path}/Rooms/Room_{i}"
                room.prim_path = room_path
                
                for j, wall in enumerate(room.walls):
                    wall.prim_path = f"{room_path}/Walls/Wall_{j}"
                
                if room.floor_slab:
                    room.floor_slab.prim_path = f"{room_path}/Floor"
                if room.ceiling_slab:
                    room.ceiling_slab.prim_path = f"{room_path}/Ceiling"
            
            for i, stair in enumerate(floor.stairs):
                stair.prim_path = f"{floor_path}/Stairs/Stair_{i}"
        
        return root_path
    
    def create_wall(self, wall: Wall, parent_path: str) -> str:
        """Create a wall USD prim with mesh and physics"""
        if not self._stage:
            raise RuntimeError("No USD stage set")
        
        mesh_data = self._geometry_gen.generate_wall_mesh(wall)
        
        # Create mesh prim
        wall_path = f"{parent_path}/Wall_{wall.id[:8]}"
        wall.prim_path = wall_path
        
        # Apply physics from assembly
        if wall.assembly:
            physics_attrs = self._physics_mgr.apply_assembly_to_prim(None, wall.assembly)
        
        return wall_path
    
    def create_slab(self, slab: Slab, parent_path: str) -> str:
        """Create a floor/ceiling USD prim"""
        if not self._stage:
            raise RuntimeError("No USD stage set")
        
        mesh_data = self._geometry_gen.generate_slab_mesh(slab)
        
        slab_type = "Floor" if slab.is_floor else "Ceiling"
        slab_path = f"{parent_path}/{slab_type}_{slab.id[:8]}"
        slab.prim_path = slab_path
        
        if slab.assembly:
            physics_attrs = self._physics_mgr.apply_assembly_to_prim(None, slab.assembly)
        
        return slab_path
    
    def create_stair(self, stair: Stair, parent_path: str) -> str:
        """Create a staircase USD prim"""
        if not self._stage:
            raise RuntimeError("No USD stage set")
        
        mesh_data = self._geometry_gen.generate_stair_mesh(stair)
        
        stair_path = f"{parent_path}/Stair_{stair.id[:8]}"
        stair.prim_path = stair_path
        
        if stair.assembly:
            physics_attrs = self._physics_mgr.apply_assembly_to_prim(None, stair.assembly)
        
        return stair_path
    
    def create_opening(self, opening: Opening, wall: Wall, wall_path: str) -> str:
        """Create a door/window opening in a wall"""
        if not self._stage:
            raise RuntimeError("No USD stage set")
        
        # Create opening reference
        opening_type = "Door" if opening.is_door else "Window"
        opening_path = f"{wall_path}/{opening_type}_{opening.id[:8]}"
        opening.prim_path = opening_path
        
        return opening_path


class USDStageManager:
    """Manages USD stage setup and utilities"""
    
    @staticmethod
    def setup_stage(stage):
        """Configure stage with proper axis and units"""
        # In real USD:
        # UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
        # UsdGeom.SetStageMetersPerUnit(stage, 1.0)
        pass
    
    @staticmethod
    def create_physics_schema(stage):
        """Create custom physics attribute schema"""
        # Define the physform physics schema
        pass


__all__ = [
    'MeshData',
    'GeometryGenerator',
    'PhysicsAttributeManager',
    'PrimFactory',
    'USDStageManager',
    'PHYSFORM_NS',
]

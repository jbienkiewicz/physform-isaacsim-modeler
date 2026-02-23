"""
PhysForm Building Modeler - USD Exporter

Export building to standalone USD file with physics attributes.
"""

from typing import List, Optional, Dict, Any
from pathlib import Path
import logging

from ..core import (
    Building, Floor, Room, Wall, Slab, Opening, Stair, Roof,
    Point3D, BoundingBox, PhysicsProperties
)
from ..geometry import GeometryGenerator, PhysicsAttributeManager, PHYSFORM_NS

logger = logging.getLogger(__name__)


class USDExporter:
    """Export building to standalone USD file"""
    
    # Physics attribute namespace
    PHYSICS_NS = "physform"
    
    def __init__(self, building: Building):
        """
        Initialize USD exporter.
        
        Args:
            building: Building object to export
        """
        self._building = building
        self._geometry_gen = GeometryGenerator()
        self._physics_mgr = PhysicsAttributeManager()
        self._stage = None
        self._material_cache: Dict[str, str] = {}
    
    def export(self, filepath: str, include_physics: bool = True,
               include_materials: bool = True, binary: bool = True) -> bool:
        """
        Export building to USD file.
        
        Args:
            filepath: Output file path (.usd, .usda, .usdc)
            include_physics: Include physics custom attributes
            include_materials: Include material assignments
            binary: Use binary format (.usdc) vs ASCII (.usda)
        
        Returns:
            True if export successful
        """
        try:
            # Determine format from extension or binary flag
            path = Path(filepath)
            if path.suffix == '.usda':
                binary = False
            elif path.suffix == '.usdc':
                binary = True
            
            # Create stage
            self._create_stage(filepath)
            
            # Export building hierarchy
            self._export_building(include_physics, include_materials)
            
            # Save
            self._save_stage()
            
            logger.info(f"Successfully exported building to {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export USD: {e}")
            return False
    
    def _create_stage(self, filepath: str):
        """Create and configure USD stage"""
        try:
            from pxr import Usd, UsdGeom
            
            # Create new stage
            self._stage = Usd.Stage.CreateNew(filepath)
            
            # Configure stage
            UsdGeom.SetStageUpAxis(self._stage, UsdGeom.Tokens.z)
            UsdGeom.SetStageMetersPerUnit(self._stage, 1.0)
            
            # Set default prim
            root = self._stage.DefinePrim("/World", "Xform")
            self._stage.SetDefaultPrim(root)
            
        except ImportError:
            # Mock for testing without USD
            logger.warning("USD libraries not available, creating mock stage")
            self._stage = MockStage(filepath)
    
    def _save_stage(self):
        """Save the USD stage"""
        if hasattr(self._stage, 'Save'):
            self._stage.Save()
        elif hasattr(self._stage, 'save'):
            self._stage.save()
    
    def _export_building(self, include_physics: bool, include_materials: bool):
        """Export building hierarchy"""
        building_path = "/World/Building"
        
        # Create building prim
        self._define_xform(building_path)
        
        # Export metadata
        self._set_metadata(building_path, {
            "physform:building_name": self._building.name,
            "physform:total_floors": len(self._building.floors),
            "physform:total_area": self._building.total_area,
        })
        
        # Export each floor
        for floor in self._building.floors:
            self._export_floor(floor, building_path, include_physics, include_materials)
    
    def _export_floor(self, floor: Floor, parent_path: str,
                      include_physics: bool, include_materials: bool):
        """Export a floor"""
        floor_path = f"{parent_path}/Floor_{floor.level}"
        self._define_xform(floor_path)
        
        # Floor metadata
        self._set_metadata(floor_path, {
            "physform:level": floor.level,
            "physform:elevation": floor.elevation,
            "physform:height": floor.height,
        })
        
        # Rooms container
        rooms_path = f"{floor_path}/Rooms"
        self._define_xform(rooms_path)
        
        for i, room in enumerate(floor.rooms):
            self._export_room(room, rooms_path, i, include_physics, include_materials)
        
        # Stairs container
        if floor.stairs:
            stairs_path = f"{floor_path}/Stairs"
            self._define_xform(stairs_path)
            
            for i, stair in enumerate(floor.stairs):
                self._export_stair(stair, stairs_path, i, include_physics)
        
        # Roof
        if floor.roof:
            self._export_roof(floor.roof, floor_path, include_physics)
    
    def _export_room(self, room: Room, parent_path: str, index: int,
                     include_physics: bool, include_materials: bool):
        """Export a room"""
        room_path = f"{parent_path}/Room_{index}"
        self._define_xform(room_path)
        
        # Room metadata
        self._set_metadata(room_path, {
            "physform:room_type": room.room_type.value,
            "physform:area": room.area,
            "physform:perimeter": room.perimeter,
        })
        
        # Walls
        walls_path = f"{room_path}/Walls"
        self._define_xform(walls_path)
        
        for i, wall in enumerate(room.walls):
            self._export_wall(wall, walls_path, i, include_physics, include_materials)
        
        # Floor slab
        if room.floor_slab:
            self._export_slab(room.floor_slab, room_path, "Floor", include_physics)
        
        # Ceiling slab
        if room.ceiling_slab:
            self._export_slab(room.ceiling_slab, room_path, "Ceiling", include_physics)
    
    def _export_wall(self, wall: Wall, parent_path: str, index: int,
                     include_physics: bool, include_materials: bool):
        """Export a wall"""
        wall_path = f"{parent_path}/Wall_{index}"
        
        # Generate mesh
        mesh_data = self._geometry_gen.generate_wall_mesh(wall)
        
        # Create mesh prim
        self._create_mesh(wall_path, mesh_data)
        
        # Wall metadata
        self._set_metadata(wall_path, {
            "physform:element_type": "wall",
            "physform:length": wall.length,
            "physform:height": wall.height,
            "physform:thickness": wall.thickness,
            "physform:is_exterior": wall.is_exterior,
        })
        
        # Physics attributes
        if include_physics and wall.assembly:
            self._apply_physics(wall_path, wall.assembly.get_effective_physics())
            self._set_metadata(wall_path, {
                "physform:assembly_name": wall.assembly.name,
                "physform:assembly_thickness": wall.assembly.total_thickness,
            })
        
        # Materials
        if include_materials and wall.assembly:
            self._apply_material(wall_path, wall.assembly)
        
        # Openings
        for j, opening in enumerate(wall.openings):
            self._export_opening(opening, wall_path, wall, j, include_physics)
    
    def _export_opening(self, opening: Opening, wall_path: str, wall: Wall,
                        index: int, include_physics: bool):
        """Export a door or window opening"""
        opening_type = "Door" if opening.is_door else "Window"
        opening_path = f"{wall_path}/{opening_type}_{index}"
        
        # For now, create as Xform with reference to opening geometry
        # Full implementation would cut hole in wall and create frame
        self._define_xform(opening_path)
        
        # Calculate world position
        pos_x = wall.start.x + wall.direction.x * opening.position * wall.length
        pos_y = wall.start.y + wall.direction.y * opening.position * wall.length
        pos_z = wall.start.z + opening.sill_height
        
        self._set_transform(opening_path, (pos_x, pos_y, pos_z))
        
        # Metadata
        self._set_metadata(opening_path, {
            "physform:element_type": opening_type.lower(),
            "physform:width": opening.width,
            "physform:height": opening.height,
            "physform:sill_height": opening.sill_height,
        })
        
        if include_physics and opening.assembly:
            self._apply_physics(opening_path, opening.assembly.get_effective_physics())
    
    def _export_slab(self, slab: Slab, parent_path: str, name: str,
                     include_physics: bool):
        """Export a floor or ceiling slab"""
        slab_path = f"{parent_path}/{name}"
        
        # Generate mesh
        mesh_data = self._geometry_gen.generate_slab_mesh(slab)
        
        # Create mesh prim
        self._create_mesh(slab_path, mesh_data)
        
        # Metadata
        slab_type = "floor" if slab.is_floor else "ceiling"
        self._set_metadata(slab_path, {
            "physform:element_type": slab_type,
            "physform:thickness": slab.thickness,
            "physform:z_offset": slab.z_offset,
        })
        
        if include_physics and slab.assembly:
            self._apply_physics(slab_path, slab.assembly.get_effective_physics())
    
    def _export_stair(self, stair: Stair, parent_path: str, index: int,
                      include_physics: bool):
        """Export a staircase"""
        stair_path = f"{parent_path}/Stair_{index}"
        
        # Generate mesh
        mesh_data = self._geometry_gen.generate_stair_mesh(stair)
        
        # Create mesh prim
        self._create_mesh(stair_path, mesh_data)
        
        # Metadata
        self._set_metadata(stair_path, {
            "physform:element_type": "stair",
            "physform:stair_type": stair.stair_type.value,
            "physform:width": stair.width,
            "physform:num_steps": stair.num_steps,
            "physform:rise": stair.rise,
            "physform:run": stair.run,
        })
        
        if include_physics and stair.assembly:
            self._apply_physics(stair_path, stair.assembly.get_effective_physics())
    
    def _export_roof(self, roof: Roof, parent_path: str, include_physics: bool):
        """Export roof element"""
        roof_path = f"{parent_path}/Roof"
        
        # For now, create as Xform
        # Full implementation would generate pitched or flat roof geometry
        self._define_xform(roof_path)
        
        self._set_metadata(roof_path, {
            "physform:element_type": "roof",
            "physform:pitch": roof.pitch,
            "physform:overhang": roof.overhang,
        })
        
        if include_physics and roof.assembly:
            self._apply_physics(roof_path, roof.assembly.get_effective_physics())
    
    # USD primitive operations
    
    def _define_xform(self, path: str):
        """Define an Xform prim"""
        try:
            from pxr import UsdGeom
            UsdGeom.Xform.Define(self._stage, path)
        except ImportError:
            self._stage.define_prim(path, "Xform")
    
    def _create_mesh(self, path: str, mesh_data):
        """Create a mesh prim from mesh data"""
        if not mesh_data.points:
            self._define_xform(path)
            return
        
        try:
            from pxr import UsdGeom, Vt, Gf
            
            mesh = UsdGeom.Mesh.Define(self._stage, path)
            mesh.CreatePointsAttr(Vt.Vec3fArray(mesh_data.points))
            mesh.CreateFaceVertexCountsAttr(Vt.IntArray(mesh_data.face_vertex_counts))
            mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(mesh_data.face_vertex_indices))
            
            if mesh_data.normals:
                mesh.CreateNormalsAttr(Vt.Vec3fArray(mesh_data.normals))
            
        except ImportError:
            self._stage.create_mesh(path, mesh_data)
    
    def _set_transform(self, path: str, translation: tuple, rotation: tuple = None):
        """Set transform on a prim"""
        try:
            from pxr import UsdGeom, Gf
            
            prim = self._stage.GetPrimAtPath(path)
            xform = UsdGeom.Xformable(prim)
            xform.AddTranslateOp().Set(Gf.Vec3d(*translation))
            
            if rotation:
                xform.AddRotateXYZOp().Set(Gf.Vec3f(*rotation))
                
        except ImportError:
            self._stage.set_transform(path, translation, rotation)
    
    def _set_metadata(self, path: str, metadata: Dict[str, Any]):
        """Set custom metadata/attributes on a prim"""
        try:
            from pxr import Sdf
            
            prim = self._stage.GetPrimAtPath(path)
            for key, value in metadata.items():
                # Create custom attribute
                attr_name = key.replace(":", "_")
                if isinstance(value, bool):
                    attr = prim.CreateAttribute(attr_name, Sdf.ValueTypeNames.Bool)
                elif isinstance(value, int):
                    attr = prim.CreateAttribute(attr_name, Sdf.ValueTypeNames.Int)
                elif isinstance(value, float):
                    attr = prim.CreateAttribute(attr_name, Sdf.ValueTypeNames.Double)
                elif isinstance(value, str):
                    attr = prim.CreateAttribute(attr_name, Sdf.ValueTypeNames.String)
                else:
                    continue
                attr.Set(value)
                
        except ImportError:
            self._stage.set_metadata(path, metadata)
    
    def _apply_physics(self, path: str, physics: PhysicsProperties):
        """Apply physics attributes to a prim"""
        self._set_metadata(path, {
            f"{PHYSFORM_NS}:relative_permittivity": physics.relative_permittivity,
            f"{PHYSFORM_NS}:conductivity": physics.conductivity,
            f"{PHYSFORM_NS}:rf_absorption_db_per_m": physics.rf_absorption_db_per_m,
            f"{PHYSFORM_NS}:thermal_conductivity": physics.thermal_conductivity,
            f"{PHYSFORM_NS}:specific_heat": physics.specific_heat,
            f"{PHYSFORM_NS}:thermal_mass": physics.thermal_mass,
            f"{PHYSFORM_NS}:sound_absorption_coeff": physics.sound_absorption_coeff,
            f"{PHYSFORM_NS}:sound_transmission_class": physics.sound_transmission_class,
            f"{PHYSFORM_NS}:density": physics.density,
            f"{PHYSFORM_NS}:youngs_modulus": physics.youngs_modulus,
            f"{PHYSFORM_NS}:poissons_ratio": physics.poissons_ratio,
        })
    
    def _apply_material(self, path: str, assembly):
        """Apply material to a prim"""
        # Would create/reference USD material and bind to prim
        # For now, just store assembly reference
        self._set_metadata(path, {
            f"{PHYSFORM_NS}:material_assembly": assembly.name,
        })


class MockStage:
    """Mock USD stage for testing without pxr library"""
    
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.prims: Dict[str, Dict] = {}
    
    def define_prim(self, path: str, prim_type: str):
        self.prims[path] = {"type": prim_type, "attrs": {}}
    
    def create_mesh(self, path: str, mesh_data):
        self.prims[path] = {
            "type": "Mesh",
            "points": mesh_data.points,
            "face_counts": mesh_data.face_vertex_counts,
            "face_indices": mesh_data.face_vertex_indices,
            "attrs": {}
        }
    
    def set_transform(self, path: str, translation: tuple, rotation: tuple = None):
        if path in self.prims:
            self.prims[path]["translation"] = translation
            if rotation:
                self.prims[path]["rotation"] = rotation
    
    def set_metadata(self, path: str, metadata: Dict[str, Any]):
        if path in self.prims:
            self.prims[path]["attrs"].update(metadata)
    
    def save(self):
        """Save mock stage (for testing)"""
        import json
        
        # Convert to JSON-serializable format
        output = {
            "filepath": self.filepath,
            "prims": {}
        }
        
        for path, prim in self.prims.items():
            output["prims"][path] = {
                "type": prim.get("type"),
                "attrs": {k: str(v) for k, v in prim.get("attrs", {}).items()}
            }
        
        # Write JSON version for debugging
        json_path = self.filepath.replace('.usd', '.json')
        with open(json_path, 'w') as f:
            json.dump(output, f, indent=2)

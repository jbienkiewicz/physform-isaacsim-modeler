"""
PhysForm Building Modeler - Voxel Exporter

Export building to voxel format for ML training and simulation.
"""

from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass
import math
import logging

from ..core import (
    Building, Floor, Room, Wall, Slab, Opening, Stair,
    Point3D, BoundingBox, PhysicsProperties
)

logger = logging.getLogger(__name__)


@dataclass
class VoxelGrid:
    """Voxel grid with physics channels"""
    
    # Grid dimensions
    nx: int
    ny: int
    nz: int
    
    # World bounds
    origin: Point3D
    resolution: float
    
    # 11 physics channels
    # Channel order:
    # 0: relative_permittivity
    # 1: conductivity
    # 2: rf_absorption_db_per_m
    # 3: thermal_conductivity
    # 4: specific_heat
    # 5: thermal_mass
    # 6: sound_absorption_coeff
    # 7: sound_transmission_class
    # 8: density
    # 9: youngs_modulus
    # 10: poissons_ratio
    data: Any  # numpy array (11, nx, ny, nz)
    
    # Optional: semantic channel (element type)
    semantic: Any = None  # numpy array (nx, ny, nz) with element type IDs
    
    def world_to_voxel(self, point: Point3D) -> Tuple[int, int, int]:
        """Convert world coordinates to voxel indices"""
        ix = int((point.x - self.origin.x) / self.resolution)
        iy = int((point.y - self.origin.y) / self.resolution)
        iz = int((point.z - self.origin.z) / self.resolution)
        return (
            max(0, min(ix, self.nx - 1)),
            max(0, min(iy, self.ny - 1)),
            max(0, min(iz, self.nz - 1))
        )
    
    def voxel_to_world(self, ix: int, iy: int, iz: int) -> Point3D:
        """Convert voxel indices to world coordinates (voxel center)"""
        return Point3D(
            self.origin.x + (ix + 0.5) * self.resolution,
            self.origin.y + (iy + 0.5) * self.resolution,
            self.origin.z + (iz + 0.5) * self.resolution
        )


class VoxelExporter:
    """Export building to voxel format for ML training"""
    
    # Physics channel indices
    CH_PERMITTIVITY = 0
    CH_CONDUCTIVITY = 1
    CH_RF_ABSORPTION = 2
    CH_THERMAL_COND = 3
    CH_SPECIFIC_HEAT = 4
    CH_THERMAL_MASS = 5
    CH_SOUND_ABSORB = 6
    CH_STC = 7
    CH_DENSITY = 8
    CH_YOUNGS = 9
    CH_POISSONS = 10
    
    # Semantic labels
    SEMANTIC_AIR = 0
    SEMANTIC_WALL = 1
    SEMANTIC_FLOOR = 2
    SEMANTIC_CEILING = 3
    SEMANTIC_DOOR = 4
    SEMANTIC_WINDOW = 5
    SEMANTIC_STAIR = 6
    SEMANTIC_ROOF = 7
    
    def __init__(self, building: Building, resolution: float = 0.125):
        """
        Initialize voxel exporter.
        
        Args:
            building: Building to export
            resolution: Voxel size in meters (default 12.5cm = PhysForm standard)
        """
        self._building = building
        self._resolution = resolution
        self._grid: Optional[VoxelGrid] = None
    
    def export(self, filepath: str, include_semantic: bool = True,
               padding: float = 0.5) -> bool:
        """
        Export building to voxel format.
        
        Args:
            filepath: Output file path (.npy, .npz, or .h5)
            include_semantic: Include semantic segmentation channel
            padding: Extra space around building in meters
        
        Returns:
            True if export successful
        """
        try:
            import numpy as np
            
            # Calculate bounds with padding
            bounds = self._building.get_bounds()
            origin = Point3D(
                bounds.min.x - padding,
                bounds.min.y - padding,
                bounds.min.z - padding
            )
            
            size = bounds.size
            nx = int(math.ceil((size.x + 2 * padding) / self._resolution))
            ny = int(math.ceil((size.y + 2 * padding) / self._resolution))
            nz = int(math.ceil((size.z + 2 * padding) / self._resolution))
            
            logger.info(f"Creating voxel grid: {nx}x{ny}x{nz} at {self._resolution}m resolution")
            
            # Create grid
            data = np.zeros((11, nx, ny, nz), dtype=np.float32)
            semantic = np.zeros((nx, ny, nz), dtype=np.uint8) if include_semantic else None
            
            # Initialize with air properties
            data[self.CH_PERMITTIVITY] = 1.0  # Air permittivity
            data[self.CH_DENSITY] = 1.2  # Air density
            
            self._grid = VoxelGrid(
                nx=nx, ny=ny, nz=nz,
                origin=origin,
                resolution=self._resolution,
                data=data,
                semantic=semantic
            )
            
            # Rasterize building
            for floor in self._building.floors:
                self._rasterize_floor(floor)
            
            # Save
            self._save(filepath, include_semantic)
            
            logger.info(f"Successfully exported voxels to {filepath}")
            return True
            
        except ImportError:
            logger.error("NumPy required for voxel export")
            return False
        except Exception as e:
            logger.error(f"Failed to export voxels: {e}")
            return False
    
    def _rasterize_floor(self, floor: Floor):
        """Rasterize a floor's elements"""
        for room in floor.rooms:
            self._rasterize_room(room)
        
        for stair in floor.stairs:
            self._rasterize_stair(stair)
        
        if floor.roof:
            self._rasterize_roof(floor.roof)
    
    def _rasterize_room(self, room: Room):
        """Rasterize a room"""
        for wall in room.walls:
            self._rasterize_wall(wall)
            
            for opening in wall.openings:
                self._rasterize_opening(opening, wall)
        
        if room.floor_slab:
            self._rasterize_slab(room.floor_slab, is_floor=True)
        
        if room.ceiling_slab:
            self._rasterize_slab(room.ceiling_slab, is_floor=False)
    
    def _rasterize_wall(self, wall: Wall):
        """Rasterize a wall into the voxel grid"""
        if not wall.assembly:
            return
        
        physics = wall.assembly.get_effective_physics()
        
        # Wall geometry
        start = wall.start
        end = wall.end
        height = wall.height
        thickness = wall.thickness
        
        # Direction and normal
        length = wall.length
        if length == 0:
            return
        
        dx = (end.x - start.x) / length
        dy = (end.y - start.y) / length
        nx, ny = -dy, dx  # Normal
        
        half_t = thickness / 2
        
        # Sample along wall
        num_samples_length = max(1, int(length / self._resolution) + 1)
        num_samples_height = max(1, int(height / self._resolution) + 1)
        num_samples_thick = max(1, int(thickness / self._resolution) + 1)
        
        for il in range(num_samples_length):
            t_length = il / max(1, num_samples_length - 1)
            
            # Skip if opening at this position
            is_opening = False
            for opening in wall.openings:
                open_start = opening.position - (opening.width / 2) / length
                open_end = opening.position + (opening.width / 2) / length
                if open_start <= t_length <= open_end:
                    is_opening = True
                    break
            
            if is_opening:
                continue
            
            px = start.x + dx * length * t_length
            py = start.y + dy * length * t_length
            
            for ih in range(num_samples_height):
                t_height = ih / max(1, num_samples_height - 1)
                pz = start.z + height * t_height
                
                for it in range(num_samples_thick):
                    t_thick = (it / max(1, num_samples_thick - 1)) - 0.5
                    
                    world_x = px + nx * thickness * t_thick
                    world_y = py + ny * thickness * t_thick
                    
                    point = Point3D(world_x, world_y, pz)
                    self._set_voxel(point, physics, self.SEMANTIC_WALL)
    
    def _rasterize_opening(self, opening: Opening, wall: Wall):
        """Rasterize a door or window (as air/void)"""
        # For openings, we clear the physics to air values
        air_physics = PhysicsProperties(
            relative_permittivity=1.0,
            conductivity=0.0,
            rf_absorption_db_per_m=0.0,
            thermal_conductivity=0.025,
            specific_heat=1005,
            thermal_mass=0.001,
            sound_absorption_coeff=0.0,
            sound_transmission_class=0,
            density=1.2,
            youngs_modulus=0,
            poissons_ratio=0
        )
        
        # Opening position in world
        length = wall.length
        pos = opening.position * length
        
        dx = wall.direction.x
        dy = wall.direction.y
        nx, ny = -dy, dx
        
        cx = wall.start.x + dx * pos
        cy = wall.start.y + dy * pos
        
        # Sample opening area
        half_w = opening.width / 2
        thickness = wall.thickness
        
        num_w = max(1, int(opening.width / self._resolution) + 1)
        num_h = max(1, int(opening.height / self._resolution) + 1)
        num_t = max(1, int(thickness / self._resolution) + 1)
        
        semantic = self.SEMANTIC_DOOR if opening.is_door else self.SEMANTIC_WINDOW
        
        for iw in range(num_w):
            t_w = (iw / max(1, num_w - 1)) - 0.5
            
            for ih in range(num_h):
                t_h = ih / max(1, num_h - 1)
                pz = wall.start.z + opening.sill_height + opening.height * t_h
                
                for it in range(num_t):
                    t_t = (it / max(1, num_t - 1)) - 0.5
                    
                    px = cx + dx * opening.width * t_w + nx * thickness * t_t
                    py = cy + dy * opening.width * t_w + ny * thickness * t_t
                    
                    point = Point3D(px, py, pz)
                    self._set_voxel(point, air_physics, semantic)
    
    def _rasterize_slab(self, slab: Slab, is_floor: bool):
        """Rasterize a floor or ceiling slab"""
        if not slab.assembly or len(slab.polygon) < 3:
            return
        
        physics = slab.assembly.get_effective_physics()
        semantic = self.SEMANTIC_FLOOR if is_floor else self.SEMANTIC_CEILING
        
        # Get bounding box of polygon
        min_x = min(p.x for p in slab.polygon)
        max_x = max(p.x for p in slab.polygon)
        min_y = min(p.y for p in slab.polygon)
        max_y = max(p.y for p in slab.polygon)
        
        # Sample grid
        num_x = max(1, int((max_x - min_x) / self._resolution) + 1)
        num_y = max(1, int((max_y - min_y) / self._resolution) + 1)
        num_z = max(1, int(slab.thickness / self._resolution) + 1)
        
        for ix in range(num_x):
            px = min_x + (max_x - min_x) * ix / max(1, num_x - 1)
            
            for iy in range(num_y):
                py = min_y + (max_y - min_y) * iy / max(1, num_y - 1)
                
                # Check if point is inside polygon
                if not self._point_in_polygon(px, py, slab.polygon):
                    continue
                
                for iz in range(num_z):
                    pz = slab.z_offset + slab.thickness * iz / max(1, num_z - 1)
                    
                    point = Point3D(px, py, pz)
                    self._set_voxel(point, physics, semantic)
    
    def _rasterize_stair(self, stair: Stair):
        """Rasterize a staircase"""
        if not stair.assembly:
            return
        
        physics = stair.assembly.get_effective_physics()
        
        num_steps = stair.num_steps
        
        # Direction
        dx = stair.end.x - stair.start.x
        dy = stair.end.y - stair.start.y
        horiz_dist = math.sqrt(dx*dx + dy*dy)
        
        if horiz_dist > 0:
            dx /= horiz_dist
            dy /= horiz_dist
        else:
            dx, dy = 1.0, 0.0
        
        # Perpendicular for width
        px, py = -dy, dx
        half_w = stair.width / 2
        
        for step in range(num_steps):
            step_x = stair.start.x + dx * step * stair.run
            step_y = stair.start.y + dy * step * stair.run
            step_z = stair.start.z + step * stair.rise
            
            # Sample tread
            num_run = max(1, int(stair.run / self._resolution) + 1)
            num_w = max(1, int(stair.width / self._resolution) + 1)
            
            for ir in range(num_run):
                t_r = ir / max(1, num_run - 1)
                
                for iw in range(num_w):
                    t_w = (iw / max(1, num_w - 1)) - 0.5
                    
                    world_x = step_x + dx * stair.run * t_r + px * stair.width * t_w
                    world_y = step_y + dy * stair.run * t_r + py * stair.width * t_w
                    
                    # Tread surface
                    point = Point3D(world_x, world_y, step_z)
                    self._set_voxel(point, physics, self.SEMANTIC_STAIR)
    
    def _rasterize_roof(self, roof: Roof):
        """Rasterize roof element"""
        # Similar to slab rasterization
        # For pitched roofs, would calculate Z based on pitch
        pass
    
    def _set_voxel(self, point: Point3D, physics: PhysicsProperties, semantic: int):
        """Set voxel values at world point"""
        ix, iy, iz = self._grid.world_to_voxel(point)
        
        data = self._grid.data
        data[self.CH_PERMITTIVITY, ix, iy, iz] = physics.relative_permittivity
        data[self.CH_CONDUCTIVITY, ix, iy, iz] = physics.conductivity
        data[self.CH_RF_ABSORPTION, ix, iy, iz] = physics.rf_absorption_db_per_m
        data[self.CH_THERMAL_COND, ix, iy, iz] = physics.thermal_conductivity
        data[self.CH_SPECIFIC_HEAT, ix, iy, iz] = physics.specific_heat
        data[self.CH_THERMAL_MASS, ix, iy, iz] = physics.thermal_mass
        data[self.CH_SOUND_ABSORB, ix, iy, iz] = physics.sound_absorption_coeff
        data[self.CH_STC, ix, iy, iz] = physics.sound_transmission_class
        data[self.CH_DENSITY, ix, iy, iz] = physics.density
        data[self.CH_YOUNGS, ix, iy, iz] = physics.youngs_modulus
        data[self.CH_POISSONS, ix, iy, iz] = physics.poissons_ratio
        
        if self._grid.semantic is not None:
            self._grid.semantic[ix, iy, iz] = semantic
    
    def _point_in_polygon(self, x: float, y: float, polygon: List[Point3D]) -> bool:
        """Check if point is inside polygon using ray casting"""
        n = len(polygon)
        inside = False
        
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i].x, polygon[i].y
            xj, yj = polygon[j].x, polygon[j].y
            
            if ((yi > y) != (yj > y)) and \
               (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                inside = not inside
            
            j = i
        
        return inside
    
    def _save(self, filepath: str, include_semantic: bool):
        """Save voxel grid to file"""
        import numpy as np
        
        if filepath.endswith('.npz'):
            # Compressed numpy
            save_dict = {
                'physics': self._grid.data,
                'resolution': self._resolution,
                'origin': (self._grid.origin.x, self._grid.origin.y, self._grid.origin.z),
                'shape': (self._grid.nx, self._grid.ny, self._grid.nz),
            }
            if include_semantic and self._grid.semantic is not None:
                save_dict['semantic'] = self._grid.semantic
            
            np.savez_compressed(filepath, **save_dict)
            
        elif filepath.endswith('.h5') or filepath.endswith('.hdf5'):
            # HDF5 format
            try:
                import h5py
                
                with h5py.File(filepath, 'w') as f:
                    f.create_dataset('physics', data=self._grid.data, compression='gzip')
                    f.attrs['resolution'] = self._resolution
                    f.attrs['origin'] = (self._grid.origin.x, self._grid.origin.y, self._grid.origin.z)
                    
                    if include_semantic and self._grid.semantic is not None:
                        f.create_dataset('semantic', data=self._grid.semantic, compression='gzip')
                    
                    # Channel metadata
                    channels = f.create_group('channels')
                    channel_names = [
                        'relative_permittivity', 'conductivity', 'rf_absorption_db_per_m',
                        'thermal_conductivity', 'specific_heat', 'thermal_mass',
                        'sound_absorption_coeff', 'sound_transmission_class',
                        'density', 'youngs_modulus', 'poissons_ratio'
                    ]
                    for i, name in enumerate(channel_names):
                        channels.attrs[f'channel_{i}'] = name
                        
            except ImportError:
                logger.warning("h5py not available, falling back to npz")
                np.savez_compressed(filepath.replace('.h5', '.npz'),
                                   physics=self._grid.data,
                                   resolution=self._resolution)
        else:
            # Plain numpy
            np.save(filepath, self._grid.data)
    
    @property
    def grid(self) -> Optional[VoxelGrid]:
        """Get the voxel grid after export"""
        return self._grid

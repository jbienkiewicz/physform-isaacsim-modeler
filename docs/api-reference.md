# PhysForm Building Modeler API Reference

Programmatic access to PhysForm Building Modeler functionality.

## Quick Start

```python
from physform_modeler import get_modeler, get_material

# Get modeler instance
modeler = get_modeler()

# Access building
building = modeler.get_building()

# Get material properties
concrete = get_material("concrete")
print(f"RF Loss: {concrete.penetration_loss_db} dB")
```

## Core Classes

### PhysFormModeler

Main controller class (singleton pattern).

```python
from physform_modeler.modeler import PhysFormModeler

modeler = PhysFormModeler.get_instance()

# Building management
building = modeler.get_building()
modeler.new_building()
modeler.load_building(path)
modeler.save_building(path)

# Tool management
modeler.set_active_tool("wall")
modeler.get_active_tool()

# Selection
modeler.select(elements)
modeler.get_selection()
modeler.clear_selection()

# Undo/Redo
modeler.undo()
modeler.redo()
modeler.can_undo()
modeler.can_redo()

# Export
modeler.export_usd(path, options={})
modeler.export_voxels(path, resolution=0.125)
```

### Building

Root container for building data.

```python
from physform_modeler.core import Building

building = Building(name="My Building")

# Floor management
floor = building.add_floor(height=3.0)
building.remove_floor(floor)
building.get_floor(index)
building.floors  # List[Floor]

# Queries
building.get_all_rooms()
building.get_all_walls()
building.get_bounds()  # BoundingBox
```

### Floor

Single floor level.

```python
from physform_modeler.core import Floor

floor = Floor(level=0, height=3.0, elevation=0.0)

# Room management
room = floor.add_room(boundary_points, room_type)
floor.remove_room(room)
floor.rooms  # List[Room]

# Wall management
wall = floor.add_wall(start, end, height, thickness)
floor.walls  # List[Wall]
```

### Room

Room with boundary and properties.

```python
from physform_modeler.core import Room, RoomType

room = Room(
    boundary=[(0,0), (10,0), (10,8), (0,8)],
    room_type=RoomType.OFFICE,
    floor_material="carpet",
    ceiling_material="acoustic_ceiling_tile"
)

# Properties
room.area  # m²
room.perimeter  # m
room.centroid  # Point3D

# Walls
room.walls  # List[Wall] (auto-detected)
room.get_wall_material()
room.set_wall_material(material_name)
```

### Wall

Wall segment with material.

```python
from physform_modeler.core import Wall

wall = Wall(
    start=Point3D(0, 0, 0),
    end=Point3D(5, 0, 0),
    height=2.8,
    thickness=0.2,
    material="concrete"
)

# Properties
wall.length  # m
wall.area  # m²
wall.volume  # m³
wall.direction  # normalized vector

# Openings
door = wall.add_opening(position, width, height, OpeningType.DOOR)
wall.openings  # List[Opening]
```

### Opening

Door or window in a wall.

```python
from physform_modeler.core import Opening, OpeningType

opening = Opening(
    opening_type=OpeningType.DOOR,
    width=0.9,
    height=2.1,
    position=2.0,  # distance from wall start
    sill_height=0.0
)

# Window example
window = Opening(
    opening_type=OpeningType.WINDOW,
    width=1.2,
    height=1.0,
    position=3.0,
    sill_height=0.9
)
```

## Materials API

### Material Library

```python
from physform_modeler.materials import (
    get_material,
    get_assembly,
    MATERIAL_LIBRARY,
    ASSEMBLY_LIBRARY
)

# Get single material
concrete = get_material("concrete")

# Material properties
concrete.name
concrete.category
concrete.permittivity
concrete.conductivity
concrete.penetration_loss_db
concrete.thermal_conductivity
concrete.thermal_resistance
concrete.specific_heat
concrete.absorption_nrc
concrete.density
concrete.friction_static
concrete.friction_dynamic
concrete.color_rgb

# List all materials
for name, material in MATERIAL_LIBRARY.items():
    print(f"{name}: RF loss = {material.penetration_loss_db} dB")

# Get assembly (multi-layer construction)
wall_assembly = get_assembly("exterior_wall_brick")
wall_assembly.layers  # List of materials with thicknesses
```

## Export API

### USD Export

```python
from physform_modeler.export import USDExporter

exporter = USDExporter(
    up_axis="Z",
    meters_per_unit=1.0,
    validate_before_export=True
)

result = exporter.export_building(
    building,
    output_path="/path/to/building.usda",
    include_physics=True,
    include_materials=True
)

if result["success"]:
    print(f"Exported: {result['stats']}")
    # stats: {walls: N, rooms: N, floors: N}
else:
    print(f"Errors: {result['errors']}")
```

### Voxel Export

```python
from physform_modeler.export import VoxelExporter

exporter = VoxelExporter(resolution=0.125)

result = exporter.export_building(
    building,
    output_path="/path/to/building.h5"
)

# Result structure
# result["shape"] = (height, width, depth)
# result["channels"] = ["geometry", "permittivity", ...]
# result["bounds"] = BoundingBox
```

## Geometry API

### PrimFactory

Create USD geometry primitives.

```python
from physform_modeler.geometry import PrimFactory

factory = PrimFactory(stage)

# Create prims
wall_prim = factory.create_wall(wall, parent_prim)
room_prim = factory.create_room(room, parent_prim)
opening_prim = factory.create_opening(opening, wall_prim)
```

### PhysicsAttributeManager

Apply physics metadata to prims.

```python
from physform_modeler.geometry import PhysicsAttributeManager

manager = PhysicsAttributeManager(stage)

# Apply material physics
manager.apply_material_physics(prim, material)

# Apply room metadata
manager.apply_room_metadata(prim, room)

# Custom attributes
manager.set_physics_attribute(prim, "custom_property", value)
```

## Commands

Kit commands for undo/redo integration.

```python
import omni.kit.commands

# Add wall
omni.kit.commands.execute(
    "PhysFormAddWall",
    start=(0, 0, 0),
    end=(5, 0, 0),
    height=2.8,
    material="concrete"
)

# Delete element
omni.kit.commands.execute(
    "PhysFormDelete",
    elements=[wall, room]
)

# Set material
omni.kit.commands.execute(
    "PhysFormSetMaterial",
    element=wall,
    material="drywall"
)
```

## Events

Subscribe to modeler events.

```python
modeler = get_modeler()

# Selection changed
modeler.on_selection_changed(lambda selection: print(f"Selected: {selection}"))

# Building changed
modeler.on_building_changed(lambda: print("Building modified"))

# Tool changed
modeler.on_tool_changed(lambda tool: print(f"Tool: {tool}"))
```

## Settings

Access extension settings.

```python
import carb.settings

settings = carb.settings.get_settings()

# Read settings
snap_enabled = settings.get("/exts/physform.building.modeler/snap_enabled")
grid_size = settings.get("/exts/physform.building.modeler/grid_size")

# Write settings
settings.set("/exts/physform.building.modeler/snap_size", 0.25)
```

## Error Handling

```python
from physform_modeler.export import ValidationError, ExportError

try:
    result = exporter.export_building(building, path)
except ValidationError as e:
    print(f"Validation failed: {e.errors}")
except ExportError as e:
    print(f"Export failed: {e}")
```

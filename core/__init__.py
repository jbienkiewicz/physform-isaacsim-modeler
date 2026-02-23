"""
PhysForm Isaac Sim Modeler - Core Data Model

This module provides the foundational data structures for building modeling
with physics properties for RF, thermal, and acoustic simulation.

All dimensions use METERS as the unit of measurement.

Classes:
    Geometry:
        Point3D - 3D point
        Vector3D - 3D vector
        BoundingBox - Axis-aligned bounding box
        Transform - Position, rotation, scale
        Polygon2D - 2D polygon boundary

    Physics:
        PhysicsProperties - RF, thermal, acoustic, and physical properties
        MaterialLayer - Single layer in an assembly
        WallAssembly - Multi-layer wall construction
        SlabAssembly - Multi-layer slab construction

    Building Elements:
        Opening - Door, window, or wall opening
        Wall - Wall with openings and physics
        Slab - Floor or ceiling slab
        Room - Room with walls and slabs
        Stair - Vertical circulation
        Floor - Floor level container
        Building - Top-level building container

Example:
    >>> from physform_isaacsim_modeler.core import Building, Floor, Room
    >>> building = Building(name="Office Building")
    >>> floor = Floor(level=0, height=3.0)
    >>> room = Room(name="Reception", room_type="lobby")
    >>> floor.add_room(room)
    >>> building.add_floor(floor)
    >>> building.save("office.json")
"""

# Geometry types
from .geometry import (
    Point3D,
    Vector3D,
    BoundingBox,
    Transform,
    Polygon2D,
)

# Physics types
from .physics import (
    PhysicsProperties,
    MaterialLayer,
    WallAssembly,
    SlabAssembly,
    # Material presets
    get_concrete_physics,
    get_drywall_physics,
    get_glass_physics,
    get_wood_physics,
    get_insulation_physics,
    get_steel_physics,
    get_air_physics,
)

# Opening types
from .opening import (
    Opening,
    OpeningType,
    DoorStyle,
    WindowStyle,
    create_standard_door,
    create_standard_window,
    create_archway,
)

# Wall types
from .wall import (
    Wall,
    WallType,
    create_standard_interior_wall,
    create_standard_exterior_wall,
)

# Stair types
from .stair import (
    Stair,
    StairType,
    StairMaterial,
    StairFlight,
    Landing,
    HandrailSide,
    create_straight_stair,
    create_l_shaped_stair,
)

# Room types
from .room import (
    Room,
    RoomType,
    Slab,
    create_rectangular_room,
)

# Floor types
from .floor import (
    Floor,
    create_floor_from_rooms,
    create_empty_floor,
)

# Building types
from .building import (
    Building,
    BuildingMetadata,
    BuildingArchetype,
    GeoLocation,
    create_simple_building,
)


__all__ = [
    # Geometry
    "Point3D",
    "Vector3D",
    "BoundingBox",
    "Transform",
    "Polygon2D",
    # Physics
    "PhysicsProperties",
    "MaterialLayer",
    "WallAssembly",
    "SlabAssembly",
    "get_concrete_physics",
    "get_drywall_physics",
    "get_glass_physics",
    "get_wood_physics",
    "get_insulation_physics",
    "get_steel_physics",
    "get_air_physics",
    # Openings
    "Opening",
    "OpeningType",
    "DoorStyle",
    "WindowStyle",
    "create_standard_door",
    "create_standard_window",
    "create_archway",
    # Walls
    "Wall",
    "WallType",
    "create_standard_interior_wall",
    "create_standard_exterior_wall",
    # Stairs
    "Stair",
    "StairType",
    "StairMaterial",
    "StairFlight",
    "Landing",
    "HandrailSide",
    "create_straight_stair",
    "create_l_shaped_stair",
    # Rooms
    "Room",
    "RoomType",
    "Slab",
    "create_rectangular_room",
    # Floors
    "Floor",
    "create_floor_from_rooms",
    "create_empty_floor",
    # Building
    "Building",
    "BuildingMetadata",
    "BuildingArchetype",
    "GeoLocation",
    "create_simple_building",
]

__version__ = "0.1.0"

"""
room.py - Room containers with walls and slabs.

All dimensions are in METERS.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum
import uuid

from .geometry import Point3D, BoundingBox, Polygon2D
from .physics import PhysicsProperties, SlabAssembly, MaterialLayer, get_concrete_physics
from .wall import Wall
from .opening import Opening


class RoomType(Enum):
    """Standard room types for classification."""
    OFFICE = "office"
    CONFERENCE = "conference"
    CORRIDOR = "corridor"
    LOBBY = "lobby"
    BATHROOM = "bathroom"
    KITCHEN = "kitchen"
    STORAGE = "storage"
    MECHANICAL = "mechanical"
    ELECTRICAL = "electrical"
    DATA_CENTER = "data_center"
    LABORATORY = "laboratory"
    CLEAN_ROOM = "clean_room"
    WAREHOUSE = "warehouse"
    RETAIL = "retail"
    RESIDENTIAL = "residential"
    BEDROOM = "bedroom"
    LIVING_ROOM = "living_room"
    STAIRWELL = "stairwell"
    ELEVATOR = "elevator"
    CUSTOM = "custom"


@dataclass
class Slab:
    """
    A horizontal slab element (floor or ceiling).
    
    Attributes:
        id: Unique identifier
        polygon: Boundary polygon of the slab
        elevation: Z elevation of slab top surface (meters)
        assembly: Multi-layer slab construction
        is_floor: True if floor slab, False if ceiling
        physics: Physics properties
        has_raised_floor: Whether there's a raised access floor
        raised_floor_height: Height of raised floor void (meters)
        has_drop_ceiling: Whether there's a dropped ceiling
        drop_ceiling_height: Height of ceiling plenum (meters)
        notes: Optional notes
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    polygon: Polygon2D = field(default_factory=Polygon2D)
    elevation: float = 0.0
    assembly: SlabAssembly = field(default_factory=SlabAssembly)
    is_floor: bool = True
    physics: PhysicsProperties = field(default_factory=get_concrete_physics)
    has_raised_floor: bool = False
    raised_floor_height: float = 0.0
    has_drop_ceiling: bool = False
    drop_ceiling_height: float = 0.0
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "polygon": self.polygon.to_dict(),
            "elevation": self.elevation,
            "assembly": self.assembly.to_dict(),
            "is_floor": self.is_floor,
            "physics": self.physics.to_dict(),
            "has_raised_floor": self.has_raised_floor,
            "raised_floor_height": self.raised_floor_height,
            "has_drop_ceiling": self.has_drop_ceiling,
            "drop_ceiling_height": self.drop_ceiling_height,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Slab:
        """Deserialize from dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            polygon=Polygon2D.from_dict(data.get("polygon", {})),
            elevation=float(data.get("elevation", 0.0)),
            assembly=SlabAssembly.from_dict(data.get("assembly", {})),
            is_floor=bool(data.get("is_floor", True)),
            physics=PhysicsProperties.from_dict(data.get("physics", {})),
            has_raised_floor=bool(data.get("has_raised_floor", False)),
            raised_floor_height=float(data.get("raised_floor_height", 0.0)),
            has_drop_ceiling=bool(data.get("has_drop_ceiling", False)),
            drop_ceiling_height=float(data.get("drop_ceiling_height", 0.0)),
            notes=data.get("notes", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate slab geometry.
        
        Returns:
            List of validation error messages
        """
        errors = []
        errors.extend(self.polygon.validate())
        errors.extend(self.assembly.validate())
        
        if self.has_raised_floor and self.raised_floor_height <= 0:
            errors.append("Raised floor height must be > 0 if has_raised_floor is True")
        if self.has_drop_ceiling and self.drop_ceiling_height <= 0:
            errors.append("Drop ceiling height must be > 0 if has_drop_ceiling is True")
        
        errors.extend(self.physics.validate())
        return errors
    
    def area(self) -> float:
        """Calculate slab area in square meters."""
        return self.polygon.area()
    
    def thickness(self) -> float:
        """Get slab thickness from assembly."""
        return self.assembly.total_thickness()
    
    def volume(self) -> float:
        """Calculate slab volume in cubic meters."""
        return self.area() * self.thickness()


@dataclass
class Room:
    """
    A room defined by boundary walls.
    
    Rooms are bounded spaces within a floor, defined by:
    - A polygon boundary (for area calculations)
    - A list of walls that enclose the space
    - Optional floor and ceiling slabs
    
    Attributes:
        id: Unique identifier
        name: Room name/number
        room_type: Type classification
        polygon: Boundary polygon (ordered vertices)
        walls: List of walls bounding this room
        floor_slab: Optional floor slab for this room
        ceiling_slab: Optional ceiling slab
        height: Room height (floor to ceiling) in meters
        elevation: Floor elevation relative to building origin
        occupancy_load: Design occupancy (number of people)
        lighting_level: Target lighting level in lux
        temperature_setpoint: Target temperature in Celsius
        humidity_setpoint: Target relative humidity (0-100)
        is_pressurized: Whether room is pressure-controlled
        pressure_differential: Pressure vs adjacent spaces (Pa)
        tags: Custom tags for filtering/grouping
        notes: Optional notes
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    room_type: str = RoomType.OFFICE.value
    polygon: List[Point3D] = field(default_factory=list)
    walls: List[Wall] = field(default_factory=list)
    floor_slab: Optional[Slab] = None
    ceiling_slab: Optional[Slab] = None
    height: float = 2.7
    elevation: float = 0.0
    occupancy_load: int = 0
    lighting_level: float = 500.0  # lux, typical office
    temperature_setpoint: float = 22.0  # Celsius
    humidity_setpoint: float = 50.0  # %
    is_pressurized: bool = False
    pressure_differential: float = 0.0
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "id": self.id,
            "name": self.name,
            "room_type": self.room_type,
            "polygon": [p.to_dict() for p in self.polygon],
            "walls": [w.to_dict() for w in self.walls],
            "floor_slab": self.floor_slab.to_dict() if self.floor_slab else None,
            "ceiling_slab": self.ceiling_slab.to_dict() if self.ceiling_slab else None,
            "height": self.height,
            "elevation": self.elevation,
            "occupancy_load": self.occupancy_load,
            "lighting_level": self.lighting_level,
            "temperature_setpoint": self.temperature_setpoint,
            "humidity_setpoint": self.humidity_setpoint,
            "is_pressurized": self.is_pressurized,
            "pressure_differential": self.pressure_differential,
            "tags": self.tags,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Room:
        """Deserialize from dictionary."""
        polygon = [Point3D.from_dict(p) for p in data.get("polygon", [])]
        walls = [Wall.from_dict(w) for w in data.get("walls", [])]
        floor_slab = Slab.from_dict(data["floor_slab"]) if data.get("floor_slab") else None
        ceiling_slab = Slab.from_dict(data["ceiling_slab"]) if data.get("ceiling_slab") else None
        
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", ""),
            room_type=data.get("room_type", RoomType.OFFICE.value),
            polygon=polygon,
            walls=walls,
            floor_slab=floor_slab,
            ceiling_slab=ceiling_slab,
            height=float(data.get("height", 2.7)),
            elevation=float(data.get("elevation", 0.0)),
            occupancy_load=int(data.get("occupancy_load", 0)),
            lighting_level=float(data.get("lighting_level", 500.0)),
            temperature_setpoint=float(data.get("temperature_setpoint", 22.0)),
            humidity_setpoint=float(data.get("humidity_setpoint", 50.0)),
            is_pressurized=bool(data.get("is_pressurized", False)),
            pressure_differential=float(data.get("pressure_differential", 0.0)),
            tags=list(data.get("tags", [])),
            notes=data.get("notes", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate room configuration.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Basic validation
        if not self.name:
            errors.append("Room must have a name")
        if len(self.polygon) < 3:
            errors.append("Room polygon must have at least 3 points")
        if self.height <= 0:
            errors.append("Room height must be > 0")
        
        # Wall validation
        for wall in self.walls:
            errors.extend(wall.validate())
        
        # Slab validation
        if self.floor_slab:
            errors.extend(self.floor_slab.validate())
        if self.ceiling_slab:
            errors.extend(self.ceiling_slab.validate())
        
        # Environment validation
        if self.temperature_setpoint < -40 or self.temperature_setpoint > 60:
            errors.append("Temperature setpoint seems unrealistic")
        if self.humidity_setpoint < 0 or self.humidity_setpoint > 100:
            errors.append("Humidity must be 0-100%")
        
        return errors
    
    def floor_area(self) -> float:
        """Calculate room floor area in square meters."""
        if len(self.polygon) < 3:
            return 0.0
        
        # Use shoelace formula for polygon area
        n = len(self.polygon)
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            area += self.polygon[i].x * self.polygon[j].y
            area -= self.polygon[j].x * self.polygon[i].y
        return abs(area) / 2.0
    
    def volume(self) -> float:
        """Calculate room volume in cubic meters."""
        return self.floor_area() * self.height
    
    def perimeter(self) -> float:
        """Calculate room perimeter in meters."""
        if len(self.polygon) < 2:
            return 0.0
        
        total = 0.0
        for i in range(len(self.polygon)):
            j = (i + 1) % len(self.polygon)
            total += self.polygon[i].distance_2d(self.polygon[j])
        return total
    
    def wall_area(self) -> float:
        """Calculate total wall area (gross, without openings)."""
        return sum(wall.gross_area() for wall in self.walls)
    
    def net_wall_area(self) -> float:
        """Calculate net wall area (minus openings)."""
        return sum(wall.net_area() for wall in self.walls)
    
    def opening_area(self) -> float:
        """Calculate total opening area in walls."""
        total = 0.0
        for wall in self.walls:
            total += sum(o.area() for o in wall.openings)
        return total
    
    def centroid(self) -> Point3D:
        """Calculate room centroid."""
        if not self.polygon:
            return Point3D()
        
        cx = sum(p.x for p in self.polygon) / len(self.polygon)
        cy = sum(p.y for p in self.polygon) / len(self.polygon)
        return Point3D(cx, cy, self.elevation + self.height / 2)
    
    def bounding_box(self) -> BoundingBox:
        """Calculate room bounding box."""
        if not self.polygon:
            return BoundingBox()
        
        # Add ceiling height to get full 3D bounds
        floor_points = self.polygon
        ceiling_points = [
            Point3D(p.x, p.y, self.elevation + self.height)
            for p in self.polygon
        ]
        return BoundingBox.from_points(floor_points + ceiling_points)
    
    def add_wall(self, wall: Wall) -> None:
        """Add a wall to this room."""
        self.walls.append(wall)
    
    def remove_wall(self, wall_id: str) -> bool:
        """Remove a wall by ID."""
        for i, wall in enumerate(self.walls):
            if wall.id == wall_id:
                self.walls.pop(i)
                return True
        return False
    
    def get_wall(self, wall_id: str) -> Optional[Wall]:
        """Get a wall by ID."""
        for wall in self.walls:
            if wall.id == wall_id:
                return wall
        return None
    
    def get_all_openings(self) -> List[Opening]:
        """Get all openings from all walls."""
        openings = []
        for wall in self.walls:
            openings.extend(wall.openings)
        return openings
    
    def get_doors(self) -> List[Opening]:
        """Get all door openings."""
        return [o for o in self.get_all_openings() if o.is_door()]
    
    def get_windows(self) -> List[Opening]:
        """Get all window openings."""
        return [o for o in self.get_all_openings() if o.is_window()]


def create_rectangular_room(
    name: str,
    room_type: str,
    width: float,
    depth: float,
    height: float,
    origin: Point3D = None,
    create_walls: bool = True
) -> Room:
    """
    Create a simple rectangular room.
    
    Args:
        name: Room name
        room_type: Room type
        width: Room width (X direction) in meters
        depth: Room depth (Y direction) in meters
        height: Room height in meters
        origin: Corner position (default origin)
        create_walls: Whether to auto-generate walls
        
    Returns:
        Configured room
    """
    if origin is None:
        origin = Point3D()
    
    # Create polygon corners
    polygon = [
        Point3D(origin.x, origin.y, origin.z),
        Point3D(origin.x + width, origin.y, origin.z),
        Point3D(origin.x + width, origin.y + depth, origin.z),
        Point3D(origin.x, origin.y + depth, origin.z)
    ]
    
    room = Room(
        name=name,
        room_type=room_type,
        polygon=polygon,
        height=height,
        elevation=origin.z
    )
    
    if create_walls:
        # Create walls along each edge
        from .wall import create_standard_interior_wall
        
        for i in range(4):
            j = (i + 1) % 4
            wall = create_standard_interior_wall(
                start=polygon[i],
                end=polygon[j],
                height=height
            )
            room.add_wall(wall)
    
    return room

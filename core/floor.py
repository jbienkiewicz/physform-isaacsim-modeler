"""
floor.py - Floor level containers.

All dimensions are in METERS.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
import uuid

from .geometry import Point3D, BoundingBox, Polygon2D
from .physics import SlabAssembly, MaterialLayer, get_concrete_physics
from .room import Room, Slab
from .stair import Stair


@dataclass
class Floor:
    """
    A floor level within a building.
    
    Floors organize rooms, slabs, and vertical circulation at a specific
    elevation. Level 0 is typically ground floor, positive levels go up,
    negative levels are below grade (basement).
    
    Attributes:
        id: Unique identifier
        level: Floor level number (0 = ground, 1 = first, -1 = basement)
        name: Floor name (e.g., "Ground Floor", "Level 2", "Basement")
        elevation: Elevation of floor surface above building origin (meters)
        height: Floor-to-floor height in meters
        rooms: List of rooms on this floor
        slabs: List of floor/ceiling slabs
        stairs: List of stairs starting from this floor
        outline: Optional floor plate outline polygon
        gross_area: Gross floor area in square meters
        is_below_grade: Whether this floor is below ground level
        notes: Optional notes
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    level: int = 0
    name: str = ""
    elevation: float = 0.0
    height: float = 3.0  # floor-to-floor height
    rooms: List[Room] = field(default_factory=list)
    slabs: List[Slab] = field(default_factory=list)
    stairs: List[Stair] = field(default_factory=list)
    outline: Optional[Polygon2D] = None
    gross_area: float = 0.0
    is_below_grade: bool = False
    notes: str = ""
    
    def __post_init__(self):
        """Generate default name if not provided."""
        if not self.name:
            if self.level == 0:
                self.name = "Ground Floor"
            elif self.level > 0:
                self.name = f"Level {self.level}"
            else:
                self.name = f"Basement {abs(self.level)}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "id": self.id,
            "level": self.level,
            "name": self.name,
            "elevation": self.elevation,
            "height": self.height,
            "rooms": [r.to_dict() for r in self.rooms],
            "slabs": [s.to_dict() for s in self.slabs],
            "stairs": [st.to_dict() for st in self.stairs],
            "outline": self.outline.to_dict() if self.outline else None,
            "gross_area": self.gross_area,
            "is_below_grade": self.is_below_grade,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Floor:
        """Deserialize from dictionary."""
        rooms = [Room.from_dict(r) for r in data.get("rooms", [])]
        slabs = [Slab.from_dict(s) for s in data.get("slabs", [])]
        stairs = [Stair.from_dict(st) for st in data.get("stairs", [])]
        outline = Polygon2D.from_dict(data["outline"]) if data.get("outline") else None
        
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            level=int(data.get("level", 0)),
            name=data.get("name", ""),
            elevation=float(data.get("elevation", 0.0)),
            height=float(data.get("height", 3.0)),
            rooms=rooms,
            slabs=slabs,
            stairs=stairs,
            outline=outline,
            gross_area=float(data.get("gross_area", 0.0)),
            is_below_grade=bool(data.get("is_below_grade", False)),
            notes=data.get("notes", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate floor configuration.
        
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Height validation
        if self.height <= 0:
            errors.append("Floor height must be > 0")
        if self.height < 2.4:
            errors.append("Floor height < 2.4m may not meet code minimum")
        if self.height > 10.0:
            errors.append("Floor height > 10m seems unusually high")
        
        # Room validation
        for room in self.rooms:
            room_errors = room.validate()
            for err in room_errors:
                errors.append(f"Room '{room.name}': {err}")
        
        # Slab validation
        for slab in self.slabs:
            errors.extend(slab.validate())
        
        # Stair validation
        for stair in self.stairs:
            stair_errors = stair.validate()
            if stair.start_floor != self.level:
                errors.append(f"Stair {stair.id} start_floor doesn't match floor level")
            errors.extend(stair_errors)
        
        # Outline validation
        if self.outline:
            errors.extend(self.outline.validate())
        
        return errors
    
    def ceiling_elevation(self) -> float:
        """Get elevation of ceiling (top of this floor's space)."""
        return self.elevation + self.height
    
    def calculate_gross_area(self) -> float:
        """
        Calculate gross floor area from outline or sum of room areas.
        
        Returns:
            Gross floor area in square meters
        """
        if self.outline:
            return self.outline.area()
        return sum(room.floor_area() for room in self.rooms)
    
    def calculate_net_area(self) -> float:
        """
        Calculate net usable floor area (rooms only).
        
        Returns:
            Net floor area in square meters
        """
        return sum(room.floor_area() for room in self.rooms)
    
    def room_count(self) -> int:
        """Get number of rooms on this floor."""
        return len(self.rooms)
    
    def bounding_box(self) -> BoundingBox:
        """Calculate bounding box for all rooms on this floor."""
        if not self.rooms:
            return BoundingBox(
                min=Point3D(0, 0, self.elevation),
                max=Point3D(0, 0, self.ceiling_elevation())
            )
        
        all_points = []
        for room in self.rooms:
            bbox = room.bounding_box()
            all_points.extend([bbox.min, bbox.max])
        
        return BoundingBox.from_points(all_points)
    
    def add_room(self, room: Room) -> None:
        """Add a room to this floor."""
        room.elevation = self.elevation
        self.rooms.append(room)
    
    def remove_room(self, room_id: str) -> bool:
        """Remove a room by ID."""
        for i, room in enumerate(self.rooms):
            if room.id == room_id:
                self.rooms.pop(i)
                return True
        return False
    
    def get_room(self, room_id: str) -> Optional[Room]:
        """Get a room by ID."""
        for room in self.rooms:
            if room.id == room_id:
                return room
        return None
    
    def get_room_by_name(self, name: str) -> Optional[Room]:
        """Get a room by name (first match)."""
        for room in self.rooms:
            if room.name == name:
                return room
        return None
    
    def get_rooms_by_type(self, room_type: str) -> List[Room]:
        """Get all rooms of a specific type."""
        return [room for room in self.rooms if room.room_type == room_type]
    
    def add_slab(self, slab: Slab) -> None:
        """Add a slab to this floor."""
        self.slabs.append(slab)
    
    def add_stair(self, stair: Stair) -> None:
        """Add a stair starting from this floor."""
        stair.start_floor = self.level
        self.stairs.append(stair)
    
    def get_all_walls(self) -> List:
        """Get all walls from all rooms on this floor."""
        walls = []
        for room in self.rooms:
            walls.extend(room.walls)
        return walls
    
    def get_all_openings(self) -> List:
        """Get all openings from all rooms on this floor."""
        openings = []
        for room in self.rooms:
            openings.extend(room.get_all_openings())
        return openings
    
    def total_wall_length(self) -> float:
        """Calculate total wall length on this floor."""
        return sum(wall.length() for wall in self.get_all_walls())
    
    def total_wall_area(self) -> float:
        """Calculate total wall area on this floor."""
        return sum(wall.gross_area() for wall in self.get_all_walls())


def create_floor_from_rooms(
    level: int,
    height: float,
    rooms: List[Room],
    name: str = ""
) -> Floor:
    """
    Create a floor from a list of rooms.
    
    Args:
        level: Floor level number
        height: Floor-to-floor height
        rooms: List of Room objects
        name: Optional floor name
        
    Returns:
        Configured Floor object
    """
    floor = Floor(
        level=level,
        name=name,
        height=height
    )
    
    # Calculate elevation from level
    floor.elevation = level * height
    
    for room in rooms:
        floor.add_room(room)
    
    floor.gross_area = floor.calculate_gross_area()
    
    return floor


def create_empty_floor(
    level: int,
    height: float = 3.0,
    name: str = ""
) -> Floor:
    """
    Create an empty floor placeholder.
    
    Args:
        level: Floor level number
        height: Floor-to-floor height
        name: Optional floor name
        
    Returns:
        Empty Floor object
    """
    return Floor(
        level=level,
        name=name,
        height=height,
        elevation=level * height
    )

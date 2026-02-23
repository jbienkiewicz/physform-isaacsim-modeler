"""
building.py - Top-level building container.

All dimensions are in METERS.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
from enum import Enum
import uuid
import json

from .geometry import Point3D, BoundingBox, Transform
from .floor import Floor
from .room import Room
from .wall import Wall
from .stair import Stair


class BuildingArchetype(Enum):
    """Standard building archetypes for classification."""
    OFFICE = "office"
    WAREHOUSE = "warehouse"
    HOSPITAL = "hospital"
    SCHOOL = "school"
    RETAIL = "retail"
    HOTEL = "hotel"
    RESIDENTIAL_SINGLE = "residential_single"
    RESIDENTIAL_MULTI = "residential_multi"
    INDUSTRIAL = "industrial"
    DATA_CENTER = "data_center"
    LABORATORY = "laboratory"
    MIXED_USE = "mixed_use"
    CUSTOM = "custom"


@dataclass
class GeoLocation:
    """
    Geographic location for the building.
    
    Attributes:
        latitude: Latitude in decimal degrees
        longitude: Longitude in decimal degrees
        altitude: Altitude above sea level in meters
        address: Street address
        city: City name
        country: Country name
        timezone: Timezone string (e.g., "America/New_York")
    """
    latitude: float = 0.0
    longitude: float = 0.0
    altitude: float = 0.0
    address: str = ""
    city: str = ""
    country: str = ""
    timezone: str = "UTC"
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "altitude": self.altitude,
            "address": self.address,
            "city": self.city,
            "country": self.country,
            "timezone": self.timezone
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> GeoLocation:
        """Deserialize from dictionary."""
        return cls(
            latitude=float(data.get("latitude", 0.0)),
            longitude=float(data.get("longitude", 0.0)),
            altitude=float(data.get("altitude", 0.0)),
            address=data.get("address", ""),
            city=data.get("city", ""),
            country=data.get("country", ""),
            timezone=data.get("timezone", "UTC")
        )


@dataclass
class BuildingMetadata:
    """
    Metadata about the building.
    
    Attributes:
        archetype: Building type classification
        target_area: Target gross floor area in square meters
        created_at: Timestamp when building was created
        modified_at: Timestamp when building was last modified
        author: Name of the creator/author
        version: Model version string
        description: Description of the building
        building_code: Applicable building code (e.g., "IBC 2021")
        occupancy_class: Building code occupancy classification
        construction_type: Construction type classification
        year_built: Year of construction
        year_renovated: Year of last major renovation
        tags: Custom tags for organization
    """
    archetype: str = BuildingArchetype.OFFICE.value
    target_area: float = 0.0
    created_at: str = ""  # ISO format timestamp
    modified_at: str = ""
    author: str = ""
    version: str = "1.0.0"
    description: str = ""
    building_code: str = ""
    occupancy_class: str = ""
    construction_type: str = ""
    year_built: int = 0
    year_renovated: int = 0
    tags: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Set creation timestamp if not provided."""
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()
        if not self.modified_at:
            self.modified_at = self.created_at
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "archetype": self.archetype,
            "target_area": self.target_area,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
            "author": self.author,
            "version": self.version,
            "description": self.description,
            "building_code": self.building_code,
            "occupancy_class": self.occupancy_class,
            "construction_type": self.construction_type,
            "year_built": self.year_built,
            "year_renovated": self.year_renovated,
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> BuildingMetadata:
        """Deserialize from dictionary."""
        return cls(
            archetype=data.get("archetype", BuildingArchetype.OFFICE.value),
            target_area=float(data.get("target_area", 0.0)),
            created_at=data.get("created_at", ""),
            modified_at=data.get("modified_at", ""),
            author=data.get("author", ""),
            version=data.get("version", "1.0.0"),
            description=data.get("description", ""),
            building_code=data.get("building_code", ""),
            occupancy_class=data.get("occupancy_class", ""),
            construction_type=data.get("construction_type", ""),
            year_built=int(data.get("year_built", 0)),
            year_renovated=int(data.get("year_renovated", 0)),
            tags=list(data.get("tags", []))
        )
    
    def update_modified(self) -> None:
        """Update the modified timestamp."""
        self.modified_at = datetime.utcnow().isoformat()


@dataclass
class Building:
    """
    Top-level building container.
    
    A Building is the root object of the model hierarchy, containing:
    - Multiple floors at different elevations
    - Building-wide metadata and properties
    - Geographic location information
    - Global coordinate transform
    
    Attributes:
        id: Unique identifier
        name: Building name
        floors: List of floors in the building
        metadata: Building metadata
        location: Geographic location
        transform: Global transform (position, rotation, scale)
        default_floor_height: Default floor-to-floor height for new floors
        ground_elevation: Elevation of ground floor above datum (meters)
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "New Building"
    floors: List[Floor] = field(default_factory=list)
    metadata: BuildingMetadata = field(default_factory=BuildingMetadata)
    location: GeoLocation = field(default_factory=GeoLocation)
    transform: Transform = field(default_factory=Transform)
    default_floor_height: float = 3.0
    ground_elevation: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "id": self.id,
            "name": self.name,
            "floors": [f.to_dict() for f in self.floors],
            "metadata": self.metadata.to_dict(),
            "location": self.location.to_dict(),
            "transform": self.transform.to_dict(),
            "default_floor_height": self.default_floor_height,
            "ground_elevation": self.ground_elevation
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Building:
        """Deserialize from dictionary."""
        floors = [Floor.from_dict(f) for f in data.get("floors", [])]
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            name=data.get("name", "New Building"),
            floors=floors,
            metadata=BuildingMetadata.from_dict(data.get("metadata", {})),
            location=GeoLocation.from_dict(data.get("location", {})),
            transform=Transform.from_dict(data.get("transform", {})),
            default_floor_height=float(data.get("default_floor_height", 3.0)),
            ground_elevation=float(data.get("ground_elevation", 0.0))
        )
    
    def to_json(self, indent: int = 2) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), indent=indent)
    
    @classmethod
    def from_json(cls, json_str: str) -> Building:
        """Deserialize from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    def save(self, filepath: str) -> None:
        """Save building to JSON file."""
        with open(filepath, 'w') as f:
            f.write(self.to_json())
        self.metadata.update_modified()
    
    @classmethod
    def load(cls, filepath: str) -> Building:
        """Load building from JSON file."""
        with open(filepath, 'r') as f:
            return cls.from_json(f.read())
    
    def validate(self) -> List[str]:
        """
        Validate entire building model.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Basic validation
        if not self.name:
            errors.append("Building must have a name")
        
        # Floor validation
        if not self.floors:
            errors.append("Building must have at least one floor")
        
        # Check for duplicate floor levels
        levels = [f.level for f in self.floors]
        if len(levels) != len(set(levels)):
            errors.append("Duplicate floor levels found")
        
        # Validate each floor
        for floor in self.floors:
            floor_errors = floor.validate()
            for err in floor_errors:
                errors.append(f"Floor '{floor.name}': {err}")
        
        # Check floor heights are consistent
        for floor in self.floors:
            if floor.height <= 0:
                errors.append(f"Floor '{floor.name}' has invalid height")
        
        # Validate transform
        errors.extend(self.transform.validate())
        
        return errors
    
    def is_valid(self) -> bool:
        """Check if building model is valid."""
        return len(self.validate()) == 0
    
    # =========================================================================
    # Floor management
    # =========================================================================
    
    def add_floor(self, floor: Floor) -> None:
        """Add a floor to the building."""
        self.floors.append(floor)
        self._sort_floors()
        self.metadata.update_modified()
    
    def remove_floor(self, floor_id: str) -> bool:
        """Remove a floor by ID."""
        for i, floor in enumerate(self.floors):
            if floor.id == floor_id:
                self.floors.pop(i)
                self.metadata.update_modified()
                return True
        return False
    
    def get_floor(self, floor_id: str) -> Optional[Floor]:
        """Get a floor by ID."""
        for floor in self.floors:
            if floor.id == floor_id:
                return floor
        return None
    
    def get_floor_by_level(self, level: int) -> Optional[Floor]:
        """Get a floor by level number."""
        for floor in self.floors:
            if floor.level == level:
                return floor
        return None
    
    def _sort_floors(self) -> None:
        """Sort floors by level (lowest to highest)."""
        self.floors.sort(key=lambda f: f.level)
    
    # =========================================================================
    # Computed properties
    # =========================================================================
    
    def floor_count(self) -> int:
        """Get number of floors."""
        return len(self.floors)
    
    def above_grade_floors(self) -> int:
        """Get number of floors above grade."""
        return sum(1 for f in self.floors if not f.is_below_grade)
    
    def below_grade_floors(self) -> int:
        """Get number of floors below grade."""
        return sum(1 for f in self.floors if f.is_below_grade)
    
    def total_height(self) -> float:
        """Calculate total building height (above ground)."""
        above_grade = [f for f in self.floors if not f.is_below_grade]
        if not above_grade:
            return 0.0
        return sum(f.height for f in above_grade)
    
    def total_depth(self) -> float:
        """Calculate total below-grade depth."""
        below_grade = [f for f in self.floors if f.is_below_grade]
        if not below_grade:
            return 0.0
        return sum(f.height for f in below_grade)
    
    def gross_floor_area(self) -> float:
        """Calculate total gross floor area across all floors."""
        return sum(f.calculate_gross_area() for f in self.floors)
    
    def net_floor_area(self) -> float:
        """Calculate total net floor area (usable room area)."""
        return sum(f.calculate_net_area() for f in self.floors)
    
    def room_count(self) -> int:
        """Get total number of rooms in building."""
        return sum(f.room_count() for f in self.floors)
    
    def bounding_box(self) -> BoundingBox:
        """Calculate bounding box for entire building."""
        if not self.floors:
            return BoundingBox()
        
        all_points = []
        for floor in self.floors:
            bbox = floor.bounding_box()
            all_points.extend([bbox.min, bbox.max])
        
        return BoundingBox.from_points(all_points)
    
    # =========================================================================
    # Element queries
    # =========================================================================
    
    def get_all_rooms(self) -> List[Room]:
        """Get all rooms from all floors."""
        rooms = []
        for floor in self.floors:
            rooms.extend(floor.rooms)
        return rooms
    
    def get_all_walls(self) -> List[Wall]:
        """Get all walls from all floors."""
        walls = []
        for floor in self.floors:
            walls.extend(floor.get_all_walls())
        return walls
    
    def get_all_stairs(self) -> List[Stair]:
        """Get all stairs from all floors."""
        stairs = []
        for floor in self.floors:
            stairs.extend(floor.stairs)
        return stairs
    
    def find_room(self, room_id: str) -> Optional[Room]:
        """Find a room by ID anywhere in the building."""
        for floor in self.floors:
            room = floor.get_room(room_id)
            if room:
                return room
        return None
    
    def find_wall(self, wall_id: str) -> Optional[Wall]:
        """Find a wall by ID anywhere in the building."""
        for wall in self.get_all_walls():
            if wall.id == wall_id:
                return wall
        return None


def create_simple_building(
    name: str,
    num_floors: int = 1,
    floor_height: float = 3.0,
    archetype: str = BuildingArchetype.OFFICE.value
) -> Building:
    """
    Create a simple building with empty floors.
    
    Args:
        name: Building name
        num_floors: Number of floors to create
        floor_height: Height of each floor
        archetype: Building archetype
        
    Returns:
        Configured Building object
    """
    from .floor import create_empty_floor
    
    building = Building(
        name=name,
        default_floor_height=floor_height,
        metadata=BuildingMetadata(archetype=archetype)
    )
    
    for level in range(num_floors):
        floor = create_empty_floor(level=level, height=floor_height)
        building.add_floor(floor)
    
    return building

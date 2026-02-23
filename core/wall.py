"""
wall.py - Wall elements with openings and physics properties.

All dimensions are in METERS.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum
import uuid
import math

from .geometry import Point3D, BoundingBox, Vector3D
from .physics import (
    PhysicsProperties, WallAssembly, MaterialLayer,
    get_drywall_physics, get_insulation_physics, get_wood_physics
)
from .opening import Opening


class WallType(Enum):
    """Types of walls by function."""
    INTERIOR = "interior"
    EXTERIOR = "exterior"
    PARTITION = "partition"  # Non-structural interior
    FIRE_WALL = "fire_wall"
    SHEAR_WALL = "shear_wall"
    CURTAIN_WALL = "curtain_wall"
    FOUNDATION = "foundation"


@dataclass
class Wall:
    """
    A wall element defined by start and end points.
    
    Walls are vertical planar elements with:
    - A defined thickness (built perpendicular to the wall line)
    - A height from the floor
    - An assembly defining material layers
    - Optional openings (doors, windows)
    
    The wall extends from floor level (z=0 relative to the floor)
    upward by the specified height.
    
    Attributes:
        id: Unique identifier
        start: Start point of wall centerline
        end: End point of wall centerline
        height: Wall height in meters
        thickness: Total wall thickness in meters (computed from assembly if not set)
        assembly: Multi-layer wall construction
        openings: List of doors, windows, etc.
        physics: Overall physics properties (averaged/computed from assembly)
        wall_type: Functional type of wall
        is_structural: Whether wall is load-bearing
        fire_rating_hours: Fire resistance rating in hours
        notes: Optional notes/description
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    start: Point3D = field(default_factory=Point3D)
    end: Point3D = field(default_factory=Point3D)
    height: float = 2.7  # ~9' typical floor-to-ceiling
    thickness: float = 0.0  # 0 means compute from assembly
    assembly: WallAssembly = field(default_factory=WallAssembly)
    openings: List[Opening] = field(default_factory=list)
    physics: PhysicsProperties = field(default_factory=PhysicsProperties)
    wall_type: str = WallType.INTERIOR.value
    is_structural: bool = False
    fire_rating_hours: float = 0.0
    notes: str = ""
    
    def __post_init__(self):
        """Compute thickness from assembly if not set."""
        if self.thickness <= 0.0 and self.assembly.layers:
            self.thickness = self.assembly.total_thickness()
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "id": self.id,
            "start": self.start.to_dict(),
            "end": self.end.to_dict(),
            "height": self.height,
            "thickness": self.get_thickness(),
            "assembly": self.assembly.to_dict(),
            "openings": [o.to_dict() for o in self.openings],
            "physics": self.physics.to_dict(),
            "wall_type": self.wall_type,
            "is_structural": self.is_structural,
            "fire_rating_hours": self.fire_rating_hours,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Wall:
        """Deserialize from dictionary."""
        openings = [Opening.from_dict(o) for o in data.get("openings", [])]
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            start=Point3D.from_dict(data.get("start", {})),
            end=Point3D.from_dict(data.get("end", {})),
            height=float(data.get("height", 2.7)),
            thickness=float(data.get("thickness", 0.0)),
            assembly=WallAssembly.from_dict(data.get("assembly", {})),
            openings=openings,
            physics=PhysicsProperties.from_dict(data.get("physics", {})),
            wall_type=data.get("wall_type", WallType.INTERIOR.value),
            is_structural=bool(data.get("is_structural", False)),
            fire_rating_hours=float(data.get("fire_rating_hours", 0.0)),
            notes=data.get("notes", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate wall geometry and properties.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Geometry validation
        if self.length() < 0.01:
            errors.append("Wall length must be > 0.01m (essentially zero-length wall)")
        if self.height <= 0.0:
            errors.append("Wall height must be > 0")
        if self.get_thickness() <= 0.0:
            errors.append("Wall thickness must be > 0")
        
        # Start and end should have same Z (walls are vertical)
        if abs(self.start.z - self.end.z) > 0.001:
            errors.append("Wall start and end should have same Z coordinate")
        
        # Assembly validation
        errors.extend(self.assembly.validate())
        
        # Opening validation
        wall_length = self.length()
        for opening in self.openings:
            errors.extend(opening.validate())
            
            # Check opening fits within wall
            half_width = opening.width / 2
            if opening.position - half_width < 0:
                errors.append(f"Opening {opening.id} extends past wall start")
            if opening.position + half_width > wall_length:
                errors.append(f"Opening {opening.id} extends past wall end")
            if opening.top_height() > self.height:
                errors.append(f"Opening {opening.id} extends above wall height")
        
        # Check for overlapping openings
        sorted_openings = sorted(self.openings, key=lambda o: o.position)
        for i in range(len(sorted_openings) - 1):
            o1 = sorted_openings[i]
            o2 = sorted_openings[i + 1]
            o1_end = o1.position + o1.width / 2
            o2_start = o2.position - o2.width / 2
            if o1_end > o2_start:
                errors.append(f"Openings {o1.id} and {o2.id} overlap")
        
        # Physics validation
        errors.extend(self.physics.validate())
        
        return errors
    
    def length(self) -> float:
        """Calculate wall length in meters."""
        return self.start.distance_2d(self.end)
    
    def get_thickness(self) -> float:
        """Get wall thickness (from explicit value or assembly)."""
        if self.thickness > 0.0:
            return self.thickness
        return self.assembly.total_thickness() if self.assembly.layers else 0.15
    
    def direction(self) -> Vector3D:
        """Get normalized direction vector along wall."""
        dx = self.end.x - self.start.x
        dy = self.end.y - self.start.y
        length = self.length()
        if length == 0:
            return Vector3D(1, 0, 0)
        return Vector3D(dx / length, dy / length, 0)
    
    def normal(self) -> Vector3D:
        """Get normalized normal vector (perpendicular to wall in XY plane)."""
        d = self.direction()
        # Rotate 90 degrees in XY plane
        return Vector3D(-d.y, d.x, 0)
    
    def midpoint(self) -> Point3D:
        """Get midpoint of wall centerline."""
        return Point3D(
            (self.start.x + self.end.x) / 2,
            (self.start.y + self.end.y) / 2,
            (self.start.z + self.end.z) / 2
        )
    
    def gross_area(self) -> float:
        """Calculate gross wall area (without subtracting openings)."""
        return self.length() * self.height
    
    def net_area(self) -> float:
        """Calculate net wall area (subtracting openings)."""
        opening_area = sum(o.area() for o in self.openings)
        return self.gross_area() - opening_area
    
    def volume(self) -> float:
        """Calculate wall volume in cubic meters."""
        return self.net_area() * self.get_thickness()
    
    def bounding_box(self) -> BoundingBox:
        """Calculate axis-aligned bounding box for this wall."""
        half_thickness = self.get_thickness() / 2
        normal = self.normal()
        
        # Get all corner points
        corners = []
        for point in [self.start, self.end]:
            for z in [point.z, point.z + self.height]:
                for sign in [-1, 1]:
                    corners.append(Point3D(
                        point.x + sign * half_thickness * normal.x,
                        point.y + sign * half_thickness * normal.y,
                        z
                    ))
        
        return BoundingBox.from_points(corners)
    
    def point_at(self, distance: float) -> Point3D:
        """
        Get a point along the wall centerline at given distance from start.
        
        Args:
            distance: Distance from start point in meters
            
        Returns:
            Point3D on the wall centerline
        """
        d = self.direction()
        return Point3D(
            self.start.x + d.x * distance,
            self.start.y + d.y * distance,
            self.start.z + d.z * distance
        )
    
    def add_opening(self, opening: Opening) -> None:
        """Add an opening to this wall."""
        self.openings.append(opening)
    
    def remove_opening(self, opening_id: str) -> bool:
        """
        Remove an opening by ID.
        
        Returns:
            True if opening was found and removed
        """
        for i, opening in enumerate(self.openings):
            if opening.id == opening_id:
                self.openings.pop(i)
                return True
        return False
    
    def get_opening(self, opening_id: str) -> Optional[Opening]:
        """Get an opening by ID."""
        for opening in self.openings:
            if opening.id == opening_id:
                return opening
        return None


def create_standard_interior_wall(
    start: Point3D,
    end: Point3D,
    height: float = 2.7
) -> Wall:
    """
    Create a standard 2x4 wood stud interior wall.
    
    Assembly: 1/2" drywall | 3.5" stud cavity w/insulation | 1/2" drywall
    Total thickness: ~4.5" (0.114m)
    
    Args:
        start: Wall start point
        end: Wall end point
        height: Wall height (default 2.7m)
        
    Returns:
        Configured interior wall
    """
    assembly = WallAssembly(
        name="2x4 Wood Stud Interior",
        layers=[
            MaterialLayer(
                name="Gypsum Board",
                thickness=0.013,  # 1/2"
                physics=get_drywall_physics()
            ),
            MaterialLayer(
                name="Stud Cavity w/Insulation",
                thickness=0.089,  # 3.5"
                physics=get_insulation_physics()
            ),
            MaterialLayer(
                name="Gypsum Board",
                thickness=0.013,  # 1/2"
                physics=get_drywall_physics()
            )
        ],
        description="Standard interior partition wall"
    )
    
    return Wall(
        start=start,
        end=end,
        height=height,
        assembly=assembly,
        wall_type=WallType.INTERIOR.value,
        is_structural=False
    )


def create_standard_exterior_wall(
    start: Point3D,
    end: Point3D,
    height: float = 2.7
) -> Wall:
    """
    Create a standard 2x6 wood stud exterior wall.
    
    Assembly: 1/2" drywall | 5.5" stud cavity w/insulation | 1/2" sheathing | siding
    Total thickness: ~6.5" (0.165m)
    
    Args:
        start: Wall start point
        end: Wall end point
        height: Wall height
        
    Returns:
        Configured exterior wall
    """
    assembly = WallAssembly(
        name="2x6 Wood Stud Exterior",
        layers=[
            MaterialLayer(
                name="Gypsum Board",
                thickness=0.013,
                physics=get_drywall_physics()
            ),
            MaterialLayer(
                name="Stud Cavity w/Insulation",
                thickness=0.140,  # 5.5"
                physics=get_insulation_physics()
            ),
            MaterialLayer(
                name="Sheathing",
                thickness=0.013,
                physics=get_wood_physics()
            )
        ],
        description="Standard exterior wall with insulation"
    )
    
    return Wall(
        start=start,
        end=end,
        height=height,
        assembly=assembly,
        wall_type=WallType.EXTERIOR.value,
        is_structural=True
    )

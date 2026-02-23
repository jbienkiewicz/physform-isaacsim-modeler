"""
stair.py - Stair and vertical circulation elements.

All dimensions are in METERS.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
import uuid
import math

from .geometry import Point3D, BoundingBox, Transform
from .physics import PhysicsProperties, get_concrete_physics, get_wood_physics, get_steel_physics


class StairType(Enum):
    """Types of stairs by configuration."""
    STRAIGHT = "straight"
    L_SHAPED = "l_shaped"
    U_SHAPED = "u_shaped"
    WINDER = "winder"  # L-shape with pie-shaped steps at turn
    SPIRAL = "spiral"
    CURVED = "curved"
    SCISSOR = "scissor"  # Two interlocking flights


class StairMaterial(Enum):
    """Common stair materials."""
    CONCRETE = "concrete"
    WOOD = "wood"
    STEEL = "steel"
    GLASS = "glass"
    STONE = "stone"


class HandrailSide(Enum):
    """Which side(s) have handrails."""
    LEFT = "left"
    RIGHT = "right"
    BOTH = "both"
    NONE = "none"


@dataclass
class StairFlight:
    """
    A single flight (run) of stairs between landings.
    
    Attributes:
        num_risers: Number of risers in this flight
        direction: Direction of travel in degrees (0 = +X, 90 = +Y)
        start_position: Starting point of this flight
    """
    num_risers: int = 12
    direction: float = 0.0  # degrees
    start_position: Point3D = field(default_factory=Point3D)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "num_risers": self.num_risers,
            "direction": self.direction,
            "start_position": self.start_position.to_dict()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> StairFlight:
        """Deserialize from dictionary."""
        return cls(
            num_risers=int(data.get("num_risers", 12)),
            direction=float(data.get("direction", 0.0)),
            start_position=Point3D.from_dict(data.get("start_position", {}))
        )


@dataclass
class Landing:
    """
    A landing platform between stair flights.
    
    Attributes:
        width: Landing width in meters
        depth: Landing depth in meters
        position: Position of landing corner
        elevation: Height from reference floor
    """
    width: float = 1.2
    depth: float = 1.2
    position: Point3D = field(default_factory=Point3D)
    elevation: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "width": self.width,
            "depth": self.depth,
            "position": self.position.to_dict(),
            "elevation": self.elevation
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Landing:
        """Deserialize from dictionary."""
        return cls(
            width=float(data.get("width", 1.2)),
            depth=float(data.get("depth", 1.2)),
            position=Point3D.from_dict(data.get("position", {})),
            elevation=float(data.get("elevation", 0.0))
        )
    
    def area(self) -> float:
        """Calculate landing area."""
        return self.width * self.depth


@dataclass
class Stair:
    """
    A stair connecting two floors.
    
    Stairs are defined by their type, dimensions, and the floors they connect.
    The stair geometry is computed from these parameters following building
    code requirements.
    
    Attributes:
        id: Unique identifier
        start_floor: Floor level where stair starts (bottom)
        end_floor: Floor level where stair ends (top)
        stair_type: Configuration type (straight, L, U, spiral)
        width: Stair width in meters (clear width between walls/rails)
        tread_depth: Horizontal depth of each step in meters
        riser_height: Vertical height of each step in meters
        material: Primary stair material
        position: Starting position (bottom of first riser)
        rotation: Rotation angle in degrees (direction of ascent)
        flights: List of stair flights (for multi-flight stairs)
        landings: List of intermediate landings
        physics: Physics properties
        handrail_side: Which sides have handrails
        handrail_height: Handrail height above nosing in meters
        nosing_depth: Tread nosing overhang in meters
        is_enclosed: Whether stair is in an enclosed stairwell
        is_fire_stair: Whether this is a fire escape stair
        headroom: Minimum headroom clearance in meters
        notes: Optional notes
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    start_floor: int = 0
    end_floor: int = 1
    stair_type: str = StairType.STRAIGHT.value
    width: float = 1.0  # ~40" minimum residential
    tread_depth: float = 0.28  # ~11" typical
    riser_height: float = 0.18  # ~7" typical
    material: str = StairMaterial.CONCRETE.value
    position: Point3D = field(default_factory=Point3D)
    rotation: float = 0.0  # degrees
    flights: List[StairFlight] = field(default_factory=list)
    landings: List[Landing] = field(default_factory=list)
    physics: PhysicsProperties = field(default_factory=get_concrete_physics)
    handrail_side: str = HandrailSide.BOTH.value
    handrail_height: float = 0.9  # ~36"
    nosing_depth: float = 0.025  # ~1"
    is_enclosed: bool = False
    is_fire_stair: bool = False
    headroom: float = 2.0  # ~6'8" minimum
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "id": self.id,
            "start_floor": self.start_floor,
            "end_floor": self.end_floor,
            "stair_type": self.stair_type,
            "width": self.width,
            "tread_depth": self.tread_depth,
            "riser_height": self.riser_height,
            "material": self.material,
            "position": self.position.to_dict(),
            "rotation": self.rotation,
            "flights": [f.to_dict() for f in self.flights],
            "landings": [l.to_dict() for l in self.landings],
            "physics": self.physics.to_dict(),
            "handrail_side": self.handrail_side,
            "handrail_height": self.handrail_height,
            "nosing_depth": self.nosing_depth,
            "is_enclosed": self.is_enclosed,
            "is_fire_stair": self.is_fire_stair,
            "headroom": self.headroom,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Stair:
        """Deserialize from dictionary."""
        flights = [StairFlight.from_dict(f) for f in data.get("flights", [])]
        landings = [Landing.from_dict(l) for l in data.get("landings", [])]
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            start_floor=int(data.get("start_floor", 0)),
            end_floor=int(data.get("end_floor", 1)),
            stair_type=data.get("stair_type", StairType.STRAIGHT.value),
            width=float(data.get("width", 1.0)),
            tread_depth=float(data.get("tread_depth", 0.28)),
            riser_height=float(data.get("riser_height", 0.18)),
            material=data.get("material", StairMaterial.CONCRETE.value),
            position=Point3D.from_dict(data.get("position", {})),
            rotation=float(data.get("rotation", 0.0)),
            flights=flights,
            landings=landings,
            physics=PhysicsProperties.from_dict(data.get("physics", {})),
            handrail_side=data.get("handrail_side", HandrailSide.BOTH.value),
            handrail_height=float(data.get("handrail_height", 0.9)),
            nosing_depth=float(data.get("nosing_depth", 0.025)),
            is_enclosed=bool(data.get("is_enclosed", False)),
            is_fire_stair=bool(data.get("is_fire_stair", False)),
            headroom=float(data.get("headroom", 2.0)),
            notes=data.get("notes", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate stair geometry against building code requirements.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Floor validation
        if self.start_floor >= self.end_floor:
            errors.append("start_floor must be less than end_floor")
        
        # Dimension validation (based on IBC requirements)
        if self.width < 0.9:
            errors.append("Stair width must be >= 0.9m (IBC minimum)")
        if self.tread_depth < 0.25:
            errors.append("Tread depth must be >= 0.25m (IBC minimum 10\")")
        if self.tread_depth > 0.35:
            errors.append("Tread depth > 0.35m may be uncomfortable")
        if self.riser_height < 0.10:
            errors.append("Riser height must be >= 0.10m (4\")")
        if self.riser_height > 0.20:
            errors.append("Riser height must be <= 0.20m (IBC max 7.75\")")
        
        # Riser/tread relationship (comfort formula: 2R + T = 600-650mm)
        comfort = 2 * self.riser_height + self.tread_depth
        if comfort < 0.60 or comfort > 0.65:
            errors.append(f"Riser/tread ratio may be uncomfortable (2R + T = {comfort:.3f}m, ideal 0.60-0.65m)")
        
        # Headroom
        if self.headroom < 2.0:
            errors.append("Headroom must be >= 2.0m (IBC minimum 6'8\")")
        
        # Handrail
        if self.handrail_height < 0.86 or self.handrail_height > 0.96:
            errors.append("Handrail height should be 0.86-0.96m (34-38\")")
        
        # Physics validation
        errors.extend(self.physics.validate())
        
        return errors
    
    def total_rise(self) -> float:
        """Calculate total vertical rise in meters."""
        return self.num_risers() * self.riser_height
    
    def total_run(self) -> float:
        """Calculate total horizontal run in meters."""
        # Number of treads = risers - 1 (top riser lands on floor)
        return (self.num_risers() - 1) * self.tread_depth
    
    def num_risers(self) -> int:
        """
        Calculate number of risers needed.
        
        This is typically computed from floor-to-floor height divided by
        riser height, but can be overridden by flights.
        """
        if self.flights:
            return sum(f.num_risers for f in self.flights)
        # Default calculation would need floor height info
        # Return a reasonable default
        return 14  # Typical for ~2.5m floor height
    
    def num_treads(self) -> int:
        """Number of treads (one less than risers)."""
        return max(0, self.num_risers() - 1)
    
    def slope_angle(self) -> float:
        """Calculate stair slope angle in degrees."""
        if self.tread_depth == 0:
            return 90.0
        return math.degrees(math.atan(self.riser_height / self.tread_depth))
    
    def stringer_length(self) -> float:
        """Calculate stringer length (hypotenuse) in meters."""
        return math.sqrt(self.total_rise() ** 2 + self.total_run() ** 2)
    
    def footprint_area(self) -> float:
        """Calculate floor area footprint of stair."""
        base_area = self.total_run() * self.width
        landing_area = sum(l.area() for l in self.landings)
        return base_area + landing_area
    
    def bounding_box(self) -> BoundingBox:
        """Calculate bounding box for the stair."""
        # Simplified bounding box for straight stair
        rad = math.radians(self.rotation)
        cos_r = math.cos(rad)
        sin_r = math.sin(rad)
        
        run = self.total_run()
        rise = self.total_rise()
        
        # Get corners accounting for rotation
        corners = [
            self.position,
            Point3D(
                self.position.x + run * cos_r,
                self.position.y + run * sin_r,
                self.position.z
            ),
            Point3D(
                self.position.x + run * cos_r - self.width * sin_r,
                self.position.y + run * sin_r + self.width * cos_r,
                self.position.z + rise
            ),
            Point3D(
                self.position.x - self.width * sin_r,
                self.position.y + self.width * cos_r,
                self.position.z + rise
            )
        ]
        
        return BoundingBox.from_points(corners)
    
    def get_step_positions(self) -> List[Tuple[Point3D, float]]:
        """
        Get position and elevation of each step.
        
        Returns:
            List of (position, elevation) tuples for each tread
        """
        steps = []
        rad = math.radians(self.rotation)
        cos_r = math.cos(rad)
        sin_r = math.sin(rad)
        
        for i in range(self.num_treads()):
            dist = i * self.tread_depth
            elev = (i + 1) * self.riser_height  # Top of riser
            pos = Point3D(
                self.position.x + dist * cos_r,
                self.position.y + dist * sin_r,
                self.position.z + elev
            )
            steps.append((pos, elev))
        
        return steps


def create_straight_stair(
    start_floor: int,
    end_floor: int,
    floor_height: float,
    width: float = 1.0,
    position: Point3D = None,
    rotation: float = 0.0,
    material: str = StairMaterial.CONCRETE.value
) -> Stair:
    """
    Create a straight stair between two floors.
    
    Calculates appropriate riser height based on floor-to-floor height.
    
    Args:
        start_floor: Starting floor level
        end_floor: Ending floor level
        floor_height: Floor-to-floor height in meters
        width: Stair width
        position: Starting position (default origin)
        rotation: Direction of ascent in degrees
        material: Stair material
        
    Returns:
        Configured straight stair
    """
    if position is None:
        position = Point3D()
    
    # Calculate number of risers for comfortable height
    total_rise = floor_height * (end_floor - start_floor)
    target_riser = 0.175  # ~7" ideal
    num_risers = round(total_rise / target_riser)
    actual_riser = total_rise / num_risers
    
    # Get physics for material
    physics_map = {
        StairMaterial.CONCRETE.value: get_concrete_physics(),
        StairMaterial.WOOD.value: get_wood_physics(),
        StairMaterial.STEEL.value: get_steel_physics()
    }
    physics = physics_map.get(material, get_concrete_physics())
    
    stair = Stair(
        start_floor=start_floor,
        end_floor=end_floor,
        stair_type=StairType.STRAIGHT.value,
        width=width,
        tread_depth=0.28,
        riser_height=actual_riser,
        material=material,
        position=position,
        rotation=rotation,
        flights=[StairFlight(num_risers=num_risers, direction=rotation, start_position=position)],
        physics=physics
    )
    
    return stair


def create_l_shaped_stair(
    start_floor: int,
    end_floor: int,
    floor_height: float,
    width: float = 1.0,
    position: Point3D = None,
    rotation: float = 0.0,
    turn_direction: str = "left",
    material: str = StairMaterial.CONCRETE.value
) -> Stair:
    """
    Create an L-shaped stair with landing.
    
    Args:
        start_floor: Starting floor level
        end_floor: Ending floor level
        floor_height: Floor-to-floor height
        width: Stair width
        position: Starting position
        rotation: Initial direction in degrees
        turn_direction: "left" or "right" turn at landing
        material: Stair material
        
    Returns:
        Configured L-shaped stair
    """
    if position is None:
        position = Point3D()
    
    total_rise = floor_height * (end_floor - start_floor)
    target_riser = 0.175
    num_risers = round(total_rise / target_riser)
    actual_riser = total_rise / num_risers
    
    # Split risers between two flights
    risers_per_flight = num_risers // 2
    remainder = num_risers % 2
    
    # Calculate turn angle
    turn_angle = -90 if turn_direction == "left" else 90
    
    # Create flights
    flight1 = StairFlight(
        num_risers=risers_per_flight,
        direction=rotation,
        start_position=position
    )
    
    # Landing position (at top of first flight)
    landing_elev = risers_per_flight * actual_riser
    rad = math.radians(rotation)
    landing_pos = Point3D(
        position.x + (risers_per_flight - 1) * 0.28 * math.cos(rad),
        position.y + (risers_per_flight - 1) * 0.28 * math.sin(rad),
        position.z + landing_elev
    )
    
    landing = Landing(
        width=width,
        depth=width,
        position=landing_pos,
        elevation=landing_elev
    )
    
    flight2 = StairFlight(
        num_risers=risers_per_flight + remainder,
        direction=rotation + turn_angle,
        start_position=landing_pos
    )
    
    physics_map = {
        StairMaterial.CONCRETE.value: get_concrete_physics(),
        StairMaterial.WOOD.value: get_wood_physics(),
        StairMaterial.STEEL.value: get_steel_physics()
    }
    
    return Stair(
        start_floor=start_floor,
        end_floor=end_floor,
        stair_type=StairType.L_SHAPED.value,
        width=width,
        tread_depth=0.28,
        riser_height=actual_riser,
        material=material,
        position=position,
        rotation=rotation,
        flights=[flight1, flight2],
        landings=[landing],
        physics=physics_map.get(material, get_concrete_physics())
    )

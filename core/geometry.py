"""
geometry.py - Basic geometry types for the PhysForm modeler.

All dimensions are in METERS unless otherwise specified.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Tuple, Dict, Any, List
import math


@dataclass
class Point3D:
    """
    A point in 3D space.
    
    Attributes:
        x: X coordinate in meters
        y: Y coordinate in meters
        z: Z coordinate in meters
    """
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        """Serialize to dictionary for JSON export."""
        return {"x": self.x, "y": self.y, "z": self.z}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Point3D:
        """Deserialize from dictionary."""
        return cls(
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            z=float(data.get("z", 0.0))
        )
    
    def distance_to(self, other: Point3D) -> float:
        """Calculate Euclidean distance to another point."""
        return math.sqrt(
            (self.x - other.x) ** 2 +
            (self.y - other.y) ** 2 +
            (self.z - other.z) ** 2
        )
    
    def distance_2d(self, other: Point3D) -> float:
        """Calculate 2D distance (ignoring Z) to another point."""
        return math.sqrt(
            (self.x - other.x) ** 2 +
            (self.y - other.y) ** 2
        )
    
    def __add__(self, other: Point3D) -> Point3D:
        return Point3D(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def __sub__(self, other: Point3D) -> Point3D:
        return Point3D(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __mul__(self, scalar: float) -> Point3D:
        return Point3D(self.x * scalar, self.y * scalar, self.z * scalar)
    
    def as_tuple(self) -> Tuple[float, float, float]:
        """Return as (x, y, z) tuple."""
        return (self.x, self.y, self.z)


@dataclass
class Vector3D:
    """
    A 3D vector for directions and offsets.
    
    Attributes:
        x: X component
        y: Y component
        z: Z component
    """
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def to_dict(self) -> Dict[str, float]:
        """Serialize to dictionary."""
        return {"x": self.x, "y": self.y, "z": self.z}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Vector3D:
        """Deserialize from dictionary."""
        return cls(
            x=float(data.get("x", 0.0)),
            y=float(data.get("y", 0.0)),
            z=float(data.get("z", 0.0))
        )
    
    def magnitude(self) -> float:
        """Calculate vector magnitude (length)."""
        return math.sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)
    
    def normalize(self) -> Vector3D:
        """Return normalized (unit) vector."""
        mag = self.magnitude()
        if mag == 0:
            return Vector3D(0, 0, 0)
        return Vector3D(self.x / mag, self.y / mag, self.z / mag)
    
    def dot(self, other: Vector3D) -> float:
        """Dot product with another vector."""
        return self.x * other.x + self.y * other.y + self.z * other.z
    
    def cross(self, other: Vector3D) -> Vector3D:
        """Cross product with another vector."""
        return Vector3D(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )


@dataclass
class BoundingBox:
    """
    An axis-aligned bounding box in 3D space.
    
    Attributes:
        min: Minimum corner point (smallest x, y, z)
        max: Maximum corner point (largest x, y, z)
    """
    min: Point3D = field(default_factory=Point3D)
    max: Point3D = field(default_factory=Point3D)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "min": self.min.to_dict(),
            "max": self.max.to_dict()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> BoundingBox:
        """Deserialize from dictionary."""
        return cls(
            min=Point3D.from_dict(data.get("min", {})),
            max=Point3D.from_dict(data.get("max", {}))
        )
    
    def validate(self) -> List[str]:
        """
        Validate bounding box.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.min.x > self.max.x:
            errors.append("min.x must be <= max.x")
        if self.min.y > self.max.y:
            errors.append("min.y must be <= max.y")
        if self.min.z > self.max.z:
            errors.append("min.z must be <= max.z")
        return errors
    
    def width(self) -> float:
        """Width along X axis in meters."""
        return self.max.x - self.min.x
    
    def depth(self) -> float:
        """Depth along Y axis in meters."""
        return self.max.y - self.min.y
    
    def height(self) -> float:
        """Height along Z axis in meters."""
        return self.max.z - self.min.z
    
    def volume(self) -> float:
        """Volume in cubic meters."""
        return self.width() * self.depth() * self.height()
    
    def center(self) -> Point3D:
        """Center point of the bounding box."""
        return Point3D(
            (self.min.x + self.max.x) / 2,
            (self.min.y + self.max.y) / 2,
            (self.min.z + self.max.z) / 2
        )
    
    def contains(self, point: Point3D) -> bool:
        """Check if a point is inside this bounding box."""
        return (
            self.min.x <= point.x <= self.max.x and
            self.min.y <= point.y <= self.max.y and
            self.min.z <= point.z <= self.max.z
        )
    
    def intersects(self, other: BoundingBox) -> bool:
        """Check if this bounding box intersects another."""
        return (
            self.min.x <= other.max.x and self.max.x >= other.min.x and
            self.min.y <= other.max.y and self.max.y >= other.min.y and
            self.min.z <= other.max.z and self.max.z >= other.min.z
        )
    
    @classmethod
    def from_points(cls, points: List[Point3D]) -> BoundingBox:
        """Create a bounding box that contains all given points."""
        if not points:
            return cls()
        
        min_x = min(p.x for p in points)
        min_y = min(p.y for p in points)
        min_z = min(p.z for p in points)
        max_x = max(p.x for p in points)
        max_y = max(p.y for p in points)
        max_z = max(p.z for p in points)
        
        return cls(
            min=Point3D(min_x, min_y, min_z),
            max=Point3D(max_x, max_y, max_z)
        )


@dataclass
class Transform:
    """
    A 3D transformation with position, rotation, and scale.
    
    Attributes:
        position: Translation in meters (x, y, z)
        rotation: Euler angles in degrees (pitch, yaw, roll)
        scale: Scale factors (x, y, z), default is (1, 1, 1)
    """
    position: Point3D = field(default_factory=Point3D)
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # degrees
    scale: Tuple[float, float, float] = (1.0, 1.0, 1.0)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "position": self.position.to_dict(),
            "rotation": list(self.rotation),
            "scale": list(self.scale)
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Transform:
        """Deserialize from dictionary."""
        rotation = data.get("rotation", [0.0, 0.0, 0.0])
        scale = data.get("scale", [1.0, 1.0, 1.0])
        return cls(
            position=Point3D.from_dict(data.get("position", {})),
            rotation=tuple(rotation) if isinstance(rotation, list) else rotation,
            scale=tuple(scale) if isinstance(scale, list) else scale
        )
    
    def validate(self) -> List[str]:
        """
        Validate transform parameters.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if any(s <= 0 for s in self.scale):
            errors.append("Scale values must be positive")
        return errors
    
    @classmethod
    def identity(cls) -> Transform:
        """Create an identity transform (no transformation)."""
        return cls()


@dataclass
class Polygon2D:
    """
    A 2D polygon defined by a list of points.
    Used for floor plans, room boundaries, etc.
    Points are in the XY plane (Z is ignored for 2D operations).
    
    Attributes:
        points: List of boundary points in order (clockwise or counter-clockwise)
    """
    points: List[Point3D] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "points": [p.to_dict() for p in self.points]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Polygon2D:
        """Deserialize from dictionary."""
        points = [Point3D.from_dict(p) for p in data.get("points", [])]
        return cls(points=points)
    
    def validate(self) -> List[str]:
        """
        Validate polygon.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if len(self.points) < 3:
            errors.append("Polygon must have at least 3 points")
        return errors
    
    def area(self) -> float:
        """
        Calculate 2D area using the shoelace formula.
        Returns absolute value (always positive).
        """
        if len(self.points) < 3:
            return 0.0
        
        n = len(self.points)
        area = 0.0
        for i in range(n):
            j = (i + 1) % n
            area += self.points[i].x * self.points[j].y
            area -= self.points[j].x * self.points[i].y
        return abs(area) / 2.0
    
    def perimeter(self) -> float:
        """Calculate 2D perimeter."""
        if len(self.points) < 2:
            return 0.0
        
        total = 0.0
        for i in range(len(self.points)):
            j = (i + 1) % len(self.points)
            total += self.points[i].distance_2d(self.points[j])
        return total
    
    def centroid(self) -> Point3D:
        """Calculate 2D centroid."""
        if not self.points:
            return Point3D()
        
        cx = sum(p.x for p in self.points) / len(self.points)
        cy = sum(p.y for p in self.points) / len(self.points)
        cz = sum(p.z for p in self.points) / len(self.points)
        return Point3D(cx, cy, cz)
    
    def is_clockwise(self) -> bool:
        """Check if points are ordered clockwise (in XY plane)."""
        if len(self.points) < 3:
            return False
        
        # Use signed area - negative means clockwise
        n = len(self.points)
        signed_area = 0.0
        for i in range(n):
            j = (i + 1) % n
            signed_area += self.points[i].x * self.points[j].y
            signed_area -= self.points[j].x * self.points[i].y
        return signed_area < 0

"""
opening.py - Door, window, and other wall openings.

All dimensions are in METERS.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum
import uuid

from .geometry import Point3D, BoundingBox
from .physics import PhysicsProperties, get_glass_physics, get_wood_physics


class OpeningType(Enum):
    """Types of wall openings."""
    DOOR = "door"
    WINDOW = "window"
    ARCHWAY = "archway"
    PASS_THROUGH = "pass_through"  # Service window, etc.
    SKYLIGHT = "skylight"


class DoorStyle(Enum):
    """Door swing/operation styles."""
    SINGLE_SWING = "single_swing"
    DOUBLE_SWING = "double_swing"
    SLIDING = "sliding"
    POCKET = "pocket"
    BIFOLD = "bifold"
    REVOLVING = "revolving"
    ROLL_UP = "roll_up"


class WindowStyle(Enum):
    """Window operation styles."""
    FIXED = "fixed"
    SINGLE_HUNG = "single_hung"
    DOUBLE_HUNG = "double_hung"
    CASEMENT = "casement"
    AWNING = "awning"
    SLIDING = "sliding"
    HOPPER = "hopper"


@dataclass
class Opening:
    """
    A door, window, or other opening in a wall.
    
    Position is measured as distance along the wall from the wall's
    start point to the center of the opening.
    
    Attributes:
        id: Unique identifier for this opening
        opening_type: Type of opening (door, window, etc.)
        position: Distance along wall from start to opening center (meters)
        width: Opening width in meters
        height: Opening height in meters
        sill_height: Height from floor to bottom of opening (0 for doors)
        material: Primary material name
        style: Door or window style/operation type
        physics: Physics properties of the opening material
        frame_width: Width of frame around opening (meters)
        is_fire_rated: Whether this is a fire-rated assembly
        fire_rating_hours: Fire rating in hours (if fire rated)
        is_exterior: Whether this opens to exterior
        glazing_layers: Number of glass panes (for windows)
        notes: Optional notes/description
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    opening_type: str = OpeningType.DOOR.value
    position: float = 0.0
    width: float = 0.9  # ~36" standard door
    height: float = 2.1  # ~7' standard door height
    sill_height: float = 0.0
    material: str = "wood"
    style: str = DoorStyle.SINGLE_SWING.value
    physics: PhysicsProperties = field(default_factory=get_wood_physics)
    frame_width: float = 0.05  # 50mm frame
    is_fire_rated: bool = False
    fire_rating_hours: float = 0.0
    is_exterior: bool = False
    glazing_layers: int = 1
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "id": self.id,
            "opening_type": self.opening_type,
            "position": self.position,
            "width": self.width,
            "height": self.height,
            "sill_height": self.sill_height,
            "material": self.material,
            "style": self.style,
            "physics": self.physics.to_dict(),
            "frame_width": self.frame_width,
            "is_fire_rated": self.is_fire_rated,
            "fire_rating_hours": self.fire_rating_hours,
            "is_exterior": self.is_exterior,
            "glazing_layers": self.glazing_layers,
            "notes": self.notes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Opening:
        """Deserialize from dictionary."""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            opening_type=data.get("opening_type", OpeningType.DOOR.value),
            position=float(data.get("position", 0.0)),
            width=float(data.get("width", 0.9)),
            height=float(data.get("height", 2.1)),
            sill_height=float(data.get("sill_height", 0.0)),
            material=data.get("material", "wood"),
            style=data.get("style", DoorStyle.SINGLE_SWING.value),
            physics=PhysicsProperties.from_dict(data.get("physics", {})),
            frame_width=float(data.get("frame_width", 0.05)),
            is_fire_rated=bool(data.get("is_fire_rated", False)),
            fire_rating_hours=float(data.get("fire_rating_hours", 0.0)),
            is_exterior=bool(data.get("is_exterior", False)),
            glazing_layers=int(data.get("glazing_layers", 1)),
            notes=data.get("notes", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate opening dimensions and properties.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Dimension validation
        if self.width <= 0.0:
            errors.append("Opening width must be > 0")
        if self.height <= 0.0:
            errors.append("Opening height must be > 0")
        if self.position < 0.0:
            errors.append("Opening position must be >= 0")
        if self.sill_height < 0.0:
            errors.append("Sill height must be >= 0")
        if self.frame_width < 0.0:
            errors.append("Frame width must be >= 0")
        
        # Type-specific validation
        if self.opening_type == OpeningType.DOOR.value:
            if self.sill_height > 0.1:  # Allow small threshold
                errors.append("Doors should have sill_height close to 0")
            if self.width < 0.6:
                errors.append("Door width seems too narrow (< 0.6m)")
        
        if self.opening_type == OpeningType.WINDOW.value:
            if self.sill_height < 0.3 and not self.is_exterior:
                errors.append("Interior window sill height seems low")
            if self.glazing_layers < 1:
                errors.append("Windows must have at least 1 glazing layer")
        
        # Fire rating validation
        if self.is_fire_rated and self.fire_rating_hours <= 0:
            errors.append("Fire-rated openings must have fire_rating_hours > 0")
        
        # Physics validation
        errors.extend(self.physics.validate())
        
        return errors
    
    def area(self) -> float:
        """Calculate opening area in square meters."""
        return self.width * self.height
    
    def rough_opening_width(self) -> float:
        """Calculate rough opening width (includes framing)."""
        return self.width + 2 * self.frame_width
    
    def rough_opening_height(self) -> float:
        """Calculate rough opening height (includes framing)."""
        return self.height + self.frame_width  # Usually just top
    
    def top_height(self) -> float:
        """Height from floor to top of opening."""
        return self.sill_height + self.height
    
    def is_door(self) -> bool:
        """Check if this is a door."""
        return self.opening_type == OpeningType.DOOR.value
    
    def is_window(self) -> bool:
        """Check if this is a window."""
        return self.opening_type == OpeningType.WINDOW.value


def create_standard_door(
    position: float = 0.0,
    width: float = 0.9,
    height: float = 2.1,
    style: str = DoorStyle.SINGLE_SWING.value,
    is_exterior: bool = False
) -> Opening:
    """
    Create a standard door opening.
    
    Args:
        position: Distance along wall from start
        width: Door width (default 0.9m / 36")
        height: Door height (default 2.1m / 7')
        style: Door style
        is_exterior: Whether exterior door
        
    Returns:
        Configured door Opening
    """
    return Opening(
        opening_type=OpeningType.DOOR.value,
        position=position,
        width=width,
        height=height,
        sill_height=0.0,
        material="wood",
        style=style,
        physics=get_wood_physics(),
        is_exterior=is_exterior
    )


def create_standard_window(
    position: float = 0.0,
    width: float = 1.2,
    height: float = 1.5,
    sill_height: float = 0.9,
    style: str = WindowStyle.DOUBLE_HUNG.value,
    is_exterior: bool = True,
    glazing_layers: int = 2
) -> Opening:
    """
    Create a standard window opening.
    
    Args:
        position: Distance along wall from start
        width: Window width (default 1.2m / 4')
        height: Window height (default 1.5m / 5')
        sill_height: Height from floor (default 0.9m / 3')
        style: Window style
        is_exterior: Whether exterior window
        glazing_layers: Number of glass panes
        
    Returns:
        Configured window Opening
    """
    return Opening(
        opening_type=OpeningType.WINDOW.value,
        position=position,
        width=width,
        height=height,
        sill_height=sill_height,
        material="glass",
        style=style,
        physics=get_glass_physics(),
        is_exterior=is_exterior,
        glazing_layers=glazing_layers
    )


def create_archway(
    position: float = 0.0,
    width: float = 1.2,
    height: float = 2.4
) -> Opening:
    """
    Create an archway (open passage, no door).
    
    Args:
        position: Distance along wall from start
        width: Archway width
        height: Archway height
        
    Returns:
        Configured archway Opening
    """
    # Archway has minimal physics impact (it's open)
    air_physics = PhysicsProperties(
        rf_permittivity=1.0,
        rf_conductivity=0.0,
        rf_penetration_loss_db=0.0,
        thermal_conductivity=0.025,
        thermal_r_value=0.0,
        specific_heat=1005.0,
        acoustic_absorption=0.0,
        sound_transmission_class=0,
        density=1.2,
        friction_static=0.0,
        friction_dynamic=0.0
    )
    
    return Opening(
        opening_type=OpeningType.ARCHWAY.value,
        position=position,
        width=width,
        height=height,
        sill_height=0.0,
        material="air",
        style="open",
        physics=air_physics,
        frame_width=0.0
    )

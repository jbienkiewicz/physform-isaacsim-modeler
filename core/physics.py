"""
physics.py - Physics property containers for building elements.

Contains material properties for RF simulation, thermal analysis,
and acoustic modeling.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


@dataclass
class PhysicsProperties:
    """
    Physics properties for a building element or material.
    
    These properties are used for:
    - RF/wireless signal propagation simulation
    - Thermal analysis and energy modeling
    - Acoustic simulation and sound transmission
    - Physical simulation (friction, collisions)
    
    All values use SI units unless otherwise specified.
    
    Attributes:
        rf_permittivity: Relative permittivity (dielectric constant), dimensionless
        rf_conductivity: Electrical conductivity in S/m (Siemens per meter)
        rf_penetration_loss_db: Signal attenuation through material at 2.4 GHz in dB
        thermal_conductivity: Heat conduction coefficient in W/(m·K)
        thermal_r_value: Thermal resistance in m²·K/W
        specific_heat: Specific heat capacity in J/(kg·K)
        acoustic_absorption: Noise Reduction Coefficient (NRC), 0.0-1.0
        sound_transmission_class: STC rating (integer, typically 20-65)
        density: Material density in kg/m³
        friction_static: Static friction coefficient, dimensionless
        friction_dynamic: Dynamic (kinetic) friction coefficient, dimensionless
    """
    # RF properties
    rf_permittivity: float = 1.0
    rf_conductivity: float = 0.0
    rf_penetration_loss_db: float = 0.0
    
    # Thermal properties
    thermal_conductivity: float = 1.0
    thermal_r_value: float = 0.0
    specific_heat: float = 1000.0
    
    # Acoustic properties
    acoustic_absorption: float = 0.0
    sound_transmission_class: int = 0
    
    # Physical properties
    density: float = 1000.0
    friction_static: float = 0.5
    friction_dynamic: float = 0.4
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON export."""
        return {
            "rf_permittivity": self.rf_permittivity,
            "rf_conductivity": self.rf_conductivity,
            "rf_penetration_loss_db": self.rf_penetration_loss_db,
            "thermal_conductivity": self.thermal_conductivity,
            "thermal_r_value": self.thermal_r_value,
            "specific_heat": self.specific_heat,
            "acoustic_absorption": self.acoustic_absorption,
            "sound_transmission_class": self.sound_transmission_class,
            "density": self.density,
            "friction_static": self.friction_static,
            "friction_dynamic": self.friction_dynamic
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> PhysicsProperties:
        """Deserialize from dictionary."""
        return cls(
            rf_permittivity=float(data.get("rf_permittivity", 1.0)),
            rf_conductivity=float(data.get("rf_conductivity", 0.0)),
            rf_penetration_loss_db=float(data.get("rf_penetration_loss_db", 0.0)),
            thermal_conductivity=float(data.get("thermal_conductivity", 1.0)),
            thermal_r_value=float(data.get("thermal_r_value", 0.0)),
            specific_heat=float(data.get("specific_heat", 1000.0)),
            acoustic_absorption=float(data.get("acoustic_absorption", 0.0)),
            sound_transmission_class=int(data.get("sound_transmission_class", 0)),
            density=float(data.get("density", 1000.0)),
            friction_static=float(data.get("friction_static", 0.5)),
            friction_dynamic=float(data.get("friction_dynamic", 0.4))
        )
    
    def validate(self) -> List[str]:
        """
        Validate physics properties are within reasonable ranges.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # RF validation
        if self.rf_permittivity < 1.0:
            errors.append("rf_permittivity must be >= 1.0 (vacuum)")
        if self.rf_conductivity < 0.0:
            errors.append("rf_conductivity must be >= 0.0")
        
        # Thermal validation
        if self.thermal_conductivity <= 0.0:
            errors.append("thermal_conductivity must be > 0.0")
        if self.thermal_r_value < 0.0:
            errors.append("thermal_r_value must be >= 0.0")
        if self.specific_heat <= 0.0:
            errors.append("specific_heat must be > 0.0")
        
        # Acoustic validation
        if not 0.0 <= self.acoustic_absorption <= 1.0:
            errors.append("acoustic_absorption must be between 0.0 and 1.0")
        if self.sound_transmission_class < 0:
            errors.append("sound_transmission_class must be >= 0")
        
        # Physical validation
        if self.density <= 0.0:
            errors.append("density must be > 0.0")
        if self.friction_static < 0.0:
            errors.append("friction_static must be >= 0.0")
        if self.friction_dynamic < 0.0:
            errors.append("friction_dynamic must be >= 0.0")
        if self.friction_dynamic > self.friction_static:
            errors.append("friction_dynamic should be <= friction_static")
        
        return errors


@dataclass
class MaterialLayer:
    """
    A single layer in a multi-layer wall/slab assembly.
    
    Attributes:
        name: Layer name (e.g., "gypsum board", "insulation")
        thickness: Layer thickness in meters
        physics: Physics properties of this layer
    """
    name: str = ""
    thickness: float = 0.01  # meters
    physics: PhysicsProperties = field(default_factory=PhysicsProperties)
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "thickness": self.thickness,
            "physics": self.physics.to_dict()
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> MaterialLayer:
        """Deserialize from dictionary."""
        return cls(
            name=data.get("name", ""),
            thickness=float(data.get("thickness", 0.01)),
            physics=PhysicsProperties.from_dict(data.get("physics", {}))
        )
    
    def validate(self) -> List[str]:
        """
        Validate layer properties.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if self.thickness <= 0.0:
            errors.append(f"Layer '{self.name}': thickness must be > 0.0")
        errors.extend(self.physics.validate())
        return errors


@dataclass
class WallAssembly:
    """
    A multi-layer wall construction assembly.
    
    Represents the full build-up of a wall from interior to exterior,
    including drywall, studs, insulation, sheathing, etc.
    
    Attributes:
        name: Assembly name (e.g., "2x4 Wood Stud Wall")
        layers: List of material layers from interior to exterior
        description: Optional description of the assembly
    """
    name: str = "Default Wall"
    layers: List[MaterialLayer] = field(default_factory=list)
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "layers": [layer.to_dict() for layer in self.layers],
            "description": self.description
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> WallAssembly:
        """Deserialize from dictionary."""
        layers = [MaterialLayer.from_dict(l) for l in data.get("layers", [])]
        return cls(
            name=data.get("name", "Default Wall"),
            layers=layers,
            description=data.get("description", "")
        )
    
    def validate(self) -> List[str]:
        """
        Validate assembly.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        if not self.layers:
            errors.append("Assembly must have at least one layer")
        for layer in self.layers:
            errors.extend(layer.validate())
        return errors
    
    def total_thickness(self) -> float:
        """Calculate total assembly thickness in meters."""
        return sum(layer.thickness for layer in self.layers)
    
    def total_r_value(self) -> float:
        """Calculate total thermal R-value (sum of layer R-values)."""
        return sum(layer.physics.thermal_r_value for layer in self.layers)
    
    def effective_density(self) -> float:
        """Calculate thickness-weighted average density."""
        if not self.layers:
            return 0.0
        total_thickness = self.total_thickness()
        if total_thickness == 0:
            return 0.0
        weighted_sum = sum(
            layer.thickness * layer.physics.density 
            for layer in self.layers
        )
        return weighted_sum / total_thickness
    
    def total_rf_loss(self) -> float:
        """Calculate total RF penetration loss in dB (sum of layers)."""
        return sum(layer.physics.rf_penetration_loss_db for layer in self.layers)


@dataclass
class SlabAssembly:
    """
    A multi-layer floor/ceiling slab construction.
    
    Similar to WallAssembly but for horizontal elements.
    
    Attributes:
        name: Assembly name (e.g., "Concrete Slab on Grade")
        layers: List of material layers from bottom to top
        description: Optional description
    """
    name: str = "Default Slab"
    layers: List[MaterialLayer] = field(default_factory=list)
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "name": self.name,
            "layers": [layer.to_dict() for layer in self.layers],
            "description": self.description
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SlabAssembly:
        """Deserialize from dictionary."""
        layers = [MaterialLayer.from_dict(l) for l in data.get("layers", [])]
        return cls(
            name=data.get("name", "Default Slab"),
            layers=layers,
            description=data.get("description", "")
        )
    
    def validate(self) -> List[str]:
        """Validate slab assembly."""
        errors = []
        if not self.layers:
            errors.append("Slab assembly must have at least one layer")
        for layer in self.layers:
            errors.extend(layer.validate())
        return errors
    
    def total_thickness(self) -> float:
        """Calculate total slab thickness in meters."""
        return sum(layer.thickness for layer in self.layers)


# =============================================================================
# Pre-defined material presets
# =============================================================================

def get_concrete_physics() -> PhysicsProperties:
    """Standard concrete physics properties."""
    return PhysicsProperties(
        rf_permittivity=4.5,
        rf_conductivity=0.014,
        rf_penetration_loss_db=12.0,
        thermal_conductivity=1.7,
        thermal_r_value=0.12,
        specific_heat=880.0,
        acoustic_absorption=0.02,
        sound_transmission_class=50,
        density=2400.0,
        friction_static=0.6,
        friction_dynamic=0.5
    )


def get_drywall_physics() -> PhysicsProperties:
    """Standard gypsum drywall physics properties."""
    return PhysicsProperties(
        rf_permittivity=2.8,
        rf_conductivity=0.002,
        rf_penetration_loss_db=2.0,
        thermal_conductivity=0.16,
        thermal_r_value=0.08,
        specific_heat=1090.0,
        acoustic_absorption=0.05,
        sound_transmission_class=28,
        density=800.0,
        friction_static=0.5,
        friction_dynamic=0.4
    )


def get_glass_physics() -> PhysicsProperties:
    """Standard glass physics properties."""
    return PhysicsProperties(
        rf_permittivity=6.0,
        rf_conductivity=1e-12,
        rf_penetration_loss_db=2.5,
        thermal_conductivity=1.0,
        thermal_r_value=0.003,
        specific_heat=840.0,
        acoustic_absorption=0.03,
        sound_transmission_class=27,
        density=2500.0,
        friction_static=0.4,
        friction_dynamic=0.3
    )


def get_wood_physics() -> PhysicsProperties:
    """Standard wood (softwood lumber) physics properties."""
    return PhysicsProperties(
        rf_permittivity=2.0,
        rf_conductivity=1e-14,
        rf_penetration_loss_db=3.5,
        thermal_conductivity=0.12,
        thermal_r_value=0.88,
        specific_heat=1700.0,
        acoustic_absorption=0.10,
        sound_transmission_class=25,
        density=500.0,
        friction_static=0.5,
        friction_dynamic=0.4
    )


def get_insulation_physics() -> PhysicsProperties:
    """Standard fiberglass insulation physics properties."""
    return PhysicsProperties(
        rf_permittivity=1.1,
        rf_conductivity=0.0,
        rf_penetration_loss_db=0.5,
        thermal_conductivity=0.04,
        thermal_r_value=2.5,  # R-value per inch is ~3.7
        specific_heat=840.0,
        acoustic_absorption=0.70,
        sound_transmission_class=0,  # Insulation alone doesn't block
        density=24.0,
        friction_static=0.8,
        friction_dynamic=0.7
    )


def get_steel_physics() -> PhysicsProperties:
    """Standard steel physics properties."""
    return PhysicsProperties(
        rf_permittivity=1.0,
        rf_conductivity=1.45e6,
        rf_penetration_loss_db=40.0,  # Highly attenuating
        thermal_conductivity=50.0,
        thermal_r_value=0.0001,
        specific_heat=500.0,
        acoustic_absorption=0.01,
        sound_transmission_class=55,
        density=7850.0,
        friction_static=0.6,
        friction_dynamic=0.5
    )


def get_air_physics() -> PhysicsProperties:
    """Air gap physics properties."""
    return PhysicsProperties(
        rf_permittivity=1.0,
        rf_conductivity=0.0,
        rf_penetration_loss_db=0.0,
        thermal_conductivity=0.025,
        thermal_r_value=0.18,  # Still air gap
        specific_heat=1005.0,
        acoustic_absorption=0.0,
        sound_transmission_class=0,
        density=1.2,
        friction_static=0.0,
        friction_dynamic=0.0
    )

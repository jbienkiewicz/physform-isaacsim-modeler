"""
Assembly Definition for PhysForm Isaac Sim Modeler

Defines multi-layer wall, floor, ceiling, and roof assemblies with
composite physics property calculations.

Author: PhysForm Team (Agent BETA)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
import math

from .material import Material
from .material_library import get_material, MATERIALS


@dataclass
class AssemblyLayer:
    """
    A single layer within an assembly.
    
    Attributes:
        material: Material name (must exist in library)
        thickness: Layer thickness in meters
        description: Optional description (e.g., "exterior face")
    """
    material: str  # Material name
    thickness: float  # meters
    description: str = ""
    
    def get_material(self) -> Optional[Material]:
        """Get the Material object for this layer."""
        return get_material(self.material)
    
    def r_value(self) -> float:
        """Calculate thermal R-value for this layer."""
        mat = self.get_material()
        if mat is None or mat.thermal_conductivity <= 0:
            return 0.0
        return self.thickness / mat.thermal_conductivity
    
    def rf_loss_2_4ghz(self) -> float:
        """Estimate RF loss at 2.4 GHz, scaled by thickness."""
        mat = self.get_material()
        if mat is None or mat.thickness_typical <= 0:
            return 0.0
        scale = self.thickness / mat.thickness_typical
        return mat.rf_penetration_loss_2_4ghz * scale
    
    def rf_loss_5ghz(self) -> float:
        """Estimate RF loss at 5 GHz, scaled by thickness."""
        mat = self.get_material()
        if mat is None or mat.thickness_typical <= 0:
            return 0.0
        scale = self.thickness / mat.thickness_typical
        return mat.rf_penetration_loss_5ghz * scale
    
    def rf_loss_28ghz(self) -> float:
        """Estimate RF loss at 28 GHz, scaled by thickness."""
        mat = self.get_material()
        if mat is None or mat.thickness_typical <= 0:
            return 0.0
        scale = self.thickness / mat.thickness_typical
        return mat.rf_penetration_loss_28ghz * scale
    
    def mass_per_area(self) -> float:
        """Calculate mass per unit area (kg/m²)."""
        mat = self.get_material()
        if mat is None:
            return 0.0
        return mat.density * self.thickness
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'material': self.material,
            'thickness': self.thickness,
            'description': self.description,
        }


@dataclass
class Assembly:
    """
    Multi-layer assembly (wall, floor, ceiling, or roof).
    
    Layers are ordered from exterior to interior (or top to bottom for floors).
    
    Attributes:
        name: Unique identifier
        assembly_type: 'wall', 'floor', 'ceiling', or 'roof'
        display_name: Human-readable name
        layers: List of AssemblyLayer from exterior to interior
        description: Assembly description
    """
    name: str
    assembly_type: str  # wall, floor, ceiling, roof
    display_name: str
    layers: List[AssemblyLayer] = field(default_factory=list)
    description: str = ""
    
    def total_thickness(self) -> float:
        """Calculate total assembly thickness in meters."""
        return sum(layer.thickness for layer in self.layers)
    
    def total_thickness_inches(self) -> float:
        """Calculate total assembly thickness in inches."""
        return self.total_thickness() / 0.0254
    
    def effective_r_value(self) -> float:
        """
        Calculate effective thermal R-value (m²·K/W).
        
        Sums R-values of all layers plus surface film resistances.
        Uses ASHRAE surface resistances for typical conditions.
        """
        # ASHRAE surface film resistances (m²·K/W)
        # These vary with orientation and air velocity
        if self.assembly_type == 'wall':
            r_surface_ext = 0.030  # 15 mph wind
            r_surface_int = 0.120  # Still air
        elif self.assembly_type == 'ceiling':
            r_surface_ext = 0.044  # Heat flow down (winter)
            r_surface_int = 0.160  # Heat flow up
        elif self.assembly_type == 'floor':
            r_surface_ext = 0.160  # Heat flow down
            r_surface_int = 0.107  # Heat flow up (winter)
        elif self.assembly_type == 'roof':
            r_surface_ext = 0.030  # 15 mph wind
            r_surface_int = 0.160  # Heat flow up
        else:
            r_surface_ext = 0.030
            r_surface_int = 0.120
        
        r_total = r_surface_ext + r_surface_int
        
        for layer in self.layers:
            r_total += layer.r_value()
        
        return r_total
    
    def effective_r_value_imperial(self) -> float:
        """Calculate effective R-value in imperial units (ft²·°F·h/BTU)."""
        return self.effective_r_value() * 5.678  # Conversion factor
    
    def effective_u_value(self) -> float:
        """Calculate effective U-value (W/(m²·K))."""
        r = self.effective_r_value()
        if r <= 0:
            return float('inf')
        return 1.0 / r
    
    def effective_rf_loss(self, frequency_ghz: float = 2.4) -> float:
        """
        Calculate effective RF penetration loss in dB.
        
        Sums losses from all layers. This is a first-order approximation;
        actual loss depends on angle of incidence, polarization, etc.
        
        Args:
            frequency_ghz: Frequency (default 2.4 GHz)
            
        Returns:
            Total penetration loss in dB
        """
        total_loss = 0.0
        
        for layer in self.layers:
            if frequency_ghz <= 2.4:
                total_loss += layer.rf_loss_2_4ghz()
            elif frequency_ghz <= 5.0:
                # Interpolate
                t = (frequency_ghz - 2.4) / (5.0 - 2.4)
                loss_low = layer.rf_loss_2_4ghz()
                loss_high = layer.rf_loss_5ghz()
                total_loss += loss_low + t * (loss_high - loss_low)
            elif frequency_ghz <= 28.0:
                t = (frequency_ghz - 5.0) / (28.0 - 5.0)
                loss_low = layer.rf_loss_5ghz()
                loss_high = layer.rf_loss_28ghz()
                total_loss += loss_low + t * (loss_high - loss_low)
            else:
                total_loss += layer.rf_loss_28ghz()
        
        return total_loss
    
    def effective_rf_loss_2_4ghz(self) -> float:
        """Calculate RF loss at 2.4 GHz."""
        return sum(layer.rf_loss_2_4ghz() for layer in self.layers)
    
    def effective_rf_loss_5ghz(self) -> float:
        """Calculate RF loss at 5 GHz."""
        return sum(layer.rf_loss_5ghz() for layer in self.layers)
    
    def effective_rf_loss_28ghz(self) -> float:
        """Calculate RF loss at 28 GHz."""
        return sum(layer.rf_loss_28ghz() for layer in self.layers)
    
    def mass_per_area(self) -> float:
        """Calculate total mass per unit area (kg/m²)."""
        return sum(layer.mass_per_area() for layer in self.layers)
    
    def effective_stc(self) -> int:
        """
        Estimate effective Sound Transmission Class.
        
        This is a simplified mass-law approximation. Actual STC depends
        on assembly configuration, decoupling, and damping.
        
        Uses empirical formula: STC ≈ 20 * log10(mass) + 12
        for single-leaf assemblies, with bonuses for air gaps.
        """
        mass = self.mass_per_area()
        if mass <= 0:
            return 0
        
        # Basic mass law
        stc_base = 20 * math.log10(mass) + 12
        
        # Bonus for air gaps (decoupling)
        air_gap_bonus = 0
        for layer in self.layers:
            if layer.material == 'air_gap':
                air_gap_bonus += 6  # Each air gap adds ~6 STC
        
        # Bonus for absorption
        absorption_bonus = 0
        for layer in self.layers:
            mat = get_material(layer.material)
            if mat and mat.acoustic_nrc > 0.5:
                absorption_bonus += 3  # Absorptive layers help
        
        return int(min(stc_base + air_gap_bonus + absorption_bonus, 65))
    
    def effective_nrc(self) -> float:
        """
        Estimate effective Noise Reduction Coefficient.
        
        Returns NRC of the interior-facing surface layer.
        """
        if not self.layers:
            return 0.0
        
        # Interior face is last layer
        interior_layer = self.layers[-1]
        mat = get_material(interior_layer.material)
        if mat:
            return mat.acoustic_nrc
        return 0.0
    
    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate assembly configuration.
        
        Returns:
            Tuple of (is_valid, list of error messages)
        """
        errors = []
        
        if not self.layers:
            errors.append("Assembly has no layers")
        
        for i, layer in enumerate(self.layers):
            mat = get_material(layer.material)
            if mat is None:
                errors.append(f"Layer {i}: Material '{layer.material}' not found")
            if layer.thickness <= 0:
                errors.append(f"Layer {i}: Invalid thickness {layer.thickness}")
        
        if self.assembly_type not in ['wall', 'floor', 'ceiling', 'roof']:
            errors.append(f"Invalid assembly type: {self.assembly_type}")
        
        return len(errors) == 0, errors
    
    def summary(self) -> str:
        """Get a formatted summary of the assembly."""
        lines = [
            f"{self.display_name} ({self.name})",
            f"Type: {self.assembly_type}",
            f"Total thickness: {self.total_thickness()*1000:.1f} mm ({self.total_thickness_inches():.2f} in)",
            f"R-value: {self.effective_r_value():.3f} m²·K/W (R-{self.effective_r_value_imperial():.1f})",
            f"U-value: {self.effective_u_value():.3f} W/(m²·K)",
            f"RF loss @ 2.4 GHz: {self.effective_rf_loss_2_4ghz():.1f} dB",
            f"RF loss @ 5 GHz: {self.effective_rf_loss_5ghz():.1f} dB",
            f"RF loss @ 28 GHz: {self.effective_rf_loss_28ghz():.1f} dB",
            f"Mass: {self.mass_per_area():.1f} kg/m²",
            f"Est. STC: {self.effective_stc()}",
            "",
            "Layers (exterior to interior):",
        ]
        
        for i, layer in enumerate(self.layers):
            mat = get_material(layer.material)
            mat_name = mat.display_name if mat else layer.material
            lines.append(f"  {i+1}. {mat_name}: {layer.thickness*1000:.1f} mm")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'name': self.name,
            'assembly_type': self.assembly_type,
            'display_name': self.display_name,
            'layers': [layer.to_dict() for layer in self.layers],
            'description': self.description,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Assembly':
        """Create Assembly from dictionary."""
        layers = [
            AssemblyLayer(
                material=l['material'],
                thickness=l['thickness'],
                description=l.get('description', '')
            )
            for l in data.get('layers', [])
        ]
        return cls(
            name=data['name'],
            assembly_type=data['assembly_type'],
            display_name=data['display_name'],
            layers=layers,
            description=data.get('description', ''),
        )


# =============================================================================
# ASSEMBLY LIBRARY
# =============================================================================

ASSEMBLIES: Dict[str, Assembly] = {}


def _register_assembly(a: Assembly) -> Assembly:
    """Register an assembly in the library."""
    ASSEMBLIES[a.name] = a
    return a


# =============================================================================
# WALL ASSEMBLIES
# =============================================================================

_register_assembly(Assembly(
    name="wall_2x4_insulated",
    assembly_type="wall",
    display_name="2x4 Insulated Stud Wall",
    layers=[
        AssemblyLayer("gypsum_regular", 0.0127, "Interior gypsum"),
        AssemblyLayer("vapor_barrier", 0.00015, "Vapor barrier"),
        AssemblyLayer("insulation_fiberglass_batt", 0.089, "R-13 fiberglass"),
        # Note: Studs are parallel, not modeled as continuous layer
        AssemblyLayer("osb", 0.012, "Sheathing"),
        AssemblyLayer("air_gap", 0.025, "Rain screen"),
    ],
    description="Standard 2x4 wood frame wall with R-13 fiberglass insulation",
))

_register_assembly(Assembly(
    name="wall_2x6_insulated",
    assembly_type="wall",
    display_name="2x6 Insulated Stud Wall",
    layers=[
        AssemblyLayer("gypsum_regular", 0.0127, "Interior gypsum"),
        AssemblyLayer("vapor_barrier", 0.00015, "Vapor barrier"),
        AssemblyLayer("insulation_fiberglass_batt", 0.140, "R-21 fiberglass"),
        AssemblyLayer("osb", 0.012, "Sheathing"),
        AssemblyLayer("insulation_rigid_xps", 0.025, "Continuous insulation"),
    ],
    description="2x6 wood frame wall with R-21 cavity + continuous insulation",
))

_register_assembly(Assembly(
    name="wall_cmu_insulated",
    assembly_type="wall",
    display_name="CMU Wall with Interior Insulation",
    layers=[
        AssemblyLayer("gypsum_regular", 0.0127, "Interior gypsum"),
        AssemblyLayer("insulation_rigid_xps", 0.050, "Rigid foam"),
        AssemblyLayer("cmu_hollow", 0.200, "8\" CMU"),
    ],
    description="8\" concrete masonry with interior rigid insulation",
))

_register_assembly(Assembly(
    name="wall_curtain_glass",
    assembly_type="wall",
    display_name="Curtain Wall (Glass)",
    layers=[
        AssemblyLayer("glass_low_e", 0.024, "Low-E IGU"),
    ],
    description="Curtain wall system with low-E double glazing",
))

_register_assembly(Assembly(
    name="wall_brick_cavity",
    assembly_type="wall",
    display_name="Brick Cavity Wall",
    layers=[
        AssemblyLayer("gypsum_regular", 0.0127, "Interior gypsum"),
        AssemblyLayer("cmu_hollow", 0.200, "Backup CMU"),
        AssemblyLayer("air_gap", 0.050, "Cavity"),
        AssemblyLayer("insulation_rigid_xps", 0.050, "Continuous insulation"),
        AssemblyLayer("brick_face", 0.100, "Face brick veneer"),
    ],
    description="Brick veneer over CMU backup with insulated cavity",
))


# =============================================================================
# FLOOR ASSEMBLIES
# =============================================================================

_register_assembly(Assembly(
    name="floor_concrete_on_deck",
    assembly_type="floor",
    display_name="Concrete on Metal Deck",
    layers=[
        AssemblyLayer("carpet_commercial", 0.010, "Carpet finish"),
        AssemblyLayer("concrete_normal", 0.100, "Concrete topping"),
        AssemblyLayer("steel_structural", 0.002, "Metal deck"),
    ],
    description="Composite metal deck floor with concrete and carpet",
))

_register_assembly(Assembly(
    name="floor_wood_joist",
    assembly_type="floor",
    display_name="Wood Joist Floor",
    layers=[
        AssemblyLayer("hardwood_floor", 0.019, "Hardwood finish"),
        AssemblyLayer("plywood", 0.019, "Subfloor"),
        AssemblyLayer("air_gap", 0.241, "Joist cavity"),
        AssemblyLayer("gypsum_regular", 0.0127, "Ceiling below"),
    ],
    description="Wood frame floor with hardwood finish",
))

_register_assembly(Assembly(
    name="floor_concrete_slab",
    assembly_type="floor",
    display_name="Concrete Slab on Grade",
    layers=[
        AssemblyLayer("vinyl_tile", 0.005, "Finish floor"),
        AssemblyLayer("concrete_normal", 0.100, "Slab"),
        AssemblyLayer("vapor_barrier", 0.00015, "Moisture barrier"),
        AssemblyLayer("insulation_rigid_xps", 0.050, "Sub-slab insulation"),
    ],
    description="Insulated slab on grade with vinyl finish",
))


# =============================================================================
# CEILING ASSEMBLIES
# =============================================================================

_register_assembly(Assembly(
    name="ceiling_suspended_acoustic",
    assembly_type="ceiling",
    display_name="Suspended Acoustic Ceiling",
    layers=[
        AssemblyLayer("acoustic_ceiling_tile", 0.016, "ACT"),
        AssemblyLayer("air_gap", 0.300, "Plenum space"),
        AssemblyLayer("steel_structural", 0.001, "Metal deck above"),
    ],
    description="Suspended acoustic tile ceiling with plenum",
))

_register_assembly(Assembly(
    name="ceiling_gypsum_direct",
    assembly_type="ceiling",
    display_name="Direct-Applied Gypsum Ceiling",
    layers=[
        AssemblyLayer("gypsum_regular", 0.0127, "Gypsum"),
    ],
    description="Gypsum board direct-applied to structure",
))


# =============================================================================
# ROOF ASSEMBLIES
# =============================================================================

_register_assembly(Assembly(
    name="roof_flat_membrane",
    assembly_type="roof",
    display_name="Flat Membrane Roof",
    layers=[
        AssemblyLayer("membrane_tpo", 0.0015, "TPO membrane"),
        AssemblyLayer("insulation_rigid_xps", 0.100, "Roof insulation"),
        AssemblyLayer("vapor_barrier", 0.00015, "Vapor retarder"),
        AssemblyLayer("concrete_lightweight", 0.075, "Lightweight fill"),
        AssemblyLayer("steel_structural", 0.002, "Metal deck"),
    ],
    description="Low-slope membrane roof with rigid insulation",
))

_register_assembly(Assembly(
    name="roof_sloped_shingle",
    assembly_type="roof",
    display_name="Sloped Shingle Roof",
    layers=[
        AssemblyLayer("asphalt_shingle", 0.005, "Shingles"),
        AssemblyLayer("plywood", 0.012, "Roof sheathing"),
        AssemblyLayer("air_gap", 0.038, "Ventilation space"),
        AssemblyLayer("insulation_fiberglass_batt", 0.279, "R-38 ceiling insulation"),
        AssemblyLayer("vapor_barrier", 0.00015, "Vapor retarder"),
        AssemblyLayer("gypsum_regular", 0.0127, "Ceiling"),
    ],
    description="Asphalt shingle roof over vented attic",
))

_register_assembly(Assembly(
    name="roof_metal_standing_seam",
    assembly_type="roof",
    display_name="Metal Standing Seam Roof",
    layers=[
        AssemblyLayer("metal_roofing", 0.0006, "Metal panels"),
        AssemblyLayer("air_gap", 0.025, "Above-sheathing vent"),
        AssemblyLayer("plywood", 0.012, "Sheathing"),
        AssemblyLayer("insulation_spray_foam_closed", 0.075, "Spray foam"),
    ],
    description="Metal standing seam over spray foam",
))


# =============================================================================
# ASSEMBLY ACCESS FUNCTIONS
# =============================================================================

def get_assembly(name: str) -> Optional[Assembly]:
    """
    Get an assembly by name.
    
    Args:
        name: Assembly name (e.g., 'wall_2x4_insulated')
        
    Returns:
        Assembly object or None if not found
    """
    return ASSEMBLIES.get(name)


def list_assemblies(assembly_type: Optional[str] = None) -> List[Assembly]:
    """
    List all assemblies, optionally filtered by type.
    
    Args:
        assembly_type: Optional type filter ('wall', 'floor', 'ceiling', 'roof')
        
    Returns:
        List of Assembly objects
    """
    if assembly_type is None:
        return list(ASSEMBLIES.values())
    
    return [a for a in ASSEMBLIES.values() if a.assembly_type == assembly_type]


def list_assembly_names(assembly_type: Optional[str] = None) -> List[str]:
    """
    List all assembly names, optionally filtered by type.
    
    Args:
        assembly_type: Optional type filter
        
    Returns:
        List of assembly name strings
    """
    return [a.name for a in list_assemblies(assembly_type)]


def calculate_composite_properties(assembly: Assembly) -> Dict[str, Any]:
    """
    Calculate all composite properties for an assembly.
    
    Args:
        assembly: Assembly to analyze
        
    Returns:
        Dictionary of calculated properties
    """
    return {
        'name': assembly.name,
        'display_name': assembly.display_name,
        'assembly_type': assembly.assembly_type,
        'total_thickness_m': assembly.total_thickness(),
        'total_thickness_in': assembly.total_thickness_inches(),
        'thermal': {
            'r_value_si': assembly.effective_r_value(),
            'r_value_imperial': assembly.effective_r_value_imperial(),
            'u_value': assembly.effective_u_value(),
        },
        'rf': {
            'loss_2_4ghz_db': assembly.effective_rf_loss_2_4ghz(),
            'loss_5ghz_db': assembly.effective_rf_loss_5ghz(),
            'loss_28ghz_db': assembly.effective_rf_loss_28ghz(),
        },
        'acoustic': {
            'estimated_stc': assembly.effective_stc(),
            'interior_nrc': assembly.effective_nrc(),
        },
        'physical': {
            'mass_per_area_kg_m2': assembly.mass_per_area(),
        },
        'layer_count': len(assembly.layers),
    }


def create_custom_assembly(
    name: str,
    assembly_type: str,
    display_name: str,
    layer_specs: List[Tuple[str, float]],
    description: str = ""
) -> Assembly:
    """
    Create a custom assembly from layer specifications.
    
    Args:
        name: Unique identifier
        assembly_type: 'wall', 'floor', 'ceiling', or 'roof'
        display_name: Human-readable name
        layer_specs: List of (material_name, thickness_m) tuples
        description: Optional description
        
    Returns:
        New Assembly object (not added to library)
    """
    layers = [
        AssemblyLayer(material=mat, thickness=thick)
        for mat, thick in layer_specs
    ]
    
    return Assembly(
        name=name,
        assembly_type=assembly_type,
        display_name=display_name,
        layers=layers,
        description=description,
    )

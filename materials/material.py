"""
Material Definition for PhysForm Isaac Sim Modeler

Defines the Material dataclass with physics properties from:
- RF: ITU-R P.2040-1 (2021) - Effects of building materials on radiowave propagation
- Thermal: ASHRAE Handbook of Fundamentals 2021
- Acoustic: ASTM C423, ASTM E413
- Physical: Engineering handbooks and material science references

Author: PhysForm Team (Agent BETA)
"""

from dataclasses import dataclass, field
from typing import Tuple, Optional, Dict, Any
import math


@dataclass
class Material:
    """
    Complete material definition with multi-physics properties.
    
    All values are based on published standards and engineering references.
    Default values represent typical conditions (20°C, 50% RH where applicable).
    """
    
    # Identity
    name: str  # Unique identifier (snake_case)
    category: str  # masonry, metal, glass, wood, insulation, gypsum, ceiling, flooring, roofing, door, special
    display_name: str  # Human-readable name
    color: Tuple[float, float, float]  # RGB 0-1 for visualization
    
    # RF Properties (ITU-R P.2040-1)
    # Relative permittivity (dielectric constant) - dimensionless
    rf_permittivity: float = 1.0
    # Electrical conductivity in S/m
    rf_conductivity: float = 0.0
    # Penetration loss in dB for standard thickness
    # Values are per-material typical thickness from ITU-R P.2040-1 Table 3
    rf_penetration_loss_2_4ghz: float = 0.0  # 2.4 GHz (WiFi, Bluetooth)
    rf_penetration_loss_5ghz: float = 0.0    # 5 GHz (WiFi)
    rf_penetration_loss_28ghz: float = 0.0   # 28 GHz (5G mmWave)
    
    # Thermal Properties (ASHRAE Handbook of Fundamentals 2021)
    # Thermal conductivity in W/(m·K)
    thermal_conductivity: float = 0.0
    # R-value per inch in (m²·K)/W - for quick assembly calculations
    # Note: R_SI = thickness(m) / k, R_per_inch = 0.0254 / k
    thermal_r_value_per_inch: float = 0.0
    # Specific heat capacity in J/(kg·K)
    specific_heat: float = 0.0
    
    # Acoustic Properties
    # Noise Reduction Coefficient (ASTM C423) - 0 to 1
    # Average of absorption coefficients at 250, 500, 1000, 2000 Hz
    acoustic_nrc: float = 0.0
    # Sound Transmission Class (ASTM E413) - integer rating
    acoustic_stc: int = 0
    
    # Physical Properties
    # Density in kg/m³
    density: float = 0.0
    # Static friction coefficient (dimensionless)
    friction_static: float = 0.5
    # Dynamic/kinetic friction coefficient (dimensionless)
    friction_dynamic: float = 0.4
    
    # Optional metadata
    thickness_typical: float = 0.0  # Typical thickness in meters
    description: str = ""
    source_notes: str = ""
    
    def __post_init__(self):
        """Validate and compute derived properties."""
        # Auto-calculate R-value per inch if not provided but k is known
        if self.thermal_r_value_per_inch == 0.0 and self.thermal_conductivity > 0:
            # R = d/k, for 1 inch (0.0254 m)
            self.thermal_r_value_per_inch = 0.0254 / self.thermal_conductivity
    
    def r_value_for_thickness(self, thickness_m: float) -> float:
        """
        Calculate thermal R-value for a given thickness.
        
        Args:
            thickness_m: Thickness in meters
            
        Returns:
            R-value in (m²·K)/W
        """
        if self.thermal_conductivity <= 0:
            return 0.0
        return thickness_m / self.thermal_conductivity
    
    def rf_loss_at_frequency(self, frequency_ghz: float, thickness_m: float = None) -> float:
        """
        Estimate RF penetration loss at a given frequency.
        
        Uses linear interpolation/extrapolation from known data points.
        For accurate results, use measured values at specific frequencies.
        
        Args:
            frequency_ghz: Frequency in GHz
            thickness_m: Optional thickness override (scales from typical)
            
        Returns:
            Estimated penetration loss in dB
        """
        # Known data points
        freqs = [2.4, 5.0, 28.0]
        losses = [
            self.rf_penetration_loss_2_4ghz,
            self.rf_penetration_loss_5ghz,
            self.rf_penetration_loss_28ghz
        ]
        
        # Simple interpolation
        if frequency_ghz <= freqs[0]:
            base_loss = losses[0]
        elif frequency_ghz >= freqs[2]:
            base_loss = losses[2]
        elif frequency_ghz <= freqs[1]:
            # Interpolate between 2.4 and 5 GHz
            t = (frequency_ghz - freqs[0]) / (freqs[1] - freqs[0])
            base_loss = losses[0] + t * (losses[1] - losses[0])
        else:
            # Interpolate between 5 and 28 GHz
            t = (frequency_ghz - freqs[1]) / (freqs[2] - freqs[1])
            base_loss = losses[1] + t * (losses[2] - losses[1])
        
        # Scale by thickness if provided
        if thickness_m is not None and self.thickness_typical > 0:
            scale = thickness_m / self.thickness_typical
            base_loss *= scale
        
        return base_loss
    
    def absorption_coefficient_at_frequency(self, frequency_hz: int) -> float:
        """
        Estimate acoustic absorption coefficient at a specific frequency.
        
        This is a simplified model based on NRC. For accurate values,
        use frequency-specific absorption data.
        
        Args:
            frequency_hz: Frequency in Hz (typically 125, 250, 500, 1000, 2000, 4000)
            
        Returns:
            Estimated absorption coefficient (0-1)
        """
        # NRC is average of 250, 500, 1000, 2000 Hz
        # This is a rough approximation - real materials have complex frequency response
        nrc = self.acoustic_nrc
        
        # Simple frequency weighting (most materials absorb more at high frequencies)
        if frequency_hz <= 250:
            return nrc * 0.7
        elif frequency_hz <= 500:
            return nrc * 0.85
        elif frequency_hz <= 1000:
            return nrc * 1.0
        elif frequency_hz <= 2000:
            return nrc * 1.15
        else:
            return min(nrc * 1.3, 1.0)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'name': self.name,
            'category': self.category,
            'display_name': self.display_name,
            'color': self.color,
            'rf_permittivity': self.rf_permittivity,
            'rf_conductivity': self.rf_conductivity,
            'rf_penetration_loss_2_4ghz': self.rf_penetration_loss_2_4ghz,
            'rf_penetration_loss_5ghz': self.rf_penetration_loss_5ghz,
            'rf_penetration_loss_28ghz': self.rf_penetration_loss_28ghz,
            'thermal_conductivity': self.thermal_conductivity,
            'thermal_r_value_per_inch': self.thermal_r_value_per_inch,
            'specific_heat': self.specific_heat,
            'acoustic_nrc': self.acoustic_nrc,
            'acoustic_stc': self.acoustic_stc,
            'density': self.density,
            'friction_static': self.friction_static,
            'friction_dynamic': self.friction_dynamic,
            'thickness_typical': self.thickness_typical,
            'description': self.description,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Material':
        """Create Material from dictionary."""
        return cls(
            name=data['name'],
            category=data['category'],
            display_name=data['display_name'],
            color=tuple(data['color']),
            rf_permittivity=data.get('rf_permittivity', 1.0),
            rf_conductivity=data.get('rf_conductivity', 0.0),
            rf_penetration_loss_2_4ghz=data.get('rf_penetration_loss_2_4ghz', 0.0),
            rf_penetration_loss_5ghz=data.get('rf_penetration_loss_5ghz', 0.0),
            rf_penetration_loss_28ghz=data.get('rf_penetration_loss_28ghz', 0.0),
            thermal_conductivity=data.get('thermal_conductivity', 0.0),
            thermal_r_value_per_inch=data.get('thermal_r_value_per_inch', 0.0),
            specific_heat=data.get('specific_heat', 0.0),
            acoustic_nrc=data.get('acoustic_nrc', 0.0),
            acoustic_stc=data.get('acoustic_stc', 0),
            density=data.get('density', 0.0),
            friction_static=data.get('friction_static', 0.5),
            friction_dynamic=data.get('friction_dynamic', 0.4),
            thickness_typical=data.get('thickness_typical', 0.0),
            description=data.get('description', ''),
            source_notes=data.get('source_notes', ''),
        )
    
    def __repr__(self) -> str:
        return f"Material(name='{self.name}', category='{self.category}', density={self.density} kg/m³)"


# Category constants for validation and filtering
MATERIAL_CATEGORIES = [
    'masonry',
    'metal',
    'glass',
    'wood',
    'gypsum',
    'insulation',
    'ceiling',
    'flooring',
    'roofing',
    'door',
    'special',
]

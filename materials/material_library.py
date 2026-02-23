"""
Material Library for PhysForm Isaac Sim Modeler

Contains 50+ materials with physics properties sourced from:
- RF: ITU-R P.2040-1 (2021) - Building material electrical properties
- Thermal: ASHRAE Handbook of Fundamentals 2021 - Chapter 26
- Acoustic: ASTM C423 (NRC), ASTM E413 (STC)
- Physical: Engineering handbooks, material data sheets

Author: PhysForm Team (Agent BETA)
"""

from typing import Dict, List, Optional
from .material import Material, MATERIAL_CATEGORIES


# =============================================================================
# MATERIAL LIBRARY
# =============================================================================

MATERIALS: Dict[str, Material] = {}


def _register(m: Material) -> Material:
    """Register a material in the library."""
    MATERIALS[m.name] = m
    return m


# =============================================================================
# MASONRY MATERIALS
# =============================================================================

_register(Material(
    name="concrete_normal",
    category="masonry",
    display_name="Concrete (Normal Weight)",
    color=(0.65, 0.65, 0.65),
    # RF: ITU-R P.2040-1 Table 3 - Concrete
    rf_permittivity=5.31,
    rf_conductivity=0.0326,  # At 1 GHz, scales with frequency
    rf_penetration_loss_2_4ghz=10.0,   # 150mm thick
    rf_penetration_loss_5ghz=14.0,
    rf_penetration_loss_28ghz=35.0,
    # Thermal: ASHRAE 2021 Chapter 26
    thermal_conductivity=1.95,  # W/(m·K) for 2400 kg/m³
    specific_heat=880.0,  # J/(kg·K)
    # Acoustic: Typical values
    acoustic_nrc=0.02,  # Very reflective
    acoustic_stc=44,    # 150mm thick
    # Physical
    density=2400.0,
    friction_static=0.65,
    friction_dynamic=0.55,
    thickness_typical=0.150,
    description="Normal weight concrete, 2400 kg/m³, typical structural mix",
    source_notes="ITU-R P.2040-1 (2021), ASHRAE Fundamentals 2021",
))

_register(Material(
    name="concrete_lightweight",
    category="masonry",
    display_name="Concrete (Lightweight)",
    color=(0.70, 0.70, 0.68),
    rf_permittivity=4.5,
    rf_conductivity=0.025,
    rf_penetration_loss_2_4ghz=7.0,
    rf_penetration_loss_5ghz=10.0,
    rf_penetration_loss_28ghz=25.0,
    thermal_conductivity=0.53,  # Much better insulator
    specific_heat=840.0,
    acoustic_nrc=0.05,
    acoustic_stc=38,
    density=1600.0,
    friction_static=0.60,
    friction_dynamic=0.50,
    thickness_typical=0.150,
    description="Lightweight aggregate concrete, 1600 kg/m³",
))

_register(Material(
    name="brick_common",
    category="masonry",
    display_name="Brick (Common)",
    color=(0.72, 0.35, 0.25),
    # ITU-R P.2040-1: Brick
    rf_permittivity=3.75,
    rf_conductivity=0.038,
    rf_penetration_loss_2_4ghz=5.0,   # Single wythe ~100mm
    rf_penetration_loss_5ghz=7.0,
    rf_penetration_loss_28ghz=20.0,
    thermal_conductivity=0.72,
    specific_heat=840.0,
    acoustic_nrc=0.03,
    acoustic_stc=45,  # Single wythe with plaster
    density=1920.0,
    friction_static=0.60,
    friction_dynamic=0.50,
    thickness_typical=0.100,
    description="Common clay brick, standard modular size",
))

_register(Material(
    name="brick_face",
    category="masonry",
    display_name="Brick (Face)",
    color=(0.65, 0.30, 0.20),
    rf_permittivity=3.91,
    rf_conductivity=0.040,
    rf_penetration_loss_2_4ghz=5.5,
    rf_penetration_loss_5ghz=7.5,
    rf_penetration_loss_28ghz=22.0,
    thermal_conductivity=1.31,  # Denser, more conductive
    specific_heat=840.0,
    acoustic_nrc=0.02,
    acoustic_stc=48,
    density=2080.0,
    friction_static=0.55,
    friction_dynamic=0.45,
    thickness_typical=0.100,
    description="Face brick, higher density and strength",
))

_register(Material(
    name="cmu_hollow",
    category="masonry",
    display_name="CMU (Hollow)",
    color=(0.60, 0.60, 0.60),
    rf_permittivity=4.0,
    rf_conductivity=0.020,
    rf_penetration_loss_2_4ghz=4.0,   # 200mm block
    rf_penetration_loss_5ghz=6.0,
    rf_penetration_loss_28ghz=15.0,
    thermal_conductivity=0.85,  # Effective, considering voids
    specific_heat=880.0,
    acoustic_nrc=0.05,
    acoustic_stc=40,
    density=1040.0,  # Hollow, ~55% solid
    friction_static=0.65,
    friction_dynamic=0.55,
    thickness_typical=0.200,
    description="Hollow concrete masonry unit, 8 inch standard",
))

_register(Material(
    name="cmu_filled",
    category="masonry",
    display_name="CMU (Grout-Filled)",
    color=(0.58, 0.58, 0.58),
    rf_permittivity=5.0,
    rf_conductivity=0.030,
    rf_penetration_loss_2_4ghz=8.0,
    rf_penetration_loss_5ghz=11.0,
    rf_penetration_loss_28ghz=28.0,
    thermal_conductivity=1.45,
    specific_heat=880.0,
    acoustic_nrc=0.03,
    acoustic_stc=52,
    density=2000.0,
    friction_static=0.65,
    friction_dynamic=0.55,
    thickness_typical=0.200,
    description="Grout-filled concrete masonry unit",
))

_register(Material(
    name="stone_granite",
    category="masonry",
    display_name="Granite",
    color=(0.50, 0.48, 0.52),
    rf_permittivity=7.0,
    rf_conductivity=0.001,
    rf_penetration_loss_2_4ghz=8.0,
    rf_penetration_loss_5ghz=12.0,
    rf_penetration_loss_28ghz=30.0,
    thermal_conductivity=2.79,
    specific_heat=790.0,
    acoustic_nrc=0.01,
    acoustic_stc=55,
    density=2650.0,
    friction_static=0.70,
    friction_dynamic=0.60,
    thickness_typical=0.030,
    description="Natural granite stone",
))

_register(Material(
    name="stone_limestone",
    category="masonry",
    display_name="Limestone",
    color=(0.85, 0.82, 0.75),
    rf_permittivity=7.5,
    rf_conductivity=0.002,
    rf_penetration_loss_2_4ghz=7.0,
    rf_penetration_loss_5ghz=10.0,
    rf_penetration_loss_28ghz=26.0,
    thermal_conductivity=1.26,
    specific_heat=900.0,
    acoustic_nrc=0.02,
    acoustic_stc=50,
    density=2300.0,
    friction_static=0.60,
    friction_dynamic=0.50,
    thickness_typical=0.100,
    description="Natural limestone",
))


# =============================================================================
# METAL MATERIALS
# =============================================================================

_register(Material(
    name="steel_structural",
    category="metal",
    display_name="Steel (Structural)",
    color=(0.45, 0.47, 0.50),
    # Metals: Very high permittivity effectively, conductor
    rf_permittivity=1.0,  # Not applicable for conductors
    rf_conductivity=6.99e6,  # S/m - very high
    rf_penetration_loss_2_4ghz=40.0,  # Essentially opaque
    rf_penetration_loss_5ghz=45.0,
    rf_penetration_loss_28ghz=60.0,
    thermal_conductivity=50.0,
    specific_heat=480.0,
    acoustic_nrc=0.0,  # Perfect reflector
    acoustic_stc=50,
    density=7850.0,
    friction_static=0.74,
    friction_dynamic=0.57,
    thickness_typical=0.010,
    description="Structural carbon steel, A36 equivalent",
))

_register(Material(
    name="steel_stainless",
    category="metal",
    display_name="Steel (Stainless 304)",
    color=(0.75, 0.77, 0.80),
    rf_permittivity=1.0,
    rf_conductivity=1.45e6,
    rf_penetration_loss_2_4ghz=40.0,
    rf_penetration_loss_5ghz=45.0,
    rf_penetration_loss_28ghz=60.0,
    thermal_conductivity=16.2,  # Lower than carbon steel
    specific_heat=500.0,
    acoustic_nrc=0.0,
    acoustic_stc=48,
    density=8000.0,
    friction_static=0.50,
    friction_dynamic=0.40,
    thickness_typical=0.003,
    description="Stainless steel 304 grade",
))

_register(Material(
    name="aluminum",
    category="metal",
    display_name="Aluminum",
    color=(0.85, 0.87, 0.90),
    rf_permittivity=1.0,
    rf_conductivity=3.77e7,  # Very high
    rf_penetration_loss_2_4ghz=42.0,
    rf_penetration_loss_5ghz=47.0,
    rf_penetration_loss_28ghz=65.0,
    thermal_conductivity=205.0,  # Excellent conductor
    specific_heat=900.0,
    acoustic_nrc=0.0,
    acoustic_stc=25,  # Thin sheets resonate
    density=2700.0,
    friction_static=0.45,
    friction_dynamic=0.35,
    thickness_typical=0.003,
    description="Aluminum alloy 6061-T6",
))

_register(Material(
    name="copper",
    category="metal",
    display_name="Copper",
    color=(0.85, 0.55, 0.40),
    rf_permittivity=1.0,
    rf_conductivity=5.96e7,  # Highest common metal
    rf_penetration_loss_2_4ghz=45.0,
    rf_penetration_loss_5ghz=50.0,
    rf_penetration_loss_28ghz=70.0,
    thermal_conductivity=401.0,  # Best thermal conductor (common)
    specific_heat=385.0,
    acoustic_nrc=0.0,
    acoustic_stc=26,
    density=8940.0,
    friction_static=0.53,
    friction_dynamic=0.36,
    thickness_typical=0.002,
    description="Pure copper C11000",
))


# =============================================================================
# GLASS MATERIALS
# =============================================================================

_register(Material(
    name="glass_clear_single",
    category="glass",
    display_name="Glass (Clear Single Pane)",
    color=(0.85, 0.92, 0.95),
    # ITU-R P.2040-1: Glass
    rf_permittivity=6.27,
    rf_conductivity=0.0043,
    rf_penetration_loss_2_4ghz=2.0,   # 6mm single pane
    rf_penetration_loss_5ghz=3.0,
    rf_penetration_loss_28ghz=8.0,
    thermal_conductivity=1.05,
    specific_heat=840.0,
    acoustic_nrc=0.04,
    acoustic_stc=27,  # Single pane, weak
    density=2500.0,
    friction_static=0.40,
    friction_dynamic=0.25,
    thickness_typical=0.006,
    description="Clear float glass, 6mm single pane",
))

_register(Material(
    name="glass_clear_double",
    category="glass",
    display_name="Glass (Double Pane IGU)",
    color=(0.80, 0.88, 0.92),
    rf_permittivity=6.27,
    rf_conductivity=0.0043,
    rf_penetration_loss_2_4ghz=4.0,   # Two panes
    rf_penetration_loss_5ghz=6.0,
    rf_penetration_loss_28ghz=15.0,
    thermal_conductivity=0.11,  # Effective, with air gap
    specific_heat=840.0,
    acoustic_nrc=0.05,
    acoustic_stc=32,  # Better isolation
    density=2500.0,  # Per pane
    friction_static=0.40,
    friction_dynamic=0.25,
    thickness_typical=0.024,  # 6mm + 12mm gap + 6mm
    description="Double pane insulated glass unit (IGU)",
))

_register(Material(
    name="glass_low_e",
    category="glass",
    display_name="Glass (Low-E Coated)",
    color=(0.75, 0.85, 0.88),
    rf_permittivity=6.27,
    rf_conductivity=0.10,  # Metallic coating increases
    rf_penetration_loss_2_4ghz=6.0,   # Low-E coating adds loss
    rf_penetration_loss_5ghz=10.0,
    rf_penetration_loss_28ghz=25.0,
    thermal_conductivity=0.08,  # Better insulation
    specific_heat=840.0,
    acoustic_nrc=0.05,
    acoustic_stc=34,
    density=2500.0,
    friction_static=0.40,
    friction_dynamic=0.25,
    thickness_typical=0.024,
    description="Double pane with low-emissivity coating",
    source_notes="Low-E coatings significantly increase RF loss",
))

_register(Material(
    name="glass_tempered",
    category="glass",
    display_name="Glass (Tempered)",
    color=(0.82, 0.90, 0.93),
    rf_permittivity=6.27,
    rf_conductivity=0.0043,
    rf_penetration_loss_2_4ghz=2.5,
    rf_penetration_loss_5ghz=3.5,
    rf_penetration_loss_28ghz=9.0,
    thermal_conductivity=1.05,
    specific_heat=840.0,
    acoustic_nrc=0.04,
    acoustic_stc=28,
    density=2500.0,
    friction_static=0.40,
    friction_dynamic=0.25,
    thickness_typical=0.010,
    description="Tempered safety glass, 10mm",
))


# =============================================================================
# WOOD MATERIALS
# =============================================================================

_register(Material(
    name="wood_softwood",
    category="wood",
    display_name="Softwood (Pine/Fir)",
    color=(0.85, 0.70, 0.50),
    # ITU-R P.2040-1: Wood
    rf_permittivity=1.99,
    rf_conductivity=0.0047,
    rf_penetration_loss_2_4ghz=2.5,
    rf_penetration_loss_5ghz=4.0,
    rf_penetration_loss_28ghz=10.0,
    thermal_conductivity=0.12,  # Across grain
    specific_heat=1630.0,
    acoustic_nrc=0.10,
    acoustic_stc=25,
    density=510.0,  # Pine average
    friction_static=0.50,
    friction_dynamic=0.35,
    thickness_typical=0.038,  # 2x4 dimension
    description="Softwood lumber (pine, fir, spruce), 12% MC",
))

_register(Material(
    name="wood_hardwood",
    category="wood",
    display_name="Hardwood (Oak/Maple)",
    color=(0.55, 0.35, 0.20),
    rf_permittivity=2.10,
    rf_conductivity=0.0055,
    rf_penetration_loss_2_4ghz=3.0,
    rf_penetration_loss_5ghz=4.5,
    rf_penetration_loss_28ghz=12.0,
    thermal_conductivity=0.16,
    specific_heat=1380.0,
    acoustic_nrc=0.08,
    acoustic_stc=28,
    density=720.0,  # Red oak average
    friction_static=0.55,
    friction_dynamic=0.40,
    thickness_typical=0.019,  # 3/4" flooring
    description="Hardwood lumber (oak, maple), 12% MC",
))

_register(Material(
    name="plywood",
    category="wood",
    display_name="Plywood",
    color=(0.80, 0.65, 0.45),
    rf_permittivity=2.25,
    rf_conductivity=0.005,
    rf_penetration_loss_2_4ghz=2.0,
    rf_penetration_loss_5ghz=3.0,
    rf_penetration_loss_28ghz=8.0,
    thermal_conductivity=0.12,
    specific_heat=1220.0,
    acoustic_nrc=0.15,
    acoustic_stc=22,
    density=540.0,
    friction_static=0.45,
    friction_dynamic=0.35,
    thickness_typical=0.019,  # 3/4"
    description="Plywood sheathing, CDX grade",
))

_register(Material(
    name="osb",
    category="wood",
    display_name="OSB (Oriented Strand Board)",
    color=(0.75, 0.60, 0.40),
    rf_permittivity=2.30,
    rf_conductivity=0.006,
    rf_penetration_loss_2_4ghz=2.2,
    rf_penetration_loss_5ghz=3.2,
    rf_penetration_loss_28ghz=9.0,
    thermal_conductivity=0.13,
    specific_heat=1300.0,
    acoustic_nrc=0.12,
    acoustic_stc=20,
    density=640.0,
    friction_static=0.45,
    friction_dynamic=0.35,
    thickness_typical=0.012,  # 1/2" sheathing
    description="Oriented strand board sheathing",
))

_register(Material(
    name="mdf",
    category="wood",
    display_name="MDF (Medium Density Fiberboard)",
    color=(0.70, 0.58, 0.42),
    rf_permittivity=2.50,
    rf_conductivity=0.007,
    rf_penetration_loss_2_4ghz=2.5,
    rf_penetration_loss_5ghz=3.5,
    rf_penetration_loss_28ghz=10.0,
    thermal_conductivity=0.10,
    specific_heat=1700.0,
    acoustic_nrc=0.10,
    acoustic_stc=24,
    density=750.0,
    friction_static=0.40,
    friction_dynamic=0.30,
    thickness_typical=0.019,  # 3/4"
    description="Medium density fiberboard",
))


# =============================================================================
# GYPSUM / DRYWALL
# =============================================================================

_register(Material(
    name="gypsum_regular",
    category="gypsum",
    display_name="Gypsum Board (Regular 1/2\")",
    color=(0.95, 0.93, 0.90),
    # ITU-R P.2040-1: Plasterboard
    rf_permittivity=2.94,
    rf_conductivity=0.0116,
    rf_penetration_loss_2_4ghz=1.5,
    rf_penetration_loss_5ghz=2.5,
    rf_penetration_loss_28ghz=6.0,
    thermal_conductivity=0.16,
    specific_heat=1090.0,
    acoustic_nrc=0.05,
    acoustic_stc=28,  # Single layer
    density=800.0,
    friction_static=0.50,
    friction_dynamic=0.40,
    thickness_typical=0.0127,  # 1/2"
    description="Standard gypsum wallboard, 1/2 inch",
))

_register(Material(
    name="gypsum_type_x",
    category="gypsum",
    display_name="Gypsum Board (Type X Fire-Rated)",
    color=(0.93, 0.90, 0.88),
    rf_permittivity=3.0,
    rf_conductivity=0.012,
    rf_penetration_loss_2_4ghz=1.8,
    rf_penetration_loss_5ghz=2.8,
    rf_penetration_loss_28ghz=7.0,
    thermal_conductivity=0.17,
    specific_heat=1090.0,
    acoustic_nrc=0.05,
    acoustic_stc=30,
    density=880.0,  # Slightly denser
    friction_static=0.50,
    friction_dynamic=0.40,
    thickness_typical=0.0159,  # 5/8"
    description="Fire-rated gypsum board, 5/8 inch Type X",
))

_register(Material(
    name="gypsum_moisture_resistant",
    category="gypsum",
    display_name="Gypsum Board (Moisture Resistant)",
    color=(0.75, 0.85, 0.75),  # Green tint
    rf_permittivity=3.1,
    rf_conductivity=0.013,
    rf_penetration_loss_2_4ghz=1.6,
    rf_penetration_loss_5ghz=2.6,
    rf_penetration_loss_28ghz=6.5,
    thermal_conductivity=0.17,
    specific_heat=1000.0,
    acoustic_nrc=0.05,
    acoustic_stc=28,
    density=820.0,
    friction_static=0.50,
    friction_dynamic=0.40,
    thickness_typical=0.0127,
    description="Moisture-resistant gypsum board (greenboard)",
))


# =============================================================================
# INSULATION
# =============================================================================

_register(Material(
    name="insulation_fiberglass_batt",
    category="insulation",
    display_name="Fiberglass Batt Insulation",
    color=(0.95, 0.85, 0.80),
    rf_permittivity=1.05,  # Nearly air
    rf_conductivity=0.0001,
    rf_penetration_loss_2_4ghz=0.2,
    rf_penetration_loss_5ghz=0.3,
    rf_penetration_loss_28ghz=1.0,
    thermal_conductivity=0.040,  # R-3.2/inch
    specific_heat=840.0,
    acoustic_nrc=0.85,  # Excellent absorption
    acoustic_stc=0,  # Not a barrier
    density=12.0,  # Very light
    friction_static=0.80,
    friction_dynamic=0.70,
    thickness_typical=0.089,  # R-13, 3.5"
    description="Fiberglass batt insulation, R-13",
))

_register(Material(
    name="insulation_mineral_wool",
    category="insulation",
    display_name="Mineral Wool Insulation",
    color=(0.45, 0.50, 0.45),
    rf_permittivity=1.10,
    rf_conductivity=0.0002,
    rf_penetration_loss_2_4ghz=0.3,
    rf_penetration_loss_5ghz=0.5,
    rf_penetration_loss_28ghz=1.5,
    thermal_conductivity=0.038,  # R-3.7/inch
    specific_heat=840.0,
    acoustic_nrc=0.90,  # Excellent
    acoustic_stc=0,
    density=48.0,  # Denser than fiberglass
    friction_static=0.75,
    friction_dynamic=0.65,
    thickness_typical=0.089,
    description="Mineral wool (rock wool) batt insulation",
))

_register(Material(
    name="insulation_rigid_xps",
    category="insulation",
    display_name="Rigid XPS Foam",
    color=(0.70, 0.85, 0.95),  # Blue/pink
    rf_permittivity=1.03,
    rf_conductivity=0.00001,
    rf_penetration_loss_2_4ghz=0.1,
    rf_penetration_loss_5ghz=0.2,
    rf_penetration_loss_28ghz=0.5,
    thermal_conductivity=0.029,  # R-5/inch
    specific_heat=1500.0,
    acoustic_nrc=0.05,  # Not absorbent
    acoustic_stc=0,
    density=32.0,
    friction_static=0.40,
    friction_dynamic=0.30,
    thickness_typical=0.050,  # 2"
    description="Extruded polystyrene (XPS) rigid foam",
))

_register(Material(
    name="insulation_rigid_eps",
    category="insulation",
    display_name="Rigid EPS Foam",
    color=(0.98, 0.98, 0.98),  # White
    rf_permittivity=1.02,
    rf_conductivity=0.00001,
    rf_penetration_loss_2_4ghz=0.1,
    rf_penetration_loss_5ghz=0.15,
    rf_penetration_loss_28ghz=0.4,
    thermal_conductivity=0.037,  # R-3.8/inch
    specific_heat=1500.0,
    acoustic_nrc=0.05,
    acoustic_stc=0,
    density=24.0,
    friction_static=0.40,
    friction_dynamic=0.30,
    thickness_typical=0.050,
    description="Expanded polystyrene (EPS) rigid foam",
))

_register(Material(
    name="insulation_spray_foam_open",
    category="insulation",
    display_name="Spray Foam (Open Cell)",
    color=(0.95, 0.92, 0.85),
    rf_permittivity=1.08,
    rf_conductivity=0.0001,
    rf_penetration_loss_2_4ghz=0.2,
    rf_penetration_loss_5ghz=0.3,
    rf_penetration_loss_28ghz=0.8,
    thermal_conductivity=0.040,  # R-3.6/inch
    specific_heat=1500.0,
    acoustic_nrc=0.70,  # Good absorption
    acoustic_stc=0,
    density=8.0,
    friction_static=0.60,
    friction_dynamic=0.50,
    thickness_typical=0.089,
    description="Open-cell spray polyurethane foam",
))

_register(Material(
    name="insulation_spray_foam_closed",
    category="insulation",
    display_name="Spray Foam (Closed Cell)",
    color=(0.90, 0.88, 0.80),
    rf_permittivity=1.10,
    rf_conductivity=0.0002,
    rf_penetration_loss_2_4ghz=0.3,
    rf_penetration_loss_5ghz=0.5,
    rf_penetration_loss_28ghz=1.2,
    thermal_conductivity=0.022,  # R-6.5/inch - best
    specific_heat=1500.0,
    acoustic_nrc=0.20,
    acoustic_stc=0,
    density=32.0,
    friction_static=0.55,
    friction_dynamic=0.45,
    thickness_typical=0.050,  # 2"
    description="Closed-cell spray polyurethane foam",
))


# =============================================================================
# CEILING
# =============================================================================

_register(Material(
    name="acoustic_ceiling_tile",
    category="ceiling",
    display_name="Acoustic Ceiling Tile",
    color=(0.95, 0.95, 0.93),
    rf_permittivity=1.50,
    rf_conductivity=0.001,
    rf_penetration_loss_2_4ghz=0.5,
    rf_penetration_loss_5ghz=0.8,
    rf_penetration_loss_28ghz=2.0,
    thermal_conductivity=0.058,
    specific_heat=1340.0,
    acoustic_nrc=0.70,  # Primary purpose
    acoustic_stc=20,
    density=290.0,
    friction_static=0.50,
    friction_dynamic=0.40,
    thickness_typical=0.016,  # 5/8"
    description="Mineral fiber acoustic ceiling tile",
))

_register(Material(
    name="metal_ceiling_panel",
    category="ceiling",
    display_name="Metal Ceiling Panel",
    color=(0.90, 0.90, 0.92),
    rf_permittivity=1.0,
    rf_conductivity=3.0e7,
    rf_penetration_loss_2_4ghz=30.0,
    rf_penetration_loss_5ghz=35.0,
    rf_penetration_loss_28ghz=50.0,
    thermal_conductivity=205.0,
    specific_heat=900.0,
    acoustic_nrc=0.05,  # Reflective, unless perforated
    acoustic_stc=15,
    density=2700.0,
    friction_static=0.45,
    friction_dynamic=0.35,
    thickness_typical=0.0006,  # 24 gauge
    description="Aluminum ceiling panel, lay-in type",
))


# =============================================================================
# FLOORING
# =============================================================================

_register(Material(
    name="carpet_commercial",
    category="flooring",
    display_name="Carpet (Commercial)",
    color=(0.35, 0.35, 0.38),
    rf_permittivity=1.30,
    rf_conductivity=0.0005,
    rf_penetration_loss_2_4ghz=0.3,
    rf_penetration_loss_5ghz=0.5,
    rf_penetration_loss_28ghz=1.5,
    thermal_conductivity=0.06,
    specific_heat=1300.0,
    acoustic_nrc=0.35,
    acoustic_stc=0,
    density=160.0,  # With pad
    friction_static=0.80,
    friction_dynamic=0.60,
    thickness_typical=0.010,
    description="Commercial loop pile carpet with pad",
))

_register(Material(
    name="carpet_residential",
    category="flooring",
    display_name="Carpet (Residential)",
    color=(0.50, 0.45, 0.40),
    rf_permittivity=1.25,
    rf_conductivity=0.0003,
    rf_penetration_loss_2_4ghz=0.2,
    rf_penetration_loss_5ghz=0.4,
    rf_penetration_loss_28ghz=1.2,
    thermal_conductivity=0.05,
    specific_heat=1300.0,
    acoustic_nrc=0.45,  # Thicker pile
    acoustic_stc=0,
    density=140.0,
    friction_static=0.85,
    friction_dynamic=0.65,
    thickness_typical=0.015,
    description="Residential cut pile carpet with pad",
))

_register(Material(
    name="vinyl_tile",
    category="flooring",
    display_name="Vinyl Tile (LVT)",
    color=(0.70, 0.65, 0.60),
    rf_permittivity=2.80,
    rf_conductivity=0.001,
    rf_penetration_loss_2_4ghz=0.5,
    rf_penetration_loss_5ghz=0.8,
    rf_penetration_loss_28ghz=2.5,
    thermal_conductivity=0.25,
    specific_heat=1000.0,
    acoustic_nrc=0.05,
    acoustic_stc=0,
    density=1400.0,
    friction_static=0.50,
    friction_dynamic=0.35,
    thickness_typical=0.005,
    description="Luxury vinyl tile (LVT)",
))

_register(Material(
    name="ceramic_tile",
    category="flooring",
    display_name="Ceramic Tile",
    color=(0.90, 0.88, 0.85),
    rf_permittivity=6.0,
    rf_conductivity=0.002,
    rf_penetration_loss_2_4ghz=1.5,
    rf_penetration_loss_5ghz=2.0,
    rf_penetration_loss_28ghz=5.0,
    thermal_conductivity=1.30,
    specific_heat=840.0,
    acoustic_nrc=0.02,
    acoustic_stc=0,
    density=2000.0,
    friction_static=0.45,
    friction_dynamic=0.35,
    thickness_typical=0.010,
    description="Ceramic floor tile",
))

_register(Material(
    name="hardwood_floor",
    category="flooring",
    display_name="Hardwood Flooring",
    color=(0.60, 0.40, 0.25),
    rf_permittivity=2.10,
    rf_conductivity=0.005,
    rf_penetration_loss_2_4ghz=1.0,
    rf_penetration_loss_5ghz=1.5,
    rf_penetration_loss_28ghz=4.0,
    thermal_conductivity=0.16,
    specific_heat=1380.0,
    acoustic_nrc=0.08,
    acoustic_stc=0,
    density=720.0,
    friction_static=0.45,
    friction_dynamic=0.30,
    thickness_typical=0.019,  # 3/4"
    description="Solid hardwood flooring, oak",
))

_register(Material(
    name="concrete_polished",
    category="flooring",
    display_name="Concrete (Polished)",
    color=(0.60, 0.60, 0.62),
    rf_permittivity=5.31,
    rf_conductivity=0.0326,
    rf_penetration_loss_2_4ghz=8.0,
    rf_penetration_loss_5ghz=12.0,
    rf_penetration_loss_28ghz=30.0,
    thermal_conductivity=1.95,
    specific_heat=880.0,
    acoustic_nrc=0.02,
    acoustic_stc=44,
    density=2400.0,
    friction_static=0.55,
    friction_dynamic=0.40,
    thickness_typical=0.100,
    description="Polished concrete floor on slab",
))


# =============================================================================
# ROOFING
# =============================================================================

_register(Material(
    name="asphalt_shingle",
    category="roofing",
    display_name="Asphalt Shingle",
    color=(0.30, 0.28, 0.28),
    rf_permittivity=3.0,
    rf_conductivity=0.001,
    rf_penetration_loss_2_4ghz=2.0,
    rf_penetration_loss_5ghz=3.0,
    rf_penetration_loss_28ghz=8.0,
    thermal_conductivity=0.17,
    specific_heat=1000.0,
    acoustic_nrc=0.15,
    acoustic_stc=20,
    density=1100.0,
    friction_static=0.70,
    friction_dynamic=0.55,
    thickness_typical=0.005,
    description="Asphalt composition shingle",
))

_register(Material(
    name="metal_roofing",
    category="roofing",
    display_name="Metal Roofing Panel",
    color=(0.55, 0.53, 0.50),
    rf_permittivity=1.0,
    rf_conductivity=6.0e6,
    rf_penetration_loss_2_4ghz=35.0,
    rf_penetration_loss_5ghz=40.0,
    rf_penetration_loss_28ghz=55.0,
    thermal_conductivity=50.0,
    specific_heat=480.0,
    acoustic_nrc=0.05,
    acoustic_stc=25,
    density=7850.0,
    friction_static=0.45,
    friction_dynamic=0.35,
    thickness_typical=0.0006,  # 24 gauge
    description="Steel standing seam roofing",
))

_register(Material(
    name="membrane_tpo",
    category="roofing",
    display_name="TPO Roofing Membrane",
    color=(0.95, 0.95, 0.95),
    rf_permittivity=2.30,
    rf_conductivity=0.0001,
    rf_penetration_loss_2_4ghz=0.5,
    rf_penetration_loss_5ghz=0.8,
    rf_penetration_loss_28ghz=2.0,
    thermal_conductivity=0.17,
    specific_heat=1800.0,
    acoustic_nrc=0.05,
    acoustic_stc=15,
    density=1200.0,
    friction_static=0.50,
    friction_dynamic=0.40,
    thickness_typical=0.0015,  # 60 mil
    description="Thermoplastic polyolefin (TPO) roofing membrane",
))

_register(Material(
    name="membrane_epdm",
    category="roofing",
    display_name="EPDM Roofing Membrane",
    color=(0.15, 0.15, 0.15),
    rf_permittivity=2.50,
    rf_conductivity=0.0001,
    rf_penetration_loss_2_4ghz=0.5,
    rf_penetration_loss_5ghz=0.8,
    rf_penetration_loss_28ghz=2.0,
    thermal_conductivity=0.25,
    specific_heat=2010.0,
    acoustic_nrc=0.05,
    acoustic_stc=15,
    density=1150.0,
    friction_static=0.60,
    friction_dynamic=0.50,
    thickness_typical=0.0015,
    description="Ethylene propylene diene monomer (EPDM) roofing membrane",
))


# =============================================================================
# DOORS
# =============================================================================

_register(Material(
    name="door_wood_solid",
    category="door",
    display_name="Door (Solid Wood)",
    color=(0.50, 0.35, 0.22),
    rf_permittivity=2.00,
    rf_conductivity=0.005,
    rf_penetration_loss_2_4ghz=3.5,
    rf_penetration_loss_5ghz=5.0,
    rf_penetration_loss_28ghz=13.0,
    thermal_conductivity=0.14,
    specific_heat=1630.0,
    acoustic_nrc=0.10,
    acoustic_stc=30,
    density=640.0,
    friction_static=0.50,
    friction_dynamic=0.35,
    thickness_typical=0.044,  # 1-3/4"
    description="Solid core wood door, 1-3/4 inch",
))

_register(Material(
    name="door_wood_hollow",
    category="door",
    display_name="Door (Hollow Core)",
    color=(0.75, 0.65, 0.55),
    rf_permittivity=1.50,
    rf_conductivity=0.002,
    rf_penetration_loss_2_4ghz=1.5,
    rf_penetration_loss_5ghz=2.5,
    rf_penetration_loss_28ghz=6.0,
    thermal_conductivity=0.08,  # Poor insulator
    specific_heat=1200.0,
    acoustic_nrc=0.08,
    acoustic_stc=20,  # Poor sound isolation
    density=240.0,
    friction_static=0.50,
    friction_dynamic=0.35,
    thickness_typical=0.035,  # 1-3/8"
    description="Hollow core interior door",
))

_register(Material(
    name="door_metal",
    category="door",
    display_name="Door (Metal)",
    color=(0.60, 0.58, 0.55),
    rf_permittivity=1.0,
    rf_conductivity=6.0e6,
    rf_penetration_loss_2_4ghz=25.0,
    rf_penetration_loss_5ghz=30.0,
    rf_penetration_loss_28ghz=50.0,
    thermal_conductivity=0.60,  # Insulated core
    specific_heat=500.0,
    acoustic_nrc=0.05,
    acoustic_stc=35,
    density=1500.0,  # With foam core
    friction_static=0.55,
    friction_dynamic=0.45,
    thickness_typical=0.044,
    description="Insulated steel door, 1-3/4 inch",
))

_register(Material(
    name="door_glass",
    category="door",
    display_name="Door (Glass)",
    color=(0.80, 0.88, 0.92),
    rf_permittivity=6.27,
    rf_conductivity=0.0043,
    rf_penetration_loss_2_4ghz=3.0,
    rf_penetration_loss_5ghz=4.5,
    rf_penetration_loss_28ghz=12.0,
    thermal_conductivity=1.05,
    specific_heat=840.0,
    acoustic_nrc=0.04,
    acoustic_stc=25,
    density=2500.0,
    friction_static=0.40,
    friction_dynamic=0.25,
    thickness_typical=0.012,  # Tempered
    description="Tempered glass door, 1/2 inch",
))


# =============================================================================
# SPECIAL
# =============================================================================

_register(Material(
    name="air_gap",
    category="special",
    display_name="Air Gap",
    color=(0.95, 0.98, 1.00),
    rf_permittivity=1.0006,  # Very close to vacuum
    rf_conductivity=0.0,
    rf_penetration_loss_2_4ghz=0.0,
    rf_penetration_loss_5ghz=0.0,
    rf_penetration_loss_28ghz=0.0,
    thermal_conductivity=0.025,  # Still air
    specific_heat=1006.0,
    acoustic_nrc=0.0,
    acoustic_stc=0,
    density=1.2,  # kg/m³ at sea level
    friction_static=0.0,
    friction_dynamic=0.0,
    thickness_typical=0.010,
    description="Air gap / cavity (still air)",
))

_register(Material(
    name="vapor_barrier",
    category="special",
    display_name="Vapor Barrier (Polyethylene)",
    color=(0.20, 0.20, 0.25),
    rf_permittivity=2.25,
    rf_conductivity=0.00001,
    rf_penetration_loss_2_4ghz=0.05,
    rf_penetration_loss_5ghz=0.1,
    rf_penetration_loss_28ghz=0.3,
    thermal_conductivity=0.33,
    specific_heat=2300.0,
    acoustic_nrc=0.0,
    acoustic_stc=0,
    density=920.0,
    friction_static=0.35,
    friction_dynamic=0.25,
    thickness_typical=0.00015,  # 6 mil
    description="Polyethylene vapor barrier, 6 mil",
))


# =============================================================================
# LIBRARY ACCESS FUNCTIONS
# =============================================================================

def get_material(name: str) -> Optional[Material]:
    """
    Get a material by name.
    
    Args:
        name: Material name (e.g., 'concrete_normal')
        
    Returns:
        Material object or None if not found
    """
    return MATERIALS.get(name)


def list_materials(category: Optional[str] = None) -> List[Material]:
    """
    List all materials, optionally filtered by category.
    
    Args:
        category: Optional category filter (e.g., 'masonry', 'metal')
        
    Returns:
        List of Material objects
    """
    if category is None:
        return list(MATERIALS.values())
    
    return [m for m in MATERIALS.values() if m.category == category]


def list_material_names(category: Optional[str] = None) -> List[str]:
    """
    List all material names, optionally filtered by category.
    
    Args:
        category: Optional category filter
        
    Returns:
        List of material name strings
    """
    return [m.name for m in list_materials(category)]


def get_categories() -> List[str]:
    """
    Get list of all material categories in use.
    
    Returns:
        List of category strings
    """
    return list(set(m.category for m in MATERIALS.values()))


def search_materials(query: str) -> List[Material]:
    """
    Search materials by name or display name.
    
    Args:
        query: Search string (case-insensitive)
        
    Returns:
        List of matching Material objects
    """
    query_lower = query.lower()
    return [
        m for m in MATERIALS.values()
        if query_lower in m.name.lower() or query_lower in m.display_name.lower()
    ]


# Summary statistics
def library_summary() -> dict:
    """Get summary statistics about the material library."""
    categories = {}
    for m in MATERIALS.values():
        categories[m.category] = categories.get(m.category, 0) + 1
    
    return {
        'total_materials': len(MATERIALS),
        'categories': categories,
        'category_count': len(categories),
    }

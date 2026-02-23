"""
PhysForm Materials Library

Provides accurate building material properties for multi-physics simulation:
- RF propagation (ITU-R P.2040-1)
- Thermal analysis (ASHRAE Handbook 2021)
- Acoustic modeling (ASTM standards)

Example Usage:
    from materials import get_material, get_assembly, list_materials
    
    # Get a single material
    concrete = get_material('concrete_normal')
    print(f"Concrete permittivity: {concrete.rf_permittivity}")
    print(f"Concrete conductivity: {concrete.thermal_conductivity} W/(m·K)")
    
    # List all wood materials
    woods = list_materials(category='wood')
    for wood in woods:
        print(f"{wood.display_name}: {wood.density} kg/m³")
    
    # Get a wall assembly
    wall = get_assembly('wall_2x4_insulated')
    print(f"R-value: {wall.effective_r_value():.2f} m²·K/W")
    print(f"RF loss @ 2.4 GHz: {wall.effective_rf_loss_2_4ghz():.1f} dB")
    
    # Calculate all properties
    from materials import calculate_composite_properties
    props = calculate_composite_properties(wall)
    print(props)

Author: PhysForm Team (Agent BETA)
Version: 1.0.0
"""

# Material definition
from .material import (
    Material,
    MATERIAL_CATEGORIES,
)

# Material library
from .material_library import (
    MATERIALS,
    get_material,
    list_materials,
    list_material_names,
    get_categories,
    search_materials,
    library_summary,
)

# Assembly definition and library
from .assembly import (
    AssemblyLayer,
    Assembly,
    ASSEMBLIES,
    get_assembly,
    list_assemblies,
    list_assembly_names,
    calculate_composite_properties,
    create_custom_assembly,
)


__all__ = [
    # Material
    'Material',
    'MATERIAL_CATEGORIES',
    
    # Material library
    'MATERIALS',
    'get_material',
    'list_materials',
    'list_material_names',
    'get_categories',
    'search_materials',
    'library_summary',
    
    # Assembly
    'AssemblyLayer',
    'Assembly',
    'ASSEMBLIES',
    'get_assembly',
    'list_assemblies',
    'list_assembly_names',
    'calculate_composite_properties',
    'create_custom_assembly',
]

__version__ = '1.0.0'
__author__ = 'PhysForm Team (Agent BETA)'


# Quick validation on import
def _validate_library():
    """Validate library integrity on import."""
    errors = []
    
    # Check all assemblies reference valid materials
    for assembly in ASSEMBLIES.values():
        for layer in assembly.layers:
            if layer.material not in MATERIALS:
                errors.append(
                    f"Assembly '{assembly.name}' references unknown material '{layer.material}'"
                )
    
    if errors:
        import warnings
        for error in errors:
            warnings.warn(error)
    
    return len(errors) == 0


# Run validation
_validate_library()

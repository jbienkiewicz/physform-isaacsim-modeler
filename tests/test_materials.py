"""
Tests for material library
"""

import pytest
from unittest.mock import MagicMock
import sys

# Mock omni modules
sys.modules['omni'] = MagicMock()
sys.modules['omni.ui'] = MagicMock()


class TestMaterialLibrary:
    """Tests for MaterialLibrary"""
    
    def test_get_material_concrete(self):
        from materials import get_material
        concrete = get_material("concrete")
        assert concrete is not None
        assert concrete.name == "concrete"
        assert concrete.permittivity > 1.0  # Should be > 1 for solid materials
        assert concrete.density > 0
    
    def test_get_material_drywall(self):
        from materials import get_material
        drywall = get_material("drywall")
        assert drywall is not None
        assert drywall.penetration_loss_db > 0
    
    def test_material_rf_properties(self):
        from materials import get_material
        material = get_material("concrete")
        # ITU-R P.2040 validated ranges
        assert material.permittivity >= 1.0
        assert material.conductivity >= 0
        assert material.penetration_loss_db >= 0
    
    def test_material_thermal_properties(self):
        from materials import get_material
        material = get_material("insulation_fiberglass")
        # ASHRAE ranges
        assert material.thermal_conductivity > 0
        assert material.thermal_resistance > 0
        assert material.specific_heat > 0
    
    def test_material_not_found(self):
        from materials import get_material
        with pytest.raises(KeyError):
            get_material("nonexistent_material")
    
    def test_all_materials_have_required_properties(self):
        from materials import MATERIAL_LIBRARY
        
        required_props = [
            'permittivity', 'conductivity', 'penetration_loss_db',
            'thermal_conductivity', 'thermal_resistance', 'specific_heat',
            'absorption_nrc', 'density', 'friction_static', 'friction_dynamic'
        ]
        
        for name, material in MATERIAL_LIBRARY.items():
            for prop in required_props:
                assert hasattr(material, prop), f"{name} missing {prop}"
                value = getattr(material, prop)
                assert value is not None, f"{name}.{prop} is None"


class TestAssemblyLibrary:
    """Tests for AssemblyLibrary (multi-layer constructions)"""
    
    def test_get_assembly(self):
        from materials import get_assembly
        assembly = get_assembly("exterior_wall_brick")
        assert assembly is not None
        assert len(assembly.layers) > 0
    
    def test_assembly_layers_have_thickness(self):
        from materials import get_assembly
        assembly = get_assembly("exterior_wall_brick")
        for layer in assembly.layers:
            assert layer.thickness > 0
            assert layer.material is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

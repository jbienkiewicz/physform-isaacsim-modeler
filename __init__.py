"""
PhysForm Building Modeler for NVIDIA Isaac Sim

An interactive physics-labeled building modeler that enables creation of 
building environments with RF propagation, thermal, and acoustic material 
properties for robotics simulation.

Features:
- Interactive wall, floor, and room drawing
- 45+ physics-labeled materials (ASHRAE/ITU-R)
- 11 physics channels (RF, thermal, acoustic, structural)
- USD export with physics metadata
- Real-time physics visualization
- Multi-floor building support
- Door/window placement

Usage:
    Enable the extension in Isaac Sim's Extension Manager, or:
    
    >>> import omni.ext
    >>> manager = omni.kit.app.get_app().get_extension_manager()
    >>> manager.set_extension_enabled("physform.building.modeler", True)

Copyright (c) 2026 PhysForm / Building Physics Studio LLC
"""

__version__ = "1.0.0"
__author__ = "PhysForm Team"

# Lazy imports to avoid loading everything at module import
def get_modeler():
    """Get the PhysFormModeler singleton instance"""
    from .modeler import PhysFormModeler
    return PhysFormModeler.get_instance()

def get_material(name: str):
    """Get a material by name from the library"""
    from .materials import get_material as _get_material
    return _get_material(name)

def get_assembly(name: str):
    """Get an assembly by name from the library"""
    from .materials import get_assembly as _get_assembly
    return _get_assembly(name)

# Public API
__all__ = [
    "__version__",
    "get_modeler",
    "get_material", 
    "get_assembly",
]

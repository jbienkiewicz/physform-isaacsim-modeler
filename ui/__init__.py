"""
PhysForm Building Modeler - UI Package
Interactive building modeler extension for NVIDIA Isaac Sim.

This package provides the complete UI framework for the PhysForm Building
Modeler, including:

- Main modeler window with tool palette
- Tool-specific option panels
- Property editor for selected elements
- Building hierarchy layers panel
- Material browser popup
- Status bar with coordinates and snap info

Usage:
    from physform_modeler.ui import PhysFormModelerExtension
    
    # Extension is automatically loaded by Omniverse Kit
    # or can be instantiated manually:
    
    ext = PhysFormModelerExtension()
    ext.on_startup("physform.building.modeler-1.0.0")

Components:
    - PhysFormModelerExtension: Main extension entry point
    - ModelerWindow: Primary modeler window
    - ToolBar: Tool selection toolbar
    - ToolsPanel: Context-sensitive tool options
    - PropertiesPanel: Element property editor
    - LayersPanel: Building hierarchy tree view
    - MaterialBrowser: Material selection popup
    - StatusBar: Status and coordinate display
"""

from .extension import PhysFormModelerExtension
from .main_window import ModelerWindow
from .toolbar import ToolBar
from .tools_panel import ToolsPanel
from .properties_panel import PropertiesPanel
from .layers_panel import LayersPanel, LayerItem, LayersTreeModel
from .material_browser import MaterialBrowser, MaterialInfo, MATERIAL_LIBRARY
from .status_bar import StatusBar
from .styles import (
    COLORS,
    DIMENSIONS,
    FONTS,
    STYLES,
    ICONS,
    get_tool_color,
    get_physics_color,
    rgba_to_hex,
    hex_to_rgba,
)

__all__ = [
    # Extension
    "PhysFormModelerExtension",
    
    # Main components
    "ModelerWindow",
    "ToolBar",
    "ToolsPanel",
    "PropertiesPanel",
    "LayersPanel",
    "LayerItem",
    "LayersTreeModel",
    "MaterialBrowser",
    "MaterialInfo",
    "StatusBar",
    
    # Style constants
    "COLORS",
    "DIMENSIONS",
    "FONTS",
    "STYLES",
    "ICONS",
    "MATERIAL_LIBRARY",
    
    # Utility functions
    "get_tool_color",
    "get_physics_color",
    "rgba_to_hex",
    "hex_to_rgba",
]

__version__ = "1.0.0"
__author__ = "PhysForm Team"

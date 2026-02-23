"""
PhysForm Isaac Sim Modeler - Viewport Interaction Tools

This package provides the drawing and manipulation tools for the building modeler.
"""

# Base classes and utilities
from .tool_base import (
    BaseTool,
    Keys,
    Modifiers,
    MouseButton,
)

from .snapping import (
    SnapManager,
    SnapMode,
    SnapResult,
    SnapPoint,
    SnapOverlay,
)

from .preview import (
    PreviewManager,
    PreviewGeometry,
)

# Drawing tools
from .select_tool import SelectTool
from .wall_tool import WallTool
from .room_tool import RoomTool
from .opening_tool import OpeningTool, DoorTool, WindowTool
from .stair_tool import StairTool
from .floor_tool import FloorTool, CeilingTool
from .roof_tool import RoofTool


class ToolManager:
    """
    Manages the active tool and tool switching.
    
    Provides a central point for tool management and event routing.
    """
    
    def __init__(self, modeler):
        """
        Initialize the tool manager.
        
        Args:
            modeler: Reference to the main PhysForm modeler
        """
        self._modeler = modeler
        self._snap_manager = SnapManager()
        self._preview_manager = None
        
        # Available tools
        self._tools = {
            'select': SelectTool(modeler),
            'wall': WallTool(modeler),
            'room': RoomTool(modeler),
            'door': DoorTool(modeler),
            'window': WindowTool(modeler),
            'stair': StairTool(modeler),
            'floor': FloorTool(modeler),
            'ceiling': CeilingTool(modeler),
            'roof': RoofTool(modeler),
        }
        
        # Configure tools with managers
        for tool in self._tools.values():
            tool.set_snap_manager(self._snap_manager)
        
        # Active tool
        self._active_tool_name = 'select'
        self._active_tool = self._tools['select']
    
    def set_preview_manager(self, preview_manager: PreviewManager) -> None:
        """Set the preview manager for all tools."""
        self._preview_manager = preview_manager
        for tool in self._tools.values():
            tool.set_preview_manager(preview_manager)
    
    @property
    def active_tool(self) -> BaseTool:
        """Get the currently active tool."""
        return self._active_tool
    
    @property
    def active_tool_name(self) -> str:
        """Get the name of the active tool."""
        return self._active_tool_name
    
    @property
    def snap_manager(self) -> SnapManager:
        """Get the snap manager."""
        return self._snap_manager
    
    @property
    def available_tools(self) -> list:
        """Get list of available tool names."""
        return list(self._tools.keys())
    
    def set_tool(self, tool_name: str) -> bool:
        """
        Switch to a different tool.
        
        Args:
            tool_name: Name of tool to activate
            
        Returns:
            True if tool was switched, False if tool not found
        """
        if tool_name not in self._tools:
            return False
        
        # Deactivate current tool
        if self._active_tool:
            self._active_tool.on_deactivate()
        
        # Activate new tool
        self._active_tool_name = tool_name
        self._active_tool = self._tools[tool_name]
        self._active_tool.on_activate()
        
        return True
    
    def get_tool(self, tool_name: str) -> BaseTool:
        """Get a tool by name."""
        return self._tools.get(tool_name)
    
    def set_current_floor(self, floor: int) -> None:
        """Set current floor for all tools."""
        for tool in self._tools.values():
            tool.current_floor = floor
    
    # Event routing
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Route mouse press to active tool."""
        if self._active_tool:
            return self._active_tool.on_mouse_pressed(x, y, button, modifiers)
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Route mouse move to active tool."""
        if self._active_tool:
            return self._active_tool.on_mouse_moved(x, y, modifiers)
        return False
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Route mouse release to active tool."""
        if self._active_tool:
            return self._active_tool.on_mouse_released(x, y, button, modifiers)
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Route key press to active tool."""
        # Check for tool shortcuts first
        if self._handle_tool_shortcut(key, modifiers):
            return True
        
        if self._active_tool:
            return self._active_tool.on_key_pressed(key, modifiers)
        return False
    
    def on_key_released(self, key: int, modifiers: int) -> bool:
        """Route key release to active tool."""
        if self._active_tool:
            return self._active_tool.on_key_released(key, modifiers)
        return False
    
    def on_mouse_wheel(self, x: int, y: int, delta: float, modifiers: int) -> bool:
        """Route mouse wheel to active tool."""
        if self._active_tool:
            return self._active_tool.on_mouse_wheel(x, y, delta, modifiers)
        return False
    
    def _handle_tool_shortcut(self, key: int, modifiers: int) -> bool:
        """Handle keyboard shortcuts for tool switching."""
        # Default shortcuts
        shortcuts = {
            ord('V'): 'select',   # V for select/move
            ord('W'): 'wall',     # W for wall
            ord('R'): 'room',     # R for room (or Shift+R for roof)
            ord('D'): 'door',     # D for door
            ord('O'): 'window',   # O for opening/window
            ord('S'): 'stair',    # S for stair
            ord('F'): 'floor',    # F for floor
        }
        
        # Check for shift modifier for alternate tools
        if modifiers & Modifiers.SHIFT:
            if key == ord('R'):
                return self.set_tool('roof')
            elif key == ord('F'):
                return self.set_tool('ceiling')
        
        if key in shortcuts:
            return self.set_tool(shortcuts[key])
        
        return False
    
    def get_status_text(self) -> str:
        """Get status text from active tool."""
        if self._active_tool:
            return self._active_tool.get_status_text()
        return ""
    
    def get_help_text(self) -> str:
        """Get help text from active tool."""
        if self._active_tool:
            return self._active_tool.get_help_text()
        return ""


# Export all
__all__ = [
    # Base classes
    'BaseTool',
    'Keys',
    'Modifiers',
    'MouseButton',
    
    # Managers
    'SnapManager',
    'SnapMode',
    'SnapResult',
    'SnapPoint',
    'SnapOverlay',
    'PreviewManager',
    'PreviewGeometry',
    'ToolManager',
    
    # Tools
    'SelectTool',
    'WallTool',
    'RoomTool',
    'OpeningTool',
    'DoorTool',
    'WindowTool',
    'StairTool',
    'FloorTool',
    'CeilingTool',
    'RoofTool',
]

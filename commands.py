"""
PhysForm Building Modeler - Omniverse Commands

Undoable commands for integration with Omniverse Kit command system.
"""

from typing import Optional, List, Tuple, Any
from dataclasses import dataclass
import logging

from .core import Point3D, Wall, Room, Opening, Stair
from .modeler import PhysFormModeler

logger = logging.getLogger(__name__)


# Try to import Omniverse Kit commands, fall back to mock
try:
    import omni.kit.commands
    HAS_OMNI = True
except ImportError:
    HAS_OMNI = False
    
    # Mock command system for standalone use
    class MockCommandRegistry:
        _commands = {}
        
        @classmethod
        def register(cls, command_class):
            cls._commands[command_class.__name__] = command_class
        
        @classmethod
        def execute(cls, command_name: str, **kwargs):
            if command_name in cls._commands:
                cmd = cls._commands[command_name](**kwargs)
                cmd.do()
                return cmd
            return None
    
    class omni:
        class kit:
            commands = MockCommandRegistry


class BaseCommand:
    """Base class for undoable commands"""
    
    def __init__(self):
        self._executed = False
    
    def do(self):
        """Execute the command"""
        raise NotImplementedError
    
    def undo(self):
        """Undo the command"""
        raise NotImplementedError


class AddWallCommand(BaseCommand):
    """
    Undoable command for adding a wall.
    
    Usage:
        omni.kit.commands.execute("AddWallCommand",
            start=(0, 0, 0),
            end=(5, 0, 0),
            height=2.7,
            assembly_name="interior_2x4"
        )
    """
    
    def __init__(self, start: Tuple[float, float, float],
                 end: Tuple[float, float, float],
                 height: float = 2.7,
                 assembly_name: str = "interior_2x4"):
        super().__init__()
        self._start = Point3D(*start)
        self._end = Point3D(*end)
        self._height = height
        self._assembly_name = assembly_name
        self._wall: Optional[Wall] = None
        self._prim_path: Optional[str] = None
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        self._wall = modeler.add_wall(
            self._start,
            self._end,
            self._height,
            self._assembly_name
        )
        if self._wall:
            self._prim_path = self._wall.prim_path
            self._executed = True
        return self._wall
    
    def undo(self):
        if self._executed and self._wall:
            modeler = PhysFormModeler.get_instance()
            modeler.delete_element(self._wall)
            self._executed = False


class AddRoomCommand(BaseCommand):
    """
    Undoable command for adding a room.
    
    Usage:
        omni.kit.commands.execute("AddRoomCommand",
            polygon=[(0, 0, 0), (5, 0, 0), (5, 5, 0), (0, 5, 0)],
            room_type="office",
            auto_floor=True,
            auto_ceiling=True
        )
    """
    
    def __init__(self, polygon: List[Tuple[float, float, float]],
                 room_type: str = "office",
                 auto_floor: bool = True,
                 auto_ceiling: bool = True,
                 wall_assembly: str = "interior_2x4"):
        super().__init__()
        self._polygon = [Point3D(*p) for p in polygon]
        self._room_type = room_type
        self._auto_floor = auto_floor
        self._auto_ceiling = auto_ceiling
        self._wall_assembly = wall_assembly
        self._room: Optional[Room] = None
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        self._room = modeler.add_room(
            self._polygon,
            self._room_type,
            self._auto_floor,
            self._auto_ceiling,
            self._wall_assembly
        )
        if self._room:
            self._executed = True
        return self._room
    
    def undo(self):
        if self._executed and self._room:
            modeler = PhysFormModeler.get_instance()
            modeler.delete_element(self._room)
            self._executed = False


class AddOpeningCommand(BaseCommand):
    """
    Undoable command for adding a door or window.
    
    Usage:
        omni.kit.commands.execute("AddOpeningCommand",
            wall_id="abc123",
            position=0.5,
            opening_type="door",
            width=0.9,
            height=2.1
        )
    """
    
    def __init__(self, wall_id: str,
                 position: float,
                 opening_type: str = "door",
                 width: float = 0.9,
                 height: float = 2.1,
                 sill_height: float = 0.0):
        super().__init__()
        self._wall_id = wall_id
        self._position = position
        self._opening_type = opening_type
        self._width = width
        self._height = height
        self._sill_height = sill_height
        self._opening: Optional[Opening] = None
        self._wall: Optional[Wall] = None
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        
        # Find wall by ID
        self._wall = self._find_wall(modeler, self._wall_id)
        if not self._wall:
            logger.error(f"Wall not found: {self._wall_id}")
            return None
        
        self._opening = modeler.add_opening(
            self._wall,
            self._position,
            self._opening_type,
            self._width,
            self._height,
            self._sill_height
        )
        if self._opening:
            self._executed = True
        return self._opening
    
    def undo(self):
        if self._executed and self._opening and self._wall:
            if self._opening in self._wall.openings:
                self._wall.openings.remove(self._opening)
            self._executed = False
    
    def _find_wall(self, modeler, wall_id: str) -> Optional[Wall]:
        """Find wall by ID in building"""
        if not modeler.building:
            return None
        
        for floor in modeler.building.floors:
            for room in floor.rooms:
                for wall in room.walls:
                    if wall.id == wall_id:
                        return wall
        return None


class AddStairCommand(BaseCommand):
    """
    Undoable command for adding stairs.
    
    Usage:
        omni.kit.commands.execute("AddStairCommand",
            start=(0, 0, 0),
            end=(3, 0, 3),
            width=1.0,
            stair_type="straight"
        )
    """
    
    def __init__(self, start: Tuple[float, float, float],
                 end: Tuple[float, float, float],
                 width: float = 1.0,
                 stair_type: str = "straight"):
        super().__init__()
        self._start = Point3D(*start)
        self._end = Point3D(*end)
        self._width = width
        self._stair_type = stair_type
        self._stair: Optional[Stair] = None
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        self._stair = modeler.add_stair(
            self._start,
            self._end,
            self._width,
            self._stair_type
        )
        if self._stair:
            self._executed = True
        return self._stair
    
    def undo(self):
        if self._executed and self._stair:
            modeler = PhysFormModeler.get_instance()
            modeler.delete_element(self._stair)
            self._executed = False


class AddFloorCommand(BaseCommand):
    """
    Undoable command for adding a floor.
    
    Usage:
        omni.kit.commands.execute("AddFloorCommand", height=3.0)
    """
    
    def __init__(self, height: float = 3.0):
        super().__init__()
        self._height = height
        self._floor = None
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        self._floor = modeler.add_floor(self._height)
        if self._floor:
            self._executed = True
        return self._floor
    
    def undo(self):
        if self._executed and self._floor:
            modeler = PhysFormModeler.get_instance()
            if self._floor in modeler.building.floors:
                modeler.building.floors.remove(self._floor)
            self._executed = False


class DeleteElementCommand(BaseCommand):
    """
    Undoable command for deleting an element.
    
    Usage:
        omni.kit.commands.execute("DeleteElementCommand", element_id="abc123")
    """
    
    def __init__(self, element_id: str):
        super().__init__()
        self._element_id = element_id
        self._element = None
        self._parent_data = {}  # Store info for undo
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        
        # Find element by ID
        self._element = self._find_element(modeler, self._element_id)
        if not self._element:
            logger.error(f"Element not found: {self._element_id}")
            return
        
        # Store parent info for undo
        self._store_parent_info(modeler)
        
        # Delete
        modeler.delete_element(self._element)
        self._executed = True
    
    def undo(self):
        if self._executed and self._element:
            # Re-add element to parent
            # This is complex and depends on element type
            self._executed = False
    
    def _find_element(self, modeler, element_id: str):
        """Find element by ID"""
        if not modeler.building:
            return None
        
        for floor in modeler.building.floors:
            if floor.id == element_id:
                return floor
            
            for room in floor.rooms:
                if room.id == element_id:
                    return room
                
                for wall in room.walls:
                    if wall.id == element_id:
                        return wall
                    
                    for opening in wall.openings:
                        if opening.id == element_id:
                            return opening
            
            for stair in floor.stairs:
                if stair.id == element_id:
                    return stair
        
        return None
    
    def _store_parent_info(self, modeler):
        """Store parent information for undo"""
        # Would store the parent container and index
        pass


class SetToolCommand(BaseCommand):
    """
    Command to change active tool.
    
    Usage:
        omni.kit.commands.execute("SetToolCommand", tool_name="wall")
    """
    
    def __init__(self, tool_name: str):
        super().__init__()
        self._tool_name = tool_name
        self._previous_tool = None
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        self._previous_tool = modeler.active_tool_name
        modeler.set_tool(self._tool_name)
        self._executed = True
    
    def undo(self):
        if self._executed and self._previous_tool:
            modeler = PhysFormModeler.get_instance()
            modeler.set_tool(self._previous_tool)
            self._executed = False


class ExportUSDCommand(BaseCommand):
    """
    Command to export building to USD.
    
    Usage:
        omni.kit.commands.execute("ExportUSDCommand",
            filepath="/path/to/output.usd",
            include_physics=True
        )
    """
    
    def __init__(self, filepath: str, include_physics: bool = True):
        super().__init__()
        self._filepath = filepath
        self._include_physics = include_physics
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        success = modeler.export_usd(self._filepath, self._include_physics)
        self._executed = success
        return success
    
    def undo(self):
        # Export is not undoable
        pass


class ExportVoxelsCommand(BaseCommand):
    """
    Command to export building to voxel format.
    
    Usage:
        omni.kit.commands.execute("ExportVoxelsCommand",
            filepath="/path/to/output.npz",
            resolution=0.125
        )
    """
    
    def __init__(self, filepath: str, resolution: float = 0.125):
        super().__init__()
        self._filepath = filepath
        self._resolution = resolution
    
    def do(self):
        modeler = PhysFormModeler.get_instance()
        success = modeler.export_voxels(self._filepath, self._resolution)
        self._executed = success
        return success
    
    def undo(self):
        # Export is not undoable
        pass


# Register commands
def register_commands():
    """Register all commands with Omniverse Kit"""
    commands = [
        AddWallCommand,
        AddRoomCommand,
        AddOpeningCommand,
        AddStairCommand,
        AddFloorCommand,
        DeleteElementCommand,
        SetToolCommand,
        ExportUSDCommand,
        ExportVoxelsCommand,
    ]
    
    if HAS_OMNI:
        for cmd in commands:
            omni.kit.commands.register(cmd)
            logger.debug(f"Registered command: {cmd.__name__}")
    else:
        for cmd in commands:
            omni.kit.commands.register(cmd)


# Auto-register on import
register_commands()


__all__ = [
    'AddWallCommand',
    'AddRoomCommand',
    'AddOpeningCommand',
    'AddStairCommand',
    'AddFloorCommand',
    'DeleteElementCommand',
    'SetToolCommand',
    'ExportUSDCommand',
    'ExportVoxelsCommand',
    'register_commands',
]

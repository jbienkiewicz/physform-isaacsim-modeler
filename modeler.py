"""
PhysForm Building Modeler - Main Controller

Central orchestrator that integrates all modeler components.
"""

from typing import Optional, List, Tuple, Dict, Any, Callable
from dataclasses import dataclass
import logging

from .core import (
    Building, Floor, Room, Wall, Opening, Stair, Slab, Roof,
    Point3D, BoundingBox, RoomType, OpeningType, StairType,
    Assembly
)
from .materials import MaterialLibrary, AssemblyLibrary, get_material, get_assembly
from .geometry import PrimFactory, PhysicsAttributeManager, GeometryGenerator
from .tools import (
    BaseTool, SelectTool, WallTool, RoomTool, OpeningTool, 
    StairTool, FloorTool, RoofTool, ToolContext, SnapManager
)
from .ui import ModelerWindow, ToolBar, PropertiesPanel
from .export import USDExporter, VoxelExporter

logger = logging.getLogger(__name__)


@dataclass
class UndoAction:
    """Represents an undoable action"""
    action_type: str
    element: Any
    data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}


class SelectionManager:
    """Manages element selection"""
    
    def __init__(self):
        self._selection: List[Any] = []
        self._callbacks: List[Callable] = []
    
    @property
    def selection(self) -> List[Any]:
        return self._selection.copy()
    
    @property
    def count(self) -> int:
        return len(self._selection)
    
    @property
    def is_empty(self) -> bool:
        return len(self._selection) == 0
    
    @property
    def first(self) -> Optional[Any]:
        return self._selection[0] if self._selection else None
    
    def select(self, elements: List[Any], add: bool = False):
        """Select elements"""
        if not add:
            self._selection.clear()
        
        for elem in elements:
            if elem not in self._selection:
                self._selection.append(elem)
        
        self._notify()
    
    def deselect(self, elements: List[Any]):
        """Deselect elements"""
        for elem in elements:
            if elem in self._selection:
                self._selection.remove(elem)
        
        self._notify()
    
    def clear(self):
        """Clear selection"""
        self._selection.clear()
        self._notify()
    
    def toggle(self, element: Any):
        """Toggle element selection"""
        if element in self._selection:
            self._selection.remove(element)
        else:
            self._selection.append(element)
        self._notify()
    
    def on_changed(self, callback: Callable):
        """Register selection change callback"""
        self._callbacks.append(callback)
    
    def _notify(self):
        """Notify callbacks of selection change"""
        for callback in self._callbacks:
            try:
                callback(self._selection)
            except Exception as e:
                logger.error(f"Selection callback error: {e}")


class PhysFormModeler:
    """
    Main modeler controller - orchestrates all components.
    
    Implements singleton pattern for global access.
    """
    
    _instance = None
    
    @classmethod
    def get_instance(cls) -> 'PhysFormModeler':
        """Get singleton instance"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    @classmethod
    def reset_instance(cls):
        """Reset singleton (for testing)"""
        cls._instance = None
    
    def __init__(self):
        """Initialize the modeler"""
        # USD stage
        self._stage = None
        
        # Data model
        self._building: Optional[Building] = None
        self._current_floor: int = 0
        
        # Libraries
        self._material_library = MaterialLibrary()
        self._assembly_library = AssemblyLibrary()
        
        # Geometry
        self._prim_factory: Optional[PrimFactory] = None
        self._physics_manager = PhysicsAttributeManager()
        self._geometry_gen = GeometryGenerator()
        
        # Tools
        self._tools: Dict[str, BaseTool] = {}
        self._current_tool: str = "select"
        self._snap_manager = SnapManager()
        
        # Selection
        self._selection_manager = SelectionManager()
        
        # Undo/Redo
        self._undo_stack: List[UndoAction] = []
        self._redo_stack: List[UndoAction] = []
        self._max_undo = 100
        
        # UI
        self._window: Optional[ModelerWindow] = None
        
        # Callbacks
        self._on_building_changed: List[Callable] = []
        self._on_floor_changed: List[Callable] = []
        
        # Initialize default building
        self.new_building()
    
    def initialize(self, stage):
        """
        Initialize modeler with USD stage.
        
        Args:
            stage: USD stage from Omniverse
        """
        self._stage = stage
        self._prim_factory = PrimFactory(stage)
        
        self._init_tools()
        self._create_building_hierarchy()
        
        logger.info("PhysForm Modeler initialized")
    
    def _init_tools(self):
        """Initialize viewport tools"""
        self._tools = {
            "select": SelectTool(self),
            "wall": WallTool(self),
            "room": RoomTool(self),
            "door": OpeningTool(self, "door"),
            "window": OpeningTool(self, "window"),
            "stair": StairTool(self),
            "floor": FloorTool(self),
            "roof": RoofTool(self),
        }
        
        # Start with select tool
        self._tools["select"].on_activate()
    
    def _create_building_hierarchy(self):
        """Create USD hierarchy for building"""
        if self._prim_factory and self._building:
            self._prim_factory.create_building_hierarchy(self._building)
    
    # ==================== Building Operations ====================
    
    def new_building(self, name: str = "Building"):
        """Create a new building"""
        self._building = Building(name=name)
        
        # Add ground floor
        ground_floor = Floor(level=0, height=3.0, elevation=0.0)
        self._building.add_floor(ground_floor)
        
        self._current_floor = 0
        
        # Clear undo/redo
        self._undo_stack.clear()
        self._redo_stack.clear()
        
        # Clear selection
        self._selection_manager.clear()
        
        # Update USD
        self._create_building_hierarchy()
        
        # Notify
        self._notify_building_changed()
        
        logger.info(f"Created new building: {name}")
    
    @property
    def building(self) -> Optional[Building]:
        """Get current building"""
        return self._building
    
    @property
    def current_floor(self) -> Optional[Floor]:
        """Get current floor"""
        if self._building and 0 <= self._current_floor < len(self._building.floors):
            return self._building.floors[self._current_floor]
        return None
    
    def set_current_floor(self, level: int):
        """Set active floor by level"""
        if self._building:
            for i, floor in enumerate(self._building.floors):
                if floor.level == level:
                    self._current_floor = i
                    self._notify_floor_changed()
                    return
    
    def add_floor(self, height: float = 3.0) -> Floor:
        """Add new floor above current highest"""
        if not self._building:
            return None
        
        floor = Floor(height=height)
        self._building.add_floor(floor)
        
        # Record undo
        self._record_undo(UndoAction("add_floor", floor))
        
        # Update USD
        if self._prim_factory:
            # Create floor in hierarchy
            pass
        
        self._notify_building_changed()
        
        return floor
    
    # ==================== Wall Operations ====================
    
    def add_wall(self, start: Point3D, end: Point3D, height: float = None,
                 assembly_name: str = "interior_2x4") -> Optional[Wall]:
        """
        Add wall to current floor.
        
        Args:
            start: Wall start point
            end: Wall end point
            height: Wall height (uses floor ceiling height if None)
            assembly_name: Name of wall assembly
        
        Returns:
            Created wall or None
        """
        floor = self.current_floor
        if not floor:
            logger.warning("No current floor")
            return None
        
        # Get assembly
        assembly = self._assembly_library.get_assembly(assembly_name)
        if not assembly:
            logger.warning(f"Assembly not found: {assembly_name}")
            assembly = self._assembly_library.get_assembly("interior_2x4")
        
        # Use floor ceiling height if not specified
        if height is None:
            height = floor.ceiling_height
        
        # Create wall
        wall = Wall(
            start=start,
            end=end,
            height=height,
            assembly=assembly,
            is_exterior=False
        )
        
        # Add to a room (create default room if needed)
        if not floor.rooms:
            default_room = Room(room_type=RoomType.OTHER, name="Default")
            floor.add_room(default_room)
        
        floor.rooms[0].walls.append(wall)
        
        # Create USD geometry
        if self._prim_factory:
            room_path = floor.rooms[0].prim_path or f"/World/Building/Floor_{floor.level}/Rooms/Room_0"
            walls_path = f"{room_path}/Walls"
            self._prim_factory.create_wall(wall, walls_path)
        
        # Record undo
        self._record_undo(UndoAction("add_wall", wall, {"floor": floor.level}))
        
        self._notify_building_changed()
        
        logger.debug(f"Added wall: {wall.length:.2f}m")
        return wall
    
    # ==================== Room Operations ====================
    
    def add_room(self, polygon: List[Point3D], room_type: str = "office",
                 auto_floor: bool = True, auto_ceiling: bool = True,
                 wall_assembly: str = "interior_2x4") -> Optional[Room]:
        """
        Add room from polygon.
        
        Args:
            polygon: List of corner points
            room_type: Room type name
            auto_floor: Auto-create floor slab
            auto_ceiling: Auto-create ceiling
            wall_assembly: Assembly for walls
        
        Returns:
            Created room or None
        """
        floor = self.current_floor
        if not floor or len(polygon) < 3:
            return None
        
        # Parse room type
        try:
            rtype = RoomType(room_type.lower())
        except ValueError:
            rtype = RoomType.OTHER
        
        # Get assembly
        assembly = self._assembly_library.get_assembly(wall_assembly)
        
        # Create room
        room = Room(
            room_type=rtype,
            polygon=polygon,
            height=floor.ceiling_height
        )
        
        # Create walls from polygon
        for i in range(len(polygon)):
            j = (i + 1) % len(polygon)
            wall = Wall(
                start=polygon[i],
                end=polygon[j],
                height=floor.ceiling_height,
                assembly=assembly
            )
            room.walls.append(wall)
        
        # Create floor slab
        if auto_floor:
            floor_assembly = self._assembly_library.get_assembly("floor_slab_on_grade")
            room.floor_slab = Slab(
                polygon=polygon,
                thickness=0.2,
                assembly=floor_assembly,
                is_floor=True,
                z_offset=floor.elevation
            )
        
        # Create ceiling
        if auto_ceiling:
            ceiling_assembly = self._assembly_library.get_assembly("ceiling_drywall")
            room.ceiling_slab = Slab(
                polygon=polygon,
                thickness=0.02,
                assembly=ceiling_assembly,
                is_floor=False,
                z_offset=floor.elevation + floor.ceiling_height
            )
        
        # Add to floor
        floor.add_room(room)
        
        # Record undo
        self._record_undo(UndoAction("add_room", room, {"floor": floor.level}))
        
        self._notify_building_changed()
        
        logger.debug(f"Added room: {room.room_type.value}, {room.area:.2f}m²")
        return room
    
    # ==================== Opening Operations ====================
    
    def add_opening(self, wall: Wall, position: float, opening_type: str,
                    width: float, height: float, sill_height: float = 0.0) -> Optional[Opening]:
        """
        Add door or window to wall.
        
        Args:
            wall: Target wall
            position: Position along wall (0-1)
            opening_type: "door" or "window"
            width: Opening width
            height: Opening height
            sill_height: Height above floor (for windows)
        
        Returns:
            Created opening or None
        """
        if not wall:
            return None
        
        # Validate position
        position = max(0.1, min(0.9, position))
        
        # Check if opening fits
        wall_length = wall.length
        if width > wall_length * 0.8:
            logger.warning("Opening too wide for wall")
            return None
        
        # Create opening
        otype = OpeningType.DOOR if opening_type.lower() == "door" else OpeningType.WINDOW
        
        opening = Opening(
            opening_type=otype,
            position=position,
            width=width,
            height=height,
            sill_height=sill_height if otype == OpeningType.WINDOW else 0.0
        )
        
        wall.add_opening(opening)
        
        # Update wall geometry in USD
        if self._prim_factory and wall.prim_path:
            self._prim_factory.create_opening(opening, wall, wall.prim_path)
        
        # Record undo
        self._record_undo(UndoAction("add_opening", opening, {"wall_id": wall.id}))
        
        self._notify_building_changed()
        
        return opening
    
    # ==================== Stair Operations ====================
    
    def add_stair(self, start: Point3D, end: Point3D, width: float = 1.0,
                  stair_type: str = "straight") -> Optional[Stair]:
        """
        Add staircase.
        
        Args:
            start: Start point (lower)
            end: End point (upper)
            width: Stair width
            stair_type: Type of stair
        
        Returns:
            Created stair or None
        """
        floor = self.current_floor
        if not floor:
            return None
        
        # Parse type
        try:
            stype = StairType(stair_type.lower())
        except ValueError:
            stype = StairType.STRAIGHT
        
        stair = Stair(
            stair_type=stype,
            start=start,
            end=end,
            width=width
        )
        
        floor.add_stair(stair)
        
        # Create USD geometry
        if self._prim_factory:
            stairs_path = f"/World/Building/Floor_{floor.level}/Stairs"
            self._prim_factory.create_stair(stair, stairs_path)
        
        # Record undo
        self._record_undo(UndoAction("add_stair", stair, {"floor": floor.level}))
        
        self._notify_building_changed()
        
        return stair
    
    # ==================== Element Operations ====================
    
    def delete_element(self, element: Any):
        """Delete an element"""
        if element is None:
            return
        
        # Remove from selection
        self._selection_manager.deselect([element])
        
        # Find and remove from model
        for floor in self._building.floors:
            for room in floor.rooms:
                if element in room.walls:
                    room.walls.remove(element)
                    break
                for wall in room.walls:
                    if element in wall.openings:
                        wall.openings.remove(element)
                        break
            
            if element in floor.rooms:
                floor.rooms.remove(element)
            if element in floor.stairs:
                floor.stairs.remove(element)
        
        # Remove USD prim
        if hasattr(element, 'prim_path') and element.prim_path and self._stage:
            # Would delete prim from stage
            pass
        
        # Record undo
        self._record_undo(UndoAction("delete", element))
        
        self._notify_building_changed()
    
    # ==================== Tool Operations ====================
    
    def set_tool(self, tool_name: str):
        """Switch active tool"""
        if self._current_tool in self._tools:
            self._tools[self._current_tool].on_deactivate()
        
        self._current_tool = tool_name
        
        if tool_name in self._tools:
            self._tools[tool_name].on_activate()
        
        # Notify UI
        if self._window:
            self._window.on_tool_changed(tool_name)
        
        logger.debug(f"Tool changed to: {tool_name}")
    
    @property
    def active_tool(self) -> Optional[BaseTool]:
        """Get active tool"""
        return self._tools.get(self._current_tool)
    
    @property
    def active_tool_name(self) -> str:
        """Get active tool name"""
        return self._current_tool
    
    # ==================== Selection ====================
    
    def select(self, elements: List[Any], add: bool = False):
        """Select elements"""
        self._selection_manager.select(elements, add)
        
        if self._window:
            self._window.on_selection_changed(self._selection_manager.selection)
    
    def clear_selection(self):
        """Clear selection"""
        self._selection_manager.clear()
        
        if self._window:
            self._window.on_selection_changed([])
    
    @property
    def selection(self) -> List[Any]:
        """Get current selection"""
        return self._selection_manager.selection
    
    # ==================== Undo/Redo ====================
    
    def _record_undo(self, action: UndoAction):
        """Record action for undo"""
        self._undo_stack.append(action)
        
        # Limit stack size
        while len(self._undo_stack) > self._max_undo:
            self._undo_stack.pop(0)
        
        # Clear redo stack
        self._redo_stack.clear()
    
    def undo(self) -> bool:
        """Undo last action"""
        if not self._undo_stack:
            return False
        
        action = self._undo_stack.pop()
        self._redo_stack.append(action)
        
        self._reverse_action(action)
        return True
    
    def redo(self) -> bool:
        """Redo last undone action"""
        if not self._redo_stack:
            return False
        
        action = self._redo_stack.pop()
        self._undo_stack.append(action)
        
        self._apply_action(action)
        return True
    
    def _reverse_action(self, action: UndoAction):
        """Reverse an action"""
        if action.action_type in ("add_wall", "add_room", "add_stair", "add_opening", "add_floor"):
            self.delete_element(action.element)
        elif action.action_type == "delete":
            # Re-add element
            pass
    
    def _apply_action(self, action: UndoAction):
        """Apply/redo an action"""
        # Re-execute the action
        pass
    
    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0
    
    @property
    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0
    
    # ==================== Export ====================
    
    def export_usd(self, filepath: str, include_physics: bool = True) -> bool:
        """Export building to USD file"""
        if not self._building:
            logger.error("No building to export")
            return False
        
        exporter = USDExporter(self._building)
        return exporter.export(filepath, include_physics=include_physics)
    
    def export_voxels(self, filepath: str, resolution: float = 0.125) -> bool:
        """Export building to voxel format"""
        if not self._building:
            logger.error("No building to export")
            return False
        
        exporter = VoxelExporter(self._building, resolution=resolution)
        return exporter.export(filepath)
    
    # ==================== UI ====================
    
    def show_window(self):
        """Show modeler window"""
        if not self._window:
            self._window = ModelerWindow(self)
        self._window.show()
    
    def hide_window(self):
        """Hide modeler window"""
        if self._window:
            self._window.hide()
    
    # ==================== Callbacks ====================
    
    def on_building_changed(self, callback: Callable):
        """Register building change callback"""
        self._on_building_changed.append(callback)
    
    def on_floor_changed(self, callback: Callable):
        """Register floor change callback"""
        self._on_floor_changed.append(callback)
    
    def _notify_building_changed(self):
        """Notify building change callbacks"""
        for callback in self._on_building_changed:
            try:
                callback(self._building)
            except Exception as e:
                logger.error(f"Building change callback error: {e}")
    
    def _notify_floor_changed(self):
        """Notify floor change callbacks"""
        for callback in self._on_floor_changed:
            try:
                callback(self.current_floor)
            except Exception as e:
                logger.error(f"Floor change callback error: {e}")
    
    # ==================== Properties ====================
    
    @property
    def material_library(self) -> MaterialLibrary:
        return self._material_library
    
    @property
    def assembly_library(self) -> AssemblyLibrary:
        return self._assembly_library
    
    @property
    def snap_manager(self) -> SnapManager:
        return self._snap_manager

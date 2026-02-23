"""
PhysForm Building Modeler - Layers Panel
Tree view showing the building hierarchy.
"""

from typing import Any, Callable, Dict, List, Optional
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, FONTS, STYLES, get_tool_color


class LayerItem:
    """Represents an item in the layers tree."""
    
    def __init__(
        self,
        id: str,
        name: str,
        item_type: str,
        parent: Optional["LayerItem"] = None,
        element: Any = None,
    ):
        self.id = id
        self.name = name
        self.item_type = item_type
        self.parent = parent
        self.element = element
        self.children: List["LayerItem"] = []
        self.visible = True
        self.locked = False
        self.expanded = True
    
    def add_child(self, child: "LayerItem"):
        child.parent = self
        self.children.append(child)
    
    def remove_child(self, child: "LayerItem"):
        if child in self.children:
            self.children.remove(child)
            child.parent = None


class LayersTreeModel(ui.AbstractItemModel):
    """Model for the layers tree view."""
    
    def __init__(self):
        super().__init__()
        self._root_items: List[LayerItem] = []
        self._item_lookup: Dict[str, LayerItem] = {}
    
    def get_item_children(self, item: LayerItem = None) -> List[LayerItem]:
        if item is None:
            return self._root_items
        return item.children
    
    def get_item_value_model_count(self, item: LayerItem) -> int:
        return 3  # Name, Visible, Locked
    
    def get_item_value_model(self, item: LayerItem, column_id: int):
        if column_id == 0:
            return ui.SimpleStringModel(item.name)
        elif column_id == 1:
            return ui.SimpleBoolModel(item.visible)
        elif column_id == 2:
            return ui.SimpleBoolModel(item.locked)
        return None
    
    def add_item(self, item: LayerItem, parent_id: str = None):
        self._item_lookup[item.id] = item
        
        if parent_id and parent_id in self._item_lookup:
            parent = self._item_lookup[parent_id]
            parent.add_child(item)
        else:
            self._root_items.append(item)
        
        self._item_changed(None)
    
    def remove_item(self, item_id: str):
        if item_id not in self._item_lookup:
            return
        
        item = self._item_lookup[item_id]
        
        if item.parent:
            item.parent.remove_child(item)
        elif item in self._root_items:
            self._root_items.remove(item)
        
        del self._item_lookup[item_id]
        self._item_changed(None)
    
    def get_item(self, item_id: str) -> Optional[LayerItem]:
        return self._item_lookup.get(item_id)
    
    def clear(self):
        self._root_items.clear()
        self._item_lookup.clear()
        self._item_changed(None)


class LayersTreeDelegate(ui.AbstractItemDelegate):
    """Delegate for rendering layers tree items."""
    
    def __init__(self, on_visibility_changed: Callable, on_lock_changed: Callable):
        super().__init__()
        self._on_visibility_changed = on_visibility_changed
        self._on_lock_changed = on_lock_changed
    
    def build_branch(
        self,
        model: LayersTreeModel,
        item: LayerItem,
        column_id: int,
        level: int,
        expanded: bool,
    ):
        """Build the branch (expand/collapse arrow)."""
        if column_id == 0 and item.children:
            with ui.HStack(width=16):
                icon = "▼" if expanded else "▶"
                ui.Label(
                    icon,
                    width=16,
                    style={
                        "color": COLORS["text_secondary"],
                        "font_size": 10,
                    },
                )
    
    def build_widget(
        self,
        model: LayersTreeModel,
        item: LayerItem,
        column_id: int,
        level: int,
        expanded: bool,
    ):
        """Build the widget for a tree item."""
        if column_id == 0:
            # Name column with type icon
            with ui.HStack(spacing=DIMENSIONS["spacing_xs"]):
                # Type indicator
                type_color = self._get_type_color(item.item_type)
                ui.Rectangle(
                    width=4,
                    height=16,
                    style={
                        "background_color": type_color,
                        "border_radius": 2,
                    },
                )
                
                # Type icon
                icon = self._get_type_icon(item.item_type)
                ui.Label(
                    icon,
                    width=16,
                    style={"font_size": 12},
                )
                
                # Name
                name_color = COLORS["text_primary"] if item.visible else COLORS["text_disabled"]
                ui.Label(
                    item.name,
                    style={
                        "color": name_color,
                        "font_size": FONTS["small_size"],
                    },
                )
        
        elif column_id == 1:
            # Visibility toggle
            with ui.HStack(width=20):
                icon = "👁" if item.visible else "👁‍🗨"
                btn = ui.Button(
                    icon,
                    width=20,
                    height=16,
                    style={
                        "Button": {
                            "background_color": 0,
                            "border_width": 0,
                        },
                    },
                    clicked_fn=lambda i=item: self._toggle_visibility(i),
                )
        
        elif column_id == 2:
            # Lock toggle
            with ui.HStack(width=20):
                icon = "🔒" if item.locked else "🔓"
                ui.Button(
                    icon,
                    width=20,
                    height=16,
                    style={
                        "Button": {
                            "background_color": 0,
                            "border_width": 0,
                        },
                    },
                    clicked_fn=lambda i=item: self._toggle_lock(i),
                )
    
    def _get_type_color(self, item_type: str) -> int:
        """Get color for item type."""
        color_map = {
            "building": COLORS["primary"],
            "floor": COLORS["tool_floor"],
            "room": COLORS["tool_room"],
            "wall": COLORS["tool_wall"],
            "door": COLORS["tool_door"],
            "window": COLORS["tool_window"],
            "stair": COLORS["tool_stair"],
            "roof": COLORS["tool_roof"],
        }
        return color_map.get(item_type, COLORS["secondary"])
    
    def _get_type_icon(self, item_type: str) -> str:
        """Get emoji icon for item type."""
        icon_map = {
            "building": "🏢",
            "floor": "📋",
            "room": "🏠",
            "wall": "🧱",
            "door": "🚪",
            "window": "🪟",
            "stair": "🪜",
            "roof": "🏚",
        }
        return icon_map.get(item_type, "📦")
    
    def _toggle_visibility(self, item: LayerItem):
        """Toggle item visibility."""
        item.visible = not item.visible
        if self._on_visibility_changed:
            self._on_visibility_changed(item.id, item.visible)
    
    def _toggle_lock(self, item: LayerItem):
        """Toggle item lock state."""
        item.locked = not item.locked
        if self._on_lock_changed:
            self._on_lock_changed(item.id, item.locked)


class LayersPanel:
    """
    Tree view panel showing the building hierarchy.
    
    Displays:
    - Building
      └─ Floor 0
         ├─ Room: Office 1
         │  ├─ Wall N
         │  └─ Door 1
         └─ Room: Corridor
      └─ Floor 1
         └─ ...
    """
    
    def __init__(
        self,
        on_selection_changed: Callable[[str], None] = None,
        on_visibility_changed: Callable[[str, bool], None] = None,
        on_lock_changed: Callable[[str, bool], None] = None,
    ):
        """
        Initialize the layers panel.
        
        Args:
            on_selection_changed: Callback when selection changes (item_id)
            on_visibility_changed: Callback when visibility changes (item_id, visible)
            on_lock_changed: Callback when lock state changes (item_id, locked)
        """
        self._on_selection_changed = on_selection_changed
        self._on_visibility_changed = on_visibility_changed
        self._on_lock_changed = on_lock_changed
        
        self._frame: Optional[ui.CollapsableFrame] = None
        self._tree_view: Optional[ui.TreeView] = None
        self._model: Optional[LayersTreeModel] = None
        self._delegate: Optional[LayersTreeDelegate] = None
        self._selected_id: Optional[str] = None
        
        self._build()
    
    def _build(self):
        """Build the layers panel UI."""
        self._frame = ui.CollapsableFrame(
            "🗂 Layers",
            height=200,
            collapsed=False,
            style=STYLES["collapsible"],
        )
        
        with self._frame:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                # Toolbar
                self._build_toolbar()
                
                # Tree view
                self._build_tree_view()
    
    def _build_toolbar(self):
        """Build the layers toolbar."""
        with ui.HStack(height=24, spacing=DIMENSIONS["spacing_xs"]):
            ui.Spacer(width=DIMENSIONS["spacing_xs"])
            
            # Add floor button
            ui.Button(
                "+Floor",
                width=50,
                height=20,
                tooltip="Add new floor",
                style=STYLES["tool_button"],
                clicked_fn=self._on_add_floor,
            )
            
            ui.Spacer()
            
            # Expand all
            ui.Button(
                "⊞",
                width=20,
                height=20,
                tooltip="Expand all",
                style=STYLES["tool_button"],
                clicked_fn=self._expand_all,
            )
            
            # Collapse all
            ui.Button(
                "⊟",
                width=20,
                height=20,
                tooltip="Collapse all",
                style=STYLES["tool_button"],
                clicked_fn=self._collapse_all,
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_xs"])
    
    def _build_tree_view(self):
        """Build the tree view widget."""
        self._model = LayersTreeModel()
        self._delegate = LayersTreeDelegate(
            self._on_visibility_changed,
            self._on_lock_changed,
        )
        
        self._tree_view = ui.TreeView(
            self._model,
            delegate=self._delegate,
            root_visible=False,
            header_visible=False,
            style=STYLES["tree_view"],
        )
        
        # Handle selection
        self._tree_view.set_selection_changed_fn(self._on_tree_selection_changed)
    
    def _on_tree_selection_changed(self, items: List[LayerItem]):
        """Handle tree selection change."""
        if items:
            self._selected_id = items[0].id
            if self._on_selection_changed:
                self._on_selection_changed(self._selected_id)
        else:
            self._selected_id = None
    
    def _on_add_floor(self):
        """Handle add floor button click."""
        # This should be handled by the main extension
        pass
    
    def _expand_all(self):
        """Expand all tree items."""
        if self._tree_view:
            # Expand all items in model
            def expand_recursive(items):
                for item in items:
                    item.expanded = True
                    expand_recursive(item.children)
            
            expand_recursive(self._model._root_items)
            self._model._item_changed(None)
    
    def _collapse_all(self):
        """Collapse all tree items."""
        if self._tree_view:
            def collapse_recursive(items):
                for item in items:
                    item.expanded = False
                    collapse_recursive(item.children)
            
            collapse_recursive(self._model._root_items)
            self._model._item_changed(None)
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    def set_building(self, building: Any):
        """
        Set the building to display in the hierarchy.
        
        Args:
            building: The building model object
        """
        self._model.clear()
        
        if building is None:
            return
        
        # Create root building item
        building_item = LayerItem(
            id=getattr(building, "id", "building"),
            name=getattr(building, "name", "Building"),
            item_type="building",
            element=building,
        )
        self._model.add_item(building_item)
        
        # Add floors
        floors = getattr(building, "floors", [])
        for floor in floors:
            floor_item = LayerItem(
                id=getattr(floor, "id", f"floor_{floors.index(floor)}"),
                name=getattr(floor, "name", f"Floor {floors.index(floor)}"),
                item_type="floor",
                element=floor,
            )
            self._model.add_item(floor_item, building_item.id)
            
            # Add rooms
            rooms = getattr(floor, "rooms", [])
            for room in rooms:
                self._add_room_to_tree(room, floor_item.id)
    
    def _add_room_to_tree(self, room: Any, parent_id: str):
        """Add a room and its elements to the tree."""
        room_item = LayerItem(
            id=getattr(room, "id", str(id(room))),
            name=getattr(room, "name", "Room"),
            item_type="room",
            element=room,
        )
        self._model.add_item(room_item, parent_id)
        
        # Add walls
        walls = getattr(room, "walls", [])
        for wall in walls:
            wall_item = LayerItem(
                id=getattr(wall, "id", str(id(wall))),
                name=getattr(wall, "name", "Wall"),
                item_type="wall",
                element=wall,
            )
            self._model.add_item(wall_item, room_item.id)
            
            # Add openings (doors, windows)
            openings = getattr(wall, "openings", [])
            for opening in openings:
                opening_type = getattr(opening, "opening_type", "door")
                opening_item = LayerItem(
                    id=getattr(opening, "id", str(id(opening))),
                    name=getattr(opening, "name", opening_type.capitalize()),
                    item_type=opening_type,
                    element=opening,
                )
                self._model.add_item(opening_item, wall_item.id)
    
    def add_element(self, element: Any, parent_id: str = None):
        """
        Add an element to the tree.
        
        Args:
            element: The element to add
            parent_id: ID of the parent item (or None for root)
        """
        element_type = getattr(element, "element_type", "element")
        item = LayerItem(
            id=getattr(element, "id", str(id(element))),
            name=getattr(element, "name", element_type.capitalize()),
            item_type=element_type,
            element=element,
        )
        self._model.add_item(item, parent_id)
    
    def remove_element(self, element_id: str):
        """
        Remove an element from the tree.
        
        Args:
            element_id: ID of the element to remove
        """
        self._model.remove_item(element_id)
    
    def select_element(self, element_id: str):
        """
        Select an element in the tree.
        
        Args:
            element_id: ID of the element to select
        """
        item = self._model.get_item(element_id)
        if item and self._tree_view:
            self._tree_view.selection = [item]
    
    def refresh(self):
        """Refresh the tree view."""
        if self._model:
            self._model._item_changed(None)
    
    @property
    def frame(self) -> ui.CollapsableFrame:
        """Get the panel frame."""
        return self._frame
    
    @property
    def selected_id(self) -> Optional[str]:
        """Get the currently selected item ID."""
        return self._selected_id
    
    def get_selected_element(self) -> Optional[Any]:
        """Get the currently selected element."""
        if self._selected_id:
            item = self._model.get_item(self._selected_id)
            if item:
                return item.element
        return None
    
    def destroy(self):
        """Clean up the panel."""
        if self._tree_view:
            self._tree_view = None
        
        if self._model:
            self._model.clear()
            self._model = None
        
        self._delegate = None
        
        if self._frame:
            self._frame.destroy()
            self._frame = None

"""
PhysForm Building Modeler - Main Window
Central modeler window containing all UI panels.
"""

from typing import Any, Callable, Optional
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, STYLES
from .toolbar import ToolBar
from .tools_panel import ToolsPanel
from .properties_panel import PropertiesPanel
from .layers_panel import LayersPanel
from .status_bar import StatusBar
from .material_browser import MaterialBrowser


class ModelerWindow:
    """
    Main modeler window containing all UI panels.
    
    Layout:
    ┌──────────────────────────────┐
    │         Toolbar              │
    ├──────────────────────────────┤
    │       Tool Options           │
    ├──────────────────────────────┤
    │                              │
    │      Properties Panel        │
    │                              │
    ├──────────────────────────────┤
    │                              │
    │       Layers Panel           │
    │                              │
    ├──────────────────────────────┤
    │        Status Bar            │
    └──────────────────────────────┘
    """
    
    WINDOW_TITLE = "PhysForm Building Modeler"
    DEFAULT_WIDTH = 380
    DEFAULT_HEIGHT = 800
    
    def __init__(
        self,
        on_tool_changed: Callable[[str], None] = None,
        on_selection_changed: Callable[[Any], None] = None,
        on_property_changed: Callable[[str, Any], None] = None,
    ):
        """
        Initialize the main modeler window.
        
        Args:
            on_tool_changed: Callback when tool selection changes
            on_selection_changed: Callback when layer selection changes
            on_property_changed: Callback when a property is edited
        """
        self._on_tool_changed = on_tool_changed
        self._on_selection_changed = on_selection_changed
        self._on_property_changed = on_property_changed
        
        # UI Components
        self._window: Optional[ui.Window] = None
        self._toolbar: Optional[ToolBar] = None
        self._tools_panel: Optional[ToolsPanel] = None
        self._properties_panel: Optional[PropertiesPanel] = None
        self._layers_panel: Optional[LayersPanel] = None
        self._status_bar: Optional[StatusBar] = None
        self._material_browser: Optional[MaterialBrowser] = None
        
        # State
        self._current_tool = "select"
        self._current_building = None
        self._is_visible = False
        
        self._build()
    
    def _build(self):
        """Build the main window UI."""
        self._window = ui.Window(
            self.WINDOW_TITLE,
            width=self.DEFAULT_WIDTH,
            height=self.DEFAULT_HEIGHT,
            flags=ui.WINDOW_FLAGS_NO_SCROLLBAR,
        )
        
        # Set window style
        self._window.frame.style = STYLES["window"]
        
        with self._window.frame:
            with ui.VStack(spacing=0):
                # Toolbar
                self._build_toolbar_section()
                
                # Scrollable content area
                with ui.ScrollingFrame(
                    horizontal_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_ALWAYS_OFF,
                    vertical_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_AS_NEEDED,
                    style={
                        "ScrollingFrame": {
                            "background_color": COLORS["background"],
                        }
                    },
                ):
                    with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                        ui.Spacer(height=DIMENSIONS["spacing_sm"])
                        
                        # Tool Options Panel
                        self._build_tools_section()
                        
                        # Properties Panel
                        self._build_properties_section()
                        
                        # Layers Panel
                        self._build_layers_section()
                        
                        ui.Spacer()
                
                # Status Bar (fixed at bottom)
                self._build_status_section()
        
        # Create material browser (lazy, shown on demand)
        self._material_browser = MaterialBrowser(
            on_material_selected=self._on_material_selected
        )
        
        self._is_visible = True
    
    def _build_toolbar_section(self):
        """Build the toolbar section."""
        self._toolbar = ToolBar(
            on_tool_selected=self._handle_tool_selected
        )
    
    def _build_tools_section(self):
        """Build the tool options section."""
        self._tools_panel = ToolsPanel(
            on_option_changed=self._handle_tool_option_changed
        )
        # Initial tool
        self._tools_panel.set_tool("select")
    
    def _build_properties_section(self):
        """Build the properties section."""
        with ui.CollapsableFrame(
            "📋 Properties",
            height=0,
            collapsed=False,
            style=STYLES["collapsible"],
        ):
            self._properties_panel = PropertiesPanel(
                on_property_changed=self._handle_property_changed
            )
    
    def _build_layers_section(self):
        """Build the layers section."""
        self._layers_panel = LayersPanel(
            on_selection_changed=self._handle_layer_selection_changed,
            on_visibility_changed=self._handle_visibility_changed,
            on_lock_changed=self._handle_lock_changed,
        )
    
    def _build_status_section(self):
        """Build the status bar section."""
        self._status_bar = StatusBar()
    
    # =========================================================================
    # Internal Event Handlers
    # =========================================================================
    
    def _handle_tool_selected(self, tool_id: str):
        """Handle tool selection from toolbar."""
        self._current_tool = tool_id
        
        # Update tools panel
        if self._tools_panel:
            self._tools_panel.set_tool(tool_id)
        
        # Update status bar hint
        if self._status_bar:
            hints = {
                "select": "Click to select, drag to move",
                "wall": "Click to place wall start point",
                "room": "Click to place room corner",
                "door": "Click on a wall to place door",
                "window": "Click on a wall to place window",
                "stair": "Click to place stair start",
                "floor": "Click to place floor corner",
                "roof": "Click to define roof boundary",
            }
            self._status_bar.set_tool_hint(hints.get(tool_id, ""))
        
        # Notify callback
        if self._on_tool_changed:
            self._on_tool_changed(tool_id)
    
    def _handle_tool_option_changed(self, tool_id: str, option: str, value: Any):
        """Handle tool option change."""
        # Tool options changed - could update preview or constraints
        pass
    
    def _handle_property_changed(self, property_name: str, value: Any):
        """Handle property edit."""
        if self._on_property_changed:
            self._on_property_changed(property_name, value)
    
    def _handle_layer_selection_changed(self, item_id: str):
        """Handle layer selection change."""
        # Get the element from layers panel
        if self._layers_panel:
            element = self._layers_panel.get_selected_element()
            
            # Update properties panel
            if self._properties_panel:
                self._properties_panel.set_selection(element)
            
            # Notify callback
            if self._on_selection_changed:
                self._on_selection_changed(element)
    
    def _handle_visibility_changed(self, item_id: str, visible: bool):
        """Handle visibility toggle."""
        # Update element visibility in scene
        pass
    
    def _handle_lock_changed(self, item_id: str, locked: bool):
        """Handle lock state toggle."""
        # Update element lock state
        pass
    
    def _on_material_selected(self, material):
        """Handle material selection from browser."""
        # Apply material to selected element or current tool
        if self._status_bar:
            self._status_bar.set_status(f"Selected material: {material.name}")
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    @property
    def window(self) -> ui.Window:
        """Get the underlying omni.ui Window."""
        return self._window
    
    @property
    def current_tool(self) -> str:
        """Get the currently selected tool ID."""
        return self._current_tool
    
    @property
    def toolbar(self) -> ToolBar:
        """Get the toolbar component."""
        return self._toolbar
    
    @property
    def tools_panel(self) -> ToolsPanel:
        """Get the tools panel component."""
        return self._tools_panel
    
    @property
    def properties_panel(self) -> PropertiesPanel:
        """Get the properties panel component."""
        return self._properties_panel
    
    @property
    def layers_panel(self) -> LayersPanel:
        """Get the layers panel component."""
        return self._layers_panel
    
    @property
    def status_bar(self) -> StatusBar:
        """Get the status bar component."""
        return self._status_bar
    
    @property
    def material_browser(self) -> MaterialBrowser:
        """Get the material browser component."""
        return self._material_browser
    
    def set_building(self, building: Any):
        """
        Set the current building model.
        
        Args:
            building: The building model object
        """
        self._current_building = building
        
        # Update layers panel
        if self._layers_panel:
            self._layers_panel.set_building(building)
        
        # Clear selection
        if self._properties_panel:
            self._properties_panel.set_selection(None)
    
    def select_element(self, element: Any):
        """
        Select an element and update all panels.
        
        Args:
            element: The element to select
        """
        # Update properties panel
        if self._properties_panel:
            self._properties_panel.set_selection(element)
        
        # Update layers panel selection
        if self._layers_panel and element:
            element_id = getattr(element, "id", None)
            if element_id:
                self._layers_panel.select_element(element_id)
    
    def select_tool(self, tool_id: str):
        """
        Programmatically select a tool.
        
        Args:
            tool_id: ID of the tool to select
        """
        if self._toolbar:
            self._toolbar.select_tool(tool_id)
    
    def get_tool_options(self, tool_id: str = None) -> dict:
        """
        Get current options for a tool.
        
        Args:
            tool_id: Tool ID (defaults to current tool)
            
        Returns:
            Dictionary of tool options
        """
        if tool_id is None:
            tool_id = self._current_tool
        
        if self._tools_panel:
            return self._tools_panel.get_options(tool_id)
        return {}
    
    def set_status(self, message: str, status_type: str = "info"):
        """
        Set the status bar message.
        
        Args:
            message: Status message
            status_type: Type ("info", "success", "warning", "error")
        """
        if self._status_bar:
            self._status_bar.set_status(message, status_type)
    
    def set_coordinates(self, x: float, y: float, z: float):
        """
        Update the coordinate display.
        
        Args:
            x, y, z: Coordinates in meters
        """
        if self._status_bar:
            self._status_bar.set_coordinates(x, y, z)
    
    def set_snap_mode(self, enabled: bool, size: float = None):
        """
        Update the snap mode indicator.
        
        Args:
            enabled: Whether snap is enabled
            size: Snap grid size in meters
        """
        if self._status_bar:
            self._status_bar.set_snap_mode(enabled, size)
    
    def show_material_browser(self, category: str = None):
        """
        Show the material browser popup.
        
        Args:
            category: Optional category filter
        """
        if self._material_browser:
            self._material_browser.show(category)
    
    def show(self):
        """Show the window."""
        if self._window:
            self._window.visible = True
            self._is_visible = True
    
    def hide(self):
        """Hide the window."""
        if self._window:
            self._window.visible = False
            self._is_visible = False
    
    def toggle(self):
        """Toggle window visibility."""
        if self._is_visible:
            self.hide()
        else:
            self.show()
    
    @property
    def visible(self) -> bool:
        """Check if window is visible."""
        return self._is_visible
    
    def focus(self):
        """Bring window to front."""
        if self._window:
            self._window.focus()
    
    def dock_in(self, window_name: str, position: ui.DockPosition = ui.DockPosition.RIGHT):
        """
        Dock this window in another window.
        
        Args:
            window_name: Name of the window to dock in
            position: Dock position
        """
        if self._window:
            self._window.dock_in(window_name, position)
    
    def refresh(self):
        """Refresh all panels."""
        if self._properties_panel:
            self._properties_panel.refresh()
        
        if self._layers_panel:
            self._layers_panel.refresh()
    
    def destroy(self):
        """Clean up and destroy the window."""
        # Destroy components
        if self._toolbar:
            self._toolbar.destroy()
            self._toolbar = None
        
        if self._tools_panel:
            self._tools_panel.destroy()
            self._tools_panel = None
        
        if self._properties_panel:
            self._properties_panel.destroy()
            self._properties_panel = None
        
        if self._layers_panel:
            self._layers_panel.destroy()
            self._layers_panel = None
        
        if self._status_bar:
            self._status_bar.destroy()
            self._status_bar = None
        
        if self._material_browser:
            self._material_browser.destroy()
            self._material_browser = None
        
        # Destroy window
        if self._window:
            self._window.destroy()
            self._window = None
        
        self._is_visible = False

"""
PhysForm Building Modeler - Toolbar
Horizontal toolbar with tool selection buttons.
"""

from typing import Callable, Dict, List, Optional, Tuple
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, STYLES, get_tool_color


class ToolBar:
    """
    Horizontal toolbar with tool selection buttons.
    
    Provides quick access to all building tools with keyboard shortcuts
    and visual feedback for the currently selected tool.
    """
    
    # Tool definitions: (id, display_name, shortcut_key, tooltip)
    TOOLS: List[Tuple[str, str, str, str]] = [
        ("select", "Select", "S", "Select and move elements (S)"),
        ("wall", "Wall", "W", "Draw walls (W)"),
        ("room", "Room", "R", "Draw rooms (R)"),
        ("door", "Door", "D", "Place doors (D)"),
        ("window", "Window", "N", "Place windows (N)"),
        ("stair", "Stairs", "T", "Draw stairs (T)"),
        ("floor", "Floor", "F", "Draw floors (F)"),
        ("roof", "Roof", "O", "Draw roofs (O)"),
    ]
    
    # Separator positions (insert separator after these tool indices)
    SEPARATORS_AFTER = [0]  # Separator after "select" tool
    
    def __init__(self, on_tool_selected: Callable[[str], None]):
        """
        Initialize the toolbar.
        
        Args:
            on_tool_selected: Callback when a tool is selected, receives tool id
        """
        self._on_tool_selected = on_tool_selected
        self._current_tool = "select"
        self._buttons: Dict[str, ui.Button] = {}
        self._frame: Optional[ui.Frame] = None
        self._shortcut_sub = None
        
        self._build()
        self._setup_shortcuts()
    
    def _build(self):
        """Build the toolbar UI."""
        self._frame = ui.Frame(height=DIMENSIONS["toolbar_height"])
        
        with self._frame:
            with ui.ZStack():
                # Background
                ui.Rectangle(
                    style={
                        "background_color": COLORS["surface"],
                        "border_color": COLORS["border"],
                        "border_width": 1,
                        "border_radius": DIMENSIONS["radius_md"],
                    }
                )
                
                # Tool buttons
                with ui.HStack(spacing=DIMENSIONS["spacing_xs"]):
                    ui.Spacer(width=DIMENSIONS["spacing_sm"])
                    
                    for idx, (tool_id, name, shortcut, tooltip) in enumerate(self.TOOLS):
                        self._build_tool_button(tool_id, name, shortcut, tooltip)
                        
                        # Add separator if needed
                        if idx in self.SEPARATORS_AFTER:
                            self._build_separator()
                    
                    ui.Spacer()
                    
                    # Right side: utility buttons
                    self._build_utility_buttons()
                    
                    ui.Spacer(width=DIMENSIONS["spacing_sm"])
    
    def _build_tool_button(self, tool_id: str, name: str, shortcut: str, tooltip: str):
        """Build a single tool button."""
        is_active = tool_id == self._current_tool
        
        with ui.VStack(width=DIMENSIONS["toolbar_button_size"]):
            ui.Spacer(height=DIMENSIONS["spacing_xs"])
            
            button = ui.Button(
                name[0:2].upper(),  # Use first 2 letters as icon placeholder
                width=DIMENSIONS["toolbar_button_size"],
                height=DIMENSIONS["toolbar_button_size"] - 4,
                tooltip=tooltip,
                style=self._get_button_style(tool_id, is_active),
                clicked_fn=lambda t=tool_id: self._on_tool_clicked(t),
            )
            
            self._buttons[tool_id] = button
            
            ui.Spacer(height=DIMENSIONS["spacing_xs"])
    
    def _build_separator(self):
        """Build a vertical separator."""
        with ui.VStack(width=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_md"])
            ui.Rectangle(
                width=1,
                style={"background_color": COLORS["border"]},
            )
            ui.Spacer(height=DIMENSIONS["spacing_md"])
    
    def _build_utility_buttons(self):
        """Build utility buttons on the right side."""
        # Undo button
        ui.Button(
            "↶",
            width=28,
            height=28,
            tooltip="Undo (Ctrl+Z)",
            style=STYLES["tool_button"],
            clicked_fn=self._on_undo,
        )
        
        # Redo button
        ui.Button(
            "↷",
            width=28,
            height=28,
            tooltip="Redo (Ctrl+Y)",
            style=STYLES["tool_button"],
            clicked_fn=self._on_redo,
        )
        
        self._build_separator()
        
        # Snap toggle
        self._snap_button = ui.Button(
            "⊞",
            width=28,
            height=28,
            tooltip="Toggle Snap (G)",
            style=STYLES["tool_button"],
            clicked_fn=self._on_toggle_snap,
        )
        
        # Grid toggle
        ui.Button(
            "⊟",
            width=28,
            height=28,
            tooltip="Toggle Grid (H)",
            style=STYLES["tool_button"],
            clicked_fn=self._on_toggle_grid,
        )
    
    def _get_button_style(self, tool_id: str, is_active: bool) -> dict:
        """Get the style for a tool button."""
        tool_color = get_tool_color(tool_id)
        
        if is_active:
            return {
                "Button": {
                    "background_color": tool_color,
                    "border_color": COLORS["accent"],
                    "border_width": 2,
                    "border_radius": DIMENSIONS["radius_sm"],
                    "color": COLORS["text_primary"],
                },
                "Button:hovered": {
                    "background_color": tool_color,
                },
            }
        else:
            return {
                "Button": {
                    "background_color": COLORS["surface_light"],
                    "border_color": COLORS["border"],
                    "border_width": 1,
                    "border_radius": DIMENSIONS["radius_sm"],
                    "color": COLORS["text_secondary"],
                },
                "Button:hovered": {
                    "background_color": tool_color,
                    "border_color": tool_color,
                    "color": COLORS["text_primary"],
                },
            }
    
    def _setup_shortcuts(self):
        """Set up keyboard shortcuts for tools."""
        try:
            import omni.kit.app
            
            app = omni.kit.app.get_app()
            input_interface = app.get_input_interface()
            
            # Register keyboard shortcuts
            # Note: In production, use carb.input or omni.kit.hotkeys
            # This is a simplified version
            
        except ImportError:
            # Running outside of Kit environment
            pass
    
    def _on_tool_clicked(self, tool_id: str):
        """Handle tool button click."""
        self.select_tool(tool_id)
    
    def _on_undo(self):
        """Handle undo button click."""
        try:
            import omni.kit.commands
            omni.kit.commands.execute("Undo")
        except ImportError:
            pass
    
    def _on_redo(self):
        """Handle redo button click."""
        try:
            import omni.kit.commands
            omni.kit.commands.execute("Redo")
        except ImportError:
            pass
    
    def _on_toggle_snap(self):
        """Handle snap toggle button click."""
        # This should be handled by the main extension
        pass
    
    def _on_toggle_grid(self):
        """Handle grid toggle button click."""
        # This should be handled by the main extension
        pass
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    def select_tool(self, tool_id: str):
        """
        Select a tool.
        
        Args:
            tool_id: ID of the tool to select
        """
        if tool_id not in self._buttons:
            return
        
        # Update previous button style
        if self._current_tool in self._buttons:
            self._buttons[self._current_tool].style = self._get_button_style(
                self._current_tool, False
            )
        
        # Update new button style
        self._current_tool = tool_id
        self._buttons[tool_id].style = self._get_button_style(tool_id, True)
        
        # Notify callback
        if self._on_tool_selected:
            self._on_tool_selected(tool_id)
    
    @property
    def current_tool(self) -> str:
        """Get the currently selected tool ID."""
        return self._current_tool
    
    @property
    def frame(self) -> ui.Frame:
        """Get the toolbar frame."""
        return self._frame
    
    def get_tool_info(self, tool_id: str) -> Optional[Tuple[str, str, str, str]]:
        """Get info for a specific tool."""
        for tool in self.TOOLS:
            if tool[0] == tool_id:
                return tool
        return None
    
    def enable_tool(self, tool_id: str, enabled: bool = True):
        """Enable or disable a tool button."""
        if tool_id in self._buttons:
            self._buttons[tool_id].enabled = enabled
    
    def show(self):
        """Show the toolbar."""
        if self._frame:
            self._frame.visible = True
    
    def hide(self):
        """Hide the toolbar."""
        if self._frame:
            self._frame.visible = False
    
    def destroy(self):
        """Clean up the toolbar."""
        if self._shortcut_sub:
            self._shortcut_sub = None
        
        self._buttons.clear()
        
        if self._frame:
            self._frame.destroy()
            self._frame = None

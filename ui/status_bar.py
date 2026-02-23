"""
PhysForm Building Modeler - Status Bar
Bottom status bar showing coordinates, snap mode, and status messages.
"""

from typing import Optional
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, FONTS, STYLES


class StatusBar:
    """
    Bottom status bar displaying current state information.
    
    Shows:
    - Status message (left)
    - Coordinate display (center)
    - Snap mode indicator (right)
    - Tool hint (right)
    """
    
    def __init__(self):
        """Initialize the status bar."""
        self._frame: Optional[ui.Frame] = None
        self._status_label: Optional[ui.Label] = None
        self._coords_label: Optional[ui.Label] = None
        self._snap_label: Optional[ui.Label] = None
        self._tool_hint_label: Optional[ui.Label] = None
        
        # Current state
        self._current_status = "Ready"
        self._current_coords = (0.0, 0.0, 0.0)
        self._snap_enabled = True
        self._snap_size = 0.1
        self._current_tool_hint = ""
        
        self._build()
    
    def _build(self):
        """Build the status bar UI."""
        self._frame = ui.Frame(height=DIMENSIONS["status_bar_height"])
        
        with self._frame:
            with ui.ZStack():
                # Background
                ui.Rectangle(
                    style={
                        "background_color": COLORS["surface_dark"],
                        "border_color": COLORS["border"],
                        "border_width": 1,
                    }
                )
                
                # Content
                with ui.HStack(spacing=DIMENSIONS["spacing_md"]):
                    ui.Spacer(width=DIMENSIONS["spacing_sm"])
                    
                    # Left section: Status message
                    with ui.HStack(width=ui.Fraction(2)):
                        self._status_label = ui.Label(
                            self._current_status,
                            style={
                                "color": COLORS["text_secondary"],
                                "font_size": FONTS["small_size"],
                            },
                            elided_text=True,
                        )
                    
                    # Separator
                    self._build_separator()
                    
                    # Center section: Coordinates
                    with ui.HStack(width=ui.Fraction(1.5)):
                        ui.Label(
                            "XYZ:",
                            style={
                                "color": COLORS["text_disabled"],
                                "font_size": FONTS["small_size"],
                            },
                            width=30,
                        )
                        self._coords_label = ui.Label(
                            self._format_coords(*self._current_coords),
                            style={
                                "color": COLORS["text_primary"],
                                "font_size": FONTS["small_size"],
                            },
                        )
                    
                    # Separator
                    self._build_separator()
                    
                    # Right section: Snap mode
                    with ui.HStack(width=100):
                        self._snap_indicator = ui.Rectangle(
                            width=8,
                            height=8,
                            style={
                                "background_color": COLORS["success"] if self._snap_enabled else COLORS["text_disabled"],
                                "border_radius": 4,
                            },
                        )
                        ui.Spacer(width=DIMENSIONS["spacing_xs"])
                        self._snap_label = ui.Label(
                            self._format_snap(),
                            style={
                                "color": COLORS["text_secondary"],
                                "font_size": FONTS["small_size"],
                            },
                        )
                    
                    # Separator
                    self._build_separator()
                    
                    # Tool hint
                    with ui.HStack(width=ui.Fraction(1.5)):
                        self._tool_hint_label = ui.Label(
                            self._current_tool_hint,
                            style={
                                "color": COLORS["text_hint"],
                                "font_size": FONTS["small_size"],
                            },
                            elided_text=True,
                        )
                    
                    ui.Spacer(width=DIMENSIONS["spacing_sm"])
    
    def _build_separator(self):
        """Build a vertical separator."""
        with ui.VStack(width=1):
            ui.Spacer(height=4)
            ui.Rectangle(
                width=1,
                style={
                    "background_color": COLORS["border"],
                }
            )
            ui.Spacer(height=4)
    
    def _format_coords(self, x: float, y: float, z: float) -> str:
        """Format coordinates for display."""
        return f"{x:8.3f}, {y:8.3f}, {z:8.3f}"
    
    def _format_snap(self) -> str:
        """Format snap mode for display."""
        if self._snap_enabled:
            return f"Snap: {self._snap_size}m"
        return "Snap: Off"
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    def set_status(self, message: str, status_type: str = "info"):
        """
        Update the status message.
        
        Args:
            message: Status message to display
            status_type: Type of status ("info", "success", "warning", "error")
        """
        self._current_status = message
        if self._status_label:
            self._status_label.text = message
            
            # Set color based on status type
            color_map = {
                "info": COLORS["text_secondary"],
                "success": COLORS["success"],
                "warning": COLORS["warning"],
                "error": COLORS["error"],
            }
            self._status_label.style = {
                "color": color_map.get(status_type, COLORS["text_secondary"]),
                "font_size": FONTS["small_size"],
            }
    
    def set_coordinates(self, x: float, y: float, z: float):
        """
        Update the coordinate display.
        
        Args:
            x: X coordinate in meters
            y: Y coordinate in meters
            z: Z coordinate in meters
        """
        self._current_coords = (x, y, z)
        if self._coords_label:
            self._coords_label.text = self._format_coords(x, y, z)
    
    def set_snap_mode(self, enabled: bool, size: float = None):
        """
        Update the snap mode indicator.
        
        Args:
            enabled: Whether snap is enabled
            size: Snap grid size in meters (optional)
        """
        self._snap_enabled = enabled
        if size is not None:
            self._snap_size = size
        
        if self._snap_label:
            self._snap_label.text = self._format_snap()
        
        if self._snap_indicator:
            self._snap_indicator.style = {
                "background_color": COLORS["success"] if enabled else COLORS["text_disabled"],
                "border_radius": 4,
            }
    
    def set_tool_hint(self, hint: str):
        """
        Set the tool hint text.
        
        Args:
            hint: Hint text to display (e.g., "Click to place first point")
        """
        self._current_tool_hint = hint
        if self._tool_hint_label:
            self._tool_hint_label.text = hint
    
    def clear_tool_hint(self):
        """Clear the tool hint text."""
        self.set_tool_hint("")
    
    @property
    def frame(self) -> ui.Frame:
        """Get the status bar frame."""
        return self._frame
    
    def show(self):
        """Show the status bar."""
        if self._frame:
            self._frame.visible = True
    
    def hide(self):
        """Hide the status bar."""
        if self._frame:
            self._frame.visible = False
    
    def destroy(self):
        """Clean up the status bar."""
        if self._frame:
            self._frame.destroy()
            self._frame = None

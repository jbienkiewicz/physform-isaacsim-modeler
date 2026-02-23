"""
PhysForm Building Modeler - Tools Panel
Context-sensitive options panel for the currently selected tool.
"""

from typing import Any, Callable, Dict, List, Optional
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, FONTS, STYLES


class ToolsPanel:
    """
    Context-sensitive panel showing options for the currently selected tool.
    
    Each tool has its own set of options (dimensions, materials, etc.)
    that are displayed when that tool is active.
    """
    
    # Default values for each tool
    DEFAULTS = {
        "wall": {
            "height": 2.8,
            "thickness": 0.2,
            "assembly": "concrete_block",
        },
        "room": {
            "type": "office",
            "auto_floor": True,
            "auto_ceiling": True,
            "height": 2.8,
        },
        "door": {
            "type": "single",
            "width": 0.9,
            "height": 2.1,
            "frame_width": 0.05,
        },
        "window": {
            "type": "fixed",
            "width": 1.2,
            "height": 1.5,
            "sill_height": 0.9,
            "glazing": "double",
        },
        "stair": {
            "width": 1.0,
            "rise": 0.18,
            "run": 0.28,
            "landing": True,
        },
        "floor": {
            "thickness": 0.3,
            "assembly": "concrete_slab",
        },
        "roof": {
            "type": "flat",
            "pitch": 0,
            "overhang": 0.5,
        },
    }
    
    # Assembly/material options
    ASSEMBLIES = {
        "wall": [
            ("concrete_block", "Concrete Block"),
            ("brick_cavity", "Brick Cavity Wall"),
            ("stud_drywall", "Wood Stud + Drywall"),
            ("steel_stud", "Steel Stud + Drywall"),
            ("clt_panel", "CLT Panel"),
            ("curtain_wall", "Curtain Wall"),
        ],
        "floor": [
            ("concrete_slab", "Concrete Slab"),
            ("wood_joist", "Wood Joist"),
            ("steel_deck", "Steel Deck"),
            ("clt_floor", "CLT Floor"),
        ],
        "roof": [
            ("flat", "Flat"),
            ("gable", "Gable"),
            ("hip", "Hip"),
            ("shed", "Shed"),
        ],
    }
    
    ROOM_TYPES = [
        ("office", "Office"),
        ("corridor", "Corridor"),
        ("lobby", "Lobby"),
        ("conference", "Conference Room"),
        ("bathroom", "Bathroom"),
        ("kitchen", "Kitchen"),
        ("storage", "Storage"),
        ("mechanical", "Mechanical"),
        ("server", "Server Room"),
        ("custom", "Custom"),
    ]
    
    DOOR_TYPES = [
        ("single", "Single"),
        ("double", "Double"),
        ("sliding", "Sliding"),
        ("revolving", "Revolving"),
        ("fire", "Fire Door"),
        ("glass", "Glass Door"),
    ]
    
    WINDOW_TYPES = [
        ("fixed", "Fixed"),
        ("casement", "Casement"),
        ("double_hung", "Double Hung"),
        ("sliding", "Sliding"),
        ("awning", "Awning"),
    ]
    
    GLAZING_TYPES = [
        ("single", "Single Pane"),
        ("double", "Double Pane"),
        ("triple", "Triple Pane"),
        ("low_e", "Low-E Double"),
    ]
    
    def __init__(self, on_option_changed: Callable[[str, str, Any], None] = None):
        """
        Initialize the tools panel.
        
        Args:
            on_option_changed: Callback when an option changes (tool_id, option_name, value)
        """
        self._on_option_changed = on_option_changed
        self._current_tool: Optional[str] = None
        self._frame: Optional[ui.Frame] = None
        self._content_frame: Optional[ui.Frame] = None
        self._options: Dict[str, Dict[str, Any]] = {}
        self._widgets: Dict[str, Any] = {}
        
        # Initialize options with defaults
        for tool_id, defaults in self.DEFAULTS.items():
            self._options[tool_id] = defaults.copy()
        
        self._build()
    
    def _build(self):
        """Build the tools panel UI."""
        self._frame = ui.CollapsableFrame(
            "Tool Options",
            height=0,
            collapsed=False,
            style=STYLES["collapsible"],
        )
        
        with self._frame:
            self._content_frame = ui.Frame()
            with self._content_frame:
                # Default: show select tool info
                self._build_select_options()
    
    def _clear_content(self):
        """Clear the current content."""
        if self._content_frame:
            self._content_frame.clear()
        self._widgets.clear()
    
    def _build_select_options(self):
        """Build options for select tool (info only)."""
        with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            ui.Label(
                "Click to select elements",
                style={"color": COLORS["text_secondary"]},
                alignment=ui.Alignment.CENTER,
            )
            ui.Label(
                "Drag to move selected",
                style={"color": COLORS["text_hint"], "font_size": FONTS["small_size"]},
                alignment=ui.Alignment.CENTER,
            )
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_wall_options(self):
        """Build options for wall tool."""
        opts = self._options.get("wall", self.DEFAULTS["wall"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Height
            self._build_float_field("Height (m)", "height", opts["height"], 0.5, 10.0)
            
            # Thickness
            self._build_float_field("Thickness (m)", "thickness", opts["thickness"], 0.05, 1.0)
            
            # Assembly dropdown
            self._build_dropdown(
                "Assembly", "assembly", opts["assembly"],
                self.ASSEMBLIES["wall"]
            )
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_room_options(self):
        """Build options for room tool."""
        opts = self._options.get("room", self.DEFAULTS["room"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Room type
            self._build_dropdown("Room Type", "type", opts["type"], self.ROOM_TYPES)
            
            # Height
            self._build_float_field("Height (m)", "height", opts["height"], 2.0, 10.0)
            
            # Auto-generate options
            self._build_checkbox("Auto-generate Floor", "auto_floor", opts["auto_floor"])
            self._build_checkbox("Auto-generate Ceiling", "auto_ceiling", opts["auto_ceiling"])
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_door_options(self):
        """Build options for door tool."""
        opts = self._options.get("door", self.DEFAULTS["door"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Door type
            self._build_dropdown("Door Type", "type", opts["type"], self.DOOR_TYPES)
            
            # Dimensions
            self._build_float_field("Width (m)", "width", opts["width"], 0.6, 3.0)
            self._build_float_field("Height (m)", "height", opts["height"], 1.8, 3.0)
            self._build_float_field("Frame Width (m)", "frame_width", opts["frame_width"], 0.02, 0.15)
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_window_options(self):
        """Build options for window tool."""
        opts = self._options.get("window", self.DEFAULTS["window"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Window type
            self._build_dropdown("Window Type", "type", opts["type"], self.WINDOW_TYPES)
            
            # Dimensions
            self._build_float_field("Width (m)", "width", opts["width"], 0.3, 5.0)
            self._build_float_field("Height (m)", "height", opts["height"], 0.3, 4.0)
            self._build_float_field("Sill Height (m)", "sill_height", opts["sill_height"], 0.0, 2.0)
            
            # Glazing
            self._build_dropdown("Glazing", "glazing", opts["glazing"], self.GLAZING_TYPES)
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_stair_options(self):
        """Build options for stair tool."""
        opts = self._options.get("stair", self.DEFAULTS["stair"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Dimensions
            self._build_float_field("Width (m)", "width", opts["width"], 0.8, 3.0)
            self._build_float_field("Rise (m)", "rise", opts["rise"], 0.1, 0.25)
            self._build_float_field("Run (m)", "run", opts["run"], 0.2, 0.4)
            
            # Options
            self._build_checkbox("Include Landing", "landing", opts["landing"])
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_floor_options(self):
        """Build options for floor tool."""
        opts = self._options.get("floor", self.DEFAULTS["floor"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Thickness
            self._build_float_field("Thickness (m)", "thickness", opts["thickness"], 0.1, 1.0)
            
            # Assembly
            self._build_dropdown(
                "Assembly", "assembly", opts["assembly"],
                self.ASSEMBLIES["floor"]
            )
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    def _build_roof_options(self):
        """Build options for roof tool."""
        opts = self._options.get("roof", self.DEFAULTS["roof"])
        
        with ui.VStack(spacing=DIMENSIONS["spacing_md"]):
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
            
            # Roof type
            self._build_dropdown(
                "Roof Type", "type", opts["type"],
                self.ASSEMBLIES["roof"]
            )
            
            # Pitch (for non-flat roofs)
            self._build_float_field("Pitch (degrees)", "pitch", opts["pitch"], 0, 60)
            
            # Overhang
            self._build_float_field("Overhang (m)", "overhang", opts["overhang"], 0, 2.0)
            
            ui.Spacer(height=DIMENSIONS["spacing_sm"])
    
    # =========================================================================
    # Widget Builders
    # =========================================================================
    
    def _build_float_field(
        self, label: str, key: str, value: float, min_val: float, max_val: float
    ):
        """Build a labeled float input field with slider."""
        with ui.HStack(height=24):
            ui.Label(
                label,
                width=120,
                style={"color": COLORS["text_secondary"], "font_size": FONTS["small_size"]},
            )
            
            model = ui.SimpleFloatModel(value, min=min_val, max=max_val)
            model.add_value_changed_fn(
                lambda m, k=key: self._on_value_changed(k, m.as_float)
            )
            
            slider = ui.FloatSlider(
                model=model,
                min=min_val,
                max=max_val,
                style=STYLES["slider"],
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            
            field = ui.FloatField(
                model=model,
                width=60,
                style=STYLES["input_field"],
            )
            
            self._widgets[key] = {"model": model, "slider": slider, "field": field}
    
    def _build_dropdown(
        self, label: str, key: str, value: str, options: List[tuple]
    ):
        """Build a labeled dropdown."""
        with ui.HStack(height=24):
            ui.Label(
                label,
                width=120,
                style={"color": COLORS["text_secondary"], "font_size": FONTS["small_size"]},
            )
            
            # Find current index
            current_idx = 0
            option_labels = []
            for idx, (opt_id, opt_label) in enumerate(options):
                option_labels.append(opt_label)
                if opt_id == value:
                    current_idx = idx
            
            combo = ui.ComboBox(
                current_idx,
                *option_labels,
                style=STYLES["dropdown"],
            )
            
            combo.model.add_item_changed_fn(
                lambda m, i, k=key, opts=options: self._on_combo_changed(k, opts, m.get_item_value_model().as_int)
            )
            
            self._widgets[key] = {"combo": combo, "options": options}
    
    def _build_checkbox(self, label: str, key: str, value: bool):
        """Build a labeled checkbox."""
        with ui.HStack(height=24):
            model = ui.SimpleBoolModel(value)
            model.add_value_changed_fn(
                lambda m, k=key: self._on_value_changed(k, m.as_bool)
            )
            
            cb = ui.CheckBox(
                model=model,
                width=20,
                style=STYLES["checkbox"],
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            
            ui.Label(
                label,
                style={"color": COLORS["text_secondary"], "font_size": FONTS["small_size"]},
            )
            
            self._widgets[key] = {"model": model, "checkbox": cb}
    
    # =========================================================================
    # Event Handlers
    # =========================================================================
    
    def _on_value_changed(self, key: str, value: Any):
        """Handle value change from widget."""
        if self._current_tool and self._current_tool in self._options:
            self._options[self._current_tool][key] = value
            
            if self._on_option_changed:
                self._on_option_changed(self._current_tool, key, value)
    
    def _on_combo_changed(self, key: str, options: List[tuple], index: int):
        """Handle combobox selection change."""
        if index < len(options):
            value = options[index][0]
            self._on_value_changed(key, value)
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    def set_tool(self, tool_id: str):
        """
        Set the current tool and show its options.
        
        Args:
            tool_id: ID of the tool to show options for
        """
        self._current_tool = tool_id
        self._clear_content()
        
        with self._content_frame:
            build_methods = {
                "select": self._build_select_options,
                "wall": self._build_wall_options,
                "room": self._build_room_options,
                "door": self._build_door_options,
                "window": self._build_window_options,
                "stair": self._build_stair_options,
                "floor": self._build_floor_options,
                "roof": self._build_roof_options,
            }
            
            builder = build_methods.get(tool_id, self._build_select_options)
            builder()
    
    def get_option(self, tool_id: str, key: str) -> Any:
        """Get the current value of a tool option."""
        if tool_id in self._options and key in self._options[tool_id]:
            return self._options[tool_id][key]
        return None
    
    def get_options(self, tool_id: str) -> Dict[str, Any]:
        """Get all options for a tool."""
        return self._options.get(tool_id, {}).copy()
    
    def set_option(self, tool_id: str, key: str, value: Any):
        """Set a tool option value."""
        if tool_id not in self._options:
            self._options[tool_id] = {}
        self._options[tool_id][key] = value
        
        # Update widget if visible
        if tool_id == self._current_tool and key in self._widgets:
            widget = self._widgets[key]
            if "model" in widget:
                if isinstance(value, bool):
                    widget["model"].set_value(value)
                elif isinstance(value, (int, float)):
                    widget["model"].set_value(float(value))
    
    @property
    def frame(self) -> ui.CollapsableFrame:
        """Get the panel frame."""
        return self._frame
    
    def destroy(self):
        """Clean up the panel."""
        self._widgets.clear()
        self._options.clear()
        
        if self._frame:
            self._frame.destroy()
            self._frame = None

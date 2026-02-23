"""
PhysForm Building Modeler - Properties Panel
Shows and edits properties of selected building elements.
"""

from typing import Any, Callable, Dict, List, Optional
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, FONTS, STYLES


class PropertiesPanel:
    """
    Panel for viewing and editing properties of selected building elements.
    
    Organized into collapsible sections:
    - Geometry (position, dimensions, rotation)
    - Assembly (material layers)
    - Physics (RF, thermal, acoustic properties)
    - Appearance (color, visibility, display options)
    """
    
    def __init__(self, on_property_changed: Callable[[str, Any], None] = None):
        """
        Initialize the properties panel.
        
        Args:
            on_property_changed: Callback when a property changes (property_name, value)
        """
        self._on_property_changed = on_property_changed
        self._selected_element: Optional[Any] = None
        self._frame: Optional[ui.Frame] = None
        self._sections: Dict[str, ui.CollapsableFrame] = {}
        self._widgets: Dict[str, Any] = {}
        
        self._build()
    
    def _build(self):
        """Build the properties panel UI."""
        self._frame = ui.Frame()
        
        with self._frame:
            with ui.ScrollingFrame(
                horizontal_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_ALWAYS_OFF,
                style=STYLES["scrolling_frame"],
            ):
                with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                    # Header
                    self._build_header()
                    
                    # Sections
                    self._build_geometry_section()
                    self._build_assembly_section()
                    self._build_physics_section()
                    self._build_appearance_section()
                    
                    ui.Spacer()
    
    def _build_header(self):
        """Build the panel header showing element type and name."""
        with ui.HStack(height=32):
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            
            self._type_label = ui.Label(
                "No Selection",
                style={
                    "color": COLORS["text_primary"],
                    "font_size": FONTS["header_size"],
                },
            )
            
            ui.Spacer()
            
            # Element ID/path (for debugging)
            self._id_label = ui.Label(
                "",
                style={
                    "color": COLORS["text_hint"],
                    "font_size": FONTS["small_size"],
                },
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
    
    def _build_geometry_section(self):
        """Build the geometry properties section."""
        section = ui.CollapsableFrame(
            "📐 Geometry",
            collapsed=False,
            style=STYLES["collapsible"],
        )
        self._sections["geometry"] = section
        
        with section:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
                
                # Position
                self._build_vector3_field("Position", "position", (0, 0, 0))
                
                # Rotation
                self._build_vector3_field("Rotation", "rotation", (0, 0, 0), suffix="°")
                
                # Dimensions (context-dependent)
                self._build_vector3_field("Dimensions", "dimensions", (1, 1, 1), labels=["L", "W", "H"])
                
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
    
    def _build_assembly_section(self):
        """Build the assembly/materials section."""
        section = ui.CollapsableFrame(
            "🧱 Assembly",
            collapsed=False,
            style=STYLES["collapsible"],
        )
        self._sections["assembly"] = section
        
        with section:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
                
                # Assembly name
                with ui.HStack(height=24):
                    ui.Label("Type:", width=80, style={"color": COLORS["text_secondary"]})
                    self._assembly_label = ui.Label(
                        "None",
                        style={"color": COLORS["text_primary"]},
                    )
                    ui.Button(
                        "Change...",
                        width=70,
                        height=20,
                        clicked_fn=self._on_change_assembly,
                        style=STYLES["tool_button"],
                    )
                
                # Material layers list
                self._layers_frame = ui.Frame()
                with self._layers_frame:
                    self._build_layers_placeholder()
                
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
    
    def _build_layers_placeholder(self):
        """Build placeholder for material layers."""
        with ui.VStack():
            ui.Label(
                "No assembly selected",
                style={"color": COLORS["text_hint"], "font_size": FONTS["small_size"]},
                alignment=ui.Alignment.CENTER,
            )
    
    def _build_physics_section(self):
        """Build the physics properties section."""
        section = ui.CollapsableFrame(
            "⚡ Physics Properties",
            collapsed=False,
            style=STYLES["collapsible"],
        )
        self._sections["physics"] = section
        
        with section:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
                
                # RF Properties
                self._build_subsection_header("📡 RF Properties", COLORS["physics_rf"])
                self._build_readonly_field("Loss (dB/m)", "rf_loss", "—")
                self._build_readonly_field("Reflection (dB)", "rf_reflection", "—")
                
                ui.Spacer(height=DIMENSIONS["spacing_sm"])
                
                # Thermal Properties
                self._build_subsection_header("🌡️ Thermal Properties", COLORS["physics_thermal"])
                self._build_readonly_field("R-Value", "thermal_r", "—")
                self._build_readonly_field("U-Value", "thermal_u", "—")
                
                ui.Spacer(height=DIMENSIONS["spacing_sm"])
                
                # Acoustic Properties
                self._build_subsection_header("🔊 Acoustic Properties", COLORS["physics_acoustic"])
                self._build_readonly_field("STC Rating", "acoustic_stc", "—")
                self._build_readonly_field("NRC", "acoustic_nrc", "—")
                
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
    
    def _build_appearance_section(self):
        """Build the appearance section."""
        section = ui.CollapsableFrame(
            "🎨 Appearance",
            collapsed=True,
            style=STYLES["collapsible"],
        )
        self._sections["appearance"] = section
        
        with section:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
                
                # Visibility toggle
                with ui.HStack(height=24):
                    ui.Label("Visible:", width=80, style={"color": COLORS["text_secondary"]})
                    self._visible_checkbox = ui.CheckBox(
                        width=20,
                        style=STYLES["checkbox"],
                    )
                    self._visible_checkbox.model.set_value(True)
                
                # Color override
                with ui.HStack(height=24):
                    ui.Label("Color:", width=80, style={"color": COLORS["text_secondary"]})
                    self._color_widget = ui.ColorWidget(
                        width=60,
                        height=20,
                    )
                    ui.Spacer(width=DIMENSIONS["spacing_sm"])
                    ui.Button(
                        "Reset",
                        width=50,
                        height=20,
                        style=STYLES["tool_button"],
                    )
                
                # Display mode
                with ui.HStack(height=24):
                    ui.Label("Display:", width=80, style={"color": COLORS["text_secondary"]})
                    self._display_combo = ui.ComboBox(
                        0,
                        "Solid",
                        "Wireframe",
                        "X-Ray",
                        style=STYLES["dropdown"],
                    )
                
                ui.Spacer(height=DIMENSIONS["spacing_xs"])
    
    # =========================================================================
    # Widget Builders
    # =========================================================================
    
    def _build_vector3_field(
        self,
        label: str,
        key: str,
        default: tuple,
        labels: List[str] = None,
        suffix: str = ""
    ):
        """Build a Vector3 input field."""
        if labels is None:
            labels = ["X", "Y", "Z"]
        
        with ui.VStack(spacing=2):
            ui.Label(
                label,
                style={"color": COLORS["text_secondary"], "font_size": FONTS["small_size"]},
            )
            
            with ui.HStack(height=24, spacing=DIMENSIONS["spacing_xs"]):
                models = []
                for i, (comp_label, comp_default) in enumerate(zip(labels, default)):
                    ui.Label(
                        comp_label,
                        width=12,
                        style={"color": COLORS["text_hint"], "font_size": FONTS["small_size"]},
                    )
                    
                    model = ui.SimpleFloatModel(comp_default)
                    model.add_value_changed_fn(
                        lambda m, k=key, idx=i: self._on_vector_changed(k, idx, m.as_float)
                    )
                    models.append(model)
                    
                    field = ui.FloatField(
                        model=model,
                        style=STYLES["input_field"],
                    )
                
                if suffix:
                    ui.Label(
                        suffix,
                        width=15,
                        style={"color": COLORS["text_hint"]},
                    )
                
                self._widgets[key] = models
    
    def _build_readonly_field(self, label: str, key: str, value: str):
        """Build a read-only display field."""
        with ui.HStack(height=20):
            ui.Label(
                label,
                width=100,
                style={"color": COLORS["text_secondary"], "font_size": FONTS["small_size"]},
            )
            
            value_label = ui.Label(
                value,
                style={"color": COLORS["text_primary"], "font_size": FONTS["small_size"]},
            )
            
            self._widgets[key] = value_label
    
    def _build_subsection_header(self, title: str, color: int):
        """Build a colored subsection header."""
        with ui.HStack(height=20):
            ui.Rectangle(
                width=3,
                style={"background_color": color, "border_radius": 1},
            )
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            ui.Label(
                title,
                style={
                    "color": COLORS["text_primary"],
                    "font_size": FONTS["default_size"],
                },
            )
    
    # =========================================================================
    # Event Handlers
    # =========================================================================
    
    def _on_vector_changed(self, key: str, index: int, value: float):
        """Handle vector component change."""
        if self._on_property_changed and self._selected_element:
            # Get current values
            models = self._widgets.get(key, [])
            if len(models) >= 3:
                vec = [m.as_float for m in models]
                self._on_property_changed(key, tuple(vec))
    
    def _on_change_assembly(self):
        """Handle change assembly button click."""
        # This should open the material browser
        # For now, just log
        print("Change assembly clicked")
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    def set_selection(self, element: Any):
        """
        Set the currently selected element and update the panel.
        
        Args:
            element: The selected building element (or None for no selection)
        """
        self._selected_element = element
        
        if element is None:
            self._type_label.text = "No Selection"
            self._id_label.text = ""
            self._clear_values()
            return
        
        # Update header
        element_type = getattr(element, "element_type", "Element")
        element_name = getattr(element, "name", "Unnamed")
        self._type_label.text = f"{element_type}: {element_name}"
        
        element_id = getattr(element, "id", "")
        self._id_label.text = str(element_id)[:20] if element_id else ""
        
        # Update geometry
        self._update_geometry(element)
        
        # Update assembly
        self._update_assembly(element)
        
        # Update physics
        self._update_physics(element)
    
    def _clear_values(self):
        """Clear all values in the panel."""
        # Reset vector fields
        for key in ["position", "rotation", "dimensions"]:
            if key in self._widgets:
                for model in self._widgets[key]:
                    model.set_value(0.0)
        
        # Reset readonly fields
        for key in ["rf_loss", "rf_reflection", "thermal_r", "thermal_u", "acoustic_stc", "acoustic_nrc"]:
            if key in self._widgets:
                self._widgets[key].text = "—"
        
        # Reset assembly
        if hasattr(self, "_assembly_label"):
            self._assembly_label.text = "None"
    
    def _update_geometry(self, element: Any):
        """Update geometry section with element values."""
        # Position
        position = getattr(element, "position", (0, 0, 0))
        if "position" in self._widgets:
            for i, model in enumerate(self._widgets["position"]):
                if i < len(position):
                    model.set_value(position[i])
        
        # Rotation
        rotation = getattr(element, "rotation", (0, 0, 0))
        if "rotation" in self._widgets:
            for i, model in enumerate(self._widgets["rotation"]):
                if i < len(rotation):
                    model.set_value(rotation[i])
        
        # Dimensions
        dimensions = getattr(element, "dimensions", (1, 1, 1))
        if "dimensions" in self._widgets:
            for i, model in enumerate(self._widgets["dimensions"]):
                if i < len(dimensions):
                    model.set_value(dimensions[i])
    
    def _update_assembly(self, element: Any):
        """Update assembly section with element values."""
        assembly = getattr(element, "assembly", None)
        if assembly:
            assembly_name = getattr(assembly, "name", str(assembly))
            if hasattr(self, "_assembly_label"):
                self._assembly_label.text = assembly_name
        else:
            if hasattr(self, "_assembly_label"):
                self._assembly_label.text = "None"
    
    def _update_physics(self, element: Any):
        """Update physics section with element values."""
        physics = getattr(element, "physics", {})
        
        # RF Properties
        if "rf_loss" in self._widgets and "rf" in physics:
            self._widgets["rf_loss"].text = f"{physics['rf'].get('loss', 0):.1f}"
        if "rf_reflection" in self._widgets and "rf" in physics:
            self._widgets["rf_reflection"].text = f"{physics['rf'].get('reflection', 0):.1f}"
        
        # Thermal Properties
        if "thermal_r" in self._widgets and "thermal" in physics:
            self._widgets["thermal_r"].text = f"{physics['thermal'].get('r_value', 0):.2f}"
        if "thermal_u" in self._widgets and "thermal" in physics:
            self._widgets["thermal_u"].text = f"{physics['thermal'].get('u_value', 0):.3f}"
        
        # Acoustic Properties
        if "acoustic_stc" in self._widgets and "acoustic" in physics:
            self._widgets["acoustic_stc"].text = f"{physics['acoustic'].get('stc', 0)}"
        if "acoustic_nrc" in self._widgets and "acoustic" in physics:
            self._widgets["acoustic_nrc"].text = f"{physics['acoustic'].get('nrc', 0):.2f}"
    
    def refresh(self):
        """Refresh the panel with current element values."""
        if self._selected_element:
            self.set_selection(self._selected_element)
    
    @property
    def frame(self) -> ui.Frame:
        """Get the panel frame."""
        return self._frame
    
    @property
    def selected_element(self) -> Any:
        """Get the currently selected element."""
        return self._selected_element
    
    def collapse_all(self):
        """Collapse all sections."""
        for section in self._sections.values():
            section.collapsed = True
    
    def expand_all(self):
        """Expand all sections."""
        for section in self._sections.values():
            section.collapsed = False
    
    def destroy(self):
        """Clean up the panel."""
        self._widgets.clear()
        self._sections.clear()
        self._selected_element = None
        
        if self._frame:
            self._frame.destroy()
            self._frame = None

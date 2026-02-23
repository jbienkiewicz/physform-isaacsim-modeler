"""
PhysForm Building Modeler - Material Browser
Popup window for selecting materials and assemblies.
"""

from typing import Any, Callable, Dict, List, Optional, Tuple
import omni.ui as ui

from .styles import COLORS, DIMENSIONS, FONTS, STYLES


class MaterialInfo:
    """Information about a material."""
    
    def __init__(
        self,
        id: str,
        name: str,
        category: str,
        color: int,
        thickness: float = 0.0,
        rf_loss: float = 0.0,
        thermal_r: float = 0.0,
        acoustic_stc: int = 0,
        description: str = "",
    ):
        self.id = id
        self.name = name
        self.category = category
        self.color = color
        self.thickness = thickness
        self.rf_loss = rf_loss
        self.thermal_r = thermal_r
        self.acoustic_stc = acoustic_stc
        self.description = description


# Built-in material library
MATERIAL_LIBRARY: Dict[str, List[MaterialInfo]] = {
    "Masonry": [
        MaterialInfo("concrete_8", "Concrete 8\"", "Masonry", 0xFF808080, 0.2, 15.0, 0.64, 50,
                    "Standard 8-inch concrete block"),
        MaterialInfo("concrete_12", "Concrete 12\"", "Masonry", 0xFF707070, 0.3, 20.0, 0.96, 55,
                    "12-inch concrete block"),
        MaterialInfo("brick_4", "Brick 4\"", "Masonry", 0xFFB35A2C, 0.1, 8.0, 0.44, 40,
                    "Standard clay brick"),
        MaterialInfo("cmu_filled", "CMU Filled", "Masonry", 0xFF606060, 0.2, 18.0, 1.11, 52,
                    "Concrete masonry unit, grouted"),
        MaterialInfo("stone_granite", "Granite", "Masonry", 0xFF8B7355, 0.05, 25.0, 0.05, 45,
                    "Natural granite stone"),
    ],
    "Wood": [
        MaterialInfo("plywood_half", "Plywood 1/2\"", "Wood", 0xFFDEB887, 0.0127, 2.0, 0.62, 25,
                    "Half-inch plywood sheathing"),
        MaterialInfo("plywood_3qtr", "Plywood 3/4\"", "Wood", 0xFFD2B48C, 0.019, 3.0, 0.94, 28,
                    "Three-quarter inch plywood"),
        MaterialInfo("osb", "OSB", "Wood", 0xFFC4A35A, 0.0127, 2.5, 0.62, 24,
                    "Oriented strand board"),
        MaterialInfo("hardwood", "Hardwood", "Wood", 0xFF8B4513, 0.019, 4.0, 0.91, 30,
                    "Solid hardwood"),
        MaterialInfo("clt_5ply", "CLT 5-Ply", "Wood", 0xFFCD853F, 0.175, 12.0, 5.0, 40,
                    "Cross-laminated timber, 5-ply"),
    ],
    "Glass": [
        MaterialInfo("single_pane", "Single Pane", "Glass", 0x80ADD8E6, 0.006, 0.5, 0.91, 26,
                    "Single pane clear glass"),
        MaterialInfo("double_pane", "Double Pane", "Glass", 0x8087CEEB, 0.024, 1.0, 1.69, 30,
                    "Insulated glass unit"),
        MaterialInfo("triple_pane", "Triple Pane", "Glass", 0x806495ED, 0.044, 1.5, 2.78, 34,
                    "Triple-pane insulated glass"),
        MaterialInfo("low_e", "Low-E Glass", "Glass", 0x804169E1, 0.024, 2.0, 3.13, 32,
                    "Low-emissivity coated glass"),
        MaterialInfo("laminated", "Laminated", "Glass", 0x80B0C4DE, 0.012, 3.0, 0.97, 35,
                    "Laminated safety glass"),
    ],
    "Metal": [
        MaterialInfo("steel_sheet", "Steel Sheet", "Metal", 0xFFA9A9A9, 0.002, 35.0, 0.003, 20,
                    "Thin steel sheet metal"),
        MaterialInfo("steel_plate", "Steel Plate", "Metal", 0xFF808080, 0.012, 45.0, 0.006, 30,
                    "Steel plate"),
        MaterialInfo("aluminum", "Aluminum", "Metal", 0xFFC0C0C0, 0.003, 30.0, 0.002, 18,
                    "Aluminum sheet"),
        MaterialInfo("metal_deck", "Metal Deck", "Metal", 0xFF696969, 0.038, 40.0, 0.1, 35,
                    "Corrugated metal deck"),
        MaterialInfo("copper", "Copper", "Metal", 0xFFB87333, 0.002, 32.0, 0.002, 22,
                    "Copper sheet"),
    ],
    "Insulation": [
        MaterialInfo("fiberglass_r11", "Fiberglass R-11", "Insulation", 0xFFFFE4B5, 0.089, 0.5, 1.94, 5,
                    "Fiberglass batt insulation R-11"),
        MaterialInfo("fiberglass_r19", "Fiberglass R-19", "Insulation", 0xFFFFDEAD, 0.152, 0.5, 3.35, 7,
                    "Fiberglass batt insulation R-19"),
        MaterialInfo("xps_1", "XPS 1\"", "Insulation", 0xFF87CEEB, 0.025, 0.2, 0.88, 3,
                    "Extruded polystyrene 1-inch"),
        MaterialInfo("xps_2", "XPS 2\"", "Insulation", 0xFF87CEEB, 0.051, 0.3, 1.76, 4,
                    "Extruded polystyrene 2-inch"),
        MaterialInfo("spray_foam", "Spray Foam", "Insulation", 0xFFFFF8DC, 0.025, 0.1, 1.09, 6,
                    "Closed-cell spray foam"),
    ],
    "Gypsum": [
        MaterialInfo("drywall_half", "Drywall 1/2\"", "Gypsum", 0xFFF5F5F5, 0.0127, 1.0, 0.45, 28,
                    "Half-inch gypsum board"),
        MaterialInfo("drywall_5_8", "Drywall 5/8\"", "Gypsum", 0xFFFFFFFF, 0.0159, 1.2, 0.56, 30,
                    "5/8-inch gypsum board"),
        MaterialInfo("type_x", "Type X 5/8\"", "Gypsum", 0xFFFFFAFA, 0.0159, 1.5, 0.56, 35,
                    "Fire-rated Type X gypsum"),
        MaterialInfo("densglass", "DensGlass", "Gypsum", 0xFFE6E6FA, 0.0127, 2.0, 0.45, 32,
                    "Glass mat gypsum sheathing"),
    ],
    "Composite": [
        MaterialInfo("sip_4", "SIP 4\"", "Composite", 0xFFF0E68C, 0.102, 8.0, 3.7, 38,
                    "Structural insulated panel 4-inch"),
        MaterialInfo("sip_6", "SIP 6\"", "Composite", 0xFFEEE8AA, 0.152, 10.0, 5.6, 42,
                    "Structural insulated panel 6-inch"),
        MaterialInfo("icf", "ICF", "Composite", 0xFFD3D3D3, 0.279, 15.0, 3.9, 50,
                    "Insulated concrete form"),
        MaterialInfo("fiber_cement", "Fiber Cement", "Composite", 0xFFBDB76B, 0.008, 6.0, 0.04, 26,
                    "Fiber cement siding"),
    ],
}


class MaterialBrowser:
    """
    Popup window for browsing and selecting materials.
    
    Features:
    - Category tabs
    - Search box
    - Material grid with color swatches
    - Physics property preview
    """
    
    def __init__(self, on_material_selected: Callable[[MaterialInfo], None] = None):
        """
        Initialize the material browser.
        
        Args:
            on_material_selected: Callback when a material is selected
        """
        self._on_material_selected = on_material_selected
        self._window: Optional[ui.Window] = None
        self._current_category = "Masonry"
        self._search_text = ""
        self._selected_material: Optional[MaterialInfo] = None
        self._material_widgets: Dict[str, ui.Widget] = {}
        self._grid_frame: Optional[ui.Frame] = None
        self._preview_frame: Optional[ui.Frame] = None
    
    def show(self, category_filter: str = None):
        """
        Show the material browser popup.
        
        Args:
            category_filter: Optional category to filter (show only this category)
        """
        if category_filter:
            self._current_category = category_filter
        
        # Create window if needed
        if self._window is None:
            self._build_window()
        
        self._window.visible = True
        self._window.focus()
    
    def hide(self):
        """Hide the material browser."""
        if self._window:
            self._window.visible = False
    
    def _build_window(self):
        """Build the browser window."""
        self._window = ui.Window(
            "Material Browser",
            width=600,
            height=500,
            flags=ui.WINDOW_FLAGS_NO_SCROLLBAR,
        )
        
        with self._window.frame:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                # Header with search
                self._build_header()
                
                # Main content
                with ui.HStack():
                    # Left: Categories + Grid
                    with ui.VStack(width=ui.Fraction(2)):
                        self._build_category_tabs()
                        self._build_material_grid()
                    
                    # Right: Preview panel
                    with ui.VStack(width=180):
                        self._build_preview_panel()
                
                # Footer with buttons
                self._build_footer()
    
    def _build_header(self):
        """Build the header with search box."""
        with ui.HStack(height=32):
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            
            ui.Label(
                "🔍",
                width=24,
                style={"font_size": 16},
            )
            
            # Search field
            search_model = ui.SimpleStringModel("")
            search_model.add_value_changed_fn(
                lambda m: self._on_search_changed(m.get_value_as_string())
            )
            
            ui.StringField(
                model=search_model,
                style=STYLES["input_field"],
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
    
    def _build_category_tabs(self):
        """Build the category tab bar."""
        with ui.HStack(height=28, spacing=2):
            ui.Spacer(width=DIMENSIONS["spacing_xs"])
            
            for category in MATERIAL_LIBRARY.keys():
                is_active = category == self._current_category
                
                style = {
                    "Button": {
                        "background_color": COLORS["primary"] if is_active else COLORS["surface"],
                        "border_radius": DIMENSIONS["radius_sm"],
                        "padding": DIMENSIONS["spacing_xs"],
                    },
                    "Button:hovered": {
                        "background_color": COLORS["primary_light"],
                    },
                }
                
                ui.Button(
                    category,
                    width=70,
                    height=24,
                    style=style,
                    clicked_fn=lambda c=category: self._select_category(c),
                )
            
            ui.Spacer()
    
    def _build_material_grid(self):
        """Build the material grid."""
        self._grid_frame = ui.Frame()
        self._refresh_grid()
    
    def _refresh_grid(self):
        """Refresh the material grid with current filters."""
        if self._grid_frame is None:
            return
        
        self._grid_frame.clear()
        self._material_widgets.clear()
        
        with self._grid_frame:
            with ui.ScrollingFrame(
                horizontal_scrollbar_policy=ui.ScrollBarPolicy.SCROLLBAR_ALWAYS_OFF,
                style=STYLES["scrolling_frame"],
            ):
                with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                    ui.Spacer(height=DIMENSIONS["spacing_xs"])
                    
                    # Get materials for current category
                    materials = MATERIAL_LIBRARY.get(self._current_category, [])
                    
                    # Filter by search text
                    if self._search_text:
                        search_lower = self._search_text.lower()
                        materials = [
                            m for m in materials
                            if search_lower in m.name.lower()
                            or search_lower in m.description.lower()
                        ]
                    
                    # Build grid rows (3 per row)
                    row_materials = []
                    for i, material in enumerate(materials):
                        row_materials.append(material)
                        if len(row_materials) == 3:
                            self._build_material_row(row_materials)
                            row_materials = []
                    
                    # Handle remaining materials
                    if row_materials:
                        self._build_material_row(row_materials)
                    
                    ui.Spacer()
    
    def _build_material_row(self, materials: List[MaterialInfo]):
        """Build a row of material swatches."""
        with ui.HStack(height=80, spacing=DIMENSIONS["spacing_sm"]):
            ui.Spacer(width=DIMENSIONS["spacing_xs"])
            
            for material in materials:
                self._build_material_swatch(material)
            
            # Fill remaining space
            remaining = 3 - len(materials)
            for _ in range(remaining):
                ui.Spacer(width=120)
            
            ui.Spacer()
    
    def _build_material_swatch(self, material: MaterialInfo):
        """Build a single material swatch."""
        is_selected = self._selected_material and self._selected_material.id == material.id
        
        with ui.VStack(width=120, height=75):
            # Color swatch
            with ui.ZStack(height=50):
                border_color = COLORS["accent"] if is_selected else COLORS["border"]
                border_width = 2 if is_selected else 1
                
                rect = ui.Rectangle(
                    style={
                        "background_color": material.color,
                        "border_color": border_color,
                        "border_width": border_width,
                        "border_radius": DIMENSIONS["radius_sm"],
                    },
                )
                
                # Make clickable
                ui.InvisibleButton(
                    clicked_fn=lambda m=material: self._select_material(m),
                )
            
            # Material name
            ui.Label(
                material.name,
                alignment=ui.Alignment.CENTER,
                style={
                    "color": COLORS["text_primary"],
                    "font_size": FONTS["small_size"],
                },
                elided_text=True,
            )
            
            self._material_widgets[material.id] = rect
    
    def _build_preview_panel(self):
        """Build the material preview panel."""
        self._preview_frame = ui.Frame()
        self._refresh_preview()
    
    def _refresh_preview(self):
        """Refresh the preview panel."""
        if self._preview_frame is None:
            return
        
        self._preview_frame.clear()
        
        with self._preview_frame:
            with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                ui.Spacer(height=DIMENSIONS["spacing_sm"])
                
                if self._selected_material is None:
                    ui.Label(
                        "Select a material",
                        style={"color": COLORS["text_hint"]},
                        alignment=ui.Alignment.CENTER,
                    )
                    return
                
                mat = self._selected_material
                
                # Large color swatch
                ui.Rectangle(
                    height=60,
                    style={
                        "background_color": mat.color,
                        "border_color": COLORS["border"],
                        "border_width": 1,
                        "border_radius": DIMENSIONS["radius_md"],
                    },
                )
                
                # Name
                ui.Label(
                    mat.name,
                    style={
                        "color": COLORS["text_primary"],
                        "font_size": FONTS["header_size"],
                    },
                    alignment=ui.Alignment.CENTER,
                )
                
                # Description
                ui.Label(
                    mat.description,
                    style={
                        "color": COLORS["text_secondary"],
                        "font_size": FONTS["small_size"],
                    },
                    alignment=ui.Alignment.CENTER,
                    word_wrap=True,
                )
                
                ui.Spacer(height=DIMENSIONS["spacing_md"])
                
                # Properties
                ui.Label(
                    "Properties",
                    style={
                        "color": COLORS["text_primary"],
                        "font_size": FONTS["default_size"],
                    },
                )
                
                self._build_property_row("Thickness", f"{mat.thickness * 1000:.0f} mm")
                self._build_property_row("RF Loss", f"{mat.rf_loss:.1f} dB")
                self._build_property_row("R-Value", f"{mat.thermal_r:.2f}")
                self._build_property_row("STC", str(mat.acoustic_stc))
                
                ui.Spacer()
    
    def _build_property_row(self, label: str, value: str):
        """Build a property display row."""
        with ui.HStack(height=18):
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            ui.Label(
                label + ":",
                width=70,
                style={
                    "color": COLORS["text_secondary"],
                    "font_size": FONTS["small_size"],
                },
            )
            ui.Label(
                value,
                style={
                    "color": COLORS["text_primary"],
                    "font_size": FONTS["small_size"],
                },
            )
    
    def _build_footer(self):
        """Build the footer with action buttons."""
        with ui.HStack(height=36):
            ui.Spacer()
            
            ui.Button(
                "Cancel",
                width=80,
                height=28,
                style=STYLES["tool_button"],
                clicked_fn=self.hide,
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
            
            ui.Button(
                "Select",
                width=80,
                height=28,
                style={
                    "Button": {
                        "background_color": COLORS["primary"],
                        "border_radius": DIMENSIONS["radius_sm"],
                    },
                },
                clicked_fn=self._on_select_clicked,
            )
            
            ui.Spacer(width=DIMENSIONS["spacing_sm"])
    
    # =========================================================================
    # Event Handlers
    # =========================================================================
    
    def _on_search_changed(self, text: str):
        """Handle search text change."""
        self._search_text = text
        self._refresh_grid()
    
    def _select_category(self, category: str):
        """Select a category tab."""
        self._current_category = category
        self._selected_material = None
        
        # Rebuild window to update tab states
        if self._window:
            self._window.frame.clear()
            with self._window.frame:
                with ui.VStack(spacing=DIMENSIONS["spacing_sm"]):
                    self._build_header()
                    with ui.HStack():
                        with ui.VStack(width=ui.Fraction(2)):
                            self._build_category_tabs()
                            self._build_material_grid()
                        with ui.VStack(width=180):
                            self._build_preview_panel()
                    self._build_footer()
    
    def _select_material(self, material: MaterialInfo):
        """Select a material."""
        self._selected_material = material
        self._refresh_grid()
        self._refresh_preview()
    
    def _on_select_clicked(self):
        """Handle select button click."""
        if self._selected_material and self._on_material_selected:
            self._on_material_selected(self._selected_material)
        self.hide()
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    @property
    def selected_material(self) -> Optional[MaterialInfo]:
        """Get the currently selected material."""
        return self._selected_material
    
    def get_material(self, material_id: str) -> Optional[MaterialInfo]:
        """Get a material by ID."""
        for materials in MATERIAL_LIBRARY.values():
            for material in materials:
                if material.id == material_id:
                    return material
        return None
    
    def get_materials_by_category(self, category: str) -> List[MaterialInfo]:
        """Get all materials in a category."""
        return MATERIAL_LIBRARY.get(category, [])
    
    @property
    def categories(self) -> List[str]:
        """Get list of available categories."""
        return list(MATERIAL_LIBRARY.keys())
    
    def destroy(self):
        """Clean up the browser."""
        self._material_widgets.clear()
        self._selected_material = None
        
        if self._window:
            self._window.destroy()
            self._window = None

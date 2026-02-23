"""
PhysForm Building Modeler - UI Styles
Centralized styling constants for consistent UI appearance.
"""

# =============================================================================
# Color Palette (ARGB format for omni.ui)
# =============================================================================

COLORS = {
    # Primary brand colors
    "primary": 0xFF1976D2,          # Blue - main actions
    "primary_light": 0xFF42A5F5,    # Lighter blue - hover states
    "primary_dark": 0xFF1565C0,     # Darker blue - pressed states
    
    # Secondary colors
    "secondary": 0xFF424242,        # Dark gray - secondary elements
    "secondary_light": 0xFF616161,  # Lighter gray
    "secondary_dark": 0xFF212121,   # Darker gray
    
    # Accent colors
    "accent": 0xFFFF9800,           # Orange - highlights, active tools
    "accent_light": 0xFFFFB74D,     # Light orange
    "accent_dark": 0xFFF57C00,      # Dark orange
    
    # Surface colors (dark theme)
    "background": 0xFF1E1E1E,       # Main background
    "surface": 0xFF2D2D2D,          # Card/panel surface
    "surface_light": 0xFF3C3C3C,    # Elevated surface
    "surface_dark": 0xFF1A1A1A,     # Recessed surface
    
    # Status colors
    "error": 0xFFD32F2F,            # Red - errors, warnings
    "success": 0xFF388E3C,          # Green - success states
    "warning": 0xFFFFA000,          # Amber - warnings
    "info": 0xFF1976D2,             # Blue - informational
    
    # Text colors
    "text_primary": 0xFFFFFFFF,     # White - primary text
    "text_secondary": 0xFFB0B0B0,   # Gray - secondary text
    "text_disabled": 0xFF707070,    # Darker gray - disabled
    "text_hint": 0xFF909090,        # Hint text
    
    # Border colors
    "border": 0xFF404040,           # Default border
    "border_light": 0xFF505050,     # Light border
    "border_focus": 0xFF1976D2,     # Focused element border
    
    # Tool-specific colors
    "tool_wall": 0xFF795548,        # Brown - walls
    "tool_door": 0xFF8D6E63,        # Light brown - doors
    "tool_window": 0xFF90CAF9,      # Light blue - windows
    "tool_floor": 0xFF9E9E9E,       # Gray - floors
    "tool_roof": 0xFFFF7043,        # Deep orange - roofs
    "tool_stair": 0xFF78909C,       # Blue gray - stairs
    "tool_room": 0xFF81C784,        # Light green - rooms
    
    # Physics property colors
    "physics_rf": 0xFF7B1FA2,       # Purple - RF properties
    "physics_thermal": 0xFFE64A19,  # Deep orange - thermal
    "physics_acoustic": 0xFF00796B, # Teal - acoustic
}

# =============================================================================
# Dimension Constants
# =============================================================================

DIMENSIONS = {
    # Spacing
    "spacing_xs": 2,
    "spacing_sm": 4,
    "spacing_md": 8,
    "spacing_lg": 12,
    "spacing_xl": 16,
    "spacing_xxl": 24,
    
    # Border radius
    "radius_sm": 2,
    "radius_md": 4,
    "radius_lg": 8,
    
    # Icon sizes
    "icon_sm": 16,
    "icon_md": 24,
    "icon_lg": 32,
    "icon_xl": 48,
    
    # Button sizes
    "button_height_sm": 24,
    "button_height_md": 32,
    "button_height_lg": 40,
    
    # Panel widths
    "panel_width_sm": 200,
    "panel_width_md": 300,
    "panel_width_lg": 400,
    
    # Toolbar
    "toolbar_height": 40,
    "toolbar_button_size": 32,
    
    # Status bar
    "status_bar_height": 24,
    
    # Tree view
    "tree_indent": 16,
    "tree_item_height": 24,
}

# =============================================================================
# Font Styles
# =============================================================================

FONTS = {
    "default_size": 14,
    "small_size": 12,
    "large_size": 16,
    "header_size": 18,
    "title_size": 20,
}

# =============================================================================
# UI Style Dictionaries (for omni.ui styling)
# =============================================================================

STYLES = {
    # Main window style
    "window": {
        "Window": {
            "background_color": COLORS["background"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_md"],
        }
    },
    
    # Tool button style
    "tool_button": {
        "Button": {
            "background_color": COLORS["surface"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
            "margin": DIMENSIONS["spacing_xs"],
            "padding": DIMENSIONS["spacing_sm"],
        },
        "Button:hovered": {
            "background_color": COLORS["surface_light"],
            "border_color": COLORS["primary"],
        },
        "Button:pressed": {
            "background_color": COLORS["primary_dark"],
        },
        "Button:selected": {
            "background_color": COLORS["primary"],
            "border_color": COLORS["accent"],
            "border_width": 2,
        },
    },
    
    # Tool button (active/selected state)
    "tool_button_active": {
        "Button": {
            "background_color": COLORS["primary"],
            "border_color": COLORS["accent"],
            "border_width": 2,
            "border_radius": DIMENSIONS["radius_sm"],
            "margin": DIMENSIONS["spacing_xs"],
            "padding": DIMENSIONS["spacing_sm"],
        },
    },
    
    # Property label style
    "property_label": {
        "Label": {
            "color": COLORS["text_secondary"],
            "font_size": FONTS["small_size"],
        }
    },
    
    # Property value style
    "property_value": {
        "Label": {
            "color": COLORS["text_primary"],
            "font_size": FONTS["default_size"],
        }
    },
    
    # Section header style
    "section_header": {
        "Label": {
            "color": COLORS["text_primary"],
            "font_size": FONTS["header_size"],
        },
        "CollapsableFrame": {
            "background_color": COLORS["surface"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_md"],
            "margin": DIMENSIONS["spacing_sm"],
            "padding": DIMENSIONS["spacing_md"],
        },
    },
    
    # Input field style
    "input_field": {
        "Field": {
            "background_color": COLORS["surface_dark"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
            "padding": DIMENSIONS["spacing_sm"],
        },
        "Field:hovered": {
            "border_color": COLORS["border_light"],
        },
        "Field:focused": {
            "border_color": COLORS["border_focus"],
        },
    },
    
    # Dropdown/ComboBox style
    "dropdown": {
        "ComboBox": {
            "background_color": COLORS["surface_dark"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
            "padding": DIMENSIONS["spacing_sm"],
        },
    },
    
    # Slider style
    "slider": {
        "Slider": {
            "background_color": COLORS["surface_dark"],
            "border_radius": DIMENSIONS["radius_sm"],
        },
        "Slider:hovered": {
            "background_color": COLORS["surface"],
        },
    },
    
    # Checkbox style
    "checkbox": {
        "CheckBox": {
            "background_color": COLORS["surface_dark"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
        },
        "CheckBox:checked": {
            "background_color": COLORS["primary"],
            "border_color": COLORS["primary"],
        },
    },
    
    # TreeView style
    "tree_view": {
        "TreeView": {
            "background_color": COLORS["surface_dark"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
        },
        "TreeView.Item": {
            "margin": DIMENSIONS["spacing_xs"],
        },
        "TreeView.Item:selected": {
            "background_color": COLORS["primary"],
        },
    },
    
    # Status bar style
    "status_bar": {
        "Frame": {
            "background_color": COLORS["surface_dark"],
            "border_color": COLORS["border"],
            "border_width": 1,
        },
        "Label": {
            "color": COLORS["text_secondary"],
            "font_size": FONTS["small_size"],
        },
    },
    
    # Tooltip style
    "tooltip": {
        "Tooltip": {
            "background_color": COLORS["surface"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
            "padding": DIMENSIONS["spacing_sm"],
        },
        "Label": {
            "color": COLORS["text_primary"],
            "font_size": FONTS["small_size"],
        },
    },
    
    # Material swatch style
    "material_swatch": {
        "Rectangle": {
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
        },
        "Rectangle:hovered": {
            "border_color": COLORS["primary"],
            "border_width": 2,
        },
        "Rectangle:selected": {
            "border_color": COLORS["accent"],
            "border_width": 2,
        },
    },
    
    # Collapsible frame style
    "collapsible": {
        "CollapsableFrame": {
            "background_color": COLORS["surface"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_md"],
            "margin": DIMENSIONS["spacing_sm"],
            "padding": 0,
        },
        "CollapsableFrame:hovered": {
            "background_color": COLORS["surface_light"],
        },
    },
    
    # Scrolling frame style
    "scrolling_frame": {
        "ScrollingFrame": {
            "background_color": COLORS["surface_dark"],
            "border_color": COLORS["border"],
            "border_width": 1,
            "border_radius": DIMENSIONS["radius_sm"],
        },
    },
}

# =============================================================================
# Icon Paths (relative to extension data directory)
# =============================================================================

ICONS = {
    "select": "icons/select.svg",
    "wall": "icons/wall.svg",
    "room": "icons/room.svg",
    "door": "icons/door.svg",
    "window": "icons/window.svg",
    "stair": "icons/stair.svg",
    "floor": "icons/floor.svg",
    "roof": "icons/roof.svg",
    "settings": "icons/settings.svg",
    "undo": "icons/undo.svg",
    "redo": "icons/redo.svg",
    "delete": "icons/delete.svg",
    "copy": "icons/copy.svg",
    "paste": "icons/paste.svg",
    "snap": "icons/snap.svg",
    "grid": "icons/grid.svg",
    "expand": "icons/expand.svg",
    "collapse": "icons/collapse.svg",
    "visible": "icons/visible.svg",
    "hidden": "icons/hidden.svg",
    "lock": "icons/lock.svg",
    "unlock": "icons/unlock.svg",
}

# =============================================================================
# Helper Functions
# =============================================================================

def get_tool_color(tool_name: str) -> int:
    """Get the color associated with a specific tool."""
    color_map = {
        "select": COLORS["primary"],
        "wall": COLORS["tool_wall"],
        "room": COLORS["tool_room"],
        "door": COLORS["tool_door"],
        "window": COLORS["tool_window"],
        "stair": COLORS["tool_stair"],
        "floor": COLORS["tool_floor"],
        "roof": COLORS["tool_roof"],
    }
    return color_map.get(tool_name, COLORS["secondary"])


def get_physics_color(physics_type: str) -> int:
    """Get the color associated with a physics property type."""
    color_map = {
        "rf": COLORS["physics_rf"],
        "thermal": COLORS["physics_thermal"],
        "acoustic": COLORS["physics_acoustic"],
    }
    return color_map.get(physics_type, COLORS["secondary"])


def rgba_to_hex(r: int, g: int, b: int, a: int = 255) -> int:
    """Convert RGBA values (0-255) to ARGB hex format."""
    return (a << 24) | (r << 16) | (g << 8) | b


def hex_to_rgba(hex_color: int) -> tuple:
    """Convert ARGB hex format to RGBA tuple (0-255)."""
    a = (hex_color >> 24) & 0xFF
    r = (hex_color >> 16) & 0xFF
    g = (hex_color >> 8) & 0xFF
    b = hex_color & 0xFF
    return (r, g, b, a)

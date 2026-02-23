"""
PhysForm Building Modeler - Extension Entry Point
Main extension class for NVIDIA Isaac Sim / Omniverse Kit.
"""

from typing import Optional
import carb
import omni.ext
import omni.ui as ui
import omni.kit.commands

from .main_window import ModelerWindow
from .styles import COLORS


class PhysFormModelerExtension(omni.ext.IExt):
    """
    PhysForm Building Modeler Extension.
    
    An interactive building modeler for creating physics-labeled building models
    in NVIDIA Isaac Sim. Supports RF propagation, thermal, and acoustic
    material properties.
    """
    
    EXTENSION_NAME = "PhysForm Building Modeler"
    MENU_PATH = "Window/PhysForm/Building Modeler"
    
    def __init__(self):
        """Initialize extension state."""
        super().__init__()
        
        self._window: Optional[ModelerWindow] = None
        self._menu_entry = None
        self._settings = None
        self._stage_event_sub = None
        self._viewport_event_sub = None
        
        # Extension state
        self._current_building = None
        self._current_tool = "select"
        self._snap_enabled = True
        self._snap_size = 0.1
        self._grid_enabled = True
        
    def on_startup(self, ext_id: str):
        """
        Called when the extension starts up.
        
        Args:
            ext_id: The extension identifier
        """
        carb.log_info(f"[PhysForm] {self.EXTENSION_NAME} starting up (ext_id={ext_id})")
        
        # Store extension ID
        self._ext_id = ext_id
        
        # Load settings
        self._load_settings()
        
        # Register menu item
        self._register_menu()
        
        # Create UI
        self._create_ui()
        
        # Set up event subscriptions
        self._setup_events()
        
        # Register commands
        self._register_commands()
        
        carb.log_info(f"[PhysForm] {self.EXTENSION_NAME} started successfully")
    
    def on_shutdown(self):
        """Called when the extension shuts down."""
        carb.log_info(f"[PhysForm] {self.EXTENSION_NAME} shutting down")
        
        # Unsubscribe from events
        self._teardown_events()
        
        # Unregister commands
        self._unregister_commands()
        
        # Remove menu entry
        self._unregister_menu()
        
        # Destroy UI
        self._destroy_ui()
        
        # Save settings
        self._save_settings()
        
        carb.log_info(f"[PhysForm] {self.EXTENSION_NAME} shutdown complete")
    
    # =========================================================================
    # Initialization
    # =========================================================================
    
    def _load_settings(self):
        """Load extension settings from persistent storage."""
        try:
            settings = carb.settings.get_settings()
            
            self._snap_enabled = settings.get_as_bool(
                "/exts/physform.modeler/snap_enabled"
            ) or True
            
            self._snap_size = settings.get_as_float(
                "/exts/physform.modeler/snap_size"
            ) or 0.1
            
            self._grid_enabled = settings.get_as_bool(
                "/exts/physform.modeler/grid_enabled"
            ) or True
            
        except Exception as e:
            carb.log_warn(f"[PhysForm] Could not load settings: {e}")
    
    def _save_settings(self):
        """Save extension settings to persistent storage."""
        try:
            settings = carb.settings.get_settings()
            
            settings.set_bool("/exts/physform.modeler/snap_enabled", self._snap_enabled)
            settings.set_float("/exts/physform.modeler/snap_size", self._snap_size)
            settings.set_bool("/exts/physform.modeler/grid_enabled", self._grid_enabled)
            
        except Exception as e:
            carb.log_warn(f"[PhysForm] Could not save settings: {e}")
    
    def _register_menu(self):
        """Register the menu item."""
        try:
            import omni.kit.menu.utils as menu_utils
            
            self._menu_entry = menu_utils.add_menu_items(
                [
                    menu_utils.MenuItemDescription(
                        name="Building Modeler",
                        onclick_fn=self._on_menu_click,
                        hotkey=(carb.input.KeyboardInput.B, carb.input.KEYBOARD_MODIFIER_FLAG_CONTROL),
                    )
                ],
                "Window/PhysForm",
            )
            
        except ImportError:
            # Fallback: register via editor menu
            try:
                import omni.kit.ui
                
                editor_menu = omni.kit.ui.get_editor_menu()
                self._menu_entry = editor_menu.add_item(
                    self.MENU_PATH,
                    self._on_menu_click,
                    toggle=True,
                    value=True,
                )
                
            except Exception as e:
                carb.log_warn(f"[PhysForm] Could not register menu: {e}")
    
    def _unregister_menu(self):
        """Unregister the menu item."""
        if self._menu_entry:
            try:
                import omni.kit.menu.utils as menu_utils
                menu_utils.remove_menu_items(self._menu_entry, "Window/PhysForm")
            except ImportError:
                pass
            self._menu_entry = None
    
    def _create_ui(self):
        """Create the main UI window."""
        self._window = ModelerWindow(
            on_tool_changed=self._on_tool_changed,
            on_selection_changed=self._on_selection_changed,
            on_property_changed=self._on_property_changed,
        )
        
        # Apply initial state
        self._window.set_snap_mode(self._snap_enabled, self._snap_size)
    
    def _destroy_ui(self):
        """Destroy the UI."""
        if self._window:
            self._window.destroy()
            self._window = None
    
    def _setup_events(self):
        """Set up event subscriptions."""
        try:
            import omni.usd
            
            # Subscribe to stage events
            usd_context = omni.usd.get_context()
            if usd_context:
                self._stage_event_sub = usd_context.get_stage_event_stream().create_subscription_to_pop(
                    self._on_stage_event,
                    name="PhysFormModeler_StageEvent"
                )
            
        except ImportError:
            pass
        
        try:
            import omni.kit.viewport.utility as viewport_utils
            
            # Subscribe to viewport events for coordinate updates
            viewport_api = viewport_utils.get_active_viewport()
            if viewport_api:
                # Set up mouse move handler for coordinate display
                pass
                
        except ImportError:
            pass
    
    def _teardown_events(self):
        """Tear down event subscriptions."""
        self._stage_event_sub = None
        self._viewport_event_sub = None
    
    def _register_commands(self):
        """Register custom Kit commands."""
        # Example commands that could be registered:
        # - PhysFormCreateWall
        # - PhysFormCreateRoom
        # - PhysFormCreateDoor
        # etc.
        pass
    
    def _unregister_commands(self):
        """Unregister custom Kit commands."""
        pass
    
    # =========================================================================
    # Event Handlers
    # =========================================================================
    
    def _on_menu_click(self, *args):
        """Handle menu item click."""
        if self._window:
            self._window.toggle()
    
    def _on_stage_event(self, event):
        """Handle USD stage events."""
        import omni.usd
        
        if event.type == int(omni.usd.StageEventType.OPENED):
            # New stage opened - reset state
            self._on_stage_opened()
        
        elif event.type == int(omni.usd.StageEventType.CLOSING):
            # Stage closing - save any pending changes
            self._on_stage_closing()
        
        elif event.type == int(omni.usd.StageEventType.SELECTION_CHANGED):
            # Selection changed - update properties panel
            self._on_selection_changed_external()
    
    def _on_stage_opened(self):
        """Handle stage opened event."""
        carb.log_info("[PhysForm] Stage opened")
        
        # Look for existing PhysForm building in stage
        self._scan_for_buildings()
        
        # Reset tool
        if self._window:
            self._window.select_tool("select")
    
    def _on_stage_closing(self):
        """Handle stage closing event."""
        carb.log_info("[PhysForm] Stage closing")
        
        # Clear current building
        self._current_building = None
        
        if self._window:
            self._window.set_building(None)
    
    def _on_selection_changed_external(self):
        """Handle external selection change (from viewport)."""
        try:
            import omni.usd
            
            usd_context = omni.usd.get_context()
            selection = usd_context.get_selection()
            selected_paths = selection.get_selected_prim_paths()
            
            if selected_paths:
                # Get the first selected prim
                stage = usd_context.get_stage()
                prim = stage.GetPrimAtPath(selected_paths[0])
                
                # Check if it's a PhysForm element
                if prim.HasCustomDataKey("physform:element_type"):
                    # Convert to our element representation
                    element = self._prim_to_element(prim)
                    if self._window:
                        self._window.select_element(element)
            else:
                # Clear selection
                if self._window:
                    self._window.select_element(None)
                    
        except Exception as e:
            carb.log_warn(f"[PhysForm] Selection update failed: {e}")
    
    def _on_tool_changed(self, tool_id: str):
        """Handle tool change from UI."""
        self._current_tool = tool_id
        carb.log_info(f"[PhysForm] Tool changed to: {tool_id}")
        
        # Update viewport interaction mode
        self._update_viewport_mode()
    
    def _on_selection_changed(self, element):
        """Handle selection change from layers panel."""
        if element:
            carb.log_info(f"[PhysForm] Selected element: {getattr(element, 'name', 'unknown')}")
            
            # Select corresponding prim in USD
            self._select_element_prim(element)
    
    def _on_property_changed(self, property_name: str, value):
        """Handle property edit from properties panel."""
        carb.log_info(f"[PhysForm] Property changed: {property_name} = {value}")
        
        # Update the USD prim
        self._update_element_property(property_name, value)
    
    # =========================================================================
    # Building Operations
    # =========================================================================
    
    def _scan_for_buildings(self):
        """Scan the current stage for PhysForm buildings."""
        try:
            import omni.usd
            
            usd_context = omni.usd.get_context()
            stage = usd_context.get_stage()
            
            if not stage:
                return
            
            # Look for PhysForm root
            for prim in stage.Traverse():
                if prim.HasCustomDataKey("physform:building"):
                    self._current_building = self._prim_to_building(prim)
                    
                    if self._window:
                        self._window.set_building(self._current_building)
                        self._window.set_status("Building loaded", "success")
                    
                    carb.log_info(f"[PhysForm] Found building: {prim.GetPath()}")
                    return
            
            # No building found
            carb.log_info("[PhysForm] No existing building found in stage")
            
        except Exception as e:
            carb.log_warn(f"[PhysForm] Scan for buildings failed: {e}")
    
    def _prim_to_building(self, prim) -> dict:
        """Convert a USD prim to a building representation."""
        # Placeholder - real implementation would parse the USD structure
        return {
            "id": str(prim.GetPath()),
            "name": prim.GetName(),
            "floors": [],
        }
    
    def _prim_to_element(self, prim) -> dict:
        """Convert a USD prim to an element representation."""
        # Placeholder - real implementation would parse the prim attributes
        element_type = prim.GetCustomDataByKey("physform:element_type") or "element"
        
        return {
            "id": str(prim.GetPath()),
            "name": prim.GetName(),
            "element_type": element_type,
        }
    
    def _select_element_prim(self, element):
        """Select the USD prim for an element."""
        try:
            import omni.usd
            
            element_id = getattr(element, "id", None) or element.get("id")
            if element_id:
                usd_context = omni.usd.get_context()
                selection = usd_context.get_selection()
                selection.set_selected_prim_paths([element_id], True)
                
        except Exception as e:
            carb.log_warn(f"[PhysForm] Could not select prim: {e}")
    
    def _update_element_property(self, property_name: str, value):
        """Update a property on the selected element's USD prim."""
        try:
            import omni.usd
            
            usd_context = omni.usd.get_context()
            selection = usd_context.get_selection()
            selected_paths = selection.get_selected_prim_paths()
            
            if not selected_paths:
                return
            
            stage = usd_context.get_stage()
            prim = stage.GetPrimAtPath(selected_paths[0])
            
            # Use Kit commands for undo support
            omni.kit.commands.execute(
                "ChangeProperty",
                prop_path=f"{selected_paths[0]}.physform:{property_name}",
                value=value,
                prev=None,
            )
            
        except Exception as e:
            carb.log_warn(f"[PhysForm] Could not update property: {e}")
    
    def _update_viewport_mode(self):
        """Update viewport interaction mode based on current tool."""
        # Different tools may need different viewport interaction:
        # - select: normal selection mode
        # - wall/room: drawing mode with click handlers
        # - door/window: placement mode
        pass
    
    # =========================================================================
    # Public API
    # =========================================================================
    
    def get_window(self) -> Optional[ModelerWindow]:
        """Get the modeler window."""
        return self._window
    
    def show_window(self):
        """Show the modeler window."""
        if self._window:
            self._window.show()
    
    def hide_window(self):
        """Hide the modeler window."""
        if self._window:
            self._window.hide()
    
    def create_building(self, name: str = "Building"):
        """
        Create a new building in the current stage.
        
        Args:
            name: Name for the building
        """
        try:
            import omni.usd
            from pxr import Usd, UsdGeom, Sdf
            
            usd_context = omni.usd.get_context()
            stage = usd_context.get_stage()
            
            if not stage:
                carb.log_warn("[PhysForm] No stage available")
                return None
            
            # Create building root prim
            building_path = f"/PhysForm/{name}"
            building_prim = stage.DefinePrim(building_path, "Xform")
            building_prim.SetCustomDataByKey("physform:building", True)
            building_prim.SetCustomDataByKey("physform:version", "1.0")
            
            # Create building model
            self._current_building = {
                "id": building_path,
                "name": name,
                "floors": [],
            }
            
            if self._window:
                self._window.set_building(self._current_building)
                self._window.set_status(f"Created building: {name}", "success")
            
            carb.log_info(f"[PhysForm] Created building: {building_path}")
            return self._current_building
            
        except Exception as e:
            carb.log_error(f"[PhysForm] Failed to create building: {e}")
            return None
    
    def set_snap_enabled(self, enabled: bool):
        """Enable or disable snap to grid."""
        self._snap_enabled = enabled
        if self._window:
            self._window.set_snap_mode(enabled, self._snap_size)
    
    def set_snap_size(self, size: float):
        """Set the snap grid size in meters."""
        self._snap_size = size
        if self._window:
            self._window.set_snap_mode(self._snap_enabled, size)
    
    @property
    def current_building(self):
        """Get the current building model."""
        return self._current_building
    
    @property
    def current_tool(self) -> str:
        """Get the current tool ID."""
        return self._current_tool

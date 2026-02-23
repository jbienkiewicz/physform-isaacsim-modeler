"""
PhysForm Building Modeler - NVIDIA Kit Extension Entry Point

This module provides the extension interface for NVIDIA Omniverse Kit.
It registers the PhysForm Building Modeler as an extension that can be
enabled/disabled through the Extension Manager.
"""

import omni.ext
import omni.ui as ui
import omni.kit.commands
from omni.kit.viewport.utility import get_active_viewport

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class PhysFormBuildingModelerExtension(omni.ext.IExt):
    """
    PhysForm Building Modeler Extension
    
    Provides interactive physics-labeled building modeling capabilities
    for NVIDIA Isaac Sim / Omniverse.
    """
    
    EXTENSION_NAME = "physform.building.modeler"
    WINDOW_TITLE = "PhysForm Building Modeler"
    MENU_PATH = "Window/PhysForm/Building Modeler"
    
    def __init__(self):
        super().__init__()
        self._window: Optional[ui.Window] = None
        self._modeler = None
        self._menu_entry = None
        
    def on_startup(self, ext_id: str):
        """Called when the extension is enabled"""
        logger.info(f"[PhysForm] Starting {self.EXTENSION_NAME} (ext_id: {ext_id})")
        
        # Import modeler components
        try:
            from .modeler import PhysFormModeler
            from .ui import ModelerWindow
            from .commands import register_commands
            
            # Register extension commands
            register_commands()
            logger.debug("[PhysForm] Commands registered")
            
            # Create the modeler singleton
            self._modeler = PhysFormModeler.get_instance()
            logger.debug("[PhysForm] Modeler initialized")
            
            # Add menu entry
            self._menu_entry = omni.kit.ui.get_editor_menu().add_item(
                self.MENU_PATH,
                self._on_menu_click,
                toggle=True,
                value=False
            )
            
            logger.info(f"[PhysForm] {self.EXTENSION_NAME} started successfully")
            
        except Exception as e:
            logger.error(f"[PhysForm] Failed to start extension: {e}")
            raise
    
    def on_shutdown(self):
        """Called when the extension is disabled"""
        logger.info(f"[PhysForm] Shutting down {self.EXTENSION_NAME}")
        
        try:
            # Remove menu entry
            if self._menu_entry:
                omni.kit.ui.get_editor_menu().remove_item(self._menu_entry)
                self._menu_entry = None
            
            # Close window
            if self._window:
                self._window.destroy()
                self._window = None
            
            # Cleanup modeler
            if self._modeler:
                self._modeler.shutdown()
                self._modeler = None
            
            # Unregister commands
            try:
                from .commands import unregister_commands
                unregister_commands()
            except:
                pass
            
            logger.info(f"[PhysForm] {self.EXTENSION_NAME} shutdown complete")
            
        except Exception as e:
            logger.error(f"[PhysForm] Error during shutdown: {e}")
    
    def _on_menu_click(self, menu, toggled: bool):
        """Handle menu item click"""
        if toggled:
            self._show_window()
        else:
            self._hide_window()
    
    def _show_window(self):
        """Show the modeler window"""
        if self._window is None:
            try:
                from .ui import ModelerWindow
                self._window = ModelerWindow(
                    title=self.WINDOW_TITLE,
                    modeler=self._modeler,
                    width=380,
                    height=800
                )
                logger.debug("[PhysForm] Window created")
            except Exception as e:
                logger.error(f"[PhysForm] Failed to create window: {e}")
                return
        
        self._window.visible = True
        
        # Update menu toggle state
        if self._menu_entry:
            omni.kit.ui.get_editor_menu().set_value(self.MENU_PATH, True)
    
    def _hide_window(self):
        """Hide the modeler window"""
        if self._window:
            self._window.visible = False
        
        # Update menu toggle state
        if self._menu_entry:
            omni.kit.ui.get_editor_menu().set_value(self.MENU_PATH, False)
    
    def get_window(self) -> Optional[ui.Window]:
        """Get the modeler window instance"""
        return self._window
    
    def get_modeler(self):
        """Get the modeler instance"""
        return self._modeler


# Global extension instance for access from other modules
_extension_instance: Optional[PhysFormBuildingModelerExtension] = None


def get_extension() -> Optional[PhysFormBuildingModelerExtension]:
    """Get the current extension instance"""
    return _extension_instance


def get_modeler():
    """Get the modeler instance from the extension"""
    if _extension_instance:
        return _extension_instance.get_modeler()
    return None

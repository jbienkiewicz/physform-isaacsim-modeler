"""
Selection and manipulation tool for the PhysForm building modeler.

Allows selecting, moving, duplicating, and deleting building elements.
"""

from typing import Optional, Tuple, List, Set, Any
from .tool_base import BaseTool, Keys, Modifiers, MouseButton

try:
    from pxr import Usd, UsdGeom, Gf
    OMNIVERSE_AVAILABLE = True
except ImportError:
    OMNIVERSE_AVAILABLE = False


class SelectTool(BaseTool):
    """
    Selection and manipulation tool.
    
    Features:
    - Click to select single element
    - Shift+click to add/remove from selection
    - Drag to move selected elements
    - Delete key to delete selected
    - Ctrl+D to duplicate
    - Escape to deselect all
    - Box selection (drag from empty space)
    """
    
    # Selection tolerance in screen pixels
    PICK_TOLERANCE = 5.0
    
    # Minimum drag distance to start move (prevents accidental moves)
    MIN_DRAG_DISTANCE = 3.0
    
    def __init__(self, modeler: Any):
        """Initialize the select tool."""
        super().__init__(modeler)
        
        # Selection state
        self._selected_elements: List[Any] = []
        self._hover_element: Optional[Any] = None
        
        # Drag state
        self._drag_start: Optional[Tuple[int, int]] = None  # Screen coords
        self._drag_start_world: Optional[Tuple[float, float, float]] = None
        self._drag_offset: Optional[Tuple[float, float, float]] = None
        self._is_dragging = False
        self._drag_threshold_met = False
        
        # Box selection state
        self._box_selecting = False
        self._box_start: Optional[Tuple[int, int]] = None
        self._box_end: Optional[Tuple[int, int]] = None
        
        # Original positions for undo
        self._original_positions: List[Tuple[float, float, float]] = []
        
        # Clipboard for copy/paste
        self._clipboard: List[Any] = []
    
    @property
    def selected_elements(self) -> List[Any]:
        """Get currently selected elements."""
        return self._selected_elements.copy()
    
    @property
    def selection_count(self) -> int:
        """Get number of selected elements."""
        return len(self._selected_elements)
    
    @property
    def has_selection(self) -> bool:
        """Check if anything is selected."""
        return len(self._selected_elements) > 0
    
    def on_activate(self) -> None:
        """Called when select tool is activated."""
        self._active = True
        # Don't clear selection when activating
    
    def on_deactivate(self) -> None:
        """Called when select tool is deactivated."""
        self._active = False
        self._cancel_drag()
        self._cancel_box_selection()
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - start selection or drag."""
        if button == MouseButton.LEFT:
            # Convert to world position
            world_pos = self.screen_to_world(x, y)
            
            # Try to pick an element at this position
            element = self._pick_element_at(x, y)
            
            if element:
                # Clicked on an element
                shift_held = bool(modifiers & Modifiers.SHIFT)
                
                if shift_held:
                    # Toggle selection
                    if element in self._selected_elements:
                        self._deselect(element)
                    else:
                        self._add_to_selection(element)
                else:
                    # Check if clicking on already-selected element
                    if element not in self._selected_elements:
                        # Replace selection
                        self._clear_selection()
                        self._add_to_selection(element)
                
                # Start potential drag
                if element in self._selected_elements:
                    self._start_drag(x, y, world_pos)
            else:
                # Clicked on empty space
                shift_held = bool(modifiers & Modifiers.SHIFT)
                
                if not shift_held:
                    # Clear selection
                    self._clear_selection()
                
                # Start box selection
                self._start_box_selection(x, y)
            
            return True
        
        elif button == MouseButton.RIGHT:
            # Right-click - cancel current operation or show context menu
            if self._is_dragging:
                self._cancel_drag()
                return True
            elif self._box_selecting:
                self._cancel_box_selection()
                return True
        
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update drag or hover."""
        if self._is_dragging and self._drag_start:
            # Check if we've exceeded drag threshold
            if not self._drag_threshold_met:
                dx = x - self._drag_start[0]
                dy = y - self._drag_start[1]
                if (dx * dx + dy * dy) >= self.MIN_DRAG_DISTANCE * self.MIN_DRAG_DISTANCE:
                    self._drag_threshold_met = True
                    self._store_original_positions()
            
            if self._drag_threshold_met:
                # Update drag
                world_pos = self.screen_to_world(x, y)
                if world_pos:
                    self._update_drag(world_pos, modifiers)
            
            return True
        
        elif self._box_selecting and self._box_start:
            # Update box selection
            self._box_end = (x, y)
            self._update_box_selection_preview()
            return True
        
        else:
            # Update hover
            element = self._pick_element_at(x, y)
            if element != self._hover_element:
                self._hover_element = element
                self._update_hover_highlight()
        
        return False
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse release - finalize drag or box selection."""
        if button == MouseButton.LEFT:
            if self._is_dragging and self._drag_threshold_met:
                # Finalize drag
                world_pos = self.screen_to_world(x, y)
                if world_pos:
                    self._finalize_drag(world_pos, modifiers)
                return True
            
            elif self._box_selecting:
                # Finalize box selection
                self._box_end = (x, y)
                self._finalize_box_selection(modifiers)
                return True
            
            # Clean up drag state
            self._cancel_drag()
        
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Handle key press - delete, duplicate, etc."""
        if key == Keys.DELETE or key == Keys.BACKSPACE:
            if self.has_selection:
                self._delete_selected()
                return True
        
        elif key == Keys.ESCAPE:
            if self._is_dragging:
                self._cancel_drag()
                return True
            elif self._box_selecting:
                self._cancel_box_selection()
                return True
            elif self.has_selection:
                self._clear_selection()
                return True
        
        elif key == ord('D') and (modifiers & Modifiers.CTRL):
            # Ctrl+D - Duplicate
            if self.has_selection:
                self._duplicate_selected()
                return True
        
        elif key == ord('C') and (modifiers & Modifiers.CTRL):
            # Ctrl+C - Copy
            if self.has_selection:
                self._copy_selected()
                return True
        
        elif key == ord('V') and (modifiers & Modifiers.CTRL):
            # Ctrl+V - Paste
            if self._clipboard:
                self._paste()
                return True
        
        elif key == ord('A') and (modifiers & Modifiers.CTRL):
            # Ctrl+A - Select all
            self._select_all()
            return True
        
        return False
    
    # Selection management
    
    def _add_to_selection(self, element: Any) -> None:
        """Add an element to the selection."""
        if element not in self._selected_elements:
            self._selected_elements.append(element)
            self._update_selection_highlight(element, True)
            self._notify_selection_changed()
    
    def _deselect(self, element: Any) -> None:
        """Remove an element from the selection."""
        if element in self._selected_elements:
            self._selected_elements.remove(element)
            self._update_selection_highlight(element, False)
            self._notify_selection_changed()
    
    def _clear_selection(self) -> None:
        """Clear all selection."""
        for element in self._selected_elements:
            self._update_selection_highlight(element, False)
        self._selected_elements.clear()
        self._notify_selection_changed()
    
    def _select_all(self) -> None:
        """Select all selectable elements."""
        if self._modeler and hasattr(self._modeler, 'get_all_elements'):
            elements = self._modeler.get_all_elements()
            for element in elements:
                self._add_to_selection(element)
    
    def select(self, elements: List[Any], add: bool = False) -> None:
        """
        Programmatically select elements.
        
        Args:
            elements: Elements to select
            add: If True, add to existing selection. If False, replace.
        """
        if not add:
            self._clear_selection()
        
        for element in elements:
            self._add_to_selection(element)
    
    def _update_selection_highlight(self, element: Any, selected: bool) -> None:
        """Update visual highlight on an element."""
        if hasattr(element, 'set_selected'):
            element.set_selected(selected)
        
        # If using USD, could also set selection attributes
        if hasattr(element, 'prim_path') and self._modeler and self._modeler.stage:
            # Could use omni.kit.selection or custom highlighting
            pass
    
    def _update_hover_highlight(self) -> None:
        """Update hover highlight."""
        # Could show a subtle highlight on hovered element
        pass
    
    def _notify_selection_changed(self) -> None:
        """Notify the modeler that selection has changed."""
        if self._modeler and hasattr(self._modeler, 'on_selection_changed'):
            self._modeler.on_selection_changed(self._selected_elements)
    
    # Picking
    
    def _pick_element_at(self, x: int, y: int) -> Optional[Any]:
        """
        Pick an element at the given screen coordinates.
        
        Uses ray casting to find the element under the cursor.
        """
        if not self._modeler:
            return None
        
        # Get all pickable elements
        if not hasattr(self._modeler, 'get_all_elements'):
            return None
        
        elements = self._modeler.get_all_elements()
        
        # Convert screen to world ray
        world_pos = self.screen_to_world(x, y)
        if not world_pos:
            return None
        
        # Find closest element
        closest_element = None
        closest_distance = float('inf')
        
        for element in elements:
            distance = self._distance_to_element(world_pos, element)
            if distance is not None and distance < closest_distance:
                if distance < self._screen_to_world_tolerance():
                    closest_distance = distance
                    closest_element = element
        
        return closest_element
    
    def _distance_to_element(
        self,
        pos: Tuple[float, float, float],
        element: Any
    ) -> Optional[float]:
        """Calculate distance from a point to an element."""
        # Handle different element types
        if hasattr(element, 'start_point') and hasattr(element, 'end_point'):
            # Line-like element (wall)
            return self._distance_to_line_segment(
                pos, element.start_point, element.end_point
            )
        elif hasattr(element, 'center'):
            # Point-like element
            return self._distance_2d(pos, element.center)
        elif hasattr(element, 'bounds'):
            # Bounded element
            return self._distance_to_bounds(pos, element.bounds)
        
        return None
    
    def _distance_to_line_segment(
        self,
        point: Tuple[float, float, float],
        start: Tuple[float, float, float],
        end: Tuple[float, float, float]
    ) -> float:
        """Calculate distance from point to line segment (2D)."""
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        
        len_sq = dx * dx + dy * dy
        if len_sq < 1e-10:
            return self._distance_2d(point, start)
        
        # Projection parameter
        t = max(0, min(1, (
            (point[0] - start[0]) * dx + (point[1] - start[1]) * dy
        ) / len_sq))
        
        # Closest point on segment
        closest = (start[0] + t * dx, start[1] + t * dy, point[2])
        
        return self._distance_2d(point, closest)
    
    def _distance_to_bounds(
        self,
        point: Tuple[float, float, float],
        bounds: Tuple[Tuple[float, float, float], Tuple[float, float, float]]
    ) -> float:
        """Calculate distance from point to bounding box (2D)."""
        min_p, max_p = bounds
        
        # Clamp point to box
        closest_x = max(min_p[0], min(point[0], max_p[0]))
        closest_y = max(min_p[1], min(point[1], max_p[1]))
        
        return self._distance_2d(point, (closest_x, closest_y, point[2]))
    
    def _screen_to_world_tolerance(self) -> float:
        """Get pick tolerance in world units (based on screen tolerance and zoom)."""
        # Approximate conversion from screen pixels to world units
        # This should ideally use actual viewport zoom
        return self.PICK_TOLERANCE * 0.05  # Rough approximation
    
    # Drag operations
    
    def _start_drag(
        self,
        x: int,
        y: int,
        world_pos: Optional[Tuple[float, float, float]]
    ) -> None:
        """Start a drag operation."""
        self._drag_start = (x, y)
        self._drag_start_world = world_pos
        self._is_dragging = True
        self._drag_threshold_met = False
    
    def _store_original_positions(self) -> None:
        """Store original positions for undo."""
        self._original_positions.clear()
        for element in self._selected_elements:
            if hasattr(element, 'position'):
                self._original_positions.append(element.position)
            elif hasattr(element, 'start_point'):
                self._original_positions.append(element.start_point)
    
    def _update_drag(
        self,
        world_pos: Tuple[float, float, float],
        modifiers: int
    ) -> None:
        """Update drag - move selected elements."""
        if not self._drag_start_world:
            return
        
        # Calculate delta
        delta = (
            world_pos[0] - self._drag_start_world[0],
            world_pos[1] - self._drag_start_world[1],
            0.0  # Keep Z constant for now
        )
        
        # Snap delta if grid enabled
        snapped_delta = self.snap_to_grid(delta)
        
        # Constrain to axis if shift held
        if modifiers & Modifiers.SHIFT:
            if abs(snapped_delta[0]) >= abs(snapped_delta[1]):
                snapped_delta = (snapped_delta[0], 0.0, 0.0)
            else:
                snapped_delta = (0.0, snapped_delta[1], 0.0)
        
        # Move selected elements
        for i, element in enumerate(self._selected_elements):
            if i < len(self._original_positions):
                orig = self._original_positions[i]
                new_pos = (
                    orig[0] + snapped_delta[0],
                    orig[1] + snapped_delta[1],
                    orig[2] + snapped_delta[2]
                )
                self._move_element_to(element, new_pos)
    
    def _finalize_drag(
        self,
        world_pos: Tuple[float, float, float],
        modifiers: int
    ) -> None:
        """Finalize drag operation."""
        # Final position update
        self._update_drag(world_pos, modifiers)
        
        # Notify modeler of position changes
        if self._modeler and hasattr(self._modeler, 'on_elements_moved'):
            self._modeler.on_elements_moved(self._selected_elements)
        
        self._cancel_drag()
    
    def _cancel_drag(self) -> None:
        """Cancel drag and restore original positions."""
        if self._is_dragging and self._drag_threshold_met:
            # Restore original positions
            for i, element in enumerate(self._selected_elements):
                if i < len(self._original_positions):
                    self._move_element_to(element, self._original_positions[i])
        
        self._drag_start = None
        self._drag_start_world = None
        self._drag_offset = None
        self._is_dragging = False
        self._drag_threshold_met = False
        self._original_positions.clear()
    
    def _move_element_to(
        self,
        element: Any,
        position: Tuple[float, float, float]
    ) -> None:
        """Move an element to a new position."""
        if hasattr(element, 'move_to'):
            element.move_to(position)
        elif hasattr(element, 'position'):
            element.position = position
        # Could also handle USD transforms directly
    
    # Box selection
    
    def _start_box_selection(self, x: int, y: int) -> None:
        """Start box selection."""
        self._box_selecting = True
        self._box_start = (x, y)
        self._box_end = (x, y)
    
    def _update_box_selection_preview(self) -> None:
        """Update box selection preview rectangle."""
        # Could draw a selection rectangle overlay
        pass
    
    def _finalize_box_selection(self, modifiers: int) -> None:
        """Finalize box selection - select all elements in box."""
        if not self._box_start or not self._box_end:
            self._cancel_box_selection()
            return
        
        # Get box bounds
        min_x = min(self._box_start[0], self._box_end[0])
        max_x = max(self._box_start[0], self._box_end[0])
        min_y = min(self._box_start[1], self._box_end[1])
        max_y = max(self._box_start[1], self._box_end[1])
        
        # Only select if box has some size
        if max_x - min_x < 3 or max_y - min_y < 3:
            self._cancel_box_selection()
            return
        
        # Convert corners to world
        world_min = self.screen_to_world(min_x, max_y)  # Note: Y is flipped
        world_max = self.screen_to_world(max_x, min_y)
        
        if not world_min or not world_max:
            self._cancel_box_selection()
            return
        
        # Find elements in box
        if self._modeler and hasattr(self._modeler, 'get_all_elements'):
            elements = self._modeler.get_all_elements()
            
            shift_held = bool(modifiers & Modifiers.SHIFT)
            if not shift_held:
                self._clear_selection()
            
            for element in elements:
                if self._element_in_box(element, world_min, world_max):
                    self._add_to_selection(element)
        
        self._cancel_box_selection()
    
    def _element_in_box(
        self,
        element: Any,
        box_min: Tuple[float, float, float],
        box_max: Tuple[float, float, float]
    ) -> bool:
        """Check if element is inside selection box."""
        # Get element bounds or position
        if hasattr(element, 'bounds'):
            elem_min, elem_max = element.bounds
            # Check for intersection
            return not (
                elem_max[0] < box_min[0] or elem_min[0] > box_max[0] or
                elem_max[1] < box_min[1] or elem_min[1] > box_max[1]
            )
        elif hasattr(element, 'center'):
            center = element.center
            return (
                box_min[0] <= center[0] <= box_max[0] and
                box_min[1] <= center[1] <= box_max[1]
            )
        elif hasattr(element, 'start_point') and hasattr(element, 'end_point'):
            # Wall - check if either endpoint is in box, or line intersects box
            start = element.start_point
            end = element.end_point
            in_box = lambda p: box_min[0] <= p[0] <= box_max[0] and box_min[1] <= p[1] <= box_max[1]
            return in_box(start) or in_box(end)
        
        return False
    
    def _cancel_box_selection(self) -> None:
        """Cancel box selection."""
        self._box_selecting = False
        self._box_start = None
        self._box_end = None
        # Clear preview
    
    # Operations on selection
    
    def _delete_selected(self) -> None:
        """Delete selected elements."""
        if not self._modeler:
            return
        
        elements_to_delete = self._selected_elements.copy()
        self._clear_selection()
        
        if hasattr(self._modeler, 'delete_elements'):
            self._modeler.delete_elements(elements_to_delete)
        else:
            for element in elements_to_delete:
                if hasattr(element, 'delete'):
                    element.delete()
    
    def _duplicate_selected(self) -> None:
        """Duplicate selected elements."""
        if not self._modeler:
            return
        
        duplicates = []
        
        if hasattr(self._modeler, 'duplicate_elements'):
            duplicates = self._modeler.duplicate_elements(self._selected_elements)
        else:
            for element in self._selected_elements:
                if hasattr(element, 'duplicate'):
                    dup = element.duplicate()
                    if dup:
                        # Offset duplicate slightly
                        if hasattr(dup, 'move_by'):
                            dup.move_by((0.5, 0.5, 0))
                        duplicates.append(dup)
        
        # Select the duplicates
        if duplicates:
            self._clear_selection()
            for dup in duplicates:
                self._add_to_selection(dup)
    
    def _copy_selected(self) -> None:
        """Copy selected elements to clipboard."""
        self._clipboard = self._selected_elements.copy()
    
    def _paste(self) -> None:
        """Paste elements from clipboard."""
        if not self._clipboard or not self._modeler:
            return
        
        pasted = []
        
        if hasattr(self._modeler, 'duplicate_elements'):
            pasted = self._modeler.duplicate_elements(self._clipboard)
        
        if pasted:
            self._clear_selection()
            for element in pasted:
                self._add_to_selection(element)
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        count = len(self._selected_elements)
        if count == 0:
            return "Select: Click to select, Shift+Click to add, drag to box select"
        elif count == 1:
            return "1 element selected. Drag to move, Delete to remove, Ctrl+D to duplicate"
        else:
            return f"{count} elements selected. Drag to move, Delete to remove, Ctrl+D to duplicate"
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return """Select Tool

Click: Select element
Shift+Click: Add/remove from selection
Drag: Move selected elements
Box drag: Select multiple elements

Keyboard:
- Delete/Backspace: Delete selected
- Ctrl+D: Duplicate selected
- Ctrl+C: Copy selected
- Ctrl+V: Paste
- Ctrl+A: Select all
- Escape: Deselect all or cancel operation
- Shift (while dragging): Constrain to axis
"""

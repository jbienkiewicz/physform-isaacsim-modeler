"""
Stair drawing tool for the PhysForm building modeler.

Allows drawing stairs between floors.
"""

from typing import Optional, Tuple, List, Any, Dict
from .tool_base import BaseTool, Keys, Modifiers, MouseButton
import math


class StairTool(BaseTool):
    """
    Stair drawing tool.
    
    Draw stairs by clicking start and end points.
    
    Features:
    - Multiple stair types (straight, L, U, spiral)
    - Automatic riser/tread calculation
    - Code compliance checking
    - Landing generation
    - Multi-floor support
    """
    
    # Stair code requirements (typical building codes)
    CODE_REQUIREMENTS = {
        'min_tread_depth': 0.254,    # 10 inches
        'max_riser_height': 0.178,   # 7 inches  
        'min_riser_height': 0.102,   # 4 inches
        'min_width': 0.914,          # 36 inches
        'min_headroom': 2.032,       # 80 inches (6'8")
        'max_flight_rise': 3.658,    # 12 feet (need landing)
    }
    
    # Stair type presets
    STAIR_TYPES = {
        'straight': {
            'turns': 0,
            'description': 'Straight run'
        },
        'L': {
            'turns': 1,
            'description': '90° turn with landing'
        },
        'U': {
            'turns': 2,
            'description': '180° turn (switchback)'
        },
        'spiral': {
            'turns': -1,  # Continuous
            'description': 'Spiral staircase'
        },
        'winder': {
            'turns': 1,
            'description': '90° turn with winder treads'
        },
    }
    
    def __init__(self, modeler: Any):
        """Initialize the stair tool."""
        super().__init__(modeler)
        
        # Stair parameters
        self._stair_type = "straight"
        self._width = 1.0  # meters
        self._tread_depth = 0.28  # meters
        self._riser_height = 0.175  # meters (will be calculated)
        
        # Floor settings
        self._start_floor = 0
        self._end_floor = 1
        
        # Drawing state
        self._start_point: Optional[Tuple[float, float, float]] = None
        self._end_point: Optional[Tuple[float, float, float]] = None
        self._direction: Optional[float] = None  # Angle in radians
        
        # Calculated stair data
        self._num_risers = 0
        self._actual_riser_height = 0.0
        self._run_length = 0.0
        self._is_code_compliant = True
    
    @property
    def stair_type(self) -> str:
        """Get stair type."""
        return self._stair_type
    
    @stair_type.setter
    def stair_type(self, stype: str) -> None:
        """Set stair type."""
        if stype in self.STAIR_TYPES:
            self._stair_type = stype
    
    @property
    def width(self) -> float:
        """Get stair width."""
        return self._width
    
    @width.setter
    def width(self, w: float) -> None:
        """Set stair width."""
        self._width = max(0.6, min(3.0, w))
    
    @property
    def start_floor(self) -> int:
        """Get starting floor."""
        return self._start_floor
    
    @start_floor.setter
    def start_floor(self, floor: int) -> None:
        """Set starting floor."""
        self._start_floor = max(0, floor)
        if self._end_floor <= self._start_floor:
            self._end_floor = self._start_floor + 1
    
    @property
    def end_floor(self) -> int:
        """Get ending floor."""
        return self._end_floor
    
    @end_floor.setter
    def end_floor(self, floor: int) -> None:
        """Set ending floor."""
        self._end_floor = floor
        if self._end_floor <= self._start_floor:
            self._end_floor = self._start_floor + 1
    
    def on_activate(self) -> None:
        """Called when stair tool is activated."""
        self._active = True
        self._reset_state()
    
    def on_deactivate(self) -> None:
        """Called when stair tool is deactivated."""
        self._active = False
        self._reset_state()
        self.clear_preview()
    
    def _reset_state(self) -> None:
        """Reset tool state."""
        self._start_point = None
        self._end_point = None
        self._direction = None
    
    def on_mouse_pressed(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse press - set stair points."""
        if button == MouseButton.LEFT:
            # Calculate Z based on current floor being set
            if self._start_point is None:
                plane_z = self._start_floor * self._floor_height
            else:
                plane_z = self._start_point[2]  # Keep on same plane
            
            world_pos = self.screen_to_world(x, y, plane_z=plane_z)
            if not world_pos:
                return False
            
            snapped = self.snap_to_grid(world_pos)
            
            # Apply orthogonal constraint if shift held
            if (modifiers & Modifiers.SHIFT) and self._start_point:
                snapped = self.constrain_orthogonal(self._start_point, snapped)
            
            if self._start_point is None:
                # Set start point
                self._start_point = snapped
            else:
                # Set end point and create stair
                self._end_point = snapped
                
                # Calculate stair direction
                dx = self._end_point[0] - self._start_point[0]
                dy = self._end_point[1] - self._start_point[1]
                self._direction = math.atan2(dy, dx)
                
                # Calculate stair parameters
                self._calculate_stair_params()
                
                if self._validate_stair():
                    self._create_stair()
                    self._reset_state()
                else:
                    # Show warning but allow anyway?
                    self._create_stair()
                    self._reset_state()
            
            return True
        
        elif button == MouseButton.RIGHT:
            # Cancel
            self._reset_state()
            self.clear_preview()
            return True
        
        return False
    
    def on_mouse_moved(self, x: int, y: int, modifiers: int) -> bool:
        """Handle mouse move - update preview."""
        if self._start_point is None:
            return False
        
        world_pos = self.screen_to_world(x, y, plane_z=self._start_point[2])
        if not world_pos:
            return False
        
        snapped = self.snap_to_grid(world_pos)
        
        # Apply orthogonal constraint if shift held
        if modifiers & Modifiers.SHIFT:
            snapped = self.constrain_orthogonal(self._start_point, snapped)
        
        self._end_point = snapped
        
        # Calculate direction
        dx = self._end_point[0] - self._start_point[0]
        dy = self._end_point[1] - self._start_point[1]
        self._direction = math.atan2(dy, dx)
        
        # Calculate stair parameters
        self._calculate_stair_params()
        
        # Update preview
        self._update_preview()
        
        return True
    
    def on_mouse_released(self, x: int, y: int, button: int, modifiers: int) -> bool:
        """Handle mouse release."""
        return False
    
    def on_key_pressed(self, key: int, modifiers: int) -> bool:
        """Handle key press."""
        if key == Keys.ESCAPE:
            self._reset_state()
            self.clear_preview()
            return True
        
        elif key == ord('T'):
            # Cycle stair type
            types = list(self.STAIR_TYPES.keys())
            idx = types.index(self._stair_type)
            self._stair_type = types[(idx + 1) % len(types)]
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_UP:
            # Next floor up
            self.end_floor = self._end_floor + 1
            self._calculate_stair_params()
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_DOWN:
            # Floor down (but stay above start)
            if self._end_floor > self._start_floor + 1:
                self.end_floor = self._end_floor - 1
                self._calculate_stair_params()
                self._update_preview()
            return True
        
        elif key == Keys.ARROW_RIGHT:
            # Increase width
            self.width = self._width + 0.1
            self._update_preview()
            return True
        
        elif key == Keys.ARROW_LEFT:
            # Decrease width
            self.width = self._width - 0.1
            self._update_preview()
            return True
        
        return False
    
    def _calculate_stair_params(self) -> None:
        """Calculate stair parameters based on points and floor heights."""
        if not self._start_point or not self._end_point:
            return
        
        # Total rise
        start_z = self._start_floor * self._floor_height
        end_z = self._end_floor * self._floor_height
        total_rise = end_z - start_z
        
        # Calculate number of risers (aim for ideal height)
        ideal_riser = 0.175  # 17.5 cm ideal
        self._num_risers = round(total_rise / ideal_riser)
        self._num_risers = max(3, self._num_risers)  # At least 3 steps
        
        # Actual riser height
        self._actual_riser_height = total_rise / self._num_risers
        
        # Run length (horizontal distance)
        dx = self._end_point[0] - self._start_point[0]
        dy = self._end_point[1] - self._start_point[1]
        self._run_length = math.sqrt(dx * dx + dy * dy)
        
        # Calculate tread depth from run
        num_treads = self._num_risers - 1  # One less tread than risers
        if num_treads > 0:
            self._tread_depth = self._run_length / num_treads
        
        # Check code compliance
        self._is_code_compliant = self._check_code_compliance()
    
    def _check_code_compliance(self) -> bool:
        """Check if stair meets building code requirements."""
        code = self.CODE_REQUIREMENTS
        
        issues = []
        
        if self._actual_riser_height > code['max_riser_height']:
            issues.append(f"Riser too high ({self._actual_riser_height*100:.1f}cm > {code['max_riser_height']*100:.1f}cm)")
        
        if self._actual_riser_height < code['min_riser_height']:
            issues.append(f"Riser too low ({self._actual_riser_height*100:.1f}cm < {code['min_riser_height']*100:.1f}cm)")
        
        if self._tread_depth < code['min_tread_depth']:
            issues.append(f"Tread too shallow ({self._tread_depth*100:.1f}cm < {code['min_tread_depth']*100:.1f}cm)")
        
        if self._width < code['min_width']:
            issues.append(f"Stair too narrow ({self._width*100:.1f}cm < {code['min_width']*100:.1f}cm)")
        
        # Store issues for display
        self._compliance_issues = issues
        
        return len(issues) == 0
    
    def _validate_stair(self) -> bool:
        """Validate stair can be created."""
        if not self._start_point or not self._end_point:
            return False
        
        # Check minimum run length
        if self._run_length < 0.5:
            return False
        
        # Check minimum rise
        total_rise = (self._end_floor - self._start_floor) * self._floor_height
        if total_rise < 0.3:
            return False
        
        return True
    
    def _create_stair(self) -> Optional[Any]:
        """Create the stair."""
        if not self._modeler:
            return None
        
        stair_params = {
            'start_point': self._start_point,
            'end_point': self._end_point,
            'direction': self._direction,
            'stair_type': self._stair_type,
            'width': self._width,
            'start_floor': self._start_floor,
            'end_floor': self._end_floor,
            'num_risers': self._num_risers,
            'riser_height': self._actual_riser_height,
            'tread_depth': self._tread_depth,
            'run_length': self._run_length,
            'is_code_compliant': self._is_code_compliant,
        }
        
        # Create stair through modeler
        if hasattr(self._modeler, 'create_stair'):
            stair = self._modeler.create_stair(**stair_params)
            return stair
        
        # Fallback - create stair data object
        return type('Stair', (), stair_params)()
    
    def _update_preview(self) -> None:
        """Update stair preview."""
        self.clear_preview()
        
        if not self._preview_manager or not self._start_point or not self._end_point:
            return
        
        start_z = self._start_floor * self._floor_height
        end_z = self._end_floor * self._floor_height
        
        # Create stair preview
        self._preview_manager.create_preview(
            "stair",
            start=self._start_point,
            end=self._end_point,
            width=self._width,
            start_z=start_z,
            end_z=end_z,
            valid=self._is_code_compliant
        )
        
        # Show start/end markers
        self._preview_manager.create_preview(
            "point",
            position=self._start_point,
            size=0.08,
            color_key="highlight"
        )
        
        self._preview_manager.create_preview(
            "point",
            position=(self._end_point[0], self._end_point[1], end_z),
            size=0.08,
            color_key="highlight"
        )
    
    def get_status_text(self) -> str:
        """Get status bar text."""
        if self._start_point is None:
            return f"Stair ({self._stair_type}): Click to set start point"
        else:
            compliance = "✓" if self._is_code_compliant else "⚠️"
            return (
                f"Stair: {self._num_risers} risers @ {self._actual_riser_height*100:.1f}cm, "
                f"tread {self._tread_depth*100:.1f}cm {compliance}"
            )
    
    def get_help_text(self) -> str:
        """Get help text for this tool."""
        return """Stair Tool

Click: Set start point
Click again: Set end point and create stair

Keyboard:
- T: Cycle stair type (straight, L, U, spiral)
- Up/Down arrows: Adjust end floor
- Left/Right arrows: Adjust width
- Shift: Constrain to orthogonal

Right-click: Cancel
Escape: Cancel

Stair will show warning if not code-compliant.
"""
    
    def set_floors(self, start_floor: int, end_floor: int) -> None:
        """Set start and end floors."""
        self._start_floor = max(0, start_floor)
        self._end_floor = end_floor
        if self._end_floor <= self._start_floor:
            self._end_floor = self._start_floor + 1

# PhysForm Building Modeler User Guide

Complete guide to using the PhysForm Building Modeler in NVIDIA Isaac Sim.

## Table of Contents
1. [Interface Overview](#interface-overview)
2. [Drawing Tools](#drawing-tools)
3. [Materials](#materials)
4. [Export Options](#export-options)
5. [Advanced Features](#advanced-features)

## Interface Overview

### Main Window Components

```
┌─────────────────────────────────────┐
│  PhysForm Building Modeler    [─][×]│
├─────────────────────────────────────┤
│ [V][W][R][D][O][F]  Tools          │
├─────────────────────────────────────┤
│                                     │
│  Properties Panel                   │
│  ├─ Selection Info                  │
│  ├─ Dimensions                      │
│  ├─ Material                        │
│  └─ Physics Preview                 │
│                                     │
├─────────────────────────────────────┤
│                                     │
│  Layers Panel                       │
│  ├─ Floor 1 (Ground)               │
│  ├─ Floor 2                        │
│  └─ [+] Add Floor                  │
│                                     │
├─────────────────────────────────────┤
│ Grid: 1.0m │ Pos: (0.0, 0.0)       │
└─────────────────────────────────────┘
```

## Drawing Tools

### Wall Tool (W)

**Basic Wall Drawing:**
1. Press `W` or click wall icon
2. Click for start point
3. Move and click for end point
4. Continue clicking to chain walls
5. Press `Escape` to finish

**Options:**
- **Chain Mode**: Keep adding connected walls
- **Orthogonal** (Shift): Lock to 90° angles
- **Height**: Default 2.8m (adjustable in Properties)
- **Thickness**: Default 0.2m (adjustable)

### Room Tool (R)

**Auto-detect Room:**
1. Draw enclosing walls first
2. Select Room Tool
3. Click inside enclosed area
4. Room boundary auto-detected

**Manual Room:**
1. Select Room Tool
2. Click corners to define boundary
3. Double-click to close polygon

### Opening Tools (D, O)

**Place Door:**
1. Select Door Tool (D)
2. Click on wall segment
3. Adjust position with drag
4. Set dimensions in Properties

**Place Window:**
1. Select Window Tool (O)
2. Click on wall segment
3. Adjust height from floor (sill height)
4. Set dimensions in Properties

### Floor Tool (F)

**Add Floor:**
1. Select Floor Tool
2. Click [+] in Layers panel
3. Set floor height
4. New floor becomes active

**Navigate Floors:**
- Click floor name to activate
- Use visibility toggles to show/hide
- Ground floor is always Floor 1

## Materials

### Material Categories

| Category | Count | Use Case |
|----------|-------|----------|
| Masonry | 6 | Exterior walls, foundations |
| Drywall | 3 | Interior partitions |
| Glass | 4 | Windows, glass walls |
| Wood | 4 | Framing, finish |
| Metal | 3 | Structure, doors |
| Insulation | 4 | Thermal envelope |
| Flooring | 10 | Floor finishes |
| Ceiling | 3 | Ceiling systems |
| Doors | 4 | Door assemblies |
| Special | 6 | RF shielding, acoustic |

### Physics Properties

Each material includes validated properties:

**RF Properties (ITU-R P.2040):**
- `permittivity`: Relative permittivity (εr)
- `conductivity`: Electrical conductivity (S/m)
- `penetration_loss_db`: RF penetration loss (dB)

**Thermal Properties (ASHRAE):**
- `thermal_conductivity`: W/(m·K)
- `thermal_resistance`: R-value (m²·K/W)
- `specific_heat`: J/(kg·K)

**Acoustic Properties:**
- `absorption_nrc`: Noise Reduction Coefficient (0-1)

**Physical Properties:**
- `density`: kg/m³
- `friction_static`: Static friction coefficient
- `friction_dynamic`: Dynamic friction coefficient

### Assigning Materials

1. Select element (wall, floor, room)
2. Click material dropdown in Properties
3. Browse by category or search
4. Preview shows physics values
5. Click to apply

## Export Options

### USD Export

Creates OpenUSD file with physics metadata:

```python
# Physics attributes in USD
physform:material_name = "concrete"
physform:permittivity = 5.31
physform:conductivity = 0.0038
physform:penetration_loss_db = 23.0
physform:thermal_conductivity = 1.4
physform:thermal_resistance = 0.1
physform:specific_heat = 880.0
physform:absorption_nrc = 0.02
physform:density = 2300.0
physform:friction_static = 0.6
physform:friction_dynamic = 0.4
```

**Export Settings:**
- Include physics data: ✓
- Include materials: ✓
- Up axis: Z (default)
- Units: Meters

### Voxel Export

Creates HDF5 file for ML training:

```python
# Voxel data structure
{
    "geometry": [H, W, D, 1],      # Occupancy
    "physics": [H, W, D, 10],      # 10 physics channels
    "metadata": {
        "resolution": 0.125,
        "bounds": [min_x, min_y, min_z, max_x, max_y, max_z],
        "channels": ["permittivity", "conductivity", ...]
    }
}
```

## Advanced Features

### Snap System

- **Grid Snap**: Snap to grid intersections
- **Point Snap**: Snap to wall endpoints
- **Edge Snap**: Snap along wall edges
- **Midpoint Snap**: Snap to segment midpoints

Toggle snaps with `S` key.

### Undo/Redo

Full undo/redo support:
- `Ctrl+Z`: Undo last action
- `Ctrl+Shift+Z`: Redo
- Undo stack persists per session

### Multi-Select

- `Ctrl+Click`: Add to selection
- `Shift+Click`: Range select
- `Ctrl+A`: Select all on floor

### Copy/Paste

- `Ctrl+C`: Copy selected
- `Ctrl+V`: Paste at cursor
- Works across floors

## Troubleshooting

**Walls not connecting:**
- Enable snap (S key)
- Zoom in for precision
- Check grid alignment

**Room not detecting:**
- Ensure walls form closed polygon
- Check for small gaps
- Try manual room mode

**Export fails:**
- Check write permissions
- Verify valid file path
- Review validation errors

## Keyboard Reference

| Key | Action |
|-----|--------|
| V | Select Tool |
| W | Wall Tool |
| R | Room Tool |
| D | Door Tool |
| O | Window Tool |
| F | Floor Tool |
| Escape | Cancel/Deselect |
| Delete | Delete Selected |
| Ctrl+Z | Undo |
| Ctrl+Shift+Z | Redo |
| Ctrl+C | Copy |
| Ctrl+V | Paste |
| Ctrl+A | Select All |
| G | Toggle Grid |
| S | Toggle Snap |
| H | Toggle Physics Viz |
| + / - | Zoom |
| Arrow Keys | Pan |

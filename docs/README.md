# PhysForm Building Modeler for Isaac Sim

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](./CHANGELOG.md)
[![Kit](https://img.shields.io/badge/Kit-105.x%20|%20106.x-green.svg)](https://developer.nvidia.com/isaac-sim)
[![License](https://img.shields.io/badge/license-Proprietary-red.svg)](./LICENSE)

An interactive physics-labeled building modeler for NVIDIA Isaac Sim that enables creation of building environments with RF propagation, thermal, and acoustic material properties for robotics simulation.

## 🎯 Overview

PhysForm Building Modeler provides the **missing physics layer** for indoor robotics simulation. Buildings aren't just geometry—they're governed by invisible physics (RF propagation, thermal gradients, acoustics) that current models can't see.

**Key Value:** Robots trained in PhysForm environments develop physics-appropriate behaviors because the training data encodes real-world material properties from ASHRAE, ITU-R, and ASTM standards.

## ✨ Features

### Interactive Building Tools
- **Wall Drawing** - Click-to-place walls with automatic snapping and chaining
- **Room Creation** - Define rooms by boundary or wall enclosure
- **Floor Management** - Multi-story buildings with per-floor control
- **Openings** - Place doors and windows on walls
- **Stairs** - Connect floors with configurable staircases

### Physics-Labeled Materials
- **45+ Materials** with complete physics properties
- **11 Physics Channels:**
  - RF: permittivity, conductivity, penetration loss
  - Thermal: conductivity, resistance, specific heat
  - Acoustic: absorption NRC
  - Structural: density, friction (static/dynamic)
  
### Real-Time Visualization
- RF propagation heatmaps
- Thermal gradient overlays
- Acoustic absorption indicators

### Export Options
- USD with `physform:` physics namespace
- Voxelized training data (HDF5)
- Isaac Sim-ready scenes

## 📦 Installation

### Isaac Sim Extension Manager
1. Open Isaac Sim
2. Go to **Window → Extensions**
3. Search for "PhysForm Building Modeler"
4. Click **Enable**

### Manual Installation
```bash
# Clone to Isaac Sim extensions directory
cd ~/.local/share/ov/pkg/isaac-sim-*/extsUser/
git clone https://github.com/physform/building-modeler physform.building.modeler

# Or copy the extension folder
cp -r physform-isaacsim-modeler ~/.local/share/ov/pkg/isaac-sim-*/extsUser/physform.building.modeler
```

## 🚀 Quick Start

1. **Enable Extension** via Window → Extensions → PhysForm Building Modeler
2. **Open Modeler** via Window → PhysForm → Building Modeler
3. **Select Wall Tool** (W key)
4. **Click-drag** to draw walls in the viewport
5. **Select materials** from the Properties panel
6. **Export** via File → Export Building

### Keyboard Shortcuts
| Key | Action |
|-----|--------|
| V | Select Tool |
| W | Wall Tool |
| R | Room Tool |
| D | Door Tool |
| O | Window Tool |
| F | Floor Tool |
| Escape | Cancel / Deselect |
| Delete | Delete Selected |
| Ctrl+Z | Undo |
| Ctrl+Shift+Z | Redo |
| G | Toggle Grid |
| S | Toggle Snap |

## 🏗️ Material Library

### Categories
| Category | Materials | Key Properties |
|----------|-----------|----------------|
| Masonry | concrete, brick, stone | High density, RF blocking |
| Drywall | standard, fire-rated | Common interior walls |
| Glass | single, double, triple | RF transparent, thermal variable |
| Wood | softwood, hardwood, plywood | Moderate RF, good acoustic |
| Metal | steel, aluminum | RF reflective, high thermal |
| Insulation | fiberglass, foam, spray | Low thermal conductivity |
| Flooring | carpet, tile, vinyl | Surface friction, acoustic |
| Doors | wood, metal, glass | Openings with specific properties |

### Physics Properties
All materials include validated properties from industry standards:
- **RF:** ITU-R P.2040 building material parameters
- **Thermal:** ASHRAE Fundamentals thermal properties
- **Acoustic:** NRC absorption coefficients
- **Structural:** Material densities, friction coefficients

## 📤 Export Formats

### USD Export
Creates OpenUSD files with physics metadata in the `physform:` namespace:
```
physform:material_name = "concrete"
physform:permittivity = 5.31
physform:conductivity = 0.0038
physform:penetration_loss_db = 23.0
physform:thermal_conductivity = 1.4
physform:density = 2300.0
```

### Voxel Export
Creates HDF5 files for ML training with 11-channel physics voxel grids:
- Resolution: 0.125m (configurable)
- Channels: geometry + 10 physics properties

## 🔧 Configuration

Settings are stored in extension settings and can be modified via:
```python
import carb.settings
settings = carb.settings.get_settings()

# Grid/snap
settings.set("/exts/physform.building.modeler/snap_enabled", True)
settings.set("/exts/physform.building.modeler/snap_size", 0.1)
settings.set("/exts/physform.building.modeler/grid_size", 1.0)

# Defaults
settings.set("/exts/physform.building.modeler/default_wall_height", 2.8)
settings.set("/exts/physform.building.modeler/default_wall_thickness", 0.2)
```

## 📖 Documentation

- [Getting Started Guide](./getting-started.md)
- [User Guide](./user-guide.md)
- [API Reference](./api-reference.md)
- [Changelog](./CHANGELOG.md)

## 🤝 Integration

### With Isaac Sim Robotics
```python
from physform_modeler import get_modeler

modeler = get_modeler()
building = modeler.get_building()

# Access physics data for simulation
for floor in building.floors:
    for room in floor.rooms:
        material = room.get_wall_material()
        rf_loss = material.penetration_loss_db
        # Use in path planning, signal modeling, etc.
```

### With PhysForm Encoder API
Export buildings to feed the PhysForm 3D UNet encoder for physics-aware embeddings.

## 📄 License

Proprietary - Building Physics Studio LLC

## 🔗 Links

- [PhysForm Website](https://physform.ai)
- [Documentation](https://docs.physform.ai)
- [GitHub](https://github.com/physform)
- [Support](mailto:support@physform.ai)

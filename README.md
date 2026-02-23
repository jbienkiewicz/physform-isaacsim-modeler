# PhysForm Building Modeler for Isaac Sim

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](docs/CHANGELOG.md)
[![Kit](https://img.shields.io/badge/Kit-105.x%20%7C%20106.x-green.svg)](https://developer.nvidia.com/isaac-sim)

Interactive physics-labeled building modeler for NVIDIA Isaac Sim. Create building environments with RF propagation, thermal, and acoustic material properties for robotics simulation.

![Preview](data/images/preview.svg)

## Features

- **Interactive Drawing**: Click-to-place walls, rooms, doors, windows
- **45+ Physics Materials**: ASHRAE/ITU-R validated properties
- **11 Physics Channels**: RF, thermal, acoustic, structural
- **Multi-Floor Buildings**: Full building modeling support
- **USD Export**: Physics metadata in `physform:` namespace
- **ML Training**: Voxel export for neural networks

## Quick Start

### Installation

**Option 1: Extension Manager**
1. Open Isaac Sim
2. Window → Extensions
3. Search "PhysForm Building Modeler"
4. Click Enable

**Option 2: Manual**
```bash
cp -r physform-isaacsim-modeler ~/.local/share/ov/pkg/isaac-sim-*/extsUser/physform.building.modeler
```

### Usage

1. Enable extension in Isaac Sim
2. Window → PhysForm → Building Modeler
3. Select Wall Tool (W)
4. Click to draw walls
5. Assign materials in Properties panel
6. Export via File → Export Building

## Keyboard Shortcuts

| Key | Tool |
|-----|------|
| V | Select |
| W | Wall |
| R | Room |
| D | Door |
| O | Window |
| F | Floor |
| G | Toggle Grid |
| S | Toggle Snap |

## Documentation

- [Getting Started](docs/getting-started.md)
- [User Guide](docs/user-guide.md)
- [API Reference](docs/api-reference.md)
- [Changelog](docs/CHANGELOG.md)

## Project Structure

```
physform-isaacsim-modeler/
├── __init__.py          # Package init
├── extension.py         # Kit extension entry point
├── modeler.py           # Main controller
├── commands.py          # Kit commands
├── config/
│   └── extension.toml   # Extension configuration
├── core/                # Data models (Building, Room, Wall)
├── tools/               # Drawing tools
├── ui/                  # UI components
├── materials/           # Material library
├── geometry/            # USD geometry generation
├── export/              # USD/Voxel exporters
├── docs/                # Documentation
├── data/                # Icons, images
└── tests/               # Unit tests
```

## Requirements

- NVIDIA Isaac Sim 2023.1+ (Kit 105.x or 106.x)
- Python 3.10 or 3.11
- GPU with 8GB+ VRAM (recommended)

## License

Proprietary - Building Physics Studio LLC

## Links

- [PhysForm Website](https://physform.ai)
- [Documentation](https://docs.physform.ai)
- [Support](mailto:support@physform.ai)

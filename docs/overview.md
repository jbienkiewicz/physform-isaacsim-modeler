# PhysForm Building Modeler Overview

## What is PhysForm?

PhysForm Building Modeler is an interactive building design tool for NVIDIA Isaac Sim that creates **physics-labeled building environments** for robotics simulation.

## Why Physics-Labeled Buildings?

Traditional building models are just geometry. But real buildings have invisible properties that affect robots:

- **RF Propagation**: Concrete blocks WiFi signals, glass doesn't
- **Thermal Gradients**: HVAC creates temperature variations
- **Acoustics**: Carpet absorbs sound, tile reflects it
- **Surface Friction**: Robots slip on wet tile, grip carpet

PhysForm encodes these properties from industry standards (ASHRAE, ITU-R, ASTM) so robots can learn physics-appropriate behaviors.

## Key Benefits

### For Robotics Engineers
- Pre-labeled environments save weeks of manual material assignment
- Accurate physics enables realistic simulation
- Export directly to Isaac Sim scenes

### For ML/AI Teams
- Generate training data with physics ground truth
- Voxel export for 3D neural networks
- Consistent material properties across datasets

### For Researchers
- Validated against building science standards
- Reproducible environments
- Extensible material library

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Isaac Sim / Kit                       │
├─────────────────────────────────────────────────────────┤
│              PhysForm Building Modeler                   │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐       │
│  │   UI    │ │  Tools  │ │Materials│ │ Export  │       │
│  └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘       │
│       └──────────┼──────────┼──────────┘               │
│              ┌───┴────┐                                 │
│              │  Core  │  (Building, Floor, Room, Wall)  │
│              └───┬────┘                                 │
│                  │                                      │
│              ┌───┴────┐                                 │
│              │Geometry│  (PrimFactory, USD Generation)  │
│              └────────┘                                 │
├─────────────────────────────────────────────────────────┤
│                    OpenUSD / USD                         │
└─────────────────────────────────────────────────────────┘
```

## Physics Channels

PhysForm encodes 11 physics channels:

| Channel | Unit | Source | Use Case |
|---------|------|--------|----------|
| permittivity | εr | ITU-R | RF propagation |
| conductivity | S/m | ITU-R | RF losses |
| penetration_loss | dB | ITU-R | Signal planning |
| thermal_conductivity | W/(m·K) | ASHRAE | HVAC simulation |
| thermal_resistance | m²·K/W | ASHRAE | Insulation |
| specific_heat | J/(kg·K) | ASHRAE | Thermal mass |
| absorption_nrc | 0-1 | - | Acoustics |
| density | kg/m³ | - | Structural |
| friction_static | - | - | Locomotion |
| friction_dynamic | - | - | Locomotion |

## Integration Points

- **Isaac Sim**: Direct extension integration
- **USD**: Physics metadata in `physform:` namespace
- **ROS2**: Export scenes for robot simulation
- **ML Training**: Voxel export for neural networks

## Next Steps

- [Getting Started](./getting-started.md)
- [User Guide](./user-guide.md)
- [API Reference](./api-reference.md)

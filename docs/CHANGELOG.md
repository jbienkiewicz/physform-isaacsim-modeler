# Changelog

All notable changes to PhysForm Building Modeler will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-02-20

### Added
- Initial production release
- Interactive wall drawing with click-to-place and chaining
- Room creation by boundary and wall enclosure
- Multi-floor building support
- Door and window placement on walls
- Stair tool for connecting floors
- 45+ physics-labeled materials with ASHRAE/ITU-R properties
- 11 physics channels (RF, thermal, acoustic, structural)
- Real-time grid and snap system
- Material picker with physics preview
- Properties panel with dimension editing
- Layers panel for floor management
- USD export with `physform:` physics namespace
- Voxel export for ML training (HDF5)
- Undo/redo support
- Keyboard shortcuts for all tools
- Kit 105.x and 106.x compatibility

### Physics Materials
- Masonry: concrete, concrete_block, brick, stone_granite, stone_marble, stucco
- Drywall: drywall, drywall_fire_rated, plaster
- Glass: glass, glass_double, glass_triple, glass_tinted
- Wood: wood_softwood, wood_hardwood, wood_plywood, wood_mdf
- Metal: steel, aluminum, metal_stud
- Insulation: fiberglass, mineral_wool, foam_xps, spray_foam
- Flooring: carpet, vinyl_tile, ceramic_tile, rubber, linoleum, terrazzo, slate, cork, bamboo, epoxy
- Ceiling: acoustic_ceiling_tile, ceiling_gypsum, metal_deck
- Doors: wood_solid, wood_hollow, metal, glass
- Special: air, water, fire_rated_assembly, rf_shielding, acoustic_panel, composite_panel

## [0.9.0] - 2026-02-19

### Added
- Beta release for internal testing
- Core modeler architecture
- Basic wall and room tools
- Material library foundation

### Changed
- Refactored geometry generation for performance

### Fixed
- Wall intersection calculations
- Room boundary detection

## [0.1.0] - 2026-02-11

### Added
- Initial development release
- Project structure
- Basic UI framework

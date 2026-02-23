# Getting Started with PhysForm Building Modeler

This guide will walk you through creating your first physics-labeled building in Isaac Sim.

## Prerequisites

- NVIDIA Isaac Sim 2023.1+ (Kit 105.x or 106.x)
- GPU with 8GB+ VRAM recommended
- PhysForm Building Modeler extension enabled

## Installation

1. Open Isaac Sim
2. Navigate to **Window → Extensions**
3. Search for "PhysForm"
4. Click **Enable** on "PhysForm Building Modeler"

## Creating Your First Building

### Step 1: Open the Modeler

1. Go to **Window → PhysForm → Building Modeler**
2. The modeler panel will appear on the right side

### Step 2: Draw Walls

1. Select the **Wall Tool** (press `W` or click the wall icon)
2. Click in the viewport to place the first wall point
3. Move the cursor and click again for the end point
4. Continue clicking to chain walls together
5. Press `Escape` to finish

**Tips:**
- Hold `Shift` for orthogonal walls (90°)
- The grid helps with alignment (toggle with `G`)
- Snap to grid points (toggle with `S`)

### Step 3: Create a Room

Once you have an enclosed area:

1. Select the **Room Tool** (press `R`)
2. Click inside the enclosed walls
3. The room will be automatically detected
4. Select a room type from the Properties panel

### Step 4: Add Openings

1. Select the **Door Tool** (press `D`) or **Window Tool** (press `O`)
2. Click on a wall segment
3. The opening will be placed at that location
4. Adjust size/position in Properties panel

### Step 5: Assign Materials

1. Select a wall, floor, or room
2. In the Properties panel, click the material dropdown
3. Choose a material (e.g., "concrete", "drywall")
4. Physics properties update automatically

### Step 6: Export

1. Go to **File → Export Building** (or use the Export button)
2. Choose export format:
   - **USD**: Full geometry with physics metadata
   - **Voxels**: ML training data (HDF5)
3. Select output location
4. Click **Export**

## Understanding the Interface

### Tool Panel
Located at the top of the modeler window:
- **Select (V)**: Click to select elements
- **Wall (W)**: Draw walls
- **Room (R)**: Define rooms
- **Door (D)**: Place doors
- **Window (O)**: Place windows
- **Floor (F)**: Add/manage floors

### Properties Panel
Shows properties for selected elements:
- **Dimensions**: Width, height, thickness
- **Material**: Material assignment with physics preview
- **Room Type**: Office, residential, etc.

### Layers Panel
Manage building floors:
- Add/remove floors
- Set floor heights
- Toggle visibility

### Status Bar
Shows current state:
- Grid size
- Cursor position
- Active tool
- Messages

## Keyboard Shortcuts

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
| G | Toggle Grid |
| S | Toggle Snap |

## Next Steps

- Read the [User Guide](./user-guide.md) for advanced features
- Explore the [Material Library](./user-guide.md#materials)
- Check the [API Reference](./api-reference.md) for scripting

## Getting Help

- **Documentation**: https://docs.physform.ai
- **GitHub Issues**: https://github.com/physform/building-modeler/issues
- **Email**: support@physform.ai

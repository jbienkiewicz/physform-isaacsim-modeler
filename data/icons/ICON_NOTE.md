# Extension Icon

The extension icon should be a 256x256 PNG file named `extension_icon.png`.

Current placeholder: `extension_icon.svg` (vector version)

To convert SVG to PNG:
```bash
# Using ImageMagick
convert extension_icon.svg -resize 256x256 extension_icon.png

# Using Inkscape
inkscape extension_icon.svg -w 256 -h 256 -o extension_icon.png
```

## Icon Guidelines
- 256x256 pixels minimum
- PNG format with transparency
- Clear, recognizable at small sizes
- Match Omniverse visual style

# Synthetic Test Fixtures

This directory contains synthetically generated test images for Phase 1 integration testing.
All images are created programmatically and are in the public domain (CC0).

## Image Inventory

### Grayscale Images (512×512)
- `gray_gradient_512.png` - Linear gradient pattern
- `gray_checkerboard_512.png` - Checkerboard pattern (32px squares)
- `gray_circles_512.png` - Concentric circles pattern
- `gray_noise_512.png` - Random noise pattern
- `gray_text_512.png` - Text-like horizontal lines

### Grayscale Images (1920×1080)
- `gray_gradient_1080p.png` - Linear gradient pattern
- `gray_checkerboard_1080p.png` - Checkerboard pattern (64px squares)
- `gray_circles_1080p.png` - Concentric circles pattern

### RGB Images (512×512)
- `rgb_gradient_512.png` - Multi-channel gradient
- `rgb_colorful_512.png` - Four-quadrant color blocks

### RGB Images (1920×1080)
- `rgb_gradient_1080p.png` - Multi-channel gradient

### Watermark Logos
- `watermark_64.png` - 64×64 'W' pattern
- `watermark_128.png` - 128×128 'W' pattern
- `watermark_256.png` - 256×256 'W' pattern

## Licensing

All images are synthetically generated and are in the public domain (CC0).
No copyrighted or proprietary content is included.

## Regeneration

To regenerate all fixtures:

```bash
python tests/test_fixtures_synthetic/generate_fixtures.py
```

## File Sizes

All images are PNG format and under 1MB each:
- 512×512 grayscale: ~50-200 KB
- 1920×1080 grayscale: ~200-800 KB
- RGB images: ~100-500 KB
- Watermarks: ~5-20 KB

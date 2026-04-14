"""Generate synthetic test fixtures for integration tests.

This script creates small test images (<1MB) with various characteristics:
- Grayscale and RGB images
- Various sizes (512², 1080p)
- Different patterns for testing robustness

All images are synthetically generated (public domain).
"""

import numpy as np
from PIL import Image
from pathlib import Path


def create_grayscale_gradient(size: tuple, output_path: Path):
    """Create a grayscale gradient image."""
    height, width = size
    gradient = np.linspace(0, 255, width, dtype=np.uint8)
    img = np.tile(gradient, (height, 1))
    Image.fromarray(img, mode='L').save(output_path)
    print(f"Created: {output_path}")


def create_grayscale_checkerboard(size: tuple, output_path: Path, square_size: int = 32):
    """Create a grayscale checkerboard pattern."""
    height, width = size
    img = np.zeros((height, width), dtype=np.uint8)
    
    for i in range(0, height, square_size):
        for j in range(0, width, square_size):
            if ((i // square_size) + (j // square_size)) % 2 == 0:
                img[i:i+square_size, j:j+square_size] = 255
    
    Image.fromarray(img, mode='L').save(output_path)
    print(f"Created: {output_path}")


def create_grayscale_circles(size: tuple, output_path: Path):
    """Create a grayscale image with concentric circles."""
    height, width = size
    center_y, center_x = height // 2, width // 2
    
    y, x = np.ogrid[:height, :width]
    distances = np.sqrt((x - center_x)**2 + (y - center_y)**2)
    
    # Create concentric circles
    img = (np.sin(distances / 10) * 127 + 128).astype(np.uint8)
    
    Image.fromarray(img, mode='L').save(output_path)
    print(f"Created: {output_path}")


def create_grayscale_noise(size: tuple, output_path: Path):
    """Create a grayscale noise image."""
    height, width = size
    img = np.random.randint(0, 256, (height, width), dtype=np.uint8)
    Image.fromarray(img, mode='L').save(output_path)
    print(f"Created: {output_path}")


def create_grayscale_text_pattern(size: tuple, output_path: Path):
    """Create a grayscale image with text-like patterns."""
    height, width = size
    img = np.ones((height, width), dtype=np.uint8) * 240
    
    # Add horizontal lines (simulating text)
    for i in range(50, height - 50, 40):
        img[i:i+5, 50:width-50] = 50
    
    Image.fromarray(img, mode='L').save(output_path)
    print(f"Created: {output_path}")


def create_rgb_gradient(size: tuple, output_path: Path):
    """Create an RGB gradient image."""
    height, width = size
    img = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Red gradient
    img[:, :, 0] = np.tile(np.linspace(0, 255, width, dtype=np.uint8), (height, 1))
    # Green gradient
    img[:, :, 1] = np.tile(np.linspace(0, 255, height, dtype=np.uint8).reshape(-1, 1), (1, width))
    # Blue constant
    img[:, :, 2] = 128
    
    Image.fromarray(img, mode='RGB').save(output_path)
    print(f"Created: {output_path}")


def create_rgb_colorful(size: tuple, output_path: Path):
    """Create a colorful RGB image with blocks."""
    height, width = size
    img = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Divide into 4 quadrants with different colors
    h2, w2 = height // 2, width // 2
    
    img[:h2, :w2] = [255, 0, 0]      # Red
    img[:h2, w2:] = [0, 255, 0]      # Green
    img[h2:, :w2] = [0, 0, 255]      # Blue
    img[h2:, w2:] = [255, 255, 0]    # Yellow
    
    Image.fromarray(img, mode='RGB').save(output_path)
    print(f"Created: {output_path}")


def create_watermark_logo(size: tuple, output_path: Path):
    """Create a simple watermark logo."""
    height, width = size
    img = np.zeros((height, width), dtype=np.uint8)
    
    # Create a simple 'W' pattern
    center_y, center_x = height // 2, width // 2
    thickness = max(2, min(height, width) // 20)
    
    # Left stroke
    img[center_y-height//4:center_y+height//4, center_x-width//4:center_x-width//4+thickness] = 255
    # Middle stroke
    img[center_y:center_y+height//4, center_x-thickness//2:center_x+thickness//2] = 255
    # Right stroke
    img[center_y-height//4:center_y+height//4, center_x+width//4-thickness:center_x+width//4] = 255
    
    Image.fromarray(img, mode='L').save(output_path)
    print(f"Created: {output_path}")


def main():
    """Generate all test fixtures."""
    fixtures_dir = Path(__file__).parent
    fixtures_dir.mkdir(exist_ok=True)
    
    print("Generating test fixtures...")
    print(f"Output directory: {fixtures_dir}")
    
    # Grayscale images - 512x512
    create_grayscale_gradient((512, 512), fixtures_dir / "gray_gradient_512.png")
    create_grayscale_checkerboard((512, 512), fixtures_dir / "gray_checkerboard_512.png")
    create_grayscale_circles((512, 512), fixtures_dir / "gray_circles_512.png")
    create_grayscale_noise((512, 512), fixtures_dir / "gray_noise_512.png")
    create_grayscale_text_pattern((512, 512), fixtures_dir / "gray_text_512.png")
    
    # Grayscale images - 1080p (1920x1080)
    create_grayscale_gradient((1080, 1920), fixtures_dir / "gray_gradient_1080p.png")
    create_grayscale_checkerboard((1080, 1920), fixtures_dir / "gray_checkerboard_1080p.png", square_size=64)
    create_grayscale_circles((1080, 1920), fixtures_dir / "gray_circles_1080p.png")
    
    # RGB images - 512x512
    create_rgb_gradient((512, 512), fixtures_dir / "rgb_gradient_512.png")
    create_rgb_colorful((512, 512), fixtures_dir / "rgb_colorful_512.png")
    
    # RGB images - 1080p
    create_rgb_gradient((1080, 1920), fixtures_dir / "rgb_gradient_1080p.png")
    
    # Watermark logos
    create_watermark_logo((128, 128), fixtures_dir / "watermark_128.png")
    create_watermark_logo((64, 64), fixtures_dir / "watermark_64.png")
    create_watermark_logo((256, 256), fixtures_dir / "watermark_256.png")
    
    print("\nAll fixtures generated successfully!")
    print(f"Total files: {len(list(fixtures_dir.glob('*.png')))}")


if __name__ == "__main__":
    main()

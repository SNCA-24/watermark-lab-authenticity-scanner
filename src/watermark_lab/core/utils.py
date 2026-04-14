"""Image handling and validation utilities."""

import numpy as np
from PIL import Image, ImageOps
from pathlib import Path
import hashlib
import logging
from typing import Tuple, Optional

logger = logging.getLogger(__name__)


def load_image(path: Path, grayscale: bool = True) -> np.ndarray:
    """
    Load image from file with format validation and normalization.
    
    Args:
        path: Path to image file
        grayscale: Whether to convert to grayscale
        
    Returns:
        Image as float32 array in [0, 1]
    """
    logger.info(f"Loading image: {path}")
    
    # Load image
    img = Image.open(path)
    # Normalize orientation so that what users see matches typical viewers
    try:
        img = ImageOps.exif_transpose(img)
    except Exception:
        # If EXIF is missing or invalid, keep original orientation
        pass
    
    # Convert to grayscale if requested
    if grayscale and img.mode != 'L':
        img = img.convert('L')
    elif not grayscale and img.mode not in ['RGB', 'RGBA']:
        img = img.convert('RGB')
    
    # Convert to numpy array
    img_array = np.array(img)
    
    # Normalize to float32 [0, 1]
    img_normalized = img_array.astype(np.float32) / 255.0
    
    logger.debug(f"Loaded image: shape={img_normalized.shape}, dtype={img_normalized.dtype}, range=[{img_normalized.min():.3f}, {img_normalized.max():.3f}]")
    
    return img_normalized


def save_image(img: np.ndarray, path: Path, format: str = 'PNG') -> None:
    """
    Save image to file with uint8 conversion and clamping.
    
    Args:
        img: Image as float32 array in [0, 1]
        path: Output path
        format: Image format ('PNG' or 'JPEG')
    """
    logger.info(f"Saving image: {path} (format={format})")
    
    # Clamp to [0, 1]
    img_clamped = np.clip(img, 0.0, 1.0)
    
    # Convert to uint8
    img_uint8 = (img_clamped * 255).astype(np.uint8)
    
    # Create PIL image
    if img_uint8.ndim == 2:
        pil_img = Image.fromarray(img_uint8, mode='L')
    else:
        pil_img = Image.fromarray(img_uint8, mode='RGB')
    
    # Save with appropriate format
    if format.upper() == 'JPEG':
        pil_img.save(path, format='JPEG', quality=95)
        logger.warning("Saved as JPEG - quality loss may affect watermark extraction")
    else:
        pil_img.save(path, format='PNG')
    
    logger.debug(f"Saved image: {path}")


def compute_sha256(path: Path) -> str:
    """
    Compute SHA256 hash of file.
    
    Args:
        path: Path to file
        
    Returns:
        Hexadecimal hash string
    """
    sha256_hash = hashlib.sha256()
    
    with open(path, "rb") as f:
        # Read in chunks for memory efficiency
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    
    hash_str = sha256_hash.hexdigest()
    logger.debug(f"Computed SHA256 for {path}: {hash_str[:16]}...")
    
    return hash_str


def validate_image_dimensions(img: np.ndarray, min_dim: int = 64, max_dim: int = 8192) -> Tuple[bool, str]:
    """
    Validate image dimensions are within acceptable range.
    
    Args:
        img: Image array
        min_dim: Minimum dimension
        max_dim: Maximum dimension
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if img.ndim < 2:
        return False, "Image must be at least 2D"
    
    height, width = img.shape[:2]
    
    if min(height, width) < min_dim:
        return False, f"Image dimensions {(height, width)} below minimum {min_dim}×{min_dim}"
    
    if max(height, width) > max_dim:
        return False, f"Image dimensions {(height, width)} exceed maximum {max_dim}×{max_dim}"
    
    return True, "Valid"


def validate_image_format(path: Path) -> Tuple[bool, str]:
    """
    Validate image file format using magic numbers.
    
    Args:
        path: Path to image file
        
    Returns:
        Tuple of (is_valid, format_or_error)
    """
    if not path.exists():
        return False, "File does not exist"
    
    # Check file size
    file_size = path.stat().st_size
    if file_size > 50 * 1024 * 1024:  # 50MB
        return False, "File size exceeds 50MB limit"
    
    # Read magic numbers
    with open(path, 'rb') as f:
        header = f.read(12)
    
    # Check format
    if header[:4] == b'\x89PNG':
        return True, "PNG"
    elif header[:3] == b'\xff\xd8\xff':
        return True, "JPEG"
    elif header[:4] in [b'II*\x00', b'MM\x00*']:
        return True, "TIFF"
    elif header[:2] == b'BM':
        return True, "BMP"
    else:
        return False, "Unsupported or invalid image format"


def ensure_grayscale(img: np.ndarray) -> np.ndarray:
    """
    Ensure image is grayscale (2D).
    
    Args:
        img: Image array
        
    Returns:
        Grayscale image (2D array)
    """
    if img.ndim == 2:
        return img
    elif img.ndim == 3:
        # Convert RGB to grayscale using standard weights
        if img.shape[2] == 3:
            # RGB
            weights = np.array([0.299, 0.587, 0.114])
            return np.dot(img, weights)
        elif img.shape[2] == 4:
            # RGBA - ignore alpha
            weights = np.array([0.299, 0.587, 0.114, 0.0])
            return np.dot(img, weights)
        else:
            raise ValueError(f"Unexpected number of channels: {img.shape[2]}")
    else:
        raise ValueError(f"Unexpected image dimensions: {img.ndim}")


def safe_path_join(base: Path, user_input: str) -> Path:
    """
    Safely join paths preventing traversal attacks.
    
    Args:
        base: Base directory path
        user_input: User-provided path component
        
    Returns:
        Safe resolved path
        
    Raises:
        ValueError: If path traversal attempt detected
    """
    result = (base / user_input).resolve()
    
    # Check if result is within base directory
    try:
        result.relative_to(base.resolve())
    except ValueError:
        raise ValueError(f"Path traversal attempt detected: {user_input}")
    
    return result



def validate_image_input(file_path: Path) -> Tuple[bool, str]:
    """
    Validate image file before processing.
    
    Checks:
    - File existence
    - File size (<= 50MB)
    - Format (using magic numbers)
    - Dimensions (64 <= dim <= 8192)
    
    Args:
        file_path: Path to image file
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Check existence
    if not file_path.exists():
        return False, f"File does not exist: {file_path}"
    
    # Check format and size
    is_valid_format, format_or_error = validate_image_format(file_path)
    if not is_valid_format:
        return False, format_or_error
    
    # Load and check dimensions
    try:
        img = load_image(file_path, grayscale=False)
        is_valid_dims, dims_error = validate_image_dimensions(img)
        if not is_valid_dims:
            return False, dims_error
    except Exception as e:
        return False, f"Failed to load image: {str(e)}"
    
    return True, f"Valid {format_or_error} image"


def validate_alpha(alpha: float) -> Tuple[bool, str]:
    """
    Validate alpha parameter.
    
    Args:
        alpha: Embedding strength
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not isinstance(alpha, (int, float)):
        return False, f"Alpha must be numeric, got {type(alpha)}"
    
    if alpha < 0.0 or alpha > 0.05:
        return False, f"Alpha {alpha} out of valid range [0, 0.05]"
    
    # Check precision (max 4 decimal places)
    alpha_str = f"{alpha:.4f}"
    if len(alpha_str.split('.')[-1]) > 4:
        return False, f"Alpha precision limited to 4 decimal places"
    
    return True, "Valid"


def validate_watermark_shape(shape: Tuple[int, int]) -> Tuple[bool, str]:
    """
    Validate watermark dimensions are powers of 2.
    
    Args:
        shape: (height, width)
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    def is_power_of_2(n: int) -> bool:
        return n > 0 and (n & (n - 1)) == 0
    
    height, width = shape
    
    if not is_power_of_2(height):
        return False, f"Height {height} must be a power of 2 (e.g., 64, 128, 256)"
    
    if not is_power_of_2(width):
        return False, f"Width {width} must be a power of 2 (e.g., 64, 128, 256)"
    
    return True, "Valid"


def parse_bands(bands_str: str) -> list:
    """
    Parse band specification from string.
    
    Args:
        bands_str: Comma-separated bands (e.g., "LH,HL")
        
    Returns:
        List of band names
    """
    bands = [b.strip().upper() for b in bands_str.split(',')]
    valid_bands = {'LL', 'LH', 'HL', 'HH'}
    
    for band in bands:
        if band not in valid_bands:
            raise ValueError(f"Invalid band: {band}. Must be one of {valid_bands}")
    
    return bands


def parse_shape(shape_str: str) -> Tuple[int, int]:
    """
    Parse shape specification from string.
    
    Args:
        shape_str: Shape in format "HxW" (e.g., "128x128")
        
    Returns:
        Tuple of (height, width)
    """
    try:
        parts = shape_str.lower().split('x')
        if len(parts) != 2:
            raise ValueError("Shape must be in format HxW (e.g., 128x128)")
        
        height = int(parts[0])
        width = int(parts[1])
        
        return (height, width)
    except Exception as e:
        raise ValueError(f"Invalid shape format: {shape_str}. Expected HxW (e.g., 128x128)")

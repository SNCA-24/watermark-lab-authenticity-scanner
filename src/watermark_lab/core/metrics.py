"""Quality and robustness metrics computation."""

import numpy as np
from skimage.metrics import structural_similarity as ssim
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def compute_psnr(original: np.ndarray, modified: np.ndarray) -> float:
    """
    Compute Peak Signal-to-Noise Ratio.
    
    PSNR = 10 * log10(MAX^2 / MSE)
    
    Args:
        original: Original image (float32, [0,1])
        modified: Modified image (float32, [0,1])
        
    Returns:
        PSNR in dB (higher is better, inf for identical images)
    """
    # Ensure same shape
    if original.shape != modified.shape:
        raise ValueError(f"Shape mismatch: {original.shape} vs {modified.shape}")
    
    # Compute MSE
    mse = np.mean((original - modified) ** 2)
    
    # Handle identical images
    if mse == 0:
        logger.debug("PSNR: Images are identical (MSE=0)")
        return float('inf')
    
    # MAX = 1.0 for float32 [0,1] range
    max_val = 1.0
    psnr = 10 * np.log10(max_val ** 2 / mse)
    
    logger.debug(f"PSNR: {psnr:.2f} dB (MSE={mse:.6f})")
    
    return float(psnr)


def compute_ssim(
    original: np.ndarray,
    modified: np.ndarray,
    window_size: int = 11,
    multichannel: bool = False,
    data_range: float = 1.0
) -> float:
    """
    Compute Structural Similarity Index.
    
    Uses scikit-image implementation with documented settings.
    
    Args:
        original: Original image (float32, [0,1])
        modified: Modified image (float32, [0,1])
        window_size: Size of sliding window (default: 11)
        multichannel: Whether to treat last dimension as channels
        data_range: Data range (default: 1.0 for [0,1])
        
    Returns:
        SSIM value in [0, 1] (1.0 is perfect similarity)
    """
    # Ensure same shape
    if original.shape != modified.shape:
        raise ValueError(f"Shape mismatch: {original.shape} vs {modified.shape}")
    
    # Determine if multichannel
    if original.ndim == 3 and not multichannel:
        multichannel = True
    
    # Compute SSIM
    if multichannel:
        ssim_value = ssim(
            original,
            modified,
            win_size=window_size,
            data_range=data_range,
            channel_axis=-1
        )
    else:
        ssim_value = ssim(
            original,
            modified,
            win_size=window_size,
            data_range=data_range
        )
    
    logger.debug(f"SSIM: {ssim_value:.4f}")
    
    return float(ssim_value)


def compute_ber(extracted: np.ndarray, original: np.ndarray) -> float:
    """
    Compute Bit Error Rate (pre-ECC).
    
    BER = (number of bit errors) / (total bits)
    
    Args:
        extracted: Extracted watermark (float32, [0,1])
        original: Original watermark (float32, [0,1])
        
    Returns:
        BER as percentage (0-100, lower is better)
    """
    # Ensure same shape
    if extracted.shape != original.shape:
        raise ValueError(f"Shape mismatch: {extracted.shape} vs {original.shape}")
    
    # Binarize both watermarks
    extracted_binary = (extracted > 0.5).astype(np.int32)
    original_binary = (original > 0.5).astype(np.int32)
    
    # Count bit errors
    bit_errors = np.sum(extracted_binary != original_binary)
    total_bits = extracted_binary.size
    
    # Compute BER as percentage
    ber = (bit_errors / total_bits) * 100.0
    
    logger.debug(f"BER: {ber:.2f}% ({bit_errors}/{total_bits} bit errors)")
    
    return float(ber)


def compute_diff_visualization(
    original: np.ndarray,
    modified: np.ndarray,
    scale: float = 10.0
) -> np.ndarray:
    """
    Generate scaled absolute difference for visualization.
    
    Args:
        original: Original image (float32, [0,1])
        modified: Modified image (float32, [0,1])
        scale: Scaling factor (default: 10.0)
        
    Returns:
        Scaled difference image (float32, [0,1])
    """
    # Ensure same shape
    if original.shape != modified.shape:
        raise ValueError(f"Shape mismatch: {original.shape} vs {modified.shape}")
    
    # Compute absolute difference
    diff = np.abs(original - modified)
    
    # Scale
    diff_scaled = diff * scale
    
    # Clamp to [0, 1]
    diff_clamped = np.clip(diff_scaled, 0.0, 1.0)
    
    logger.debug(f"Difference visualization: max_diff={diff.max():.6f}, scaled_max={diff_scaled.max():.6f}")
    
    return diff_clamped


def compute_all_metrics(
    original: np.ndarray,
    modified: np.ndarray,
    original_wm: Optional[np.ndarray] = None,
    extracted_wm: Optional[np.ndarray] = None
) -> dict:
    """
    Compute all available metrics.
    
    Args:
        original: Original image
        modified: Modified image
        original_wm: Original watermark (optional, for BER)
        extracted_wm: Extracted watermark (optional, for BER)
        
    Returns:
        Dictionary of metrics
    """
    metrics = {}
    
    # Image quality metrics
    try:
        metrics['psnr'] = compute_psnr(original, modified)
    except Exception as e:
        logger.error(f"Failed to compute PSNR: {e}")
        metrics['psnr'] = None
    
    try:
        metrics['ssim'] = compute_ssim(original, modified)
    except Exception as e:
        logger.error(f"Failed to compute SSIM: {e}")
        metrics['ssim'] = None
    
    # Watermark metrics
    if original_wm is not None and extracted_wm is not None:
        try:
            metrics['ber'] = compute_ber(extracted_wm, original_wm)
        except Exception as e:
            logger.error(f"Failed to compute BER: {e}")
            metrics['ber'] = None
    
    return metrics

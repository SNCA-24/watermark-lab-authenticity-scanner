"""DWT-based watermark embedding and extraction."""

import numpy as np
import pywt
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def preprocess_watermark(
    wm: np.ndarray,
    target_shape: Tuple[int, int],
    binarize: bool = True,
    threshold: float = 0.5
) -> np.ndarray:
    """
    Preprocess watermark: resize and optionally binarize.
    
    Args:
        wm: Watermark image (float32, [0,1])
        target_shape: Target dimensions (height, width)
        binarize: Whether to binarize the watermark
        threshold: Binarization threshold
        
    Returns:
        Preprocessed watermark (float32, [0,1])
    """
    # Resize to target shape
    from PIL import Image
    
    # Convert to uint8 for PIL
    wm_uint8 = (wm * 255).astype(np.uint8)
    wm_pil = Image.fromarray(wm_uint8)
    wm_resized = wm_pil.resize((target_shape[1], target_shape[0]), Image.Resampling.LANCZOS)
    wm_resized = np.array(wm_resized).astype(np.float32) / 255.0
    
    # Binarize if requested
    if binarize:
        wm_resized = (wm_resized > threshold).astype(np.float32)
    
    logger.debug(f"Preprocessed watermark: shape={wm_resized.shape}, binarized={binarize}")
    return wm_resized


def map_to_bipolar(binary_wm: np.ndarray) -> np.ndarray:
    """
    Map binary watermark from {0,1} to {-1,+1}.
    
    Args:
        binary_wm: Binary watermark (0 or 1)
        
    Returns:
        Bipolar watermark (-1 or +1)
    """
    return 2 * binary_wm - 1


def compute_correlation(extracted: np.ndarray, original: np.ndarray) -> float:
    """
    Compute correlation between extracted and original watermarks.
    
    Args:
        extracted: Extracted watermark
        original: Original watermark
        
    Returns:
        Correlation score in [0, 1]
    """
    # Flatten arrays
    ext_flat = extracted.flatten()
    orig_flat = original.flatten()
    
    # Compute correlation coefficient
    correlation = np.corrcoef(ext_flat, orig_flat)[0, 1]
    
    # Handle NaN (can occur if arrays are constant)
    if np.isnan(correlation):
        # Check if arrays are identical
        if np.allclose(ext_flat, orig_flat):
            correlation = 1.0
        else:
            correlation = 0.0
    
    # Clamp to [0, 1]
    correlation = np.clip(correlation, 0.0, 1.0)
    
    return float(correlation)


class DWTWatermarker:
    """Handles DWT-based watermark embedding and extraction."""
    
    def __init__(
        self,
        wavelet: str = 'haar',
        level: int = 1,
        bands: list = None
    ):
        """
        Initialize DWT watermarker.
        
        Args:
            wavelet: Wavelet family (default: 'haar'/db1)
            level: Decomposition levels (default: 1)
            bands: Sub-bands for embedding (default: ['LH', 'HL'])
        """
        self.wavelet = wavelet
        self.level = level
        self.bands = bands if bands is not None else ['LH', 'HL']
        
        logger.info(f"Initialized DWTWatermarker: wavelet={wavelet}, level={level}, bands={self.bands}")
    
    def embed(
        self,
        cover: np.ndarray,
        watermark: np.ndarray,
        alpha: float,
        binarize: bool = True,
        binarize_threshold: float = 0.5
    ) -> np.ndarray:
        """
        Embed watermark into cover image using DWT.
        
        Args:
            cover: Cover image (float32, [0,1], grayscale)
            watermark: Watermark image (float32, [0,1])
            alpha: Embedding strength
            binarize: Whether to binarize watermark
            binarize_threshold: Binarization threshold
            
        Returns:
            Watermarked image (float32, [0,1])
        """
        logger.info(f"Embedding watermark: alpha={alpha}, binarize={binarize}")
        
        # Ensure cover is 2D (grayscale)
        if cover.ndim > 2:
            raise ValueError("Cover image must be grayscale (2D array)")
        
        # Apply DWT
        coeffs = pywt.dwt2(cover, self.wavelet)
        LL, (LH, HL, HH) = coeffs
        
        logger.debug(f"DWT coefficients: LL={LL.shape}, LH={LH.shape}, HL={HL.shape}, HH={HH.shape}")
        
        # Determine target shape for watermark (use first selected band)
        if 'LH' in self.bands:
            target_shape = LH.shape
        elif 'HL' in self.bands:
            target_shape = HL.shape
        elif 'HH' in self.bands:
            target_shape = HH.shape
        else:
            raise ValueError("At least one band must be selected")
        
        # Preprocess watermark
        wm_processed = preprocess_watermark(
            watermark,
            target_shape,
            binarize=binarize,
            threshold=binarize_threshold
        )
        
        # Map to bipolar
        wm_bipolar = map_to_bipolar(wm_processed)
        
        # Embed into selected bands
        if 'LH' in self.bands:
            LH = LH + alpha * wm_bipolar
            logger.debug(f"Embedded into LH band")
        
        if 'HL' in self.bands:
            HL = HL + alpha * wm_bipolar
            logger.debug(f"Embedded into HL band")
        
        if 'HH' in self.bands:
            HH = HH + alpha * wm_bipolar
            logger.debug(f"Embedded into HH band")
        
        # Reconstruct image using IDWT
        coeffs_modified = (LL, (LH, HL, HH))
        watermarked = pywt.idwt2(coeffs_modified, self.wavelet)
        
        # Clamp to [0, 1]
        watermarked = np.clip(watermarked, 0.0, 1.0)
        
        logger.info(f"Embedding complete: output shape={watermarked.shape}")
        return watermarked
    
    def extract(
        self,
        watermarked: np.ndarray,
        cover: np.ndarray,
        wm_shape: Tuple[int, int]
    ) -> Tuple[np.ndarray, float]:
        """
        Extract watermark from watermarked image (non-blind).
        
        Args:
            watermarked: Watermarked image (float32, [0,1])
            cover: Original cover image (float32, [0,1])
            wm_shape: Expected watermark dimensions (height, width)
            
        Returns:
            Tuple of (extracted_watermark, correlation_score)
        """
        logger.info(f"Extracting watermark: wm_shape={wm_shape}")
        
        # Ensure inputs are 2D
        if watermarked.ndim > 2 or cover.ndim > 2:
            raise ValueError("Images must be grayscale (2D arrays)")
        
        # Apply DWT to both images
        coeffs_wm = pywt.dwt2(watermarked, self.wavelet)
        coeffs_cover = pywt.dwt2(cover, self.wavelet)
        
        _, (LH_wm, HL_wm, HH_wm) = coeffs_wm
        _, (LH_cover, HL_cover, HH_cover) = coeffs_cover
        
        # Extract from selected bands (average if multiple bands)
        extracted_signals = []
        
        if 'LH' in self.bands:
            delta_LH = LH_wm - LH_cover
            extracted_signals.append(delta_LH)
            logger.debug(f"Extracted from LH band")
        
        if 'HL' in self.bands:
            delta_HL = HL_wm - HL_cover
            extracted_signals.append(delta_HL)
            logger.debug(f"Extracted from HL band")
        
        if 'HH' in self.bands:
            delta_HH = HH_wm - HH_cover
            extracted_signals.append(delta_HH)
            logger.debug(f"Extracted from HH band")
        
        # Average signals from multiple bands
        delta = np.mean(extracted_signals, axis=0)
        
        # Extract bits using sign function
        extracted_bipolar = np.sign(delta)
        
        # Map back to {0, 1}
        extracted_binary = (extracted_bipolar + 1) / 2
        
        # Resize to expected watermark shape
        from PIL import Image
        extracted_uint8 = (extracted_binary * 255).astype(np.uint8)
        extracted_pil = Image.fromarray(extracted_uint8)
        extracted_resized = extracted_pil.resize((wm_shape[1], wm_shape[0]), Image.Resampling.NEAREST)
        extracted_wm = np.array(extracted_resized).astype(np.float32) / 255.0
        
        # For correlation, we need the original watermark
        # Since this is non-blind, we'll return the extracted watermark
        # Correlation will be computed externally if original is available
        
        logger.info(f"Extraction complete: extracted shape={extracted_wm.shape}")
        
        # Return extracted watermark and a placeholder correlation
        # (actual correlation computed externally with original watermark)
        return extracted_wm, 0.0

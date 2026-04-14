"""Error Level Analysis (ELA) for Phase 3 scanner.

ELA recompresses an image at a fixed JPEG quality and measures the residual
between the original and recompressed images. Regions with unusually high
residuals may indicate edits or splices.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

import numpy as np
from PIL import Image


@dataclass
class ELAResult:
    heatmap: np.ndarray  # float32 in [0,1], same H×W as input
    score: float         # scalar summary score (0–1)


def _to_pil_gray(image: np.ndarray) -> Image.Image:
    """Ensure image is a grayscale PIL Image with uint8 [0,255]."""
    if image.ndim == 3:
        # Convert RGB/RGBA to grayscale via standard weights
        if image.shape[2] == 3:
            weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
            gray = np.dot(image.astype(np.float32), weights)
        elif image.shape[2] == 4:
            weights = np.array([0.299, 0.587, 0.114, 0.0], dtype=np.float32)
            gray = np.dot(image.astype(np.float32), weights)
        else:
            raise ValueError(f"Unexpected number of channels for ELA: {image.shape}")
    elif image.ndim == 2:
        gray = image.astype(np.float32)
    else:
        raise ValueError(f"Unexpected image dimensions for ELA: {image.shape}")

    # Normalize to [0,1] if needed, then scale to [0,255]
    if gray.max() > 1.0:
        gray = gray / 255.0
    gray = np.clip(gray, 0.0, 1.0)
    gray_u8 = (gray * 255.0).round().astype(np.uint8)
    return Image.fromarray(gray_u8, mode="L")


def compute_ela(
    image: np.ndarray,
    quality: int = 95,
    scale: float = 10.0,
) -> ELAResult:
    """Compute ELA heatmap and scalar score.

    Args:
        image: Input image as NumPy array (H×W or H×W×C), values in [0,1] or [0,255].
        quality: JPEG quality for recompression.
        scale: Scaling factor applied to residuals for visualization.

    Returns:
        ELAResult with:
          - heatmap: float32 [0,1], same H×W as input (grayscale).
          - score: scalar in [0,1], mean of normalized residuals.
    """
    pil_gray = _to_pil_gray(image)

    # Recompress to JPEG in-memory
    import io

    buffer = io.BytesIO()
    pil_gray.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    recompressed = Image.open(buffer).convert("L")

    orig = np.asarray(pil_gray).astype(np.float32)
    rec = np.asarray(recompressed).astype(np.float32)

    # Absolute residual
    diff = np.abs(orig - rec)

    # Scale and normalize to [0,1]
    diff_scaled = diff * scale
    diff_clamped = np.clip(diff_scaled, 0.0, 255.0)
    heatmap = (diff_clamped / 255.0).astype(np.float32)

    # Scalar score: mean of heatmap
    score = float(heatmap.mean())

    return ELAResult(heatmap=heatmap, score=score)


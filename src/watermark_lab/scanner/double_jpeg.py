"""Double-JPEG heuristic analysis for Phase 3 scanner.

True double-JPEG detection is complex and out of scope for this project.
This module exposes a simple, configurable heuristic that estimates the
apparent JPEG quality of the given image and flags a potential mismatch
when the best-fitting quality is ambiguous.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any, List, Optional

import numpy as np
from PIL import Image


@dataclass
class DoubleJPEGResult:
    q1: Optional[int]
    q2: Optional[int]
    mismatch: bool
    details: Dict[str, Any]


def _estimate_quality(image: Image.Image, candidates: List[int]) -> Dict[int, float]:
    """Estimate JPEG quality by recompressing and measuring MSE."""
    import io

    orig = np.asarray(image).astype(np.float32)
    errors: Dict[int, float] = {}

    for q in candidates:
        buf = io.BytesIO()
        image.save(buf, format="JPEG", quality=q)
        buf.seek(0)
        rec = Image.open(buf).convert(image.mode)
        rec_arr = np.asarray(rec).astype(np.float32)

        # Ensure shapes match
        if rec_arr.shape != orig.shape:
            continue

        mse = float(np.mean((orig - rec_arr) ** 2))
        errors[q] = mse

    return errors


def analyze_double_jpeg(
    image: np.ndarray,
    format_hint: Optional[str] = None,
    candidate_qualities: Optional[List[int]] = None,
) -> DoubleJPEGResult:
    """Heuristic double-JPEG analysis.

    Args:
        image: Input image as NumPy array (H×W or H×W×C), [0,1] or [0,255].
        format_hint: Optional string (e.g., 'JPEG', 'PNG') to skip analysis on non-JPEG.
        candidate_qualities: Optional list of JPEG qualities to consider.

    Returns:
        DoubleJPEGResult with:
          - q1: Estimated original quality (heuristic; may be None).
          - q2: Estimated last-save quality.
          - mismatch: True if heuristic suggests double compression with mismatch.
          - details: Extra info (error curves, notes).
    """
    if candidate_qualities is None:
        candidate_qualities = [60, 70, 80, 90, 95]

    # If we know the image isn't JPEG, skip analysis.
    if format_hint is not None and format_hint.upper() != "JPEG":
        return DoubleJPEGResult(
            q1=None,
            q2=None,
            mismatch=False,
            details={"note": "Format not JPEG; double-JPEG analysis skipped."},
        )

    # Normalize image for PIL
    if image.ndim == 2:
        arr = image.astype(np.float32)
        if arr.max() <= 1.0:
            arr = arr * 255.0
        arr = np.clip(arr, 0.0, 255.0).astype(np.uint8)
        pil = Image.fromarray(arr, mode="L")
    elif image.ndim == 3:
        arr = image.astype(np.float32)
        if arr.max() <= 1.0:
            arr = arr * 255.0
        arr = np.clip(arr, 0.0, 255.0).astype(np.uint8)
        if arr.shape[2] == 3:
            pil = Image.fromarray(arr, mode="RGB")
        elif arr.shape[2] == 4:
            pil = Image.fromarray(arr, mode="RGBA")
        else:
            raise ValueError(f"Unexpected channels for double-JPEG analysis: {image.shape}")
    else:
        raise ValueError(f"Unexpected image shape for double-JPEG analysis: {image.shape}")

    errors = _estimate_quality(pil, candidate_qualities)
    if not errors:
        return DoubleJPEGResult(
            q1=None,
            q2=None,
            mismatch=False,
            details={"note": "Could not estimate qualities (no candidates)."},
        )

    # Best estimate for last-save quality (q2) is the quality with minimum error.
    q2 = min(errors, key=errors.get)
    min_err = errors[q2]

    # Heuristic: if another quality is very close in error, treat this as ambiguous,
    # and flag potential mismatch. Otherwise, assume single compression.
    sorted_errs = sorted(errors.items(), key=lambda kv: kv[1])
    mismatch = False
    if len(sorted_errs) >= 2:
        q_alt, err_alt = sorted_errs[1]
        # If the second-best quality has error within 5% of the best, call it ambiguous.
        if min_err > 0 and (err_alt - min_err) / min_err < 0.05:
            mismatch = True

    # Approximate q1 as the second-best candidate when we detect ambiguity.
    # This is a heuristic and should be interpreted cautiously.
    q1: Optional[int] = None
    if mismatch and len(sorted_errs) >= 2:
        q1 = sorted_errs[1][0]

    details = {
        "errors": errors,
        "note": (
            "Heuristic double-JPEG analysis. q2 is the best-fit last-save quality; "
            "when mismatch is true, q1 is the second-best candidate. Both estimates "
            "are approximate and should be treated as hints, not ground truth."
        ),
    }

    return DoubleJPEGResult(q1=q1, q2=q2, mismatch=mismatch, details=details)

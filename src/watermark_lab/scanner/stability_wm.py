"""Stability invisible-watermark signal (Phase 3).

This module defines an interface for a Stability-like invisible watermark
detector. In this project implementation, we provide a stub detector that
exposes the correct contract but does not perform proprietary inference.

The goal is to make it trivial to plug in a real Stability detector later
without changing the scanner orchestration or CLI/API contracts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

import numpy as np

try:  # Optional real Stability integration (CPU-based invisible-watermark)
    from imwatermark import WatermarkDecoder  # type: ignore[import]

    _HAS_STABILITY_LIB = True
except Exception:  # Library not installed – fall back to stub behavior
    WatermarkDecoder = None  # type: ignore[assignment]
    _HAS_STABILITY_LIB = False


@dataclass
class StabilityDetectionResult:
    present: bool
    score: Optional[float]
    details: Dict[str, Any]


class StabilityDetector:
    """Interface for Stability invisible watermark detection.

    If the `invisible_watermark` library from Stability is installed, this class
    will attempt to use it to detect a watermark. Otherwise, it falls back to a
    safe stub that always reports `present=False` with explanatory details.
    """

    def __init__(
        self,
        key: str = "stability.ai",
        method: str = "dwtDct",
    ) -> None:
        self.key = key
        self.method = method
        self._available = _HAS_STABILITY_LIB and WatermarkDecoder is not None

        if self._available:
            # The Stability library typically expects a bit-length; we use the
            # length of the key in bytes as a reasonable default.
            key_bytes = key.encode("utf-8")
            try:
                self._decoder = WatermarkDecoder("bytes", len(key_bytes))  # type: ignore[call-arg]
            except Exception:
                # If decoder initialization fails, disable real detection.
                self._decoder = None
                self._available = False
        else:
            self._decoder = None

    def _detect_with_library(self, image: np.ndarray) -> StabilityDetectionResult:
        """Attempt detection using Stability's invisible_watermark library."""
        if not self._available or self._decoder is None:
            return self._stub_result()

        # Convert image to uint8 BGR as expected by the library.
        arr = image.astype(np.float32)
        if arr.max() <= 1.0:
            arr = arr * 255.0
        arr = np.clip(arr, 0.0, 255.0).astype(np.uint8)

        if arr.ndim == 2:
            # Convert grayscale to BGR with stacked channels
            bgr = np.stack([arr, arr, arr], axis=2)
        elif arr.ndim == 3 and arr.shape[2] in (1, 3, 4):
            if arr.shape[2] == 1:
                bgr = np.repeat(arr, 3, axis=2)
            elif arr.shape[2] == 3:
                # Assume RGB; convert to BGR by channel order.
                bgr = arr[:, :, ::-1]
            else:  # RGBA
                bgr = arr[:, :, :3][:, :, ::-1]
        else:
            return self._stub_result()

        try:
            wm_bytes = self._decoder.decode(bgr, self.method)  # type: ignore[attr-defined]
            present = bool(wm_bytes)
            details = {
                "implementation": "stability_invisible_watermark",
                "method": self.method,
                "key_length": len(self.key.encode("utf-8")),
                "raw_result": str(wm_bytes[:32]) if wm_bytes else "",
                "note": (
                    "Detection performed via Stability's invisible_watermark library. "
                    "Result indicates whether any bytes could be decoded with the "
                    "configured key/method."
                ),
            }
            # Library does not expose a scalar confidence score directly; leave as None.
            return StabilityDetectionResult(present=present, score=None, details=details)
        except Exception as e:
            # On any failure, fall back to stub with error details.
            details = {
                "implementation": "stability_invisible_watermark",
                "error": str(e),
                "note": "Detection failed; falling back to stub semantics.",
            }
            return StabilityDetectionResult(present=False, score=None, details=details)

    def _stub_result(self) -> StabilityDetectionResult:
        """Fallback result when real Stability library is not available."""
        details = {
            "implementation": "stub",
            "note": (
                "Stability invisible_watermark library not available or disabled. "
                "This result does not indicate presence or absence of Stability's watermark."
            ),
        }
        return StabilityDetectionResult(present=False, score=None, details=details)

    def detect(self, image: np.ndarray) -> StabilityDetectionResult:
        """Detect a Stability-like invisible watermark.

        If the Stability invisible_watermark library is installed and configured,
        use it to attempt detection; otherwise, return a stub result.
        """
        if self._available and self._decoder is not None:
            return self._detect_with_library(image)
        return self._stub_result()

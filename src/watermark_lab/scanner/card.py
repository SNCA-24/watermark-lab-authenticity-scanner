"""Authenticity Card builder and scanner orchestrator (Phase 3)."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
from PIL import Image

from watermark_lab.core.config import get_config_value, load_config
from watermark_lab.core.exceptions import C2PAToolMissingError, ScanTimeoutError
from watermark_lab.core.models import AuthenticityCard
from watermark_lab.core.utils import load_image, validate_image_input
from watermark_lab.provenance.c2pa import verify_manifest
from watermark_lab.scanner.double_jpeg import analyze_double_jpeg
from watermark_lab.scanner.ela import compute_ela
from watermark_lab.scanner.stability_wm import StabilityDetector

logger = logging.getLogger(__name__)


@dataclass
class ScannerConfig:
    max_dimension: int
    timeout_seconds: int
    ela_quality: int
    ela_threshold: float


def _load_scanner_config() -> ScannerConfig:
    cfg = load_config()
    return ScannerConfig(
        max_dimension=int(get_config_value(cfg, "scanner.max_dimension", 2048)),
        timeout_seconds=int(get_config_value(cfg, "scanner.timeout_seconds", 5)),
        ela_quality=int(get_config_value(cfg, "scanner.ela_quality", 95)),
        ela_threshold=float(get_config_value(cfg, "scanner.ela_threshold", 0.6)),
    )


def _downscale_for_scanner(img: np.ndarray, max_dim: int) -> np.ndarray:
    """Downscale image so max(H, W) <= max_dim, preserving aspect ratio."""
    h, w = img.shape[:2]
    scale = min(1.0, max_dim / max(h, w))
    if scale >= 1.0:
        return img

    new_h = max(1, int(round(h * scale)))
    new_w = max(1, int(round(w * scale)))
    pil = Image.fromarray(
        (np.clip(img, 0.0, 1.0) * 255.0).astype(np.uint8),
        mode=("L" if img.ndim == 2 else "RGB"),
    )
    pil_resized = pil.resize((new_w, new_h), Image.Resampling.LANCZOS)
    arr = np.asarray(pil_resized).astype(np.float32)
    if arr.max() > 1.0:
        arr = arr / 255.0
    return np.clip(arr.astype(np.float32), 0.0, 1.0)


class AuthenticityScanner:
    """Phase 3 image-only authenticity scanner."""

    def __init__(self, config: Optional[ScannerConfig] = None) -> None:
        self.config = config or _load_scanner_config()
        self.stability_detector = StabilityDetector()

    def scan(self, image_path: Path) -> AuthenticityCard:
        """Scan an image and build an Authenticity Card."""
        start_time = time.perf_counter()

        image_path = image_path.resolve()
        valid, msg = validate_image_input(image_path)
        if not valid:
            raise ValueError(f"Invalid input image: {msg}")

        # Load image and format hint
        pil = Image.open(image_path)
        format_hint = pil.format or ""
        pil.close()

        img = load_image(image_path, grayscale=False)
        img_down = _downscale_for_scanner(img, self.config.max_dimension)

        provenance = self._run_provenance(image_path)
        known_wm = self._run_known_watermarks(img_down)
        forensics, ela_score = self._run_forensics(img_down, format_hint)

        risk_level, reasons = self._evaluate_risk(
            provenance=provenance,
            known_wm=known_wm,
            forensics=forensics,
            ela_score=ela_score,
        )

        elapsed = time.perf_counter() - start_time
        if elapsed > self.config.timeout_seconds:
            logger.error(
                "Scanner exceeded latency budget: %.3fs > %ds",
                elapsed,
                self.config.timeout_seconds,
            )
            raise ScanTimeoutError(
                message=(
                    f"Scanner runtime {elapsed:.2f}s exceeded latency budget "
                    f"({self.config.timeout_seconds}s)"
                )
            )

        caveats = self._build_caveats()

        card = AuthenticityCard(
            image_id=image_path.name,
            provenance=provenance,
            known_watermarks=known_wm,
            forensics=forensics,
            risk_level=risk_level,
            top_reasons=reasons[:3],
            caveats=caveats,
            timestamp=datetime.now(timezone.utc),
        )

        return card

    def _run_provenance(self, image_path: Path) -> Dict[str, Any]:
        """Run C2PA verify; handle missing tool gracefully."""
        try:
            result = verify_manifest(image_path)
            return {
                "present": bool(result.get("present", False)),
                "verified": bool(result.get("verified", False)),
                "summary": result.get("parsed") or {},
            }
        except C2PAToolMissingError:
            logger.info("c2patool not available; treating provenance as not supported")
            return {
                "present": False,
                "verified": False,
                "summary": {"note": "C2PA not supported (c2patool missing)"},
            }
        except Exception as e:
            logger.error("C2PA verify failed: %s", e, exc_info=True)
            return {
                "present": False,
                "verified": False,
                "summary": {"error": str(e)},
            }

    def _run_known_watermarks(self, img: np.ndarray) -> Dict[str, Any]:
        """Run known watermark detectors (currently Stability stub)."""
        stability_res = self.stability_detector.detect(img)
        return {
            "stability": {
                "present": stability_res.present,
                "score": stability_res.score,
                "details": stability_res.details,
            }
        }

    def _run_forensics(
        self,
        img: np.ndarray,
        format_hint: str,
    ) -> (Dict[str, Any], float):
        """Run ELA and double-JPEG heuristics."""
        ela_res = compute_ela(
            img,
            quality=self.config.ela_quality,
            scale=10.0,
        )
        dj_res = analyze_double_jpeg(img, format_hint=format_hint)

        forensics = {
            "ela": {
                "score": ela_res.score,
            },
            "double_jpeg": {
                "q1": dj_res.q1,
                "q2": dj_res.q2,
                "mismatch": dj_res.mismatch,
            },
        }
        return forensics, ela_res.score

    def _evaluate_risk(
        self,
        provenance: Dict[str, Any],
        known_wm: Dict[str, Any],
        forensics: Dict[str, Any],
        ela_score: float,
    ) -> (str, list):
        """Combine signals into risk level and top reasons."""
        reasons: list = []
        score = 0

        # Provenance
        if provenance.get("present") and provenance.get("verified"):
            reasons.append("C2PA credentials present and verified")
            score -= 1
        elif provenance.get("present") and not provenance.get("verified"):
            reasons.append("C2PA manifest present but failed verification")
            score += 2

        # Known AI watermarks (Stability)
        stability = known_wm.get("stability", {})
        if stability.get("present"):
            reasons.append("Known AI watermark (Stability) reported present")
            score += 2

        # ELA
        if ela_score >= self.config.ela_threshold:
            reasons.append(
                f"ELA residuals high (score={ela_score:.3f} ≥ threshold={self.config.ela_threshold})"
            )
            score += 1

        # Double-JPEG mismatch
        dj = forensics.get("double_jpeg", {})
        if dj.get("mismatch"):
            reasons.append("Double-JPEG heuristic suggests re-compression mismatch")
            score += 1

        # Map score to risk level
        if score <= 0:
            risk = "low"
        elif score <= 2:
            risk = "medium"
        else:
            risk = "high"

        if not reasons:
            reasons.append("No strong forensic or provenance signals detected")

        return risk, reasons

    def _build_caveats(self) -> list:
        """Mandatory caveats for the Authenticity Card."""
        return [
            "absence of credentials or watermarks does not imply authenticity",
            "forensic cues are probabilistic and may produce false positives/negatives",
            "this scanner uses a stub for known AI watermarks; Stability results are not authoritative",
        ]

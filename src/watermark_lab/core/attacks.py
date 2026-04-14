"""Image attack suite for robustness benchmarking (Phase 2A).

Implements JPEG compression, Gaussian noise, small rotations, scaling with
center‑crop, and a configurable "combo" attack. All attacks:

- Operate on float32 grayscale images in [0, 1]
- Preserve the original H×W shape
- Are deterministic given an explicit random seed
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Tuple, Any, Optional

import cv2
import numpy as np

import logging

logger = logging.getLogger(__name__)


Array = np.ndarray


@dataclass
class AttackConfig:
    """Configuration for a single attack instance.

    Attributes:
        name: Human‑readable attack name, e.g. "jpeg", "noise".
        params: Dictionary of attack‑specific parameters (e.g. {"quality": 80}).
        seed: Optional RNG seed for deterministic behavior.
    """

    name: str
    params: Dict[str, Any]
    seed: Optional[int] = None


def _ensure_float_image(img: Array) -> Array:
    """Ensure image is float32 in [0, 1] and 2D."""
    if img.ndim != 2:
        raise ValueError(f"Attack suite expects 2D grayscale image, got shape {img.shape}")

    if img.dtype != np.float32:
        img = img.astype(np.float32)

    # If values look like uint8, normalize; otherwise assume already [0,1]
    vmax = float(img.max())
    if vmax > 1.0:
        logger.debug("Normalizing image from 0‑255 to [0,1] for attacks")
        img = img / 255.0

    return np.clip(img, 0.0, 1.0)


def _seed_rng(seed: Optional[int]) -> None:
    """Seed NumPy RNG for deterministic attacks."""
    if seed is not None:
        np.random.seed(seed)


def jpeg_compress(img: Array, quality: int, seed: Optional[int] = None) -> Array:
    """Apply JPEG compression with given quality while preserving size.

    Args:
        img: Grayscale float32 image in [0,1].
        quality: JPEG quality factor (1‑100).
        seed: Ignored (kept for API consistency).
    """
    _ = seed  # JPEG is deterministic without RNG
    img = _ensure_float_image(img)
    h, w = img.shape

    # Convert to uint8 0‑255
    img_u8 = (img * 255.0).round().astype(np.uint8)

    # OpenCV expects 2D for grayscale; encode as JPEG
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)]
    ok, buf = cv2.imencode(".jpg", img_u8, encode_params)
    if not ok:
        raise RuntimeError(f"cv2.imencode failed for JPEG quality={quality}")

    decoded = cv2.imdecode(buf, cv2.IMREAD_GRAYSCALE)
    if decoded is None:
        raise RuntimeError("cv2.imdecode failed for JPEG buffer")

    if decoded.shape != (h, w):
        raise RuntimeError(f"JPEG round‑trip changed size from {(h, w)} to {decoded.shape}")

    out = decoded.astype(np.float32) / 255.0
    return np.clip(out, 0.0, 1.0)


def add_gaussian_noise(img: Array, sigma: float, seed: Optional[int] = None) -> Array:
    """Add zero‑mean Gaussian noise with standard deviation `sigma` (in 0‑255 space)."""
    _seed_rng(seed)
    img = _ensure_float_image(img)

    # Interpret sigma in 0‑255 domain as per PRD notation, then scale to [0,1].
    sigma01 = sigma / 255.0
    noise = np.random.normal(loc=0.0, scale=sigma01, size=img.shape).astype(np.float32)
    out = img + noise
    return np.clip(out, 0.0, 1.0)


def rotate_image(
    img: Array,
    angle_deg: float,
    seed: Optional[int] = None,
    border_mode: int = cv2.BORDER_REFLECT_101,
) -> Array:
    """Rotate image by a small angle around its center, preserving size."""
    _ = seed  # deterministic without RNG
    img = _ensure_float_image(img)
    h, w = img.shape

    center = (w / 2.0, h / 2.0)
    mat = cv2.getRotationMatrix2D(center, angle_deg, 1.0)

    rotated = cv2.warpAffine(
        img,
        mat,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=border_mode,
    )

    if rotated.shape != (h, w):
        raise RuntimeError(f"Rotation changed size from {(h, w)} to {rotated.shape}")

    return np.clip(rotated.astype(np.float32), 0.0, 1.0)


def scale_and_center_crop(
    img: Array,
    scale: float,
    seed: Optional[int] = None,
    interpolation: int = cv2.INTER_AREA,
) -> Array:
    """Scale image then center‑crop or pad to original size.

    - If scale < 1: downscale then center‑pad (reflect) back to original size.
    - If scale > 1: upscale then center‑crop back to original size.
    """
    _ = seed  # deterministic without RNG
    img = _ensure_float_image(img)
    h, w = img.shape

    new_h = max(1, int(round(h * scale)))
    new_w = max(1, int(round(w * scale)))

    resized = cv2.resize(img, (new_w, new_h), interpolation=interpolation)

    # Initialize canvas
    canvas = np.zeros_like(img, dtype=np.float32)

    # Compute placement for center crop / pad
    y_start = max(0, (h - new_h) // 2)
    x_start = max(0, (w - new_w) // 2)
    y_end = y_start + min(h, new_h)
    x_end = x_start + min(w, new_w)

    src_y_start = max(0, (new_h - h) // 2)
    src_x_start = max(0, (new_w - w) // 2)
    src_y_end = src_y_start + (y_end - y_start)
    src_x_end = src_x_start + (x_end - x_start)

    canvas[y_start:y_end, x_start:x_end] = resized[src_y_start:src_y_end, src_x_start:src_x_end]

    return np.clip(canvas, 0.0, 1.0)


def combo_attack(
    img: Array,
    jpeg_quality: int,
    sigma: float,
    angle_deg: float,
    scale: float,
    seed: Optional[int] = None,
) -> Array:
    """Apply JPEG + noise + rotation + scale/crop in sequence.

    The seed is used once up‑front for the whole chain for determinism.
    """
    _seed_rng(seed)
    img = _ensure_float_image(img)

    out = jpeg_compress(img, quality=jpeg_quality)
    # Noise uses current RNG state (already seeded).
    out = add_gaussian_noise(out, sigma=sigma)
    out = rotate_image(out, angle_deg=angle_deg)
    out = scale_and_center_crop(out, scale=scale)

    return np.clip(out, 0.0, 1.0)


AttackFn = Callable[[Array, AttackConfig], Array]


def _apply_attack(img: Array, config: AttackConfig) -> Array:
    """Dispatch a single attack based on `AttackConfig`."""
    name = config.name.lower()
    params = dict(config.params) if config.params is not None else {}
    seed = config.seed

    logger.debug(f"Applying attack {name} with params={params}, seed={seed}")

    if name == "jpeg":
        quality = int(params.get("quality", 80))
        return jpeg_compress(img, quality=quality, seed=seed)
    if name == "noise":
        sigma = float(params.get("sigma", 5.0))
        return add_gaussian_noise(img, sigma=sigma, seed=seed)
    if name == "rotate":
        angle = float(params.get("angle_deg", 1.0))
        return rotate_image(img, angle_deg=angle, seed=seed)
    if name == "scale":
        scale = float(params.get("scale", 0.75))
        return scale_and_center_crop(img, scale=scale, seed=seed)
    if name == "combo":
        quality = int(params.get("quality", 60))
        sigma = float(params.get("sigma", 5.0))
        angle = float(params.get("angle_deg", 1.0))
        scale = float(params.get("scale", 0.75))
        return combo_attack(
            img,
            jpeg_quality=quality,
            sigma=sigma,
            angle_deg=angle,
            scale=scale,
            seed=seed,
        )

    raise ValueError(f"Unknown attack name: {config.name}")


def build_attack_configs_from_profile(profile: Dict[str, Any], seed: int = 1337) -> List[AttackConfig]:
    """Expand a JSON profile into a list of AttackConfig objects.

    Expected profile schema (see PRD Section 6.2):

    {
      "name": "newsroom_basic",
      "jpeg_q": [95, 80, 60],
      "gaussian_sigma": [5],
      "rotate_deg": [-1, 1],
      "scale": [0.75],
      "center_crop": true,
      "seed": 1337
    }

    For Phase 2A we interpret this as:
    - One JPEG attack per entry in jpeg_q.
    - One noise attack per entry in gaussian_sigma.
    - One rotation per entry in rotate_deg.
    - One scale attack per entry in scale.
    - Optionally, a single combo attack using "typical" mid‑range params
      (e.g., JPEG60 + σ=5 + first rotate_deg + first scale) when fields exist.
    """
    # Basic validation to provide clearer errors for malformed profiles.
    if not isinstance(profile, dict):
        raise ValueError("Attack profile must be a JSON object")
    for key in ["jpeg_q", "gaussian_sigma", "rotate_deg", "scale"]:
        if key in profile and not isinstance(profile[key], list):
            raise ValueError(f"Profile field '{key}' must be a list if present")

    base_seed = int(profile.get("seed", seed))

    attacks: List[AttackConfig] = []

    def next_seed(offset: int) -> int:
        return base_seed + offset

    offset = 0

    for q in profile.get("jpeg_q", []):
        attacks.append(
            AttackConfig(
                name="jpeg",
                params={"quality": int(q)},
                seed=next_seed(offset),
            )
        )
        offset += 1

    for sigma in profile.get("gaussian_sigma", []):
        attacks.append(
            AttackConfig(
                name="noise",
                params={"sigma": float(sigma)},
                seed=next_seed(offset),
            )
        )
        offset += 1

    for angle in profile.get("rotate_deg", []):
        attacks.append(
            AttackConfig(
                name="rotate",
                params={"angle_deg": float(angle)},
                seed=next_seed(offset),
            )
        )
        offset += 1

    for s in profile.get("scale", []):
        attacks.append(
            AttackConfig(
                name="scale",
                params={"scale": float(s)},
                seed=next_seed(offset),
            )
        )
        offset += 1

    # Optional combo attack
    jpeg_q = profile.get("jpeg_q", [])
    gauss = profile.get("gaussian_sigma", [])
    rot = profile.get("rotate_deg", [])
    scale_vals = profile.get("scale", [])
    if jpeg_q and gauss and rot and scale_vals and profile.get("center_crop", True):
        attacks.append(
            AttackConfig(
                name="combo",
                params={
                    "quality": int(jpeg_q[-1]),
                    "sigma": float(gauss[0]),
                    "angle_deg": float(rot[0]),
                    "scale": float(scale_vals[0]),
                },
                seed=next_seed(offset),
            )
        )

    logger.info(f"Built {len(attacks)} attack configs from profile '{profile.get('name', 'unknown')}'")
    return attacks


def apply_attack_profile(img: Array, profile: Dict[str, Any]) -> Dict[str, Array]:
    """Apply all attacks in a profile to a single image.

    Returns a dict mapping attack identifier → attacked image.
    """
    configs = build_attack_configs_from_profile(profile)
    outputs: Dict[str, Array] = {}

    for cfg in configs:
        attacked = _apply_attack(img, cfg)
        key_parts = [cfg.name]
        if "quality" in cfg.params:
            key_parts.append(f"q{cfg.params['quality']}")
        if "sigma" in cfg.params:
            key_parts.append(f"sigma{cfg.params['sigma']}")
        if "angle_deg" in cfg.params:
            key_parts.append(f"rot{cfg.params['angle_deg']}")
        if "scale" in cfg.params:
            key_parts.append(f"scale{cfg.params['scale']}")
        key = "_".join(key_parts)
        outputs[key] = attacked

    return outputs


def apply_single_attack(img: Array, config: AttackConfig) -> Array:
    """Public wrapper for applying a single AttackConfig.

    This is intended for use by batch runners and benchmarking code.
    """
    return _apply_attack(img, config)

import json
from pathlib import Path

import numpy as np

from watermark_lab.core.attacks import (
    add_gaussian_noise,
    apply_attack_profile,
    build_attack_configs_from_profile,
    combo_attack,
    jpeg_compress,
    rotate_image,
    scale_and_center_crop,
)


def _synthetic_image(h: int = 128, w: int = 128) -> np.ndarray:
    """Create a simple gradient image for testing."""
    y = np.linspace(0.0, 1.0, h, dtype=np.float32).reshape(-1, 1)
    x = np.linspace(0.0, 1.0, w, dtype=np.float32).reshape(1, -1)
    return (y + x) / 2.0


def test_jpeg_preserves_size_and_range():
    img = _synthetic_image(64, 96)
    out = jpeg_compress(img, quality=80)
    assert out.shape == img.shape
    assert out.dtype == np.float32
    assert 0.0 <= out.min() <= 1.0
    assert 0.0 <= out.max() <= 1.0


def test_gaussian_noise_deterministic_with_seed():
    img = _synthetic_image()
    out1 = add_gaussian_noise(img, sigma=5.0, seed=123)
    out2 = add_gaussian_noise(img, sigma=5.0, seed=123)
    out3 = add_gaussian_noise(img, sigma=5.0, seed=456)

    assert np.allclose(out1, out2)
    assert not np.allclose(out1, out3)


def test_rotation_preserves_size():
    img = _synthetic_image(100, 150)
    out = rotate_image(img, angle_deg=3.0)
    assert out.shape == img.shape


def test_scale_and_center_crop_preserves_size():
    img = _synthetic_image(120, 80)
    for scale in [0.75, 1.25]:
        out = scale_and_center_crop(img, scale=scale)
        assert out.shape == img.shape


def test_combo_attack_deterministic_with_seed():
    img = _synthetic_image()
    out1 = combo_attack(img, jpeg_quality=60, sigma=5.0, angle_deg=1.0, scale=0.75, seed=999)
    out2 = combo_attack(img, jpeg_quality=60, sigma=5.0, angle_deg=1.0, scale=0.75, seed=999)
    out3 = combo_attack(img, jpeg_quality=60, sigma=5.0, angle_deg=1.0, scale=0.75, seed=1000)

    assert np.allclose(out1, out2)
    assert not np.allclose(out1, out3)


def test_build_attack_configs_from_profile_and_apply():
    profile_path = Path("configs/profiles/newsroom_basic.json")
    assert profile_path.exists()
    profile = json.loads(profile_path.read_text())
    configs = build_attack_configs_from_profile(profile)

    # Expect one config per jpeg_q, gaussian_sigma, rotate_deg, and scale entry,
    # plus an optional combo attack when all fields are present.
    expected = (
        len(profile.get("jpeg_q", []))
        + len(profile.get("gaussian_sigma", []))
        + len(profile.get("rotate_deg", []))
        + len(profile.get("scale", []))
    )
    if (
        profile.get("jpeg_q")
        and profile.get("gaussian_sigma")
        and profile.get("rotate_deg")
        and profile.get("scale")
        and profile.get("center_crop", True)
    ):
        expected += 1

    assert len(configs) == expected

    img = _synthetic_image()
    outputs = apply_attack_profile(img, profile)

    # Expect at least one attacked variant per config
    assert len(outputs) == len(configs)
    for key, out in outputs.items():
        assert isinstance(key, str)
        assert out.shape == img.shape
        assert out.dtype == np.float32
        assert 0.0 <= out.min() <= 1.0
        assert 0.0 <= out.max() <= 1.0

import numpy as np

from watermark_lab.scanner.double_jpeg import analyze_double_jpeg
from watermark_lab.scanner.ela import compute_ela
from watermark_lab.scanner.stability_wm import StabilityDetector


def _synthetic_rgb(h=128, w=128):
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    r = np.tile(x, (h, 1))
    g = np.tile(y, (1, w))
    b = 0.5 * np.ones((h, w), dtype=np.float32)
    return np.stack([r, g, b], axis=2)


def test_stability_detector_stub_contract():
    img = _synthetic_rgb()
    det = StabilityDetector()
    res = det.detect(img)
    assert res.present is False
    assert res.score is None
    assert isinstance(res.details, dict)


def test_ela_basic_properties():
    img = _synthetic_rgb()
    res = compute_ela(img, quality=90)
    assert res.heatmap.shape[:2] == img.shape[:2]
    assert res.heatmap.dtype == np.float32
    assert 0.0 <= res.heatmap.min() <= 1.0
    assert 0.0 <= res.heatmap.max() <= 1.0
    assert 0.0 <= res.score <= 1.0


def test_double_jpeg_skips_non_jpeg():
    img = _synthetic_rgb()
    res = analyze_double_jpeg(img, format_hint="PNG")
    assert res.q1 is None
    assert res.q2 is None
    assert res.mismatch is False
    assert "note" in res.details


def test_double_jpeg_basic_estimation_on_jpeg(tmp_path):
    # Save a simple RGB image as JPEG and run analysis
    img = _synthetic_rgb()
    from PIL import Image

    arr = (img * 255.0).astype(np.uint8)
    pil = Image.fromarray(arr, mode="RGB")
    jpeg_path = tmp_path / "test.jpeg"
    pil.save(jpeg_path, format="JPEG", quality=85)

    # Reload as numpy
    img_jpeg = np.asarray(Image.open(jpeg_path)).astype(np.float32) / 255.0
    res = analyze_double_jpeg(img_jpeg, format_hint="JPEG")

    assert res.q2 in [60, 70, 80, 90, 95]
    # q1 may be None if no mismatch; only assert that when mismatch is true, q1 is set
    if res.mismatch:
        assert res.q1 in [60, 70, 80, 90, 95]

from pathlib import Path

from watermark_lab.core.dwt import DWTWatermarker, compute_correlation
from watermark_lab.core.metrics import compute_ssim
from watermark_lab.core.utils import load_image


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
DEFAULT_ALPHA = 0.012


def test_tiny_embed_extract_round_trip():
    cover = load_image(FIXTURES_DIR / "gray_gradient_512.png", grayscale=True)
    watermark = load_image(FIXTURES_DIR / "watermark_128.png", grayscale=True)

    watermarker = DWTWatermarker(wavelet="haar", level=1, bands=["LH", "HL"])
    watermarked = watermarker.embed(
        cover=cover,
        watermark=watermark,
        alpha=DEFAULT_ALPHA,
        binarize=True,
    )
    extracted, _ = watermarker.extract(
        watermarked=watermarked,
        cover=cover,
        wm_shape=watermark.shape,
    )

    correlation = compute_correlation(extracted, watermark)
    ssim = compute_ssim(cover, watermarked)

    assert correlation >= 0.90
    assert ssim >= 0.90

import json
import shutil
import tempfile
from pathlib import Path

from watermark_lab.cli import scan as scan_cli


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_scan_cli_generates_card_files():
    input_image = FIXTURES_DIR / "gray_gradient_512.png"

    base_tmp = Path(tempfile.mkdtemp())
    card_path = base_tmp / "card.html"
    assets_dir = base_tmp / "assets"

    try:
        rc = scan_cli.main(
            [
                "--in",
                str(input_image),
                "--card",
                str(card_path),
                "--assets",
                str(assets_dir),
            ]
        )
        assert rc == 0

        json_path = assets_dir / "card.json"
        ela_path = assets_dir / "ela_heatmap.png"

        assert json_path.exists()
        assert card_path.exists()
        assert ela_path.exists()

        data = json.loads(json_path.read_text())
        assert "image_id" in data
        assert "provenance" in data
        assert "known_watermarks" in data
        assert "forensics" in data
        assert "caveats" in data
        assert data["image_id"] == input_image.name
        assert "risk" in data["forensics"]
        assert "reasons" in data["forensics"]
        assert isinstance(data["caveats"], list)
        assert data["provenance"]["present"] is False

        html = card_path.read_text()
        assert "Authenticity Card" in html
        assert input_image.name in html
    finally:
        shutil.rmtree(base_tmp, ignore_errors=True)

#!/usr/bin/env python3
"""CLI tool for Phase 3 authenticity scanning.

Usage:

  python cli/scan.py --in suspect.jpg --card out/card.html --assets out/
"""

import argparse
import json
import logging
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from watermark_lab.core.exceptions import ScanTimeoutError
from watermark_lab.core.logging_config import setup_logging
from watermark_lab.core.utils import load_image
from watermark_lab.scanner.card import AuthenticityScanner
from watermark_lab.scanner.ela import compute_ela


logger = logging.getLogger(__name__)


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Image-only authenticity scanner (Phase 3)")
    parser.add_argument("--in", dest="input_path", required=True, help="Input image path")
    parser.add_argument(
        "--card",
        dest="card_path",
        required=True,
        help="Output HTML path for Authenticity Card",
    )
    parser.add_argument(
        "--assets",
        dest="assets_dir",
        required=True,
        help="Directory for card JSON and auxiliary assets",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging (DEBUG)",
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Also attempt to generate PDF card (requires weasyprint)",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    setup_logging(level="DEBUG" if args.verbose else "INFO")

    input_path = Path(args.input_path).resolve()
    card_path = Path(args.card_path).resolve()
    assets_dir = Path(args.assets_dir).resolve()

    try:
        logger.info("Scanner CLI starting: input=%s", input_path)
        assets_dir.mkdir(parents=True, exist_ok=True)

        scanner = AuthenticityScanner()
        card = scanner.scan(input_path)
        card_json = card.to_json()

        # Save JSON card
        json_path = assets_dir / "card.json"
        json_path.write_text(json.dumps(card_json, indent=2), encoding="utf-8")
        logger.info("Wrote Authenticity Card JSON: %s", json_path)

        # Render a minimal HTML card (using the JSON)
        html = _render_html_card(card_json)
        card_path.parent.mkdir(parents=True, exist_ok=True)
        card_path.write_text(html, encoding="utf-8")
        logger.info("Wrote Authenticity Card HTML: %s", card_path)

        # Save ELA heatmap as an auxiliary asset
        img = load_image(input_path, grayscale=False)
        ela_res = compute_ela(img)
        ela_img = (ela_res.heatmap * 255.0).astype(np.uint8)
        ela_pil = Image.fromarray(ela_img, mode="L")
        ela_path = assets_dir / "ela_heatmap.png"
        ela_pil.save(ela_path)
        logger.info("Wrote ELA heatmap: %s", ela_path)

        # Optional PDF export
        if args.pdf:
            try:
                from weasyprint import HTML  # type: ignore[import]

                pdf_path = card_path.with_suffix(".pdf")
                HTML(filename=str(card_path)).write_pdf(str(pdf_path))
                logger.info("Wrote Authenticity Card PDF: %s", pdf_path)
            except Exception as e:
                logger.warning("Failed to generate PDF card: %s", e)

        print("\n✓ Scan complete!")
        print(f"  Input: {input_path}")
        print(f"  Risk: {card_json['forensics']['risk']}")
        print(f"  JSON Card: {json_path}")
        print(f"  HTML Card: {card_path}")
        print(f"  ELA Heatmap: {ela_path}")

        return 0

    except ScanTimeoutError as e:
        logger.error("Scan timeout: %s", e)
        print(f"\n✗ Scan timeout (E_SCAN_TIMEOUT): {e}", file=sys.stderr)
        return 2
    except Exception as e:
        logger.error("Scan failed: %s", e, exc_info=True)
        print(f"\n✗ Scan error: {e}", file=sys.stderr)
        return 1


def _render_html_card(card: dict) -> str:
    """Render a simple HTML Authenticity Card from JSON."""
    provenance = card.get("provenance", {})
    known = card.get("known_watermarks", {})
    forensics = card.get("forensics", {})
    caveats = card.get("caveats", [])

    risk = forensics.get("risk", "unknown")
    reasons = forensics.get("reasons", [])

    stability = known.get("stability", {})
    ela = forensics.get("ela", {})
    dj = forensics.get("double_jpeg", {})

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Authenticity Card - {card.get('image_id', '')}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 2rem; }}
    h1, h2, h3 {{ font-weight: 600; }}
    .section {{ margin-bottom: 1.5rem; }}
    .metric {{ font-family: monospace; }}
    .badge {{ display: inline-block; padding: 0.1rem 0.4rem; border-radius: 0.25rem; font-size: 0.8rem; }}
    .badge-low {{ background-color: #e0f7e9; color: #096b3e; }}
    .badge-medium {{ background-color: #fff4e5; color: #8a4b00; }}
    .badge-high {{ background-color: #fdecea; color: #b3261e; }}
  </style>
</head>
<body>
  <h1>Authenticity Card</h1>
  <div class="section">
    <h2>Summary</h2>
    <p><strong>Image ID:</strong> <span class="metric">{card.get('image_id', '')}</span></p>
    <p><strong>Risk Level:</strong>
      <span class="badge badge-{risk}">{risk.upper()}</span>
    </p>
    <p><strong>Generated At:</strong> {card.get('timestamp', '')}</p>
  </div>

  <div class="section">
    <h2>Credentials (C2PA)</h2>
    <p>Present: {provenance.get('present', False)}</p>
    <p>Verified: {provenance.get('verified', False)}</p>
  </div>

  <div class="section">
    <h2>Known Watermarks</h2>
    <p><strong>Stability invisible watermark:</strong> present={stability.get('present', False)}</p>
  </div>

  <div class="section">
    <h2>Forensics</h2>
    <p><strong>ELA score:</strong> {ela.get('score', 'N/A')}</p>
    <p><strong>Double-JPEG:</strong> q1={dj.get('q1')}, q2={dj.get('q2')}, mismatch={dj.get('mismatch')}</p>
    <h3>Top Reasons</h3>
    <ul>
      {''.join(f'<li>{r}</li>' for r in reasons)}
    </ul>
  </div>

  <div class="section">
    <h2>Caveats</h2>
    <ul>
      {''.join(f'<li>{c}</li>' for c in caveats)}
    </ul>
  </div>
</body>
</html>
"""
    return html


if __name__ == "__main__":
    raise SystemExit(main())

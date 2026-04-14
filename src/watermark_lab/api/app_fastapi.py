"""Minimal FastAPI app for Phase 3 scanner.

Exposes:
  - POST /scan  (multipart image upload) → JSON Authenticity Card
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
import tempfile
import os

from fastapi import FastAPI, File, HTTPException, UploadFile

from watermark_lab.core.exceptions import ScanTimeoutError
from watermark_lab.scanner.card import AuthenticityScanner


app = FastAPI(title="Watermark Lab Scanner API", version="1.0.0")
scanner = AuthenticityScanner()


@app.post("/scan")
async def scan_image(file: UploadFile = File(...)) -> Dict[str, Any]:
    """Scan an uploaded image and return an Authenticity Card."""
    tmp_path: Path
    try:
        suffix = Path(file.filename or "upload").suffix or ".png"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            contents = await file.read()
            tmp.write(contents)
            tmp_path = Path(tmp.name)

        card = scanner.scan(tmp_path)
        return card.to_json()

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except ScanTimeoutError as e:
        raise HTTPException(status_code=504, detail="scan timeout") from e
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    finally:
        try:
            if 'tmp_path' in locals() and tmp_path.exists():
                os.remove(tmp_path)
        except Exception:
            # Best-effort cleanup; ignore errors
            pass

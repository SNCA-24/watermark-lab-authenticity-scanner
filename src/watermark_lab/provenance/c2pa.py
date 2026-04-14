"""C2PA provenance integration (Phase 2A/3).

Thin wrapper around the external `c2patool` binary used to attach C2PA
manifests to images and to verify existing manifests.

Design goals:
  - Never silently assume the tool exists: raise C2PAToolMissingError when
    not available so callers can surface a clear error code.
  - Keep the API small and explicit for easy testing and mocking.
  - Avoid hard dependencies in inner loops; only CLI/batch/reporting should
    call this module.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict

from watermark_lab.core.exceptions import C2PAToolMissingError, WatermarkLabError

logger = logging.getLogger(__name__)


def _ensure_c2patool_available() -> None:
    """Raise C2PAToolMissingError if `c2patool` is not on PATH."""
    if shutil.which("c2patool") is None:
        logger.error("c2patool binary not found on PATH")
        raise C2PAToolMissingError()


def attach_manifest(
    in_path: Path,
    out_path: Path,
    meta_path: Path,
    timeout_sec: int = 30,
) -> None:
    """Attach a C2PA manifest to an image using `c2patool`.

    This function assumes a recent `c2patool` CLI where the basic pattern:

        c2patool input.png --manifest meta.json --output signed.png

    attaches the manifest contained in `meta.json` and writes the signed
    output to `signed.png`.
    """
    _ensure_c2patool_available()

    in_path = in_path.resolve()
    out_path = out_path.resolve()
    meta_path = meta_path.resolve()

    if not in_path.is_file():
        raise WatermarkLabError(f"Input image does not exist: {in_path}")
    if not meta_path.is_file():
        raise WatermarkLabError(f"Metadata JSON does not exist: {meta_path}")

    cmd = [
        "c2patool",
        str(in_path),
        "--manifest",
        str(meta_path),
        "--output",
        str(out_path),
    ]

    logger.info("Running c2patool attach: %s", " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired as e:
        logger.error("c2patool attach timed out after %s seconds", timeout_sec)
        raise WatermarkLabError(f"c2patool attach timed out after {timeout_sec} seconds") from e

    if proc.returncode != 0:
        logger.error("c2patool attach failed: %s", proc.stderr.strip())
        raise WatermarkLabError(f"c2patool attach failed: {proc.stderr.strip()}")

    logger.info("c2patool attach completed: %s -> %s", in_path, out_path)


def verify_manifest(
    in_path: Path,
    timeout_sec: int = 30,
) -> Dict[str, Any]:
    """Verify a C2PA manifest using `c2patool`.

    Returns a dictionary with:
      - present: bool          # whether any manifest/provenance was detected
      - verified: bool         # whether verification passed (exit code 0)
      - raw_output: str        # raw stdout from c2patool

    The exact JSON structure output by `c2patool` may vary; this wrapper
    treats the exit code as the primary verification signal and exposes
    the raw stdout for higher-level parsing or reporting.
    """
    _ensure_c2patool_available()

    in_path = in_path.resolve()
    if not in_path.is_file():
        raise WatermarkLabError(f"Input image does not exist: {in_path}")

    cmd = [
        "c2patool",
        str(in_path),
        "--json",
    ]

    logger.info("Running c2patool verify: %s", " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
    except subprocess.TimeoutExpired as e:
        logger.error("c2patool verify timed out after %s seconds", timeout_sec)
        raise WatermarkLabError(f"c2patool verify timed out after {timeout_sec} seconds") from e

    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    verified = proc.returncode == 0

    if stderr.strip():
        logger.debug("c2patool verify stderr: %s", stderr.strip())

    present = bool(stdout.strip()) or verified

    result: Dict[str, Any] = {
        "present": present,
        "verified": verified,
        "raw_output": stdout,
    }

    # Best-effort parse of JSON to expose a richer summary if available.
    try:
        data = json.loads(stdout)
        result["parsed"] = data
    except Exception:
        # Leave raw_output as-is; callers can inspect it.
        pass

    logger.info(
        "c2patool verify completed: present=%s, verified=%s, exit_code=%s",
        present,
        verified,
        proc.returncode,
    )

    return result

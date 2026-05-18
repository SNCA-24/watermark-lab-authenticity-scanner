# Watermark Lab

A Python toolkit for invisible image watermarking, robustness experiments, provenance checks, and multi-signal authenticity scanning. The strongest supported public path in this repo is a local CLI workflow that scans an image and produces an authenticity card plus forensic artifacts.

## Tech Stack Snapshot

- **Core:** Python, NumPy, Pillow, PyWavelets, scikit-image, PyYAML
- **Scanner / Forensics:** FastAPI (optional API surface), ELA, heuristic double-JPEG analysis, optional `c2patool`, optional Stability `invisible-watermark`
- **Evaluation / Robustness:** OpenCV-based attack utilities, PSNR, SSIM, BER, correlation metrics
- **Engineering:** setuptools packaging, `pytest`, GitHub Actions smoke CI

## Why This Project Exists

Image authenticity is rarely answered by a single signal. Provenance metadata may be missing, watermarks can be absent or stripped, and forensic cues are useful but probabilistic. This project packages those tradeoffs into one local-first toolkit that explores:

- invisible watermark embedding and extraction
- robustness under common image attacks
- provenance verification through C2PA when tooling is available
- an authenticity-scan flow that combines multiple weak signals into one review artifact

The project is useful as a portfolio artifact because it shows computer-vision workflow design, evaluation thinking, packaging, testing, and honest handling of uncertainty instead of overclaiming classifier certainty.

## What This Project Builds

This repository currently builds:

- a packaged Python codebase under `src/watermark_lab/`
- DWT-based watermark embedding and non-blind extraction primitives
- image-quality and watermark-recovery metrics
- a configurable attack suite for robustness experiments
- a multi-signal authenticity scanner that outputs JSON, HTML, and an ELA heatmap
- a small FastAPI `/scan` endpoint as an early API surface
- smoke tests, unit tests, and a GitHub Actions smoke workflow
- preserved sample artifacts and result figures for recruiter-visible evidence

The supported public entry path is the authenticity-scan CLI. Broader report-generation, UI, and legacy workflow surfaces are present in the repo history but not positioned here as fully re-verified public paths.

## Architecture / Workflow

```mermaid
flowchart LR
    A["Input image"] --> B["watermark-lab-scan CLI"]
    B --> C["AuthenticityScanner"]
    C --> D["Input validation + config"]
    C --> E["C2PA verification"]
    C --> F["Known watermark check"]
    C --> G["Forensic heuristics"]
    G --> G1["ELA"]
    G --> G2["Double-JPEG heuristic"]
    C --> H["Risk aggregation + caveats"]
    H --> I["card.json"]
    H --> J["card.html"]
    G1 --> K["ela_heatmap.png"]
```

| Component | Purpose |
| --- | --- |
| `core/` | image loading, config hierarchy, logging, metrics, DWT helpers, exceptions |
| `scanner/` | authenticity scanner orchestration, ELA, double-JPEG heuristic, Stability watermark interface |
| `provenance/` | thin wrapper around external `c2patool` attach/verify flows |
| `cli/` | supported `watermark-lab-scan` entrypoint |
| `api/` | early FastAPI `/scan` endpoint |
| `tests/` | smoke, unit, integration, and synthetic fixture coverage |

## Key Features

### Scanner Features

- Generates a machine-readable authenticity card JSON
- Generates a human-readable HTML authenticity card
- Writes an ELA heatmap image as an auxiliary forensic artifact
- Combines provenance, known-watermark, and forensic signals into a low/medium/high risk label
- Emits explicit caveats so missing signals are not misread as proof of authenticity

### Watermarking / Evaluation Features

- DWT-based embedding with configurable wavelet, levels, sub-bands, and embedding strength
- Non-blind extraction using the original cover image as side information
- PSNR, SSIM, BER, and watermark correlation utilities
- Deterministic JPEG, noise, rotation, scale/crop, and combo attacks via JSON profile expansion

### Engineering Features

- Editable package install with a console script entrypoint
- Packaged YAML defaults and configuration override hierarchy
- Smoke tests for imports, packaged defaults, CLI artifact generation, and embed/extract round trip
- GitHub Actions smoke workflow on `push` and `pull_request`

## Technical Implementation

### Core Components

- `src/watermark_lab/core/dwt.py` implements DWT watermark embedding and non-blind extraction over selected sub-bands.
- `src/watermark_lab/core/metrics.py` provides PSNR, SSIM, BER, and difference-visualization helpers.
- `src/watermark_lab/core/attacks.py` implements reproducible JPEG, Gaussian noise, rotation, scale/crop, and combo attacks.
- `src/watermark_lab/core/config.py` loads packaged defaults, user config, project config, and environment overrides.
- `src/watermark_lab/core/utils.py` handles image loading, normalization, format checks, dimension validation, hashing, and safe path joining.

### Authenticity Scan Flow

- `src/watermark_lab/scanner/card.py` is the main orchestrator.
- It validates the input, optionally downsamples for scanner limits, runs provenance verification, runs the Stability watermark interface, computes ELA and double-JPEG heuristics, then aggregates the signals into a risk label and top reasons.
- `src/watermark_lab/cli/scan.py` writes three artifacts for the supported flow:
  - `card.json`
  - `card.html`
  - `ela_heatmap.png`
- Optional PDF export is attempted only when `weasyprint` is installed.

### API Surface

- `src/watermark_lab/api/app_fastapi.py` exposes `POST /scan`.
- The API saves the upload to a temporary file, calls the same scanner orchestration, returns JSON, and performs best-effort temp-file cleanup.
- This API path is present but not framed here as the primary verified public demo path.

### Verification Hooks

- `tests/smoke/test_imports.py` checks package imports and packaged defaults.
- `tests/smoke/test_scan_cli.py` checks that the CLI creates JSON, HTML, and ELA artifacts.
- `tests/smoke/test_embed_extract.py` checks a small round trip with correlation and SSIM thresholds.
- `tests/unit/test_attacks.py` checks deterministic attack behavior and profile expansion.
- `tests/unit/test_scanner_signals.py` checks Stability stub semantics plus ELA and double-JPEG behavior.
- `.github/workflows/smoke.yml` installs `.[dev]` and runs `pytest tests/smoke -q`.

## Data / Inputs / Assumptions

- The repo ships synthetic test fixtures under `tests/fixtures/`.
- The fixtures include grayscale and RGB patterns at 512x512 and 1920x1080, plus simple watermark logos.
- The fixture README states these images are synthetically generated and public domain (CC0).
- The supported scanner demo uses `assets/demo_inputs/gray_gradient_512.png`.
- The scanner accepts PNG, JPEG, TIFF, and BMP according to the packaged defaults.
- Input validation enforces file-size and dimension constraints from `src/watermark_lab/resources/defaults.yaml`.
- No large real-world datasets or model weights are committed in the supported public path.

Assumptions that matter:

- the watermarking flow is non-blind and requires the original cover image during extraction
- the authenticity scanner is heuristic and rules-based, not a trained authenticity classifier
- provenance verification depends on an external `c2patool` binary when C2PA support is needed

## Methodology / Approach

The repo covers three related but distinct problem slices:

1. **Watermarking:** embed a watermark into wavelet-domain sub-bands, then recover it later with the original image available as side information.
2. **Robustness evaluation:** measure how watermark recovery and image quality behave under recompression, noise, geometric perturbation, and combo attacks.
3. **Authenticity scanning:** combine multiple imperfect signals into a structured artifact rather than claiming one definitive authenticity decision.

The scanner logic intentionally favors explicit caveats over opaque confidence scoring:

- provenance can lower or raise risk depending on whether credentials are present and verified
- a known watermark signal can raise risk if detected
- high ELA residuals can raise risk
- double-JPEG ambiguity can raise risk
- absence of signals is not treated as proof of authenticity

## Evaluation / Results

This repo contains evidence of correctness and utility, but not a full text benchmark report with aggregate metrics.

| Evidence | What it shows | Claim boundary |
| --- | --- | --- |
| `tests/smoke/test_embed_extract.py` | tiny embed/extract round trip with `correlation >= 0.90` and `SSIM >= 0.90` | small supported check, not a broad benchmark claim |
| `tests/integration/test_phase1_full.py` | additional Phase 1 evaluation intent is preserved in the repo | not presented here as a currently verified public path |
| `tests/smoke/test_scan_cli.py` | CLI generates `card.json`, `card.html`, and `ela_heatmap.png` | confirms the supported output path |
| `results/figures/` | preserved plots for imperceptibility, robustness, and scan latency | demonstrates evaluation surfaces, not exact numeric claims in this README |
| `.github/workflows/smoke.yml` | CI installs the package and runs smoke tests | reproducibility / engineering proof |

Interpretation:

- The root-level packaged path has a credible local demo and smoke-test story.
- The repo clearly contains evaluation-oriented code and artifacts.
- Exact benchmark tables are not committed in the supported public path, so this README does not claim specific BER, latency, or robustness numbers beyond what the tests encode.

## Demo / Example Outputs

### Sample Authenticity Card

![Sample authenticity card](assets/screenshots/sample_authenticity_card.png)

Checked-in sample outputs:

- screenshot: `assets/screenshots/sample_authenticity_card.png`
- HTML artifact: `assets/screenshots/sample_authenticity_card.html`
- preserved result figures: `results/figures/phase1_corr_vs_alpha.png`, `results/figures/phase1_ssim_vs_alpha.png`, `results/figures/phase2a_alpha0008_ber_vs_attack.png`, `results/figures/phase2a_alpha0012_ber_vs_attack.png`, `results/figures/phase3_latency_hist.png`

Example supported output files:

- `out/card.html`
- `out/assets/card.json`
- `out/assets/ela_heatmap.png`

## Reproducibility / Quickstart

### Install

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

### Run the Supported Demo

```bash
watermark-lab-scan \
  --in assets/demo_inputs/gray_gradient_512.png \
  --card out/card.html \
  --assets out/assets
```

Expected outputs:

- `out/card.html`
- `out/assets/card.json`
- `out/assets/ela_heatmap.png`

### Run Smoke Tests

```bash
pytest tests/smoke -q
```

### Optional API Surface

Install API extras:

```bash
pip install -e .[api]
```

Run the API:

```bash
uvicorn watermark_lab.api.app_fastapi:app --host 127.0.0.1 --port 8000
```

Notes:

- The supported scan path does not require `c2patool`. If the binary is missing, provenance falls back to a not-supported result instead of crashing the scan.
- Optional extras exist for API, UI, reports, and watermark integrations, but they are not positioned here as fully re-verified public paths.

## Repository Structure

```text
.
├── assets/
│   ├── demo_inputs/
│   └── screenshots/
├── configs/
│   └── profiles/
├── docs/
├── results/
│   └── figures/
├── src/
│   └── watermark_lab/
├── tests/
│   ├── fixtures/
│   ├── integration/
│   ├── smoke/
│   └── unit/
├── pyproject.toml
└── README.md
```

Notes:

- `src/watermark_lab/` is the supported packaged public path.
- `docs/academic_archive/` preserves selected historical/academic context, but it is not the main entry path described in this README.

## Ownership / What I Built In This Public Repo

This public repository surfaces the package path, artifacts, and validation flow that I prepared as the supported portfolio-facing version of the project.

In the version published here, I:

- structured the public-facing code under `src/watermark_lab/`
- exposed a supported CLI scan path through `watermark-lab-scan`
- kept the scanner orchestration, DWT watermarking primitives, metrics, attack utilities, configs, and sample artifacts visible in the public repo
- added smoke tests and a lightweight GitHub Actions smoke workflow for the supported path
- curated recruiter-visible outputs such as the sample authenticity card and evaluation figures

Scope note:

- this README describes the supported public path that is shipped in this repository today
- archived academic context may still appear under `docs/`, but it is not presented here as an equally supported runtime surface

## Design Decisions and Tradeoffs

| Decision | Why | Tradeoff / Alternative |
| --- | --- | --- |
| Center the public README on the CLI scanner | it is the most direct, reproducible, recruiter-friendly path in the repo today | broader UI/report flows remain out of the supported public story |
| Use DWT watermarking with non-blind extraction | it keeps the watermarking implementation concrete and inspectable | it is not a universal blind detector and requires side information |
| Use a heuristic authenticity scanner instead of a trained classifier | the signal sources are explicit, inspectable, and easy to explain | outputs are suggestive, not ground truth |
| Keep C2PA support behind an external tool wrapper | avoids hard dependency assumptions and keeps failure modes explicit | provenance verification is only as available as the local `c2patool` install |
| Provide a Stability watermark interface with a documented stub fallback | preserves a clean extension point without pretending proprietary inference is always available | default behavior cannot prove presence or absence of Stability watermarks |
| Keep config local-first with packaged defaults and override layers | makes the demo easy to run while allowing controlled overrides | this is simpler than a production config/service-discovery setup |
| Use smoke CI instead of claiming full end-to-end coverage | supports a truthful reproducibility story for the verified path | optional extras and legacy workflows remain lightly verified |

## Limitations / Honest Scope

This project demonstrates local authenticity tooling and evaluation helpers, but it does not claim production deployment, real-world adoption, or a fully consolidated media-authenticity platform.

Current limitations:

- the first-pass supported public workflow is the CLI scan path, not the full UI/report stack
- the watermarking flow is non-blind and depends on the original cover image at extraction time
- the scanner uses heuristic signals rather than a trained authenticity classifier
- absence of provenance or watermarks does not imply authenticity
- Stability watermark detection defaults to a stub when the optional library is unavailable
- C2PA verification depends on an external binary
- benchmark figures are present, but aggregate numeric result tables are not committed in the supported public path
- the repository focuses on a curated supported path; archived context may still exist under `docs/`, but broader historical workflows are intentionally not presented as equally supported

Claim boundary:

This repo demonstrates watermarking primitives, evaluation helpers, and a local authenticity-scan workflow. It does not claim hosted deployment, production moderation usage, or definitive authenticity classification.

## Future Improvements

- expand CI beyond smoke coverage to include optional extras and a wider integration path
- migrate more benchmark/report/API workflows into the root-level packaged path
- add a small checked-in JSON example alongside the screenshot for faster skim review
- expand the public repo only where it improves the supported path, while keeping historical and academic context clearly secondary
- add clearer benchmark manifests or summary tables for the preserved result figures

## Skills Demonstrated

### AI / ML

- DWT-based watermark embedding and non-blind extraction
- image-quality and watermark-recovery evaluation with PSNR, SSIM, BER, and correlation
- heuristic computer-vision authenticity assessment through ELA and double-JPEG analysis
- multi-signal risk aggregation with explicit caveats and decision logic

### Data / Analytics

- synthetic fixture design for controlled evaluation
- attack-profile expansion from JSON configuration
- reproducible metric computation and artifact generation
- evaluation framing across image quality, robustness, and latency surfaces

### Engineering / Systems

- Python package structuring under `src/`
- CLI design for reproducible local workflows
- optional FastAPI surface for the same scanner logic
- config hierarchy and packaged defaults
- smoke testing and GitHub Actions CI
- artifact-oriented outputs for JSON, HTML, and images

### Product / Business

- explicit trust boundaries around authenticity claims
- local-first demo design for reviewer usability
- scoped portfolio packaging of a broader academic/experimental codebase
- honest documentation of limitations, deferred surfaces, and tradeoffs

## License

This repository is licensed under the MIT License.

See `LICENSE` at the repo root for the full text.

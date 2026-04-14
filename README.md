# Watermark Lab

Invisible image watermarking, robustness benchmarking, provenance checks, and authenticity scanning in one applied media-authenticity toolkit.

| Supported now | Deferred for now |
| --- | --- |
| Editable install with `pip install -e .[dev]` | Full benchmark/report workflows |
| Authenticity scan CLI on the bundled demo image | API and Streamlit surfaces as supported entry paths |
| `pytest tests/smoke -q` smoke validation | Full cleanup of the legacy `group9_sourcecode_20251202/` workspace |
| Screenshot + sample card output: [`sample_authenticity_card.png`](assets/screenshots/sample_authenticity_card.png), [`sample_authenticity_card.html`](assets/screenshots/sample_authenticity_card.html) | Optional extras and external tooling beyond the scan path |

## Why This Project Matters
Image authenticity is rarely answered by a single signal. Watermarks can be stripped or absent, provenance metadata may not exist, and forensic heuristics are useful but imperfect. This repository packages those tradeoffs into a modular system that explores:

- invisible watermark embedding and extraction
- robustness evaluation under common image attacks
- C2PA provenance verification when tooling is available
- an authenticity scan flow that combines multiple weak signals into one artifact

For portfolio purposes, the strongest supported path today is the **authenticity scan CLI**. It is the fastest way to see the system design, packaging, and reproducibility story without pulling in the heavier deferred surfaces.

## What This Repository Includes
- A packaged Python codebase under `src/watermark_lab/`
- DWT-based invisible watermarking primitives and image-quality metrics
- A multi-signal authenticity scanner that combines provenance, known-watermark checks, and forensic heuristics
- Smoke tests for package imports, CLI scan flow, and a tiny embed/extract round trip
- Preserved benchmark figures covering imperceptibility, robustness, and scan latency

## Supported Quickstart
The first-pass supported path is the **authenticity scan CLI flow**.

A lightweight GitHub Actions workflow now runs the same packaged smoke path on `push` and `pull_request` with Python 3.11.

### Install
```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

### Demo
```bash
watermark-lab-scan \
  --in assets/demo_inputs/gray_gradient_512.png \
  --card out/card.html \
  --assets out/assets
```

### Test
```bash
pytest tests/smoke -q
```

## Supported Outputs
The supported demo generates:

- `out/card.html`: human-readable authenticity card
- `out/assets/card.json`: machine-readable scan result
- `out/assets/ela_heatmap.png`: visual forensic artifact from error level analysis
- checked-in screenshot: [`assets/screenshots/sample_authenticity_card.png`](assets/screenshots/sample_authenticity_card.png)
- checked-in sample HTML card: [`assets/screenshots/sample_authenticity_card.html`](assets/screenshots/sample_authenticity_card.html)

The scan path does **not** require `c2patool`. If it is unavailable, provenance checking degrades gracefully and the scan still completes with an explicit “not supported” provenance result.

## Architecture / System Overview
```mermaid
flowchart LR
    A["Input image"] --> B["CLI scan entrypoint"]
    B --> C["Scanner orchestrator"]
    C --> D["C2PA provenance check"]
    C --> E["Known watermark check"]
    C --> F["Forensic heuristics"]
    F --> F1["ELA"]
    F --> F2["Double-JPEG signal"]
    C --> G["Risk aggregation"]
    G --> H["Authenticity Card JSON"]
    G --> I["HTML card + assets"]
```

Current root-level packaged modules:

- `core/`: image loading, config, metrics, DWT helpers, logging, exceptions
- `scanner/`: authenticity card builder, ELA, double-JPEG heuristic, known-watermark detector stub
- `provenance/`: wrapper around external `c2patool`
- `cli/`: supported `watermark-lab-scan` entrypoint
- `api/`: early FastAPI surface copied into the packaged path, but not part of the first-pass supported install/demo story

## Results / Benchmark Highlights
This repo keeps a small set of recruiter-visible result artifacts in [`results/figures/`](results/figures/):

- [`phase1_corr_vs_alpha.png`](results/figures/phase1_corr_vs_alpha.png): watermark recovery correlation vs embedding strength
- [`phase1_ssim_vs_alpha.png`](results/figures/phase1_ssim_vs_alpha.png): image-quality cost vs embedding strength
- [`phase2a_alpha0008_ber_vs_attack.png`](results/figures/phase2a_alpha0008_ber_vs_attack.png): robustness under common attacks at one operating point
- [`phase2a_alpha0012_ber_vs_attack.png`](results/figures/phase2a_alpha0012_ber_vs_attack.png): robustness at a stronger embedding setting
- [`phase3_latency_hist.png`](results/figures/phase3_latency_hist.png): scan latency distribution

The practical takeaway is the expected one: stronger watermark embedding helps robustness but increases image distortion, and provenance plus forensic heuristics are complementary rather than interchangeable.

## Repo Structure
```text
.
├── assets/
│   └── demo_inputs/
├── configs/
│   └── profiles/
├── results/
│   └── figures/
├── src/
│   └── watermark_lab/
├── tests/
│   ├── fixtures/
│   ├── smoke/
│   ├── integration/
│   └── unit/
├── pyproject.toml
└── README.md
```

Notes:

- The supported public path is the root-level packaged code under `src/watermark_lab/`.
- `group9_sourcecode_20251202/` is intentionally kept in place as a legacy workspace for deferred secondary surfaces. It is not the supported public entry path.

## Limitations And Caveats
- The first-pass supported workflow is the scan CLI, not the full benchmark/report/UI stack.
- The watermarking flow is **non-blind**: extraction depends on side information and should not be presented as a universal detector.
- The authenticity scanner uses **heuristic signals**, not a trained authenticity classifier. Outputs are useful as structured evidence, not ground truth.
- Missing provenance or missing watermarks does **not** imply authenticity.
- `c2patool` is optional and currently external; provenance checks fall back gracefully when it is unavailable.
- Only the smoke-test path is currently verified as part of the root-level packaged flow.

## Deferred / Secondary Surfaces
These remain part of the repo’s technical story, but they are not the first-pass supported path yet:

- broader robustness benchmarking workflows
- report-generation flows
- FastAPI and Streamlit surfaces
- additional legacy tests and configs still held under `group9_sourcecode_20251202/`

Those surfaces should be treated as **present but not yet fully re-verified** after the packaging cleanup.

## Future Improvements
- Expand CI beyond the smoke path to cover optional extras and deferred surfaces
- Migrate more benchmark/report/API flows into the root-level packaged path
- Remove remaining bulk legacy data from the deferred workspace
- Add one or two more curated screenshots beyond the current sample authenticity card preview
- Verify optional extras for API, UI, reporting, and external provenance tooling

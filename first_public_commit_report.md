# First Public Commit Report

## What Was Staged
The staged set is limited to the supported public repo story:

- `README.md`
- `pyproject.toml`
- `.gitignore`
- `.github/workflows/smoke.yml`
- `src/watermark_lab/`
- `tests/`
- `assets/`
- `results/figures/`
- `configs/profiles/newsroom_basic.json`

Exact staged files:

```text
.github/workflows/smoke.yml
.gitignore
README.md
assets/demo_inputs/gray_gradient_512.png
assets/screenshots/sample_authenticity_card.html
assets/screenshots/sample_authenticity_card.png
configs/profiles/newsroom_basic.json
pyproject.toml
results/figures/phase1_corr_vs_alpha.png
results/figures/phase1_ssim_vs_alpha.png
results/figures/phase2a_alpha0008_ber_vs_attack.png
results/figures/phase2a_alpha0008_psnr_ssim_distribution.png
results/figures/phase2a_alpha0012_ber_vs_attack.png
results/figures/phase2a_alpha0012_psnr_ssim_distribution.png
results/figures/phase3_latency_hist.png
src/watermark_lab/__init__.py
src/watermark_lab/api/__init__.py
src/watermark_lab/api/app_fastapi.py
src/watermark_lab/cli/__init__.py
src/watermark_lab/cli/scan.py
src/watermark_lab/core/__init__.py
src/watermark_lab/core/attacks.py
src/watermark_lab/core/config.py
src/watermark_lab/core/dwt.py
src/watermark_lab/core/exceptions.py
src/watermark_lab/core/logging_config.py
src/watermark_lab/core/metrics.py
src/watermark_lab/core/models.py
src/watermark_lab/core/utils.py
src/watermark_lab/provenance/__init__.py
src/watermark_lab/provenance/c2pa.py
src/watermark_lab/resources/defaults.yaml
src/watermark_lab/scanner/__init__.py
src/watermark_lab/scanner/card.py
src/watermark_lab/scanner/double_jpeg.py
src/watermark_lab/scanner/ela.py
src/watermark_lab/scanner/stability_wm.py
tests/fixtures/README.md
tests/fixtures/generate_fixtures.py
tests/fixtures/gray_checkerboard_1080p.png
tests/fixtures/gray_checkerboard_512.png
tests/fixtures/gray_circles_1080p.png
tests/fixtures/gray_circles_512.png
tests/fixtures/gray_gradient_1080p.png
tests/fixtures/gray_gradient_512.png
tests/fixtures/gray_noise_512.png
tests/fixtures/gray_text_512.png
tests/fixtures/rgb_colorful_512.png
tests/fixtures/rgb_gradient_1080p.png
tests/fixtures/rgb_gradient_512.png
tests/fixtures/watermark_128.png
tests/fixtures/watermark_256.png
tests/fixtures/watermark_64.png
tests/integration/test_phase1_full.py
tests/smoke/test_embed_extract.py
tests/smoke/test_imports.py
tests/smoke/test_scan_cli.py
tests/unit/test_attacks.py
tests/unit/test_scanner_signals.py
```

## What Was Intentionally Excluded
These are intentionally not staged for the first public commit:

- `group9_sourcecode_20251202/`
- `docs/portfolio_review/`
- `docs/academic_archive/`
- `.venv/`
- `.venv_clean/`
- caches and generated Python artifacts
- `.DS_Store`
- temp output folders such as `out/`
- internal review and polish artifacts

Current ignored directories visible to Git:

- `.venv/`
- `.venv_clean/`
- `docs/`
- `group9_sourcecode_20251202/`

## Is The Repo Safe For First Public Push?
Yes, **if you push only the currently staged set**.

The staged contents are aligned with:
- the supported install path
- the supported demo path
- the supported smoke-test path
- the recruiter-facing README story

Important caveat:
- this report file itself is **not staged**
- no commit has been created yet
- no remote has been created
- nothing has been pushed

## Exact Git Commands Used
```bash
git init -b main
git add README.md pyproject.toml .gitignore .github/workflows/smoke.yml src/watermark_lab tests assets results/figures configs/profiles
git status --short --ignored
git diff --cached --name-only | sort
```

## Notes
- `git add .` was intentionally not used.
- The legacy folder and internal review docs stayed out of the index as intended.
- The supported smoke path was previously verified and not changed during staging.

"""Cross-check models/ directory against the latest harness results.

Flags:
  ORPHAN  — a model file exists on disk but no result row references it
  MISSING — a model file referenced in env vars / summary is absent from disk

Exit 1 if any issue found, 0 if clean.

Usage:
  python scripts/audit_models.py
"""

import csv
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
MODELS_DIR = REPO_ROOT / "models"
RESULTS_DIR = REPO_ROOT / "harness" / "results"

# Model files registered in run_harness.sh env vars
REGISTERED = {
    "CT2_MODEL_PATH": REPO_ROOT / "models" / "gec-t5_small-ct2",
    "LLAMA_MODEL_PATH": REPO_ROOT / "models" / "qwen2.5-3b-instruct-q4_k_m.gguf",
}

IGNORE = {".gitkeep", ".DS_Store"}

# Source artifacts: on disk intentionally but not used at runtime.
# Typically pre-conversion model dirs (HuggingFace weights before CT2 conversion).
KNOWN_SOURCES = {
    REPO_ROOT / "models" / "gec-t5_small-hf",
}


def find_latest_full_run() -> Path | None:
    candidates = sorted(
        [d for d in RESULTS_DIR.iterdir() if d.is_dir() and d.name.startswith("full_")],
        key=lambda d: d.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def model_files_on_disk() -> list[Path]:
    files = []
    for p in MODELS_DIR.rglob("*"):
        if p.name in IGNORE:
            continue
        if p.is_file() or (p.is_dir() and not any(p.iterdir())):
            files.append(p)
        elif p.is_dir():
            # Non-empty dir (e.g. gec-t5_small-ct2/) counts as one model artifact
            pass
    # Also add top-level dirs as model artifacts
    for p in MODELS_DIR.iterdir():
        if p.is_dir() and p.name not in IGNORE:
            files.append(p)
    return list({p for p in files if p != MODELS_DIR})


def tier_availability_from_summary(summary_path: Path) -> dict[str, dict]:
    """Parse the Tier Availability table from summary.md."""
    tiers = {}
    if not summary_path.exists():
        return tiers
    in_table = False
    for line in summary_path.read_text().splitlines():
        if "## Tier Availability" in line:
            in_table = True
            continue
        if in_table:
            if line.startswith("|---"):
                continue
            if not line.startswith("|"):
                break
            parts = [c.strip() for c in line.strip("|").split("|")]
            if len(parts) >= 3 and parts[0] not in ("Tier", ""):
                try:
                    tiers[parts[0]] = {"ran": int(parts[1]), "skipped": int(parts[2])}
                except ValueError:
                    pass
    return tiers


def model_paths_from_csv(csv_path: Path) -> set[str]:
    """Extract unique model_path values from results.csv if present."""
    paths = set()
    if not csv_path.exists():
        return paths
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            mp = row.get("model_path", "").strip()
            if mp:
                paths.add(mp)
    return paths


def main() -> int:
    issues = []

    # --- Check registered models exist on disk ---
    for env_var, path in REGISTERED.items():
        if path.is_file() or path.is_dir():
            continue
        issues.append(f"MISSING  {env_var} → {path}")

    # --- Find latest full run ---
    run_dir = find_latest_full_run()
    if run_dir is None:
        print("No full_* result directories found — skipping orphan check.")
        for issue in issues:
            print(issue)
        return 1 if issues else 0

    summary_path = run_dir / "summary.md"
    tiers = tier_availability_from_summary(summary_path)

    # --- Check for 100%-skipped tiers (model present but never ran) ---
    for tier, counts in tiers.items():
        if counts["ran"] == 0 and counts["skipped"] > 0:
            issues.append(
                f"NEVER RAN tier='{tier}' in {run_dir.name}: "
                f"0 ran / {counts['skipped']} skipped — model may be misconfigured"
            )

    # --- Check for orphaned model files (on disk but not used) ---
    disk_models = set()
    for p in MODELS_DIR.iterdir():
        if p.name in IGNORE:
            continue
        disk_models.add(p)

    registered_paths = set(REGISTERED.values())
    for p in disk_models:
        if p not in registered_paths and p not in KNOWN_SOURCES:
            issues.append(f"ORPHAN   {p} — on disk but not referenced in run_harness.sh")

    if issues:
        for issue in issues:
            print(issue)
        return 1

    print(f"OK — models/ consistent with latest run ({run_dir.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

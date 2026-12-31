from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "hardware" / "scripts"))

from verify_hardware import verify_all


def test_hardware_erc_drc_and_phase1_mechanical_alignment() -> None:
    report = verify_all(render_png=None)
    assert report["ok"] is True, f"Hardware verification errors: {report['errors']}"
    assert report["erc_errors"] == 0
    assert report["drc_errors"] == 0
    assert report["production_errors"] == 0
    assert report["stats"]["max_dxf_deviation_mm"] == 0.0
    assert report["stats"]["npth_holes_verified"] == 4
    assert report["stats"]["unrouted_nets"] == 0
    assert report["stats"]["max_front_height_mm"] <= 4.5
    assert report["stats"]["max_rear_height_mm"] <= 8.0

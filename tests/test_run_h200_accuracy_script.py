"""The H200 run script must import the run-spec loader from the runner module."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_h200_run_script_imports() -> None:
    path = ROOT / "scripts" / "01b_run_h200_accuracy.py"
    spec = importlib.util.spec_from_file_location("h200_accuracy_script", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(module.main)

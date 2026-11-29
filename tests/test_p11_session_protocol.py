"""Phase 11 session protocol guards.

Each test here pins a defect found in the 2026-11-29 pre-run audit: the block
phase that was not randomised, the block record that could not form
``E(k) = sum_b J_b / sum_b C_b``, calibration factors leaking across sessions,
and a repeat gate read from the wrong protocol.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from tests.test_repeat_depths import (  # noqa: F401
    _write_config,
    _write_processed,
)

from rag_energy.runner import (
    _apply_block_factors,
    run_block_calibration,
    run_repeat_cv,
)


class ClockSampler:
    """Samples on the real monotonic clock, because block windows use it."""

    def __init__(self, interval_ms: int) -> None:
        self.interval_ms = interval_ms
        self._samples: list = []

    def start(self) -> None:
        from rag_energy.energy.nvml_sampler import PowerSample

        self._samples = [PowerSample(t_s=time.monotonic(), power_w=10.0)]

    def stop(self):
        from rag_energy.energy.nvml_sampler import PowerSample

        self._samples.append(PowerSample(t_s=time.monotonic() + 0.01, power_w=10.0))
        return self._samples


class ScoringReader:
    """Right at k>=2, wrong below, so block correctness is non-trivial."""

    name = "scoring"

    def __init__(self) -> None:
        self.depths: list[int] = []

    def generate(self, question: str, passages: list[str], nonce: str):
        from rag_energy.readers.base import ReaderResult

        depth = len(passages)
        self.depths.append(depth)
        # Windows monotonic ticks at ~15.6 ms; a shorter sleep yields zero-width windows.
        time.sleep(0.05)
        text = "alpha" if depth >= 2 else "wrong"
        return ReaderResult(
            text=text,
            latency_s=0.01,
            prompt_tokens=10,
            output_tokens=1,
            load_s=0.0,
            prompt_eval_s=0.005,
            eval_s=0.005,
        )


def _sweep_csv(tmp_path: Path, run_id: str) -> Path:
    """A minimal raw.csv with a valid row at every depth for two questions."""
    path = tmp_path / "runs" / run_id / "raw.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "run_id",
        "question_id",
        "k",
        "correct_em",
        "j_gpu_raw",
        "j_gpu_calibrated",
        "j_retrieval_proxy",
        "j_total",
        "valid",
        "invalid_reason",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(",".join(fields) + "\n")
        for qid in ("q1", "q2"):
            for k in (0, 2, 4):
                handle.write(f"{run_id},{qid},{k},1,10.0,10.0,0.0,10.0,1,\n")
    return path


def test_block_order_is_randomised_and_recorded(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    _sweep_csv(tmp_path, "p11_dry")
    reader = ScoringReader()

    path = run_block_calibration(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=reader,
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
        blocks_name="blocks-night-1.json",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["block_order"] != [0, 2, 4], "fixed ascending order confounds depth with time"
    assert sorted(payload["block_order"]) == [0, 2, 4]
    assert payload["block_seed"] == 20261129
    assert path.name == "blocks-night-1.json"


def test_block_records_correctness_so_the_ratio_exists(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    _sweep_csv(tmp_path, "p11_dry")

    path = run_block_calibration(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=ScoringReader(),
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    by_depth = {entry["k"]: entry for entry in payload["depths"]}
    assert by_depth[4]["correct"] == 2
    assert by_depth[4]["n"] == 2
    assert by_depth[4]["accuracy"] == 1.0
    assert by_depth[0]["correct"] == 0
    assert len(by_depth[4]["per_query"]) == 2
    assert len(by_depth[4]["segments"]) == 1
    assert by_depth[4]["segments"][0]["n"] == 2
    assert by_depth[4]["segment_size"] == 10


def test_block_takes_the_session_window_not_the_split_head(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    _sweep_csv(tmp_path, "p11_dry")

    path = run_block_calibration(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=ScoringReader(),
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
        question_ids=["q2"],
        questions_per_block=1,
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["question_ids"] == ["q2"]


def test_calibration_factors_do_not_reach_another_session(tmp_path: Path) -> None:
    raw = _sweep_csv(tmp_path, "p11_dry")

    _apply_block_factors(raw, {0: 2.0, 2: 2.0, 4: 2.0}, only_qids={"q1"})

    lines = raw.read_text(encoding="utf-8").splitlines()
    header = lines[0].split(",")
    j_cal = header.index("j_gpu_calibrated")
    rows = [line.split(",") for line in lines[1:]]
    q1 = [row for row in rows if row[1] == "q1"]
    q2 = [row for row in rows if row[1] == "q2"]
    assert all(row[j_cal] == "20.0" for row in q1)
    assert all(row[j_cal] == "10.0" for row in q2)


def test_repeat_gate_comes_from_the_run_config(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)

    path = run_repeat_cv(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=ScoringReader(),
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
        depths=(0, 2, 4),
        repeat_name="repeat-night-1.json",
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["threshold"] == 0.15, "the P1 default of 0.20 would grade P11 too loosely"
    assert payload["depths_gated"] == [0, 2, 4]
    assert path.name == "repeat-night-1.json"


def test_block_seed_changes_with_the_session(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    _sweep_csv(tmp_path, "p11_dry_n1")
    _sweep_csv(tmp_path, "p11_dry_n2")

    one = run_block_calibration(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=ScoringReader(),
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
        session="n1",
        blocks_name="blocks-night-1.json",
    )
    two = run_block_calibration(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=ScoringReader(),
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
        session="n2",
        blocks_name="blocks-night-2.json",
    )
    first = json.loads(one.read_text(encoding="utf-8"))
    second = json.loads(two.read_text(encoding="utf-8"))

    assert first["block_seed"] != second["block_seed"]
    assert first["block_order"] != second["block_order"]
    assert first["session"] == "n1"
    assert second["session"] == "n2"


def test_split_digest_is_the_id_digest_not_the_json_file_hash(tmp_path: Path) -> None:
    import hashlib

    from rag_energy.data.frames import digest
    from rag_energy.runner import _split_digest, _split_file_sha256

    path = tmp_path / "data" / "splits" / "p11_fresh.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"p11_fresh": {"qids": ["b", "a"], "digest": digest(["a", "b"])}}),
        encoding="utf-8",
    )

    assert _split_digest(tmp_path, "p11_fresh") == digest(["a", "b"])
    assert (
        _split_file_sha256(tmp_path, "p11_fresh") == hashlib.sha256(path.read_bytes()).hexdigest()
    )
    assert _split_digest(tmp_path, "p11_fresh") != _split_file_sha256(tmp_path, "p11_fresh")


def test_repository_frame_digest_matches_the_prereg(tmp_path: Path) -> None:
    from rag_energy.runner import _split_digest

    root = Path(__file__).resolve().parents[1]
    assert _split_digest(root, "p11_fresh") == (
        "541adda9d3310018d8c66e47e3d2aac97a179e56e7758e70828978a658ec5ef5"
    )


def test_repeat_gate_can_exclude_the_diagnostic_k0(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)

    path = run_repeat_cv(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=ScoringReader(),
        sampler_factory=ClockSampler,
        idle_power_w=0.0,
        depths=(0, 2, 4),
        gate_depths=(4,),
    )
    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["depths_measured"] == [0, 2, 4]
    assert payload["gate_depths"] == [4]
    assert payload["depths_gated"] == [4]
    assert "0" in payload["depths"], "k=0 is still measured and reported"


def test_p11b_prereg_has_a_matching_witness() -> None:
    from rag_energy.prereg import prereg_files, verify_sidecar

    root = Path(__file__).resolve().parents[1]
    assert prereg_files("P11B") == ("prereg/prereg-p11b-v1.md",)
    assert len(verify_sidecar(root, "P11B")) == 64

"""Multi-depth repeat support (Phase 11 protocol), CPU-only with fakes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rag_energy.registry import REGISTRY_FIELDS
from rag_energy.runner import run_repeat_cv


class FakeReader:
    name = "fake"

    def generate(self, question: str, passages: list[str], nonce: str):
        return _result()


def _result():
    from rag_energy.readers.base import ReaderResult

    return ReaderResult(
        text="alpha",
        latency_s=0.01,
        prompt_tokens=10,
        output_tokens=1,
        load_s=0.0,
        prompt_eval_s=0.005,
        eval_s=0.005,
    )


class FakeSampler:
    """Two samples 1 s apart at a fixed power, so an integral is well defined."""

    def __init__(self, interval_ms: int) -> None:
        self.interval_ms = interval_ms
        self._samples: list = []

    def start(self) -> None:
        from rag_energy.energy.nvml_sampler import PowerSample

        self._samples = [PowerSample(t_s=0.0, power_w=10.0), PowerSample(t_s=1.0, power_w=10.0)]

    def stop(self):
        return self._samples


def _write_processed(tmp_path: Path):
    import pandas as pd

    processed = tmp_path / "processed"
    processed.mkdir()
    questions = pd.DataFrame(
        [
            {
                "qid": "q1",
                "question": "Question q1?",
                "gold": "alpha",
                "wh_type": "what",
                "context_id": "squad:c1",
                "title": "t",
            },
            {
                "qid": "q2",
                "question": "Question q2?",
                "gold": "alpha",
                "wh_type": "what",
                "context_id": "squad:c2",
                "title": "t",
            },
        ]
    )
    corpus = pd.DataFrame(
        [
            {
                "passage_id": f"p{i}",
                "context_id": f"squad:c{i}",
                "title": "t",
                "chunk_index": 0,
                "text": "alpha context",
                "n_words": 2,
            }
            for i in (1, 2)
        ]
    )
    questions.to_parquet(processed / "squad_questions.parquet", index=False)
    corpus.to_parquet(processed / "squad_corpus.parquet", index=False)
    (processed / "squad_splits.json").write_text(
        json.dumps({"schema_version": 1, "splits": {"p1": ["q1", "q2"]}}),
        encoding="utf-8",
    )
    return processed


def _write_config(tmp_path: Path) -> Path:
    # A Phase 11 run may not register without a frozen preregistration, so the
    # fixture carries a stand-in protocol and its hash witness.
    import hashlib

    prereg = tmp_path / "prereg"
    prereg.mkdir(parents=True, exist_ok=True)
    text = "stand-in P11 protocol for the runner tests\n"
    (prereg / "prereg-p11-v1.md").write_text(text, encoding="utf-8")
    digest = hashlib.sha256((prereg / "prereg-p11-v1.md").read_bytes()).hexdigest()
    (prereg / "prereg-p11-v1.sha256").write_text(f"{digest}  prereg-p11-v1.md\n", encoding="utf-8")

    configs = tmp_path / "configs"
    (configs / "runs").mkdir(parents=True, exist_ok=True)
    (configs / "base.toml").write_text(
        """\
schema_version = 1
kind = "base"
seed = 20261129
[project]
name = "test"
[paths]
data_raw = "data/raw"
[reader]
backend = "ollama"
model = "fake"
num_ctx = 4096
[retrieval]
top_k = 4
passage_words = 70
[energy]
sampler = "nvml"
sample_interval_ms = 10
idle_baseline_s = 1
block_size = 2
warmup_queries = 0
nonce_hex_chars = 10
cpu_retrieval_proxy_watts = 20.0
[measurement]
repeat_blocks = 2
repeat_queries_per_block = 2
repeat_depth = 2
[gates]
k7_max_cv = 0.15
""",
        encoding="utf-8",
    )
    run = configs / "runs" / "p11.toml"
    run.parent.mkdir(parents=True, exist_ok=True)
    run.write_text(
        """\
schema_version = 1
kind = "run"
run_id = "p11_dry"
dataset = "squad"
n_questions = 2
k_grid = [0, 2, 4]
id_split = "p1"
seed = 20261129
phase = "P11"
hardware_condition = "laptop-rtx3060-6gb"
population = "dev"
[reader]
model = "fake"
[retrieval]
top_k = 4
chunking = "words"
[energy]
sampler = "nvml"
sample_interval_ms = 10
idle_baseline_s = 1
block_size = 2
warmup_queries = 0
nonce_hex_chars = 10
cpu_retrieval_proxy_watts = 20.0
[measurement]
repeat_blocks = 2
repeat_queries_per_block = 2
[scoring]
primary = "normalized_em"
[output]
dir = "runs"
""",
        encoding="utf-8",
    )
    return run


def test_repeat_cv_supports_multiple_depths(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)

    path = run_repeat_cv(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=FakeReader(),
        sampler_factory=FakeSampler,
        idle_power_w=0.0,
        depths=(0, 4),
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert set(payload["depths"]) == {"0", "4"}
    for entry in payload["depths"].values():
        assert entry["k"] in (0, 4)
        assert len(entry["per_query"]) == 2
        assert entry["cv_max"] is not None
    assert payload["k"] is None
    assert "all_depths_passed" in payload


def test_repeat_cv_allows_k0_diagnostic_outside_a_narrow_grid(tmp_path: Path) -> None:
    """P14 sweeps k=4/32 but still needs the k=0 repeat floor as a diagnostic."""
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)
    text = config.read_text(encoding="utf-8")
    text = text.replace("k_grid = [0, 2, 4]", "k_grid = [4, 32]").replace("top_k = 4", "top_k = 32")
    config.write_text(text, encoding="utf-8")

    path = run_repeat_cv(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=FakeReader(),
        sampler_factory=FakeSampler,
        idle_power_w=0.0,
        depths=(0, 4, 32),
        queries_per_block=1,
    )

    payload = json.loads(path.read_text(encoding="utf-8"))
    assert set(payload["depths"]) == {"0", "4", "32"}
    for entry in payload["depths"].values():
        assert len(entry["per_query"]) == 1


def test_repeat_cv_discards_two_warmups_after_cooldown(tmp_path: Path) -> None:
    """A 120 s cooldown leaves the first query cold; two warmups are discarded.

    Without them the first measured query can show CV > 0.5 while later queries
    are near 0.02, which is the D-086/A-031 failure mode.
    """
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)

    class CountingReader(FakeReader):
        def __init__(self) -> None:
            self.calls = 0

        def generate(self, question: str, passages: list[str], nonce: str):
            self.calls += 1
            return _result()

    reader = CountingReader()
    run_repeat_cv(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        reader=reader,
        sampler_factory=FakeSampler,
        idle_power_w=0.0,
        cooldown_s=0.01,
        depths=(4,),
    )

    # config: 2 repeat blocks x (2 discarded + 2 measured) x 1 depth = 8 calls.
    assert reader.calls == 8


def test_repeat_cv_rejects_depth_outside_grid(tmp_path: Path) -> None:
    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)

    with pytest.raises(ValueError, match="not in k_grid"):
        run_repeat_cv(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            reader=FakeReader(),
            sampler_factory=FakeSampler,
            idle_power_w=0.0,
            depths=(8,),
        )


def test_registry_schema_has_phase11_columns() -> None:
    for field in ("hardware_condition", "population", "started_utc", "finished_utc"):
        assert field in REGISTRY_FIELDS


def test_sweep_question_offset_selects_a_disjoint_window(tmp_path: Path) -> None:
    import csv

    from rag_energy.runner import run_depth_sweep

    processed = _write_processed(tmp_path)
    config = _write_config(tmp_path)

    raw = run_depth_sweep(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=tmp_path / "runs" / "registry.csv",
        reader=FakeReader(),
        sampler_factory=FakeSampler,
        idle_power_w=0.0,
        limit_questions=1,
        question_offset=1,
    )

    qids = {row["question_id"] for row in csv.DictReader(raw.open(encoding="utf-8"))}
    assert qids == {"q2"}

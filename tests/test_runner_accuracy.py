"""Accuracy-only H200 sweep runner tests.

CPU-only: a fake reader, temporary configs, frames and parquet files. No GPU,
weights, network, paid instance or real run registry is touched.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

pytest.importorskip("pandas")
pytest.importorskip("pyarrow")

import pandas as pd

from rag_energy.config import REPO_ROOT, resolve_run_config
from rag_energy.data.frames import digest
from rag_energy.readers.base import ReaderError, ReaderResult
from rag_energy.registry import read_registry

FORBIDDEN_FIELDS = (
    "j_gpu",
    "j_gpu_raw",
    "j_gpu_calibrated",
    "j_retrieval_proxy",
    "j_total",
    "power_mean_w",
    "gpu_temp_c",
    "temperature",
    "latency_s",
    "sm_clock_mhz",
    "throttle_fraction",
    "energy_j",
)

BASE_TOML = """\
schema_version = 1
kind = "base"
seed = 20261201
[project]
name = "test"
[paths]
data_processed = "data/processed"
[reader]
backend = "vllm"
model = "fake"
revision = "ffffffffffffffffffffffffffffffffffffffff"
engine_version = "0.34.0"
num_ctx = 4096
[retrieval]
backend = "bm25"
top_k = 32
passage_words = 70
[energy]
sampler = "none"
nonce_hex_chars = 10
"""

QIDS = ("q1", "q2", "q3")
QUESTIONS = {
    "q1": "What is alpha?",
    "q2": "What is beta?",
    "q3": "What is gamma?",
}
GOLDS = {"q1": "alpha", "q2": "beta", "q3": "gamma"}
ANSWERS = {
    "What is alpha?": "alpha",
    "What is beta?": "the beta river",
    "What is gamma?": "gamma",
}


class FakeReader:
    """A reader with no backend, no timing and no energy instrumentation."""

    name = "fake"

    def __init__(self, fail_on: str | None = None) -> None:
        self.fail_on = fail_on
        self.calls: list[tuple[str, list[str], str]] = []

    def generate(self, question: str, passages: list[str], nonce: str) -> ReaderResult:
        self.calls.append((question, list(passages), nonce))
        if question == self.fail_on:
            raise ReaderError("backend down")
        return ReaderResult(
            text=ANSWERS.get(question, "unknown"),
            latency_s=0.01,
            prompt_tokens=3,
            output_tokens=1,
        )


def _run_accuracy(*args, **kwargs):
    from rag_energy.runner_accuracy import run_accuracy_sweep

    return run_accuracy_sweep(*args, **kwargs)


def _write_base(root: Path) -> None:
    configs = root / "configs"
    configs.mkdir(parents=True, exist_ok=True)
    (configs / "base.toml").write_text(BASE_TOML, encoding="utf-8")


def _write_frame(
    root: Path,
    *,
    filename: str,
    split_name: str,
    qids: list[str],
    bad_digest: bool = False,
) -> None:
    splits_dir = root / "data" / "splits"
    splits_dir.mkdir(parents=True, exist_ok=True)
    value = "0" * 64 if bad_digest else digest(qids)
    document = {
        "schema_version": 1,
        "study": "replacement-freeze-v1",
        "splits": {split_name: qids},
        "digests": {split_name: value},
        "counts": {split_name: len(qids)},
    }
    (splits_dir / filename).write_text(json.dumps(document), encoding="utf-8")


def _write_prereg(root: Path, tag: str = "prereg-test-v1", *, bad_witness: bool = False) -> str:
    prereg_dir = root / "prereg"
    prereg_dir.mkdir(parents=True, exist_ok=True)
    path = prereg_dir / f"{tag}.md"
    path.write_text("frozen test prereg\n", encoding="utf-8")
    value = "1" * 64 if bad_witness else hashlib.sha256(path.read_bytes()).hexdigest()
    (prereg_dir / f"{path.name}.sha256").write_text(f"{value}  {path.name}\n", encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_run_config(
    root: Path,
    *,
    run_id: str,
    dataset: str,
    id_split: str,
    k_grid: list[int],
    frame_file: str,
    n_questions: int,
    prereg_tag: str = "prereg-test-v1",
    energy_sampler: str = "none",
    energy_claim: bool = False,
    qids: list[str] | None = None,
) -> Path:
    _write_base(root)
    source = f"data/splits/{frame_file}"
    frame_pins = ""
    if qids is not None:
        frame_pins = f'digest = "{digest(qids)}"\ncount = {len(qids)}\n'
    config = f"""\
schema_version = 1
kind = "run"
run_id = "{run_id}"
phase = "P2b"
study = "replacement-freeze-v1"
dataset = "{dataset}"
id_split = "{id_split}"
n_questions = {n_questions}
k_grid = {json.dumps(k_grid)}
seed = 20261201
hardware_condition = "h200-1g.18gb"
population = "dev"
[reader]
backend = "vllm"
model = "fake/model"
revision = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
engine_version = "0.34.0"
num_ctx = 4096
max_tokens = 24
temperature = 0.0
batch_size = 16
max_num_seqs = 16
enable_thinking = false
[retrieval]
backend = "bm25"
top_k = 32
passage_words = 70
[energy]
claim = {str(energy_claim).lower()}
sampler = "{energy_sampler}"
[frame]
source = "{source}"
{frame_pins}[provenance]
prereg = "{prereg_tag}"
engine = "vllm"
engine_version = "0.34.0"
[output]
raw_csv = "raw.csv"
"""
    path = root / "configs" / "runs" / f"{run_id}.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(config, encoding="utf-8")
    return path


def _write_squad_processed(
    root: Path,
    *,
    qids: tuple[str, ...] = QIDS,
    train: bool = False,
) -> Path:
    processed = root / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    questions = pd.DataFrame(
        [
            {
                "qid": qid,
                "question": QUESTIONS[qid],
                "gold": GOLDS[qid],
                "wh_type": "what",
                "context_id": f"c:{qid}",
                "title": "T",
            }
            for qid in qids
        ]
    )
    name = "squad_train_questions.parquet" if train else "squad_questions.parquet"
    questions.to_parquet(processed / name, index=False)
    pd.DataFrame(
        [
            {"passage_id": f"p:{qid}", "context_id": f"c:{qid}", "text": f"{GOLDS[qid]} passage"}
            for qid in qids
        ]
    ).to_parquet(processed / "squad_corpus.parquet", index=False)
    return processed


def _write_hotpot_processed(root: Path, qids: tuple[str, ...] = ("q1", "q2")) -> Path:
    processed = root / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        [
            {
                "qid": qid,
                "question": QUESTIONS[qid],
                "gold": GOLDS[qid],
                "type": "bridge",
                "level": "hard",
                "n_paragraphs": 10,
                "n_gold_paragraphs": 2,
            }
            for qid in qids
        ]
    ).to_parquet(processed / "hotpot_questions.parquet", index=False)
    rows = []
    for qid in qids:
        for index in range(10):
            rows.append(
                {
                    "passage_id": f"{qid}:{index}",
                    "qid": qid,
                    "title": "T",
                    "text": f"{qid} {GOLDS[qid]} passage {index}",
                    "is_gold": index < 2,
                }
            )
    pd.DataFrame(rows).to_parquet(processed / "hotpot_corpus.parquet", index=False)
    return processed


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def _setup_squad(tmp_path: Path, *, train: bool = False) -> tuple[Path, Path, Path]:
    _write_prereg(tmp_path)
    split_name = "train_10500" if train else "dev_all"
    frame_file = "replacement_train.json" if train else "replacement_dev.json"
    _write_frame(tmp_path, filename=frame_file, split_name=split_name, qids=list(QIDS))
    config = _write_run_config(
        tmp_path,
        run_id="h200_test_v1",
        dataset="squad",
        id_split=split_name,
        k_grid=[0, 2],
        frame_file=frame_file,
        n_questions=3,
        qids=list(QIDS),
    )
    processed = _write_squad_processed(tmp_path, train=train)
    return config, processed, tmp_path / "runs" / "registry.csv"


def test_accuracy_resume_appends_only_missing_rows(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    first = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=FakeReader(),
        limit_questions=1,
        mark_completed=False,
    )
    rows = _rows(first)
    assert len(rows) == 2
    assert read_registry(registry_path)[0]["status"] == "running"

    resumed = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=FakeReader(),
        resume=True,
    )
    all_rows = _rows(resumed)
    assert len(all_rows) == 6
    assert len({(row["question_id"], row["k"]) for row in all_rows}) == 6
    assert len({row["nonce"] for row in all_rows}) == 6
    assert (resumed.parent / "checkpoint.json").is_file()


def test_accuracy_resume_refuses_a_completed_run(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=FakeReader(),
    )

    with pytest.raises(ValueError, match="terminal run is immutable"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
            resume=True,
        )


def test_squad_dev_sweep_writes_energy_free_raw_and_provenance(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    reader = FakeReader()

    raw_path = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=reader,
    )

    rows = _rows(raw_path)
    assert len(rows) == 6
    assert not (set(rows[0]) & set(FORBIDDEN_FIELDS))
    assert {row["question_id"] for row in rows} == set(QIDS)
    assert {row["k"] for row in rows} == {"0", "2"}
    assert len({row["nonce"] for row in rows}) == 6
    assert all(row["valid"] == "1" for row in rows)

    alpha = next(row for row in rows if row["question_id"] == "q1" and row["k"] == "2")
    beta = next(row for row in rows if row["question_id"] == "q2" and row["k"] == "2")
    assert (alpha["correct_em"], alpha["correct_lenient"], alpha["f1"]) == ("1", "1", "1.0")
    assert beta["correct_em"] == "0"
    assert beta["correct_lenient"] == "1"
    assert float(beta["f1"]) == pytest.approx(2 / 3, abs=1e-6)
    assert beta["prediction"] == "the beta river"

    registry = read_registry(registry_path)
    assert len(registry) == 1
    assert registry[0]["energy_sampler"] == "none"
    assert registry[0]["status"] == "completed"
    assert len(registry[0]["config_sha256"]) == 64

    manifest = json.loads((tmp_path / "runs" / "h200_test_v1" / "manifest.json").read_text())
    assert manifest["config_sha256"] == registry[0]["config_sha256"]
    assert (
        manifest["prereg_sha256"]
        == hashlib.sha256((tmp_path / "prereg" / "prereg-test-v1.md").read_bytes()).hexdigest()
    )
    assert manifest["model_revision"] == "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    assert manifest["engine_version"] == "0.34.0"
    assert manifest["batch_size"] == 16
    assert "git_commit" in manifest
    assert manifest["energy_claim"] is False
    assert manifest["energy_sampler"] == "none"


def test_retrieval_ids_and_gold_containment_are_recorded(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    reader = FakeReader()

    raw_path = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=reader,
    )
    rows = _rows(raw_path)
    empty = next(row for row in rows if row["question_id"] == "q1" and row["k"] == "0")
    full = next(row for row in rows if row["question_id"] == "q1" and row["k"] == "2")
    assert empty["retrieved_passage_ids"] == ""
    assert empty["gold_contained"] == "0"
    passage_ids = full["retrieved_passage_ids"].split("|")
    assert passage_ids[0] == "p:q1"
    assert len(passage_ids) == 2
    assert full["gold_contained"] == "1"


def test_offset_and_limit_use_only_the_requested_window(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    registry_path.parent.mkdir(parents=True, exist_ok=True)

    raw_path = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=FakeReader(),
        limit_questions=2,
        question_offset=1,
    )
    rows = _rows(raw_path)
    assert {row["question_id"] for row in rows} == {"q2", "q3"}
    manifest = json.loads((tmp_path / "runs" / "h200_test_v1" / "manifest.json").read_text())
    assert manifest["question_offset"] == 1
    assert manifest["limit_questions"] == 2
    assert manifest["frame_window_digest"] == digest(["q2", "q3"])


def test_hotpot_uses_replacement_frame_and_grouped_corpus(tmp_path: Path) -> None:
    _write_prereg(tmp_path)
    qids = ["q1", "q2"]
    _write_frame(
        tmp_path,
        filename="replacement_dev.json",
        split_name="hotpot_transport",
        qids=qids,
    )
    config = _write_run_config(
        tmp_path,
        run_id="h200_test_hotpot_v1",
        dataset="hotpot",
        id_split="hotpot_transport",
        k_grid=[0, 2, 10],
        frame_file="replacement_dev.json",
        n_questions=2,
        qids=qids,
    )
    processed = _write_hotpot_processed(tmp_path)
    registry_path = tmp_path / "runs" / "registry.csv"
    reader = FakeReader()

    raw_path = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=reader,
    )
    rows = _rows(raw_path)
    assert len(rows) == 6
    assert {row["k"] for row in rows} == {"0", "2", "10"}
    for question, passages, _nonce in reader.calls:
        if not passages:
            continue
        own = "q1" if question == "What is alpha?" else "q2"
        other = "q2" if own == "q1" else "q1"
        assert all(own in passage_id for passage_id in passages) or all(
            own in text for text in passages
        )
        assert not any(other in text for text in passages)
    manifest = json.loads((tmp_path / "runs" / "h200_test_hotpot_v1" / "manifest.json").read_text())
    assert manifest["retrieval_scope"] == "per_question"


def test_squad_train_uses_replacement_train_frame(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path, train=True)

    raw_path = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=FakeReader(),
    )
    assert {row["question_id"] for row in _rows(raw_path)} == set(QIDS)
    manifest = json.loads((tmp_path / "runs" / "h200_test_v1" / "manifest.json").read_text())
    assert manifest["frame_source"] == "data/splits/replacement_train.json"


def test_nq_open_is_explicitly_tbd(tmp_path: Path) -> None:
    _write_prereg(tmp_path)
    _write_frame(
        tmp_path,
        filename="replacement_nq.json",
        split_name="nq_open",
        qids=["nq1"],
    )
    config = _write_run_config(
        tmp_path,
        run_id="h200_test_nq_v1",
        dataset="nq_open",
        id_split="nq_open",
        k_grid=[0, 4],
        frame_file="replacement_nq.json",
        n_questions=1,
        qids=["nq1"],
    )
    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True)
    pd.DataFrame([{"qid": "nq1", "question": "Q?", "gold": "A"}]).to_parquet(
        processed / "nq_open_questions.parquet", index=False
    )
    registry_path = tmp_path / "runs" / "registry.csv"

    with pytest.raises(NotImplementedError, match="not wired"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
        )
    assert not registry_path.exists()
    assert not (tmp_path / "runs" / "h200_test_nq_v1").exists()


def test_legacy_split_is_refused(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    text = config.read_text(encoding="utf-8").replace(
        'id_split = "dev_all"', 'id_split = "p1_primary"'
    )
    config.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError, match="legacy"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
        )
    assert not registry_path.exists()


def test_frame_digest_mismatch_is_refused(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    _write_frame(
        tmp_path,
        filename="replacement_dev.json",
        split_name="dev_all",
        qids=list(QIDS),
        bad_digest=True,
    )

    with pytest.raises(ValueError, match="digest"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
        )
    assert not registry_path.exists()


def test_prereg_witness_mismatch_is_refused(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    _write_prereg(tmp_path, bad_witness=True)

    with pytest.raises(ValueError, match="frozen"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
        )
    assert not registry_path.exists()


def test_energy_claim_config_is_refused(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    text = config.read_text(encoding="utf-8").replace('sampler = "none"', 'sampler = "nvml"')
    config.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError, match="accuracy-only"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
        )
    assert not registry_path.exists()


def test_reader_error_is_recorded_without_energy_columns(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)

    raw_path = _run_accuracy(
        config,
        root=tmp_path,
        processed_dir=processed,
        out_root=tmp_path / "runs",
        registry_path=registry_path,
        reader=FakeReader(fail_on="What is beta?"),
    )
    rows = _rows(raw_path)
    failed = [row for row in rows if row["question_id"] == "q2"]
    assert len(failed) == 2
    assert all(row["valid"] == "0" for row in failed)
    assert all(row["invalid_reason"] == "reader_error" for row in failed)
    assert all(row["prediction"] == "" for row in failed)
    assert not (set(rows[0]) & set(FORBIDDEN_FIELDS))
    manifest = json.loads((tmp_path / "runs" / "h200_test_v1" / "manifest.json").read_text())
    assert manifest["invalid_rows"] == 2


def test_missing_processed_ids_are_refused_before_registration(tmp_path: Path) -> None:
    config, processed, registry_path = _setup_squad(tmp_path)
    partial = pd.DataFrame(
        [
            {
                "qid": qid,
                "question": QUESTIONS[qid],
                "gold": GOLDS[qid],
                "wh_type": "what",
                "context_id": "c",
                "title": "T",
            }
            for qid in QIDS[:2]
        ]
    )
    partial.to_parquet(processed / "squad_questions.parquet", index=False)

    with pytest.raises(ValueError, match="missing"):
        _run_accuracy(
            config,
            root=tmp_path,
            processed_dir=processed,
            out_root=tmp_path / "runs",
            registry_path=registry_path,
            reader=FakeReader(),
        )
    assert not registry_path.exists()


@pytest.mark.parametrize(
    ("stem", "split"),
    [
        ("h200_p2a_hotpot_qwen8b", "hotpot_transport"),
        ("h200_p2b_llama8b", "dev_all"),
        ("h200_p12_train_qwen8b", "train_10500"),
    ],
)
def test_real_h200_configs_pass_accuracy_guards(stem: str, split: str) -> None:
    from rag_energy import runner_accuracy as accuracy

    spec = resolve_run_config(REPO_ROOT / "configs" / "runs" / f"{stem}.toml")
    reader = accuracy._accuracy_config(spec.data)
    ids, source, frame_digest = accuracy._load_frame(REPO_ROOT, spec.data)
    prereg_hash, _source = accuracy._resolve_prereg(REPO_ROOT, spec.data)

    assert reader["backend"] == "vllm"
    assert reader["engine_version"] == "0.34.0"
    pinned = json.loads((REPO_ROOT / "data" / "manifest.json").read_text())["replacement_study"][
        "models"
    ]
    model_key = "llama8b" if stem == "h200_p2b_llama8b" else "primary"
    assert reader["revision"] == pinned[model_key]["revision"]
    assert len(ids) == spec.data["n_questions"]
    assert source == spec.data["frame"]["source"]
    assert frame_digest == spec.data["frame"]["digest"]
    assert len(prereg_hash) == 64
    assert split == spec.data["id_split"]


def test_real_p16_config_is_tbd_at_the_loader() -> None:
    from rag_energy import runner_accuracy as accuracy

    spec = resolve_run_config(REPO_ROOT / "configs" / "runs" / "h200_p16_nq_qwen8b.toml")
    accuracy._accuracy_config(spec.data)
    with pytest.raises(NotImplementedError, match="not wired"):
        accuracy._load_split(
            REPO_ROOT / "data" / "processed",
            "nq_open",
            "nq_open",
            ["nq_dfd0e6873da9f976"],
        )

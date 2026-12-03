"""The run config must dispatch to the pinned vLLM reader."""

from __future__ import annotations

from rag_energy.readers.vllm_reader import VLLMReader
from rag_energy.runner import _default_reader, load_default_reader


def test_load_default_reader_loads_vllm(monkeypatch) -> None:
    """The sweep script must load its reader before the first row."""
    loaded: list[bool] = []

    def fake_load(self) -> None:
        loaded.append(True)

    monkeypatch.setattr(VLLMReader, "load", fake_load)
    config = {
        "reader": {
            "backend": "vllm",
            "model": "Qwen/Qwen3-8B-AWQ",
            "revision": "a" * 40,
            "gpu_memory_utilization": 0.85,
        }
    }
    reader = load_default_reader(config)
    assert isinstance(reader, VLLMReader)
    assert loaded == [True]
    assert reader.config.gpu_memory_utilization == 0.85


def test_default_reader_dispatches_vllm_config() -> None:
    config = {
        "reader": {
            "backend": "vllm",
            "model": "Qwen/Qwen3-8B-AWQ",
            "revision": "a" * 40,
            "num_ctx": 4096,
            "max_tokens": 24,
            "max_num_seqs": 1,
            "batch_size": 1,
            "temperature": 0.0,
            "seed": 20261201,
            "engine_version": "0.34.0",
        }
    }

    reader = _default_reader(config)

    assert isinstance(reader, VLLMReader)
    assert reader.config.revision == "a" * 40
    assert reader.config.max_num_seqs == 1
    assert reader.config.max_model_len == 4096

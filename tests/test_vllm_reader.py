"""vLLM reader contract: fixed prompt, greedy decoding, deterministic config."""

from __future__ import annotations

import sys
from types import ModuleType
from typing import Any

import pytest

from rag_energy.readers.base import ReaderError
from rag_energy.readers.vllm_reader import VLLMConfig, VLLMReader


class _FakeTokenizer:
    def apply_chat_template(
        self, messages: list[dict[str, str]], *, tokenize: bool, add_generation_prompt: bool
    ) -> str:
        assert tokenize is False and add_generation_prompt is True
        assert messages[0]["role"] == "system"
        return f"SYS\n{messages[1]['content']}\nAnswer:"


class _FakeOutput:
    text = " alpha\n"
    token_ids = [1, 2, 3]


class _FakeRequestOutput:
    outputs = [_FakeOutput()]
    prompt_token_ids = list(range(12))


class _FakeLLM:
    last_kwargs: dict[str, Any] = {}
    last_prompt: str = ""

    def __init__(self, **kwargs: Any) -> None:
        type(self).last_kwargs = kwargs

    def get_tokenizer(self) -> _FakeTokenizer:
        return _FakeTokenizer()

    def generate(self, prompts: list[str], params: Any) -> list[_FakeRequestOutput]:
        type(self).last_prompt = prompts[0]
        return [_FakeRequestOutput()]


class _FakeSamplingParams:
    last_kwargs: dict[str, Any] = {}

    def __init__(self, **kwargs: Any) -> None:
        type(self).last_kwargs = kwargs


def _install_fake_vllm(monkeypatch: pytest.MonkeyPatch, fail: bool = False) -> None:
    module = ModuleType("vllm")
    module.LLM = _FakeLLM  # type: ignore[attr-defined]
    module.SamplingParams = _FakeSamplingParams  # type: ignore[attr-defined]
    if fail:

        def boom(**_kwargs: Any) -> None:
            raise RuntimeError("host lost")

        module.LLM = boom  # type: ignore[assignment]
    monkeypatch.setitem(sys.modules, "vllm", module)


def test_config_rejects_nonzero_temperature() -> None:
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq", temperature=0.5))

    with pytest.raises(ReaderError, match="temperature=0"):
        reader.load()


def test_generate_uses_nonce_prompt_and_parses_result(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_vllm(monkeypatch)
    reader = VLLMReader(
        VLLMConfig(model="/models/qwen8b-awq", revision="a" * 64, max_model_len=4096)
    )

    reader.load()
    result = reader.generate("Who wrote Hamlet?", ["passage one"], "abc123")

    assert result.text == "alpha"
    assert result.prompt_tokens == 12
    assert result.output_tokens == 3
    assert "[request abc123]" in _FakeLLM.last_prompt
    assert "SYS\n" in _FakeLLM.last_prompt
    assert _FakeSamplingParams.last_kwargs == {"temperature": 0.0, "max_tokens": 24, "top_k": 1}
    assert _FakeLLM.last_kwargs["enable_prefix_caching"] is False
    assert _FakeLLM.last_kwargs["max_num_seqs"] == 1
    assert _FakeLLM.last_kwargs["max_model_len"] == 4096
    assert _FakeLLM.last_kwargs["revision"] == "a" * 64


def test_load_failure_becomes_reader_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_vllm(monkeypatch, fail=True)
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq"))

    with pytest.raises(ReaderError, match="failed to load"):
        reader.load()


def test_generate_requires_load() -> None:
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq"))

    with pytest.raises(ReaderError, match="not loaded"):
        reader.generate("q", ["p"], "nonce")

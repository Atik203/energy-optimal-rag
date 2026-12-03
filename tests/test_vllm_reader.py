"""vLLM reader contract: fixed prompt, greedy decoding, deterministic config."""

from __future__ import annotations

import sys
from types import ModuleType
from typing import Any

import pytest

from rag_energy.readers.base import ReaderError
from rag_energy.readers.vllm_reader import VLLMConfig, VLLMReader


class _FakeTokenizer:
    last_kwargs: dict[str, Any] = {}

    def apply_chat_template(
        self,
        messages: list[dict[str, str]],
        *,
        tokenize: bool,
        add_generation_prompt: bool,
        chat_template_kwargs: dict[str, Any] | None = None,
        enable_thinking: bool | None = None,
    ) -> str:
        assert tokenize is False and add_generation_prompt is True
        assert messages[0]["role"] == "system"
        type(self).last_kwargs = {
            "enable_thinking": enable_thinking,
            "chat_template_kwargs": chat_template_kwargs,
        }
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


def _install_fake_vllm(
    monkeypatch: pytest.MonkeyPatch, fail: bool = False, version: str = "0.34.0"
) -> None:
    module = ModuleType("vllm")
    module.__version__ = version  # type: ignore[attr-defined]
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
        VLLMConfig(model="/models/qwen8b-awq", revision="a" * 40, max_model_len=4096)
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
    assert _FakeLLM.last_kwargs["enforce_eager"] is True
    assert _FakeLLM.last_kwargs["max_num_seqs"] == 1
    assert _FakeLLM.last_kwargs["max_model_len"] == 4096
    assert _FakeLLM.last_kwargs["revision"] == "a" * 40


def test_load_failure_becomes_reader_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_vllm(monkeypatch, fail=True)
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq", revision="a" * 40))

    with pytest.raises(ReaderError, match="failed to load"):
        reader.load()


def test_generate_triggers_lazy_load() -> None:
    # The runner measures idle power before warm-up; the engine must load on
    # first generate, not eagerly in the calling script.
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq"))

    with pytest.raises(ReaderError, match="revision must be a pinned"):
        reader.generate("q", ["p"], "nonce")


def test_revision_must_be_a_pinned_40_hex_commit() -> None:
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq", revision="main"))

    with pytest.raises(ReaderError, match="revision"):
        reader.load()


def test_engine_version_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_vllm(monkeypatch, version="0.33.0")
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq", revision="a" * 40))

    with pytest.raises(ReaderError, match="0.34.0"):
        reader.load()


def test_thinking_is_disabled_in_chat_template(monkeypatch: pytest.MonkeyPatch) -> None:
    _install_fake_vllm(monkeypatch)
    reader = VLLMReader(VLLMConfig(model="/models/qwen8b-awq", revision="a" * 40))
    reader.load()

    reader.generate("q", ["p"], "nonce")

    assert _FakeTokenizer.last_kwargs == {"enable_thinking": False, "chat_template_kwargs": None}

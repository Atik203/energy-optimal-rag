"""vLLM reader for the replacement study.

vLLM 0.34.0 is the single engine (D-054/A-012). The primary energy arm uses
``max_num_seqs=1`` with prefix caching disabled; H200 accuracy work may use a
larger batch. The import is deferred so this module can be loaded without vLLM.
"""

from __future__ import annotations

import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from rag_energy.readers.base import ReaderError, ReaderResult
from rag_energy.readers.prompts import SYSTEM_PROMPT, build_user_prompt

_REVISION_RE = re.compile(r"^[0-9a-f]{40}$")
ENGINE_VERSION = "0.34.0"


@dataclass(frozen=True)
class VLLMConfig:
    model: str
    revision: str = ""
    max_model_len: int = 4096
    max_tokens: int = 24
    temperature: float = 0.0
    top_k: int = 1
    gpu_memory_utilization: float = 0.90
    tensor_parallel_size: int = 1
    max_num_seqs: int = 1
    seed: int = 20261201
    dtype: str = "auto"
    limit_mm_per_prompt: dict[str, int] | None = None


class VLLMReader:
    """Greedy vLLM reader with a pinned model revision and no prefix caching."""

    name = "vllm"

    def __init__(self, config: VLLMConfig) -> None:
        self.config = config
        self._llm: Any = None
        self._params: Any = None
        self._tokenizer: Any = None
        self.load_s: float | None = None

    def load(self) -> None:
        """Load the engine once; subsequent calls reuse the resident model."""
        if self._llm is not None and self._params is not None:
            return
        if self.config.temperature != 0.0:
            raise ReaderError("the vLLM reader requires temperature=0 (greedy)")
        if self.config.max_model_len <= self.config.max_tokens:
            raise ReaderError("max_model_len must exceed max_tokens")
        if self.config.max_num_seqs < 1:
            raise ReaderError("max_num_seqs must be at least 1")
        if not _REVISION_RE.fullmatch(self.config.revision):
            raise ReaderError("revision must be a pinned 40-hex commit, not a branch or tag")
        try:
            import vllm
        except ImportError as exc:  # pragma: no cover - depends on environment
            raise ReaderError(f"the vLLM reader requires vllm {ENGINE_VERSION}") from exc
        found_version = str(getattr(vllm, "__version__", ""))
        if found_version != ENGINE_VERSION:
            raise ReaderError(
                f"vLLM version mismatch: require {ENGINE_VERSION}, found {found_version!r}"
            )

        started = time.perf_counter()
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "revision": self.config.revision or None,
            "max_model_len": self.config.max_model_len,
            "gpu_memory_utilization": self.config.gpu_memory_utilization,
            "tensor_parallel_size": self.config.tensor_parallel_size,
            "enable_prefix_caching": False,
            "enforce_eager": True,
            "max_num_seqs": self.config.max_num_seqs,
            "dtype": self.config.dtype,
            "seed": self.config.seed,
            "trust_remote_code": False,
        }
        if self.config.limit_mm_per_prompt is not None:
            kwargs["limit_mm_per_prompt"] = self.config.limit_mm_per_prompt
        try:
            self._llm = vllm.LLM(**kwargs)
            self._params = vllm.SamplingParams(
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                top_k=self.config.top_k,
            )
        except Exception as exc:  # pragma: no cover - depends on model files and GPU
            raise ReaderError(f"failed to load {self.config.model}: {exc}") from exc
        self._tokenizer = self._llm.get_tokenizer()
        self.load_s = time.perf_counter() - started

    def generate(self, question: str, passages: Sequence[str], nonce: str) -> ReaderResult:
        """Generate one answer; the nonce prevents prefix-cache reuse."""
        loaded_now = False
        if self._llm is None or self._params is None or self._tokenizer is None:
            # Load on first use, after the runner's pre-warm-up idle baseline.
            # Loading eagerly in the calling script heats the GPU before that
            # baseline and inflates its CV.
            self.load()
            loaded_now = True
        prompt = self._tokenizer.apply_chat_template(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(question, passages, nonce)},
            ],
            tokenize=False,
            add_generation_prompt=True,
            # The pinned tokenizer ignores ``chat_template_kwargs`` in this
            # transformers version; the direct keyword is the one its Jinja
            # template reads. Without it the model emits an unclosed ``<think>``
            # block and no answer within the 24-token budget.
            enable_thinking=False,
        )
        started = time.perf_counter()
        try:
            outputs = self._llm.generate([prompt], self._params)
            first = outputs[0]
            completion = first.outputs[0]
            text = str(completion.text).strip()
            prompt_tokens = len(first.prompt_token_ids) if first.prompt_token_ids else None
            output_tokens = len(completion.token_ids) if completion.token_ids else None
        except Exception as exc:  # pragma: no cover - depends on the backend
            raise ReaderError(f"vLLM generation failed: {exc}") from exc
        return ReaderResult(
            text=text,
            latency_s=time.perf_counter() - started,
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            # Report load_s only on the call that actually loaded the engine.
            # Keeping it on every result makes the runner mark every measured
            # row invalid as "model_reload" (D-081/A-026).
            load_s=self.load_s if loaded_now else None,
        )

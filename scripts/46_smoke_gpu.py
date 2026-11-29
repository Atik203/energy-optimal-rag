"""46 - GPU smoke test before the P11 nights (20 queries, real reader + NVML).

Checks, in order:
  1. NVML exposes power.draw and the sampler integrates a positive window.
  2. Ollama serves the configured model without a reload inside a query.
  3. Idle baseline is stable enough for the frozen gate (CV <= 0.05).
  4. One depth sweep produces sane energy, latency and temperature.

It never writes the run registry, so the real run_id stays unused.

Usage:
  python scripts/46_smoke_gpu.py --config configs/runs/p11_squad_qwen4b.toml --n 20
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from rag_energy.config import load_toml  # noqa: E402
from rag_energy.data.loader import load_prepared_split  # noqa: E402
from rag_energy.energy.nonce import make_nonce  # noqa: E402
from rag_energy.energy.nvml_sampler import NvmlSampler  # noqa: E402
from rag_energy.readers.ollama_reader import OllamaReader  # noqa: E402
from rag_energy.retrieval.index import RetrievalIndex  # noqa: E402
from rag_energy.runner import _integrate, _measure_idle  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/runs/p11_squad_qwen4b.toml")
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--idle-seconds", type=float, default=30.0)
    args = parser.parse_args()

    config_path = ROOT / args.config
    config = load_toml(config_path)
    interval_ms = int(config.get("energy", {}).get("sample_interval_ms", 100))
    tail_s = float(config.get("energy", {}).get("post_query_tail_s", 0.0))
    nonce_chars = int(config.get("energy", {}).get("nonce_hex_chars", 10))

    print("1. NVML + idle baseline")
    idle = _measure_idle(NvmlSampler, interval_ms, args.idle_seconds)
    print(f"   idle {idle.mean_w:.3f} W  sd {idle.sd_w:.3f}  cv {idle.cv:.4f}  n {idle.n}")
    if idle.cv > 0.05:
        print("   FAIL: idle CV above 0.05")
        return 1

    print("2. prepared split")
    split = load_prepared_split(ROOT / "data" / "processed", "squad", "p11_fresh")
    print(f"   questions {len(split.questions)}  corpus {len(split.corpus)}")
    if len(split.questions) < args.n:
        print("   FAIL: split smaller than requested n")
        return 1

    print("3. reader + retrieval")
    index = RetrievalIndex.from_corpus(split.corpus)
    from rag_energy.readers.ollama_reader import OllamaConfig

    reader = OllamaReader(
        OllamaConfig(
            model=str(config["reader"]["model"]),
            num_ctx=int(config["reader"].get("num_ctx", 4096)),
            num_predict=int(config["reader"].get("num_predict", 24)),
            temperature=float(config["reader"].get("temperature", 0.0)),
            top_k=int(config["reader"].get("top_k", 1)),
            seed=int(config["reader"].get("seed", 42)),
        )
    )
    questions = split.questions.head(args.n)
    # Two warm-up queries: the first request after idle pays the model load, and
    # the protocol discards warm-ups for exactly this reason.
    for row in split.questions.head(2).itertuples(index=False):
        retrieved = index.search(str(row.qid), str(row.question), args.depth)
        reader.generate(str(row.question), [p.text for p in retrieved], make_nonce(nonce_chars))
    rows = []
    for row in questions.itertuples(index=False):
        retrieved = index.search(str(row.qid), str(row.question), args.depth)
        sampler = NvmlSampler(interval_ms)
        sampler.start()
        t0 = time.perf_counter()
        result = reader.generate(
            str(row.question),
            [p.text for p in retrieved],
            make_nonce(nonce_chars),
        )
        if tail_s > 0:
            time.sleep(tail_s)
        elapsed = time.perf_counter() - t0
        samples = sampler.stop()
        joules, average_w, duration = _integrate(samples, idle.mean_w)
        rows.append(
            {
                "qid": str(row.qid),
                "j": joules,
                "w": average_w,
                "latency": elapsed,
                "load_s": result.load_s,
                "tokens": result.prompt_tokens,
                "temp": max((getattr(s, "temp_c", 0) or 0) for s in samples) if samples else 0,
            }
        )

    joules = [r["j"] for r in rows]
    lats = [r["latency"] for r in rows]
    watts = [r["w"] for r in rows]
    reloads = [r for r in rows if (r["load_s"] or 0) > 1.0]
    print(f"   queries {len(rows)}  depth k={args.depth}")
    print(
        f"   J/query  mean {statistics.mean(joules):.3f}  min {min(joules):.3f}  max {max(joules):.3f}"
    )
    print(f"   mean W   {statistics.mean(watts):.2f}")
    print(f"   latency  mean {statistics.mean(lats):.2f}s  max {max(lats):.2f}s")
    print(f"   max temp {max(r['temp'] for r in rows):.1f} C")
    print(f"   reloads  {len(reloads)}")

    failures = []
    if min(joules) <= 0:
        failures.append("a query integrated to zero joules")
    if reloads:
        failures.append("model reloaded inside a query")
    if statistics.mean(lats) > 5.0:
        failures.append("mean latency above 5 s")
    if failures:
        print("4. FAIL: " + "; ".join(failures))
        return 1
    print("4. PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Freeze record — h200-rerun-v1

Frozen 2026-12-03, before any rerun data. No run under this tag has been launched.

| File | SHA-256 |
|---|---|
| `prereg/prereg-h200-rerun-v1.md` | `85c54767c8ca349d93a5a06ae90d90c73705d09c5b3c420c37a750a6d3d0af04` |
| `prereg/amendments.md` (A-016) | see git commit at launch |

The hash witness is `prereg/prereg-h200-rerun-v1.md.sha256`. The 11 run configs under
`configs/runs/h200r_*.toml` carry `study = "h200-rerun-v1"` and
`provenance.prereg = "prereg-h200-rerun-v1"`. Their effective-config hashes are recorded at launch
in each run manifest; no result may be produced from a config whose effective hash does not match
the launched commit.

Scope: 59,540 new Qwen3-8B/Qwen3-14B accuracy rows plus 42,280 retained Llama/Gemma P2b rows.
No gate threshold, margin, frame, seed, scoring rule or hardware condition changes. Owner decision
required before launch.

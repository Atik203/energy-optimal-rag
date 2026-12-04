# Cloud offer cost comparison — replacement study

**Snapshot:** 2026-12-02 for the 3060 offer table; P14 section updated 2026-12-04.
**Source:** `vastai search offers -n 'gpu_name=RTX_3060 gpu_ram>=12' -o dph_total --limit 500 --raw`.
**Account (2026-12-04 15:20 UTC):** credit **$5.18**, spent **$3.65** from $8.83. Instance
`63891410` was destroyed; `64090852` (energy-v2) is active at `$0.1559/h`; the tables below are
retained as pricing evidence.

This file compares **total expected cost**, not just `$/h`. Offers are filtered to be usable for the
primary condition: full GPU (`gpu_frac = 1`), `rentable = true`, ≥12 GB VRAM, ≥8 effective CPU
cores, ≥24 GB CPU RAM, ≥100 GB disk, display inactive.

## Cost model

| Component | Assumption |
|---|---|
| GPU-active hours | 35.75 h (midpoint of the Scenario B 30.5–41 h estimate) |
| Stopped/inactive hours | 25 h (between measurement blocks; GPU uncharged, disk charged) |
| Hourly rate | `dph_total_adj` (reliability-adjusted, conservative; `dph_total` shown too) |
| Storage when stopped | `storage_total_cost` × inactive hours |
| Download into instance | 30 GB (image ~12–20 GB + Qwen3-8B AWQ ~5.7 GB + data) |
| Upload from instance | 1 GB (raw/checkpoints) |
| Bandwidth | `internet_down_cost_per_tb` / `internet_up_cost_per_tb` at $/TB |
| P14 3080 Ti | separate condition, ~$1.32 projected GPU cost + ~$0.03 transfer; $1.40 cap, not in this table |

`TOTAL = adjusted_dph × 35.75 + storage_per_h × 25 + 30/1000 × down_rate + 1/1000 × up_rate`.
`eff /active h = TOTAL / 35.75`. Speeds are the offer's measured `inet_down` / `inet_up` in Mbps.

## Suitable full-GPU RTX 3060 12 GB offers, cheapest first

| Offer | $/h | adj $/h | RAM | Cores | Disk | Net down/up | BW $/TB | Transfer | Storage | GPU cost | **Total** | Eff $/active h | Rel. | CUDA | Region |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **61769471** | 0.051 | 0.055 | 31.3 GB | 24 | 793 GB | 95 / 94 Mbps | 2.67 | $0.084 | $0.016 | $1.95 | **$2.05** | 0.0574 | 0.986 | 13.2 | VN |
| 60936292 | 0.101 | 0.105 | 62.7 GB | 72 | 243 GB | 920 / 300 Mbps | 2.67 | $0.084 | $0.035 | $3.74 | $3.86 | 0.1080 | 0.98 | 13.0 | VN |
| 63207445 | 0.148 | 0.151 | 62.7 GB | 28 | 706 GB | 913 / 40 Mbps | 2.67 | $0.084 | $0.035 | $5.41 | $5.53 | 0.1546 | 1.00 | 13.2 | US |
| 62509143 | 0.188 | 0.191 | 30.7 GB | 16 | 352 GB | 90 / 56 Mbps | 2.67 | $0.084 | $0.035 | $6.84 | $6.96 | 0.1946 | 0.96 | 13.0 | AR |
| 63027162 | 0.465 | 0.468 | 125.7 GB | 24 | 1,657 GB | 805 / 857 Mbps | 2.67 | $0.084 | $0.023 | $16.74 | $16.84 | 0.4712 | 0.99 | 13.0 | JP |
| 63472610 | 0.601 | 0.610 | 141.5 GB | 56 | 1,529 GB | 474 / 890 Mbps | 6.67 | $0.207 | $0.035 | $21.79 | $22.03 | 0.6163 | 0.79 | 13.4 | CA |
| 63126786 | 0.535 | 0.584 | 125.8 GB | 64 | 1,301 GB | 720 / 154 Mbps | 40.00 | $1.240 | $0.035 | $20.86 | $22.14 | 0.6192 | 1.00 | 13.0 | US |
| 54669148 | 0.961 | 0.967 | 125.7 GB | 80 | 1,254 GB | 1,082 / 970 Mbps | 5.33 | $0.165 | $0.023 | $34.59 | $34.77 | 0.9727 | 0.99 | 13.0 | CN |
| 63449571 | 1.866 | 1.866 | 755.4 GB | 384 | 6,602 GB | 888 / 917 Mbps | 0.00 | $0.000 | $0.058 | $66.72 | $66.78 | 1.8679 | 0.98 | 13.2 | VN |

Only full, rentable, display-inactive offers are listed. Cheaper offers such as `20610589`
($0.035/h) are **0.25-GPU fractions** or not rentable and are excluded. `59689174` ($0.05/h) has
only 16.1 GB RAM, below the planned 31.3 GB, so it is excluded. `63262659` ($0.06/h) does not
appear in this filtered set as rentable+full.

## Interpretation

- **61769471 is the clear best value**: slightly below the planned $0.0516/h, full 24-core /
  31.3 GB / 793 GB machine, reliability 0.986, CUDA 13.2. Its 95 Mbps network moves 30 GB in
  roughly 45 minutes — acceptable for a one-time download.
- Faster-network offers (60936292 at 920 Mbps) cost ~1.9× more in total; the saving does not
  justify it for a 30 GB transfer.
- Stopped-instance storage is small ($0.00065/h for the best offer), so it is better to **stop the
  instance between blocks** rather than pay GPU idle time.
- Bandwidth is minor at $2.67/TB but matters for high-rate hosts: 63126786 charges $40/TB, adding
  $1.24 for the same 30 GB.

## Spot vs on-demand recheck (2026-12-02)

| Market | Offer | Price | Adj $/h | RAM | Cores | Disk | Net | Reliability |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| on-demand | **45602525** | $0.121/h | $0.132 | 31.3 GB | 12 | 760 GB | 934 Mbps | 1.00 |
| on-demand | 52384153 | $0.127/h | $0.176 | 62.7 GB | 24 | 732 GB | 686 Mbps | 0.97 |
| on-demand | 55563660 | $0.134/h | $0.138 | 62.7 GB | 12 | 514 GB | 404 Mbps | 0.99 |
| spot (bid floor) | 52384153 | $0.096/h | — | 62.7 GB | 24 | 732 GB | 686 Mbps | 0.97 |
| spot (bid floor) | 55563660 | $0.107/h | — | 62.7 GB | 12 | 514 GB | 404 Mbps | 0.99 |
| spot (bid floor) | 45602525 | $0.115/h | — | 31.3 GB | 12 | 760 GB | 934 Mbps | 1.00 |

No suitable **on-demand** offer at $0.05–0.06/h remains; the old $0.051/h candidate expired. Spot
saves roughly 10–20 %, but `UPDATE_PLAN.md` §11(8) forbids spot for confirmatory energy: an outbid
moves the instance to `stopped`, storage still accrues, and a replacement host is a different
hardware condition that must abort rather than resume. The saved ~$0.8–1.5 is not worth losing a
confirmatory session. **Recommendation: on-demand only**, cheapest suitable `45602525`.

## Why the $0.05/h full-GPU offer was rejected

Offer `63555043` shows `dph_total = $0.052/h` but **`dph_total_adj = $0.117/h`** — Vast's adjusted
rate already accounts for its `gpu_display_active = True` and 4 effective cores. With 30 GB at
$53.33/TB its transfer is ~$1.60, so its total is not cheaper than the $0.121/h display-inactive
host.

| Parameter | `63555043` | `45602525` | Why it matters |
|---|---|---|---|
| GPU fraction | 1.0 | 1.0 | both full 12 GB RTX 3060 |
| Display active | **yes** | no | desktop rendering adds GPU work/energy noise; excluded for NVML measurement |
| Effective cores | **4** (Xeon W-2102 @2.9 GHz) | 12 (Ryzen 5 5600X @3.7 GHz) | BM25 retrieval, tokenization and NVML sampling are CPU work inside the measured system |
| CPU RAM | 128.6 GB | 32.0 GB | both sufficient |
| Disk | 1,676 GB @1,810 MB/s | 760 GB @1,772 MB/s | both sufficient |
| GPU memory bandwidth | 317.5 GB/s | 317.5 GB/s | fixed by RTX 3060 model, not by offer |
| Network | 763 / 480 Mbps | 934 / 933 Mbps | both fast enough for a one-time 30 GB download |
| Bandwidth rate | **$53.33/TB** | $9/TB | ~$1.60 vs ~$0.27 for 30 GB |
| Adjusted rate | **$0.117/h** | $0.132/h | the real comparison price |

Widening the search to 6 effective cores and 16 GB RAM produced no cheaper full-GPU,
display-inactive offer: the remaining $0.05–0.07/h machines are **fractional GPUs** (`gpu_frac`
0.12–0.5), which do not provide the full 12 GB VRAM needed by Qwen3-8B AWQ.

## P14 selected host (2026-12-04, A-033/D-088)

Offer `59438739`: RTX 3080 Ti 12 GB, 6 effective cores, 16 GB RAM, reliability 0.993, South Korea.
`$0.16046/h`; storage `$0.0667/GB-month`; transfer `$1.33/TB`. With `--disk 50` the all-in rate is
**$0.1646/h**. Projected cost is **$1.32 for 8 h** and **~$0.17–$0.33 for the expected 1–2 h**;
the frozen cap is **$1.40**, and transfer is ~20 GB ≈ $0.03. Design: 500 paired IDs, `k=4/32`,
1,980 windows (1,000 raw + 800 block + 180 repeat). The frozen offer `62344929` is no longer
rentable; this is the owner-selected replacement. The P14 session was **aborted** on 2026-12-04
(idle drift 0.1164, repeat CV k=4 0.2120); it produced 1,000 valid sweep rows and a descriptive
accuracy contrast, but no energy or saving claim.

### Cumulative $8 check (2026-12-04 11:25 UTC)

Credit **$5.71**, spent **$3.12**, so **$4.88** remains under the $8 hard cap. The 3060 tail is
~1.4 h × $0.13926 ≈ **$0.20**. P14 is ~2–3 h × $0.1646 ≈ **$0.33–$0.49 projected**, while its
frozen **$1.40 cap** is the worst case. Cap-case cumulative spend is
**$3.12 + $0.20 + $1.40 = $4.72**, leaving **$3.28** of headroom. This is the live-quote preflight
for ROADMAP §4.3.

## energy-v2 selected host (2026-12-04, A-037/D-094)

**Replaced before data:** offer `49418523` (8 cores, 16 GB RAM, 93 Mbps) was too slow in setup;
instance `64086295` was stopped/destroyed. Current host is offer `63860547`: RTX 3060 12 GB,
16 effective cores, 32 GB RAM, 312 Mbps down, 50 GB disk, **$0.1559/h** all-in, reliability 0.997;
instance `64090852`. Expected ~7 h plus setup, about **$1.05-1.15**; credit $5.24 before the second
rental. The 6,570-question session uses the pre-registered A-037 protocol fix; thresholds unchanged.

## Budget sensitivity — hard $8 cap

Scenario B budget from `UPDATE_PLAN.md` §8: primary 30.5–41 h, P14 $1.40, transfer/contingency
$2.2–3.3. Only the primary rate changes:

| Adjusted primary rate | Primary cost | P14 | Transfer | **Scenario B total** | Under $8? |
|---:|---:|---:|---:|---:|---|
| $0.0516/h (planned) | $1.57–$2.12 | $1.40 | $2.2–$3.3 | **$5.17–$6.82** | yes |
| $0.080/h | $2.44–$3.28 | $1.40 | $2.2–$3.3 | $6.04–$7.98 | just |
| $0.096/h | $2.93–$3.94 | $1.40 | $2.2–$3.3 | $6.53–$8.64 | no at upper end |
| $0.117/h (display-active 4-core) | $3.57–$4.80 | $1.40 | $2.2–$3.3 | $7.17–$9.50 | no |
| **$0.132/h (cheapest suitable now)** | $4.03–$5.41 | $1.40 | $2.2–$3.3 | **$7.63–$10.11** | no |

**Threshold:** the watcher's adjusted/effective ceiling is now **$0.100/h** (D-076); the $8 hard
cap is unchanged. With P14 and full contingency, Scenario B needs roughly **≤ $0.080/h** to stay
under $8 at the upper end; Scenario A with P14 deferred fits at $0.100/h.

**P14 note:** the table's `$1.40` is the P14 cap; A-033/D-088 selected a `$0.1646/h` all-in host,
so the projected P14 cost is **≤$1.32** and every Scenario B total above is at most $0.08 lower.

Options that stay under $8 without a ≤$0.08/h offer, each requiring an owner decision before any
outcome:

1. **Wait** for a full-GPU $0.05–0.06/h offer (background watcher active) — preserves the plan.
2. **Scenario A** (20–29 primary hours) at $0.132/h → $6.24–$8.53; still above $8 at the upper end
   unless the transfer/contingency is reduced.
3. **Scenario A + cancel P14** → ~$4.84–$7.13, under $8, but removes the hardware-tier sensitivity.
4. **Spot** at ~$0.096/h floor → ~$6.5–$8.6, and forbidden by `UPDATE_PLAN.md` §11(8) for
   confirmatory energy; interruption would abort the session.

No option is selected. Do not launch a paid instance until the owner chooses one and a D-045
amendment records it.

## Deep search — cheapest full GPU, no other restrictions (2026-12-02)

Query: `vastai search offers -n 'gpu_ram>=12' -o dph_total --limit 1000 --raw`, filtered only to
`gpu_frac = 1` and `rentable = true` (123 offers). "Total primary" shows the 30.5 h / 41 h range
plus 25 h idle storage and a 30 GB model transfer. Whole-study total adds P14 $1.40 and the
$2.2–$3.3 contingency at the corresponding end of the range.

| Offer | GPU | VRAM | Adj $/h | Total primary | Whole study | Cores | RAM | Disk | Net | Display | Fits planned condition? |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **57005164** | RTX 3060 laptop | 12 GB | $0.085 | $2.71–$3.59 | **$6.31–$8.29** | 4 | 11.6 GB | 292 GB | 262 Mbps | no | **No** — laptop GPU, different hardware condition |
| 63556989 | RTX 5060 Ti | 16 GB | $0.086 | $3.11–$4.01 | $6.71–$8.71 | 32 | 29.1 GB | 1,465 GB | 812 Mbps | no | No — different GPU tier |
| 56566027 | RTX 3080 Ti | 12 GB | $0.109 | $3.40–$4.54 | $7.00–$9.24 | 4 | 16.2 GB | 701 GB | 348 Mbps | no | No — that is the P14 condition, not the primary |
| 62875250 | Tesla V100 | 16 GB | $0.111 | $3.51–$4.68 | $7.11–$9.38 | 8 | 43.1 GB | 261 GB | 1,899 Mbps | no | No — different GPU architecture |
| 57723397 | RTX 5060 Ti | 16 GB | $0.116 | $3.76–$4.97 | $7.36–$9.67 | 12 | 31.3 GB | 689 GB | 316 Mbps | no | No |
| 60817972 | **RTX 3060** | 12 GB | $0.121 | $4.06–$5.33 | $7.66–$10.03 | 12 | 15.5 GB | 402 GB | 184 Mbps | no | GPU model yes, price still breaches cap |

**Conclusion:** even the cheapest full GPU breaches $8 at the upper end of the 30.5–41 h range.
The laptop 3060 (`57005164`) is closest but needs a hardware-condition amendment and still reaches
$8.29; the cheapest *planned-condition* RTX 3060 desktop 12 GB offer (`60817972`) reaches $10.03.
D-055 said keep waiting; this 2026-12-02 recommendation is retained as pricing evidence and was
superseded by D-077 (3060 host) and D-088 (P14 host). Any further hardware-condition change still
requires an owner decision and a D-045 amendment.

## First qualifying offer found by the active watcher (2026-12-02)

The watcher at that time (`adj <= $0.08/h`, full GPU, rentable, display inactive; ceiling now
$0.100/h) found:

| Parameter | Value |
|---|---|
| Offer | `61470168` |
| GPU / VRAM | RTX 3060 / 12,288 MB (`gpu_frac = 1`) |
| Display active | false |
| Headline / adjusted rate | $0.0679/h / **$0.0693/h** |
| CPU | Celeron G5905 @ 3.5 GHz, **2 effective cores** |
| CPU RAM | 23,864 MB |
| Disk | 673 GB @ 423 MB/s |
| Network | 851 / 491 Mbps; $1.20/TB both directions (~$0.036 for 30 GB) |
| Idle storage | $0.00119/h |
| Reliability / CUDA / driver | 0.9897 / 13.3 / 610.57.04 |
| Region | Brazil |
| Projected whole study | **$5.78–$7.61** (inside the $8 cap) |

This is the first offer that meets the adjusted-rate threshold *and* the planned desktop RTX 3060
condition. The concern is the **2-core Celeron**: BM25 retrieval, vLLM tokenization and NVML
sampling run on CPU inside the measured system, so throughput and timing stability are uncertain.
It was a candidate only as of 2026-12-02. D-077 later selected the active 3060 host and D-088
selected the P14 host; any further host change still needs an owner decision and a D-045 amendment.

## Decision state

D-057 (2-core `61470168`) was superseded by D-058; D-059 tightened the watcher target to adjusted
**≤ $0.070/h and overall effective ≤ $0.070/h**, with full GPU, display-inactive, rentable and ≥6
effective cores. The ceiling was later raised to $0.100/h (D-076); the $8 hard cap is unchanged.
D-063 granted standing authority to rent the first qualifying offer, and D-074/D-075 were one-off
overrides for offer `63551599`. `63891410` and P14's host `59438739` were destroyed on 2026-12-04
under D-092/D-095. **Current:** energy-v2 instance `64090852` (offer `63860547`) at `$0.1559/h`
under A-038/D-096. No spot and no further host change without a new owner decision.

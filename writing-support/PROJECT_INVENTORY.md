# PROJECT_INVENTORY

- Root: selected project directory (absolute path omitted for privacy)
- Symlink content is not opened; inspect link targets manually if they are trusted and needed.
- Scanned: 2026-12-03 09:51
- Files seen: 1516
- Skipped directories: .cache, .git, .pytest_cache, __pycache__, build, node_modules, writing-support

## Counts
- manuscript: 14
- bib: 1
- results: 23
- code: 450
- config: 7
- data: 338
- figures: 31
- docs: 108
- office: 3
- secrets: 3
- other: 538

## README files (paths only; content not copied)
- `README.md` (6.6KB)
- `artifacts\README.md` (2.2KB)
- `data\README.md` (4.9KB)
- `legacy\README.md` (3.9KB)
- `legacy\analysis\README.md` (4.7KB)
- `legacy\analysis\p0_calibration_diagnostic\README.md` (3.8KB)
- `legacy\paper\notes\notes\README.md` (1.8KB)
- `legacy\release\README.md` (894B)
- `paper\README.md` (701B)
- `prereg\README.md` (2.4KB)

## LaTeX manuscript
- Main file(s): `legacy\paper\main.tex`, `Slides\GPU_Server_Guide.tex`, `Slides\Presentation_Script_and_QA.tex`
- Outline of `legacy\paper\main.tex`:
    Introduction
    Related Work and Conventional Method
      Related Work
      Baseline Method and Notation
      Baseline Families
    Proposed Method
      Working Principle
      Measurement
      Estimators, Gates, and Inference
    Experiments
      Setup and Dataset
      Baselines and Procedure
      Evaluation Metrics
      Statistical Analysis
    Results
      Pilot, Harness, and Measurement Validity
      Confirmatory, Descriptive, and Replication Results
      Theory, Mechanism, and Simulations
      Discussion, Threats, and Limitations
    Conclusion
    Declarations
    Acknowledgements
- Abstract found in `legacy\paper\main.tex` (322 words)
- Outline of `Slides\GPU_Server_Guide.tex`:
    What you get
    Connect
    Save a short name: \texttt{ssh uiu-gpu
    First time on the server
    VS Code (easier than typing commands)
    Files: \texttt{scp
    Jobs: Task Spooler
    One job, start to finish
    Python environments
- Outline of `Slides\Presentation_Script_and_QA.tex`:
      Who speaks when
      Say these words this way
    Member 1 \textnormal{\small --- slides 1 to 3, opening
    Member 2 \textnormal{\small --- slides 4 and 5, measurement
    Member 3 \textnormal{\small --- slides 6 and 7, ratio and decision
    Member 4 \textnormal{\small --- slides 8 and 9, fixed rules and cause
    Member 5 \textnormal{\small --- slides 10 to 12, text length, plan, then close
    Questions and short answers
      Likely questions for Member 1
      Likely questions for Member 2
      Likely questions for Member 3
      Likely questions for Member 4
      Likely questions for Member 5
    If you forget everything: one card per speaker
- Bib entries: 41; cited keys: 41
- Cited but missing from .bib (0): none
- In .bib but never cited (0): none

## Result and log candidates (check these for the real numbers)
- `Slides\Presentation_Script_and_QA.log` (35.5KB; content not previewed)
- `legacy\analysis\hotpot_qwen4b_p2_retrieval_recall.json` (1.0KB; content not previewed)
- `legacy\analysis\hotpot_qwen4b_p2_retrieval_recall_per_question.csv` (119.4KB; content not previewed)
- `legacy\analysis\qc_router\eval.json` (722B; content not previewed)
- `legacy\analysis\qc_router\eval_ci.json` (821B; content not previewed)
- `paper\main.log` (51.3KB; content not previewed)
- `paper\out\main.log` (51.4KB; content not previewed)
- `runs\overnight.log` (979B; content not previewed)
- `runs\p1_sweep.err.log` (0B; content not previewed)
- `runs\p1_sweep.out.log` (0B; content not previewed)
- `web\.next\dev\logs\next-development.log` (3.1KB; content not previewed)
- `web\.next\dev\server\app\(site)\results\page\app-paths-manifest.json` (58B; content not previewed)
- `web\.next\dev\server\app\(site)\results\page\build-manifest.json` (2.1KB; content not previewed)
- `web\.next\dev\server\app\(site)\results\page\next-font-manifest.json` (420B; content not previewed)
- `web\.next\dev\server\app\(site)\results\page\react-loadable-manifest.json` (2B; content not previewed)
- `web\.next\dev\server\app\(site)\results\page\server-reference-manifest.json` (30B; content not previewed)
- `web\.next\diagnostics\route-bundle-stats.json` (3.9KB; content not previewed)
- `web\.next\server\app\(site)\results\page.js.nft.json` (22.8KB; content not previewed)
- `web\.next\server\app\(site)\results\page\app-paths-manifest.json` (58B; content not previewed)
- `web\.next\server\app\(site)\results\page\build-manifest.json` (705B; content not previewed)
- `web\.next\server\app\(site)\results\page\next-font-manifest.json` (420B; content not previewed)
- `web\.next\server\app\(site)\results\page\react-loadable-manifest.json` (2B; content not previewed)
- `web\.next\server\app\(site)\results\page\server-reference-manifest.json` (30B; content not previewed)

## Code
- Source files: 450; likely entry points: `legacy\scripts\12_publish_runs.py`, `legacy\scripts\21_phase6_inference.py`, `legacy\scripts\22_run_blocks_design.py`, `legacy\scripts\41_qc_router_eval.py`, `scripts\00_prepare_data.py`, `scripts\01b_run_h200_accuracy.py`, `scripts\01_smoke_test.py`, `scripts\02_run_sweep.py`, `scripts\03_run_taxes.py`, `scripts\04_run_blocks.py`, `scripts\07_train_policy.py`, `scripts\10_retrieval_recall.py`, `scripts\20_inference.py`, `scripts\45_run_session.py`, `src\rag_energy\runner.py`, `src\rag_energy\runner_accuracy.py`, `src\rag_energy\stats\inference.py`, `tests\test_analyze_script.py`, `tests\test_bge_encoder_chunking.py`, `tests\test_blinded_checkpoint.py`
- Code paths (first 60, filenames only): `legacy\analysis\p0_calibration_diagnostic\diag_blocks.py`, `legacy\analysis\p0_calibration_diagnostic\diag_thermal_block.py`, `legacy\paper\tools\scripts\make_figures.py`, `legacy\paper\tools\scripts\make_frontier_figure.py`, `legacy\paper\tools\scripts\make_measurement_figure.py`, `legacy\paper\tools\scripts\make_results_figures.py`, `legacy\paper\tools\scripts\make_tables.py`, `legacy\scripts\12_publish_runs.py`, `legacy\scripts\13_margin_frontier.py`, `legacy\scripts\14_power_probe.py`, `legacy\scripts\15_replay.py`, `legacy\scripts\16_window_bias.py`, `legacy\scripts\17_recall_precision.py`, `legacy\scripts\18_identity_continuous.py`, `legacy\scripts\21_phase6_inference.py`, `legacy\scripts\22_run_blocks_design.py`, `legacy\scripts\23_phase7_analysis.py`, `legacy\scripts\24_phase7_replays.py`, `legacy\scripts\25_phase7_replay_analysis.py`, `legacy\scripts\26_phase7_sessions.py`, `legacy\scripts\27_phase7_carryover.py`, `legacy\scripts\28_phase7_session_analysis.py`, `legacy\scripts\29_p1_manifest_sidecar.py`, `legacy\scripts\30_qc_distractor.py`, `legacy\scripts\31_qc_dense_precompute.py`, `legacy\scripts\32_qc_frames.py`, `legacy\scripts\33_qc_fresh_analysis.py`, `legacy\scripts\34_qc_dose_analysis.py`, `legacy\scripts\35_qc_dense_reader.py`, `legacy\scripts\36_qc_did_analysis.py`, `legacy\scripts\37_qc_padding.py`, `legacy\scripts\38_qc_token_attribution.py`, `legacy\scripts\39_qc_router_frames.py`, `legacy\scripts\40_qc_router_policy.py`, `legacy\scripts\41_qc_router_eval.py`, `legacy\scripts\42_render_equations.py`, `legacy\scripts\43_contrast_audit.py`, `legacy\scripts\44_final_contrast.py`, `legacy\scripts\44_migrate_registry.py`, `legacy\scripts\45_paragraph_audit.py`, `legacy\scripts\46_caption_audit.py`, `legacy\scripts\47_acronym_audit.py`, `legacy\scripts\49_advance_p11b.py`, `legacy\scripts\49_patch_wvb.py`, `legacy\scripts\50_patch_charts.py`, `legacy\scripts\51_patch_more_charts.py`, `legacy\scripts\52_patch_margin.py`, `legacy\scripts\53_patch_margin_note.py`, `legacy\scripts\54_patch_timeline.py`, `legacy\scripts\55_patch_pipeline.py`, `legacy\scripts\56_fix_script_markup.py`, `legacy\scripts\57_speech_timing.py`, `legacy\scripts\58_patch_timing.py`, `legacy\scripts\59_trim_speech.py`, `legacy\scripts\60_move_figure_paths.py`, `legacy\scripts\61_fix_pipeline_and_sweep.py`, `legacy\scripts\62_remap_speech.py`, `legacy\scripts\63_fix_timing_path.py`, `legacy\scripts\64_balance_speech.py`, `legacy\scripts\65_redraw_pipeline.py`
- ... 390 additional source paths not shown
- Config and environment: `environment.yml`, `Makefile`, `pyproject.toml`, `.github\ISSUE_TEMPLATE\config.yml`, `web\package.json`, `web\.next\package.json`, `web\.next\dev\package.json`
- Reminder: config is not proof of what was run; confirm settings against logs.

## Data files (do not paste private records; describe schema only)
- `./`: 2 file(s), 2.3KB
- `.superpowers\sdd\2026-11-22-paper-voice-restructure/`: 1 file(s), 293B
- `artifacts/`: 2 file(s), 41.0KB
- `data/`: 1 file(s), 9.2KB
- `data\processed/`: 11 file(s), 359.7MB
- `data\processed\dense_minilm/`: 3 file(s), 68.1MB
- `data\raw/`: 6 file(s), 567.1MB
- `data\splits/`: 5 file(s), 1.2MB
- `legacy\analysis/`: 3 file(s), 10.3KB
- `legacy\analysis\boundary_qwen4b_p2/`: 3 file(s), 1.9KB
- `legacy\analysis\fixed_a/`: 3 file(s), 2.5KB
- `legacy\analysis\golden_squad_qwen4b_p0/`: 3 file(s), 2.3KB
- `legacy\analysis\hotpot_qwen4b_p2/`: 6 file(s), 10.0KB
- `legacy\analysis\inference/`: 1 file(s), 11.6KB
- `legacy\analysis\measurement/`: 3 file(s), 295.5KB
- `legacy\analysis\measurement_hardening\squad_qwen4b_p1/`: 2 file(s), 5.5KB
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_blocks/`: 3 file(s), 4.5KB
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_blocks_full/`: 4 file(s), 12.9KB
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_sessions/`: 1 file(s), 5.8KB
- `legacy\analysis\p4/`: 4 file(s), 57.5KB
- `legacy\analysis\per_passage_b/`: 3 file(s), 2.5KB
- `legacy\analysis\phase6/`: 9 file(s), 9.8KB
- `legacy\analysis\policy/`: 1 file(s), 2.7KB
- `legacy\analysis\policy_audit/`: 1 file(s), 1.2KB
- `legacy\analysis\qc_dense/`: 1 file(s), 911B

## Figures
- `Slides\figures/`: 18 file(s), e.g. eq_estimand.png, eq_identity.png, eq_rq.png, eq_savings.png, eq_token.png
- `legacy\paper\figures/`: 8 file(s), e.g. design.png, measurement_validity.png, p0_harness.png, p1_contrasts.png, p1_curve.png
- `web\.next\dev\static\media/`: 1 file(s), e.g. icon.1ck-f-4-gfhdh.svg
- `web\.next\static\media/`: 1 file(s), e.g. icon.1ck-f-4-gfhdh.svg
- `web\app/`: 1 file(s), e.g. icon.svg
- `web\public/`: 2 file(s), e.g. flow-diagram-v4.png, flow-diagram-v4.svg

## Notes and documents (paths only; content not copied)
- `AGENTS.md` (13.6KB)
- `CHANGELOG.md` (10.7KB)
- `CODE_OF_CONDUCT.md` (5.0KB)
- `CONTRIBUTING.md` (5.1KB)
- `DATA_LICENSE.md` (2.6KB)
- `ROADMAP.md` (13.9KB)
- `SECURITY.md` (2.9KB)
- `UPDATE_PLAN.md` (36.6KB)
- `.github\PULL_REQUEST_TEMPLATE.md` (1.3KB)
- `docs\CLOUD_OFFERS.md` (11.9KB)
- `docs\DATA_CARD.md` (3.7KB)
- `docs\DECISIONS.md` (21.2KB)
- `docs\H200_SETUP.md` (5.6KB)
- `docs\IMPLEMENTATION_PLAN.md` (6.0KB)
- `docs\MEASUREMENT.md` (4.4KB)
- `docs\OPERATIONS.md` (4.8KB)
- `docs\PROTOCOL.md` (4.5KB)
- `docs\RESULTS.md` (2.7KB)
- `docs\RISKS.md` (3.0KB)
- `legacy\analysis\boundary_qwen4b_p2\report.md` (381B)
- `legacy\analysis\fixed_a\report.md` (592B)
- `legacy\analysis\golden_squad_qwen4b_p0\report.md` (605B)
- `legacy\analysis\hotpot_qwen4b_p2\report.md` (1.5KB)
- `legacy\analysis\inference\report.md` (1.5KB)
- `legacy\analysis\measurement_hardening\squad_qwen4b_p1\carryover.md` (518B)
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_blocks\report.md` (1.1KB)
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_blocks_full\replays.md` (858B)
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_blocks_full\report.md` (1.1KB)
- `legacy\analysis\measurement_hardening\squad_qwen4b_p7_sessions\sessions.md` (658B)
- `legacy\analysis\p4\report.md` (1.6KB)

## Office files (extract text with your tool before reading)
- `legacy\Slides\Energy_Methodology_Presentation.pptx` (1.3MB)
- `legacy\Slides\reference\Porashona_Mid_Presentation_v7.pptx` (143.7KB)
- `Slides\Energy_Methodology_Presentation_v2.pptx` (1.1MB)

## Candidate writing samples for the voice profile
Provenance is UNKNOWN for all of these. Use only text the author wrote; ask which files those are, and exclude AI-written or third-party text.
- `.superpowers\sdd\2026-11-22-paper-voice-restructure\progress.md` (380 words, modified 2026-11-29)
- `legacy\docs\archive\plans\2026-11-22-paper-voice-restructure.md` (2258 words, modified 2026-12-01)
- `legacy\paper\main.tex` (19973 words, modified 2026-12-01)
- `legacy\paper\notes\notes\FIGURES.md` (2119 words, modified 2026-12-01)
- `legacy\paper\notes\notes\FORMAT.md` (1597 words, modified 2026-12-01)
- `legacy\paper\tools\tables\p0_harness.tex` (216 words, modified 2026-12-01)
- `legacy\paper\tools\tables\p1_estimates.tex` (164 words, modified 2026-12-01)
- `paper\out\main.pdf` (modified 2026-11-29)
- `Slides\Energy_Methodology_Presentation.pdf` (modified 2026-11-29)
- `Slides\Energy_Methodology_Presentation_v2.pdf` (modified 2026-12-01)
- `Slides\GPU_Server_Guide.pdf` (modified 2026-11-27)
- `Slides\GPU_Server_Guide.tex` (933 words, modified 2026-11-27)
- `Slides\Presentation_Script_and_QA.pdf` (modified 2026-12-01)
- `Slides\Presentation_Script_and_QA.tex` (3032 words, modified 2026-12-01)
- `AGENTS.md` (2084 words, modified 2026-12-02)
- `CHANGELOG.md` (1466 words, modified 2026-12-02)
- `CODE_OF_CONDUCT.md` (710 words, modified 2026-11-09)
- `CONTRIBUTING.md` (799 words, modified 2026-11-22)
- `DATA_LICENSE.md` (371 words, modified 2026-11-09)
- `ROADMAP.md` (2316 words, modified 2026-12-03)
- `SECURITY.md` (462 words, modified 2026-11-09)
- `UPDATE_PLAN.md` (6116 words, modified 2026-12-02)
- `.github\PULL_REQUEST_TEMPLATE.md` (234 words, modified 2026-11-09)
- `docs\CLOUD_OFFERS.md` (2237 words, modified 2026-12-02)
- `docs\DATA_CARD.md` (613 words, modified 2026-12-01)
- `docs\DECISIONS.md` (3049 words, modified 2026-12-03)
- `docs\H200_SETUP.md` (814 words, modified 2026-12-02)
- `docs\IMPLEMENTATION_PLAN.md` (991 words, modified 2026-12-01)
- `docs\MEASUREMENT.md` (703 words, modified 2026-12-02)
- `docs\OPERATIONS.md` (670 words, modified 2026-12-02)

## Possible secrets (listed, NOT read)
- `.env`
- `web\.env.local`
- `web\.npmrc`

## Next steps for the agent
1. Read trusted project documentation directly; use this inventory for paths and structure only.
2. Read result files directly only when needed and permitted; inspect schemas first and never copy private rows into summaries.
3. Fill `templates/project-brief.md` with source pointers; list conflicts and open questions.
4. Build `templates/voice-profile.md` from author-written samples only.

# Slides

Everything for the presentation lives here, in one place.

| File | What it is |
|---|---|
| `Energy_Methodology_Presentation.pptx` | Study 1 deck (13 slides, original; kept unchanged) |
| `Energy_Methodology_Presentation.pdf` | Study 1 deck as PDF |
| `Energy_Methodology_Presentation_v2.pptx` | **Current deck** (13 slides: full study plan, no cost content) |
| `Energy_Methodology_Presentation_v2.pdf` | Current deck as PDF |
| `Energy_Results_Presentation.pptx` | **Current results deck** (18 main slides, no backup slides, same v2 style) |
| `Energy_Results_Presentation.pdf` | Current results deck as PDF |
| `Presentation_Script_and_QA.pdf` | Speaker script for the 18-slide results deck (5 speakers, 1.5 min each) plus likely questions and answers |
| `Presentation_Script_and_QA.tex` | Source of the script, in case the wording needs editing |
| `GPU_Server_Guide.pdf` | Three-page guide for students: SSH access, `scp` transfer, Task Spooler, rules |
| `GPU_Server_Guide.tex` | Source of the guide |
| `figures/` | Every figure used in the deck, generated from registered analysis outputs |
| `reference/` | The example deck used as the style reference |

## The GPU server guide

Three pages, written for students who have never used a shared server: one line of context per
section, then the command block.

- All addresses and credentials in it are **placeholders** and are marked as such in a box on page
  1. `10.0.0.50` and `203.0.113.10` are documentation ranges, so they can never resolve to a real
  host. The real address and each person's login have to be handed over separately.
- Colour carries meaning: **amber** blocks run on the Windows laptop, **green** blocks run on the
  server.
- Section 3 sets up the short name, so students type `ssh uiu-gpu` instead of the full address.
  `scp` and VS Code Remote-SSH read the same `%USERPROFILE%\.ssh\config`.
- Section 7 documents Task Spooler, including the flags that are easy to get wrong: `ts` with no
  argument lists the queue, `ts -L` sets a **label**, `-k` kills one job, `-T` kills all running
  jobs, and `-K` stops the daemon.
- The closing box replaces a troubleshooting table: rules, a sign-off reminder, and one line
  pointing to UIU CITS for anything else.

Rebuild with:

```powershell
cd Slides
pdflatex -interaction=nonstopmode GPU_Server_Guide.tex
```

## The deck

13 slides: one title, ten main slides, one closing slide, one references slide.

| # | Slide | Main slide of | Figure on the slide |
|---|---|---|---|
| 1 | Energy-Optimal Retrieval Depth in Retrieval-Augmented Generation (title, team with IDs) | — intro, not counted | — |
| 2 | How we measure energy per correct answer | Member 1 | `eq_estimand.png` |
| 3 | Why every question is tested at all seven depths | Member 1 | `fig_readers.png` |
| 4 | How we measure GPU energy in batches | Member 2 | `fig_block_timeline.png` |
| 5 | Why every depth is calibrated against a block | Member 2 | `fig_window_vs_block.png` |
| 6 | Why we report a ratio instead of absolute joules | Member 3 | `fig_drift.png` |
| 7 | How we decide whether a smaller depth is good enough | Member 3 | `eq_savings.png`, `fig_margin.png` |
| 8 | How the rules were fixed before results were seen | Member 4 | table |
| 9 | Three experiments that test the cause | Member 4 | `fig_rq.png`, `fig_dose.png` |
| 10 | Why energy follows text length, not passage count | Member 5 | `eq_token.png`, `fig_token.png` |
| 11 | The full study on cloud hardware (what we will run next) | Member 5 | model table |
| 12 | Thank you (with repository link) | — closing | GitHub mark |
| 13 | References | — | — |

Each member presents **two main slides**. Slide 1 is the introduction, slide 12 is the close and slide
13 is references; none of those counts as a member's main slide.

## The models on slide 11

Slide 11 shows the **full study panel**. The Study 1 results on slides 4-10 remain as Study 1 evidence.

| Model | What it checks | Hardware |
|---|---|---|
| Qwen3-8B AWQ | measures energy | RTX 3060 12 GB |
| Llama 3.1 8B AWQ | checks model family | H200 18 GB |
| Qwen3-14B, 4-bit | checks model size | H200 18 GB |
| Gemma 4 12B QAT | checks generality | H200 18 GB |

Slide 11 also lists SQuAD dev 10,570, the 5,000 nested seven-depth subset, SQuAD train 10,500,
HotpotQA 500 and NQ-open 1,000. Dev is confirmatory; train, HotpotQA and NQ are secondary. A second
GPU, the RTX 3080 Ti 12 GB, repeats the energy check on 500 paired questions as a separate condition.

Study 1 used Qwen3.5-4B, Llama-3.2-3B and Qwen2.5-1.5B on a laptop RTX 3060. Its 65.25% result and
calibration evidence remain on slides 4-10 and are labelled Study 1. Do not read the slide-11 panel as
the Study 1 panel.

The closing slide carries a clickable GitHub mark and `Code and data: Atik203/energy-optimal-rag`,
linked to `https://github.com/Atik203/energy-optimal-rag`. The mark is from Primer Octicons (MIT).

Deck rules that were checked, not assumed:

- No text smaller than **14 pt**, anywhere on any slide — including the type drawn **inside** each
  figure. Figures are generated at their exact on-slide size so nothing shrinks at placement.
- Every text pair meets **WCAG AA** (worst pair 6.6:1), so it survives a projector in daylight.
- Plain white background, no busy panels.
- Animations are grouped so a card arrives as a unit, not letter by letter.
- No presenter names on the slides; names and IDs appear only on the title slide.
- No cost, budget or price content. This is a methodology deck.

## Regenerating the figures

```powershell
C:\ProgramData\anaconda3\python.exe scripts\70_figures_final.py
C:\ProgramData\anaconda3\python.exe scripts\71_pipeline_final.py
C:\ProgramData\anaconda3\python.exe scripts\72_fix_diagrams.py
C:\ProgramData\anaconda3\python.exe scripts\75_rq_figure_correct.py
C:\ProgramData\anaconda3\python.exe scripts\48b_render_deck_equations.py
C:\Python314\python.exe scripts\76_results_figures.py
C:\Python314\python.exe scripts\77_results_diagrams.py
```

The results deck uses `results_accuracy_curve.png`, `results_accuracy_forest.png`, `results_energy.png`, `results_setup_diagram.png`, `results_energy_protocol.png`, `results_primary_gate.png` and `results_margins_diagram.png` from registered analysis outputs and the frozen protocol description (18 main slides, no backup slides, speaker notes on every slide; descriptive names are used instead of internal gate or frame codes). The diagram script writes SVG sources alongside the PNGs.

All of them read only from `analysis/` and write to `Slides/figures/`. Every plotted value therefore
traces to a registered analysis output, not to a hand-typed number.

## Rebuilding the script PDF

```powershell
cd Slides
pdflatex -interaction=nonstopmode Presentation_Script_and_QA.tex
```

Eight pages, in the same colour language as the deck and the server guide: teal chips mark each
slide cue, teal panels hold what is said, amber strips hold the handover line, and the last page is
one card per speaker.

## Speaking plan

| Speaker | Slides | Spoken slides | Words | Time at 100 wpm |
|---|---|---:|---:|---:|
| Member 1 | 1-4 | 4 | 164 | 1.6 min |
| Member 2 | 5-6 | 2 | 144 | 1.4 min |
| Member 3 | 7-9 | 3 | 150 | 1.5 min |
| Member 4 | 10-12 | 3 | 138 | 1.4 min |
| Member 5 | 13-17 | 5 | 170 | 1.7 min |
| **Total** | 18 slides | 17 | **766** | **7.7 min** |

Add about 0.3 min for slide changes and pauses: about 8 min in total. The word counts are for the
five spoken script boxes; slide cues are not spoken.

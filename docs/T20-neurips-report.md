# T20 — The report in the NeurIPS 2026 template

**Status:** done; waiting for Mohammed's review
**Last updated:** 2026-12-03

## What it is

The final report must follow the NeurIPS 2026 template (`neurips_2026.tex`, `neurips_2026.sty`, `checklist.tex`) and the course rule:
"The final report should be no more than 10 pages (excluding references and supplementary material)."
Turki also asked for simpler English (IELTS band 6, like his own writing).

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | `report/neurips_2026.sty` copied from the official template; `main.tex` rebuilt on the template shell (single column, Times) | Done |
| 2 | Option `preprint`: shows the authors' names, no line numbers, footer "Preprint." (no false "Submitted to NeurIPS" line) | Done |
| 3 | Text rewritten in plain English: short sentences, common words; every number kept | Done |
| 4 | "No plan" claim corrected: the one P3 exception has no safe plan **within the 48-hour limit** (with a 57 h limit the fastest safe plan is 48.25 h) | Done |
| 5 | Added: broader impact paragraph (Section 6), acknowledgements with funding statement and data credits (OSM ODbL; Copernicus attribution line) | Done |
| 6 | Appendix A: full proofs (admissible, consistent, A* optimal, both pruning rules). Appendix B: how to reproduce, data sources, compute (i5-1155G7, 8 GB) | Done |
| 7 | `report/checklist.tex` filled in (instructions block deleted, questions and guidelines kept) | Done |
| 8 | Build: no errors, no undefined references; main text ends on page 10, references on page 10, appendix pages 11–12, checklist from page 13 | Done |

## Checklist answers to check

- **Open access to code and data: No.** The GitHub repository is private. If we make it public, change the answer to Yes and add the link.
- **Error bars: No.** The planner is deterministic and runs on the full grid of 576 departures; the heat model is tested by the sensitivity study.
- **New assets: N/A.** We do not release the charger list or the road graph with the report.

## What is left

- Mohammed's review of the text and the checklist answers.
- The slides still say the exception "has no safe plan at all"; change to "within the 48-hour limit" if we update the deck.

# Week 8 — ACT vs SmolVLA: a proper comparison

**Dates:** Tue 2026-12-15 → Mon 2026-12-21
**Artifact (required):** a comparison report (`results/comparison.md`) and a figure (`results/comparison.png`). It must state:
- the success difference (SmolVLA − ACT) with its **paired bootstrap CI** and **Newcombe CI**;
- Cohen's h;
- the exact McNemar p.

It also includes one robustness condition, run on both policies.

## Objectives
1. Run a paired evaluation design and report it honestly: fixed trial count, same start positions, every trial logged.
2. Add a **robustness probe**: one controlled perturbation, fixed in advance, applied identically to both policies. Examples are a distractor object, changed lighting, or a different cube colour.
3. Explain the outcome in terms of what each architecture brings: language conditioning, pretraining, chunking.

## Materials
- The statistics: `src/manip/eval/stats.py` docstrings. Read the Wilson, Newcombe and bootstrap functions until you can explain each line.
- Reporting practice: Kress-Gazit et al., *Robot Learning as an Empirical Science*. Search the title; it is good on evaluation rigour.
- The ACT and SmolVLA papers again, for their own ablation designs.

## Exercises
**E1 — Pre-registration.** Before running anything new, write `notes/prereg.md`. It must fix:
- the perturbation,
- the number of trials (n = 20 per condition per policy),
- the success criterion,
- the analysis: `python -m manip.eval.report … --compare SmolVLA ACT`.

**E2 — Robustness runs.** Run 20 trials × 2 policies under the perturbation. Log `task="pick_place_cube_distractor"` (or similar) in the same CSV schema.

**E3 — Report.** Write `results/comparison.md`:
- the summary table and the compare table for both conditions;
- a figure with success rates and Wilson CIs, grouped by condition;
- 5 sentences of interpretation.

State whether the CI excludes 0. If it doesn't, say "no detectable difference at n = 20", not "they are equal".

## Done when
- [ ] `results/comparison.md` and `results/comparison.png` exist and come from logged trials only.
- [ ] `PROGRESS.md` is updated with the headline: difference [CI], h, p.

# Week 9 — World models: World Models → DreamerV3 → TD-MPC2

**Dates:** Tue 2026-12-15 → Mon 2026-12-21
**Artifact (required):** a small-scale world-model reproduction. Train **TD-MPC2** (preferred, since it's PyTorch) on one DMControl task, e.g. `reacher-easy` or `cartpole-swingup`, on the V100 in fp16/fp32. Produce `results/learning_curve.png` (episode return vs env steps, ≥ 3 seeds) compared against the paper's curve for that task, plus a plot of model-predicted vs true rollouts.

## Objectives
1. Know the three ingredients (latent dynamics, reward and value prediction, and planning or imagination-based policy learning) and where each paper puts them.
2. Know the differences: reconstruction-based (World Models, Dreamer) vs decoder-free (TD-MPC2), and MPPI planning vs actor-critic in imagination.
3. Run, inspect and break a world model. Plot open-loop prediction error vs horizon. This is the intuition you'll need for SmolWAM's "latent future" head in Week 10.

## Materials
| What | Where |
|---|---|
| Ha & Schmidhuber, *World Models* | [arXiv:1803.10122](https://arxiv.org/abs/1803.10122), [interactive page](https://worldmodels.github.io/) |
| DreamerV3, Hafner et al. | [arXiv:2301.04104](https://arxiv.org/abs/2301.04104), [code (JAX)](https://github.com/danijar/dreamerv3) |
| TD-MPC2, Hansen et al. | [arXiv:2310.16828](https://arxiv.org/abs/2310.16828), [code (PyTorch)](https://github.com/nicklashansen/tdmpc2) |

## V100 rules for this week
- TD-MPC2 single-task models are small (about 1–5M parameters). fp32 is fine and avoids AMP debugging. Run the preflight on the cloned repo anyway.
- DreamerV3 is JAX. Read it only, unless you have spare time. If you do run it, check that the JAX CUDA build supports sm_70, and use `float16` compute, not `bfloat16`.
- Keep runs to 100–500k env steps per seed so that 3 seeds fit in the week.

## Exercises
**E1 — Comparison table.** In `notes/`, compare the three papers by: what the latent is trained to predict, how actions are chosen, and what is learned from imagined data.

**E2 — Reproduce.** Train TD-MPC2 on one task with 3 seeds. Plot the mean ± std return against the published curve, which is in the repo's `results/`.

**E3 — Break it.** Freeze a trained model and roll the latent dynamics open-loop for H = 1…50 steps. Plot the reward and latent prediction error vs H.

## Done when
- [ ] `results/learning_curve.png` (3 seeds, compared with the paper) and the open-loop error plot are saved.
- [ ] `PROGRESS.md` is updated.

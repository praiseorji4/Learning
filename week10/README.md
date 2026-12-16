# Week 10 — World-action models: reproduce SmolWAM on LIBERO (V100)

**Dates:** Tue 2026-12-29 → Mon 2027-01-04
**Artifact (required):** SmolWAM closed-loop LIBERO success **per suite** (Spatial / Object / Goal / Long, 10 tasks × 10 trials each, the paper's protocol) on the V100, with Wilson CIs and a comparison against the reported numbers. Save `results/libero.csv`, `results/summary.md` and `results/run.md`.

## What SmolWAM is (from the model card, 2026-10)
- A 0.88B-parameter world-action model distilled from NVIDIA Cosmos Policy (2B) by keeping 12 of its 28 DiT blocks.
- One forward pass predicts a 16-step action chunk *and* the latent future of both cameras.
- The card reports **95.5% average LIBERO success (400 episodes)** vs 98.2% for the teacher.
- The NeurIPS listing quotes different numbers (1.4B parameters, 87.5%). Reproduce against the **card and repo**, and note the discrepancy.
- It was trained in **bf16 on an A100**. The weights are shipped in fp32.
- **Licence:** the weights are under the NVIDIA One-Way Noncommercial License (non-commercial research and education only). Check that this fits the multi-group project before you build on it beyond study. The code is Apache-2.0.

## Materials
| What | Where |
|---|---|
| SmolWAM model card | [huggingface.co/timiiowolabi/SmolWAM](https://huggingface.co/timiiowolabi/SmolWAM) |
| Code and paper PDF | [github.com/iitimii/SmolWAM](https://github.com/iitimii/SmolWAM) (`paper/smolwam.pdf`, `results/`) |
| NeurIPS 2026 listing | [neurips.cc/virtual/2026/166139](https://neurips.cc/virtual/2026/166139). TODO: verify that this is the same paper; it reports different numbers |
| Teacher: Cosmos Policy LIBERO | [nvidia/Cosmos-Policy-LIBERO-Predict2-2B](https://huggingface.co/nvidia/Cosmos-Policy-LIBERO-Predict2-2B) |
| LIBERO benchmark | [arXiv:2306.03310](https://arxiv.org/abs/2306.03310), [code](https://github.com/Lifelong-Robot-Learning/LIBERO), [LeRobot LIBERO docs](https://huggingface.co/docs/lerobot/libero) |

## V100 plan
1. Run `python -m manip.v100.preflight <SmolWAM checkout> --gpu` and fix every bf16/FA2 ERROR in configs and scripts. Read every REVIEW line in the inference path.
2. Run inference in **fp16 autocast** first. A bf16-trained DiT can overflow in fp16; if the actions are NaN, or success collapses on a 1-task smoke test, run in **fp32**. Peak memory is about 2.4 GiB in bf16, so fp32 fits easily.
3. Expect latency well above the card's 57 ms/chunk (A100, bf16). Measure it and report it.
4. LIBERO needs MuJoCo with headless rendering (EGL or OSMesa) on the remote machine. Check this on day 1.

## Exercises
**E1 — Smoke test.** Run 1 task × 10 trials in fp16 and in fp32, and compare the success and latency. Choose the precision for the full run and justify it in `results/run.md`.

**E2 — Full evaluation.** Run 40 tasks × 10 trials (seed 195, as in the card). Log through `TrialLog` with `env="sim"`, `policy="SmolWAM-<precision>"` and `task="libero_<suite>"`. Report the per-suite rates with Wilson CIs next to the paper's numbers.

**E3 — Look inside.** Decode the predicted latent futures for 3 episodes, one success and two failures. Write in `notes/` whether failures are visible in the predicted future before they happen.

## Done when
- [ ] `results/summary.md` contains the per-suite table (yours vs reported), the precision used, the latency and the peak memory.
- [ ] `PROGRESS.md` is updated.

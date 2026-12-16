# Week 11 — World-action model on the real SO-101

**Dates:** Tue 2027-01-05 → Mon 2027-01-11
**Artifact (required):** a world-action model running closed-loop on the SO-101 on `pick_place_cube`. Report the success over the **20 fixed eval positions** with a Wilson CI, plus a paired comparison against ACT and SmolVLA (`results/summary.md`).

## The gap you have to close (decide on day 1)
SmolWAM was trained only on LIBERO: a Franka arm, two 256×256 cameras, and end-effector **delta** actions with 9-D proprioception. Its card says it is not expected to transfer without further training. The SO-101 differs on every axis:
- 5 DOF,
- joint-position actions,
- your cameras.

Pick one path and write the reasoning in `notes/plan.md`:
1. **Fine-tune SmolWAM on your demos.** Convert the Week 4 dataset into its observation and action format:
   - end-effector deltas from your FK (Week 1),
   - executed through your IK (Week 2),
   - with the camera layout matched.

   Train on the V100 in fp16 with GradScaler, or fp32 if fp16 is unstable. *Licence: non-commercial only.*
2. **Train a small WAM from scratch** on SO-101 data, using the SmolWAM recipe (a latent future head plus an action chunk) on a smaller backbone. This is cleaner for licensing, but the data is thin.
3. **Add a world-model head to SmolVLA**, an auxiliary latent-future loss, and test whether it changes success. This is the cheapest option and a real research question.

## Objectives
1. Get any WAM working closed-loop on hardware under the fixed protocol.
2. Quantify what the world-model component buys, e.g. with an ablation that drops the future-prediction loss.
3. Keep the eval protocol identical to Weeks 5, 7 and 8 so the comparisons stay paired.

## Exercises
**E1 — Data conversion.** Write a script converting the Week 4 LeRobot dataset to the chosen model's format. Test round-trip consistency: EE deltas integrated through FK must reproduce the recorded joint trajectory within 2 mm.

**E2 — Train and deploy.** Record in `results/run.md`: steps, precision, wall-clock time, peak memory and inference latency on the laptop or the V100.

**E3 — Evaluate.** Run 20 trials. Then run `python -m manip.eval.report week05/results/trials.csv week07/results/trials.csv week11/results/trials.csv --compare <WAM> ACT`, and the same against SmolVLA.

## Done when
- [ ] WAM k/20 [CI] and paired comparisons are in `results/summary.md`.
- [ ] `notes/plan.md` explains the chosen path.
- [ ] `PROGRESS.md` is updated.

# Week 5 — Imitation learning: ACT (and Diffusion Policy, read-only)

**Dates:** Tue 2026-11-24 → Mon 2026-11-30
**Artifact (required):** ACT trained on the V100 on your 50 Week 4 demos. Report the success over the **20 fixed eval positions** (`policy="ACT"`, `env="real"`) with a Wilson CI, and include the training curve (`results/train_loss.png`).

## Objectives
1. Understand behaviour cloning failure modes (compounding error, multimodality) and how ACT addresses them: action chunking, temporal ensembling, and a CVAE.
2. Understand Diffusion Policy as the alternative answer to multimodality. Read it; don't train it this week.
3. Run a reproducible training job on the remote V100 with fp16, and evaluate it on hardware under the fixed protocol.

## Materials
| What | Where |
|---|---|
| ACT: Zhao et al., *Learning Fine-Grained Bimanual Manipulation with Low-Cost Hardware* | [arXiv:2304.13705](https://arxiv.org/abs/2304.13705) |
| Diffusion Policy: Chi et al. | [arXiv:2303.04137](https://arxiv.org/abs/2303.04137) |
| LeRobot ACT docs | [huggingface.co/docs/lerobot/act](https://huggingface.co/docs/lerobot/act) |
| Tedrake ch. on imitation learning | [manipulation.csail.mit.edu](https://manipulation.csail.mit.edu/) |

## V100 rules for this week
- ACT is about 50M parameters, so it fits easily. Use fp16 autocast with GradScaler. LeRobot's `--policy.use_amp=true` is AMP; first confirm that it selects **fp16** on sm_70 and not bf16.
- Before launching, run `python -m manip.v100.preflight <lerobot checkout> configs/ week05/code/` on the remote and fix every ERROR.
- Expect `code/train_act.sh` and `code/act_v100.yaml`. They are written at the start of the week, against the LeRobot version installed on the V100 at that point.

## Exercises
**E1 — Reading notes.** In `notes/`, write one paragraph each on:
- why chunking helps,
- what the CVAE latent captures,
- why Diffusion Policy handles multimodality differently.

**E2 — Train.** Train ACT on the Week 4 dataset with LeRobot defaults first, then one variation (chunk size or the number of demos: 25 vs 50). Log the loss curves. Record the exact command, commit SHA and config in `results/run.md`.

**E3 — Evaluate.** Run 20 trials at the fixed positions with `TrialLog`, the same success criterion, and no cherry-picking. If the policy hits a safety limit, log the trial as a failure with a note.

## Done when
- [ ] ACT k/20 [CI] is in `results/summary.md`, along with a loss curve and `results/run.md` (reproducible).
- [ ] `python -m manip.eval.report week04/results/trials.csv week05/results/trials.csv --compare ACT scripted` has been run and saved.
- [ ] `PROGRESS.md` is updated.

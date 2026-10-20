# Manipulation → Robot Learning: a 12-week programme on the SO-101

A self-study programme that goes from classical manipulator theory to a world-action model running on a real low-cost arm, and then on a mobile manipulator. It feeds the group's physical-AI project, where our group owns the robot platform, on-robot perception, and real-world evaluation.

**Start:** Tue 2026-10-20. Week N runs from 2026-10-20 + 7(N−1) days for 7 days. Track progress in [`PROGRESS.md`](PROGRESS.md).

## The rule
**Every week ends with one concrete artifact:** code that passes its tests, a plot, or a measured success rate with a CI. A week with only reading does not count as done. Each week's README names its artifact in the first lines.

## Plan
| Week | Dates | Topic | Artifact |
|---|---|---|---|
| [1](week01/) | 10-20 → 10-26 | Spatial transforms, DH, FK | DH FK validated against the real SO-101 (mm error, ≥ 10 poses) |
| [2](week02/) | 10-27 → 11-02 | Jacobians, singularities, IK | Cartesian reach success, 20 targets, Wilson CI |
| [3](week03/) | 11-03 → 11-09 | Trajectories, joint/operational-space control | Real tracking error plot; PD vs OSC in MuJoCo |
| [4](week04/) | 11-10 → 11-16 | Manipulation systems, demos | Scripted pick-place k/20 + 50 teleop demos |
| [5](week05/) | 11-17 → 11-23 | Imitation learning: ACT | ACT k/20 on hardware (V100, fp16) |
| [6](week06/) | 11-24 → 11-30 | VLMs and grounding | Zero-shot grounding accuracy on the arm camera |
| [7](week07/) | 12-01 → 12-07 | VLAs: RT-2 → SmolVLA | SmolVLA fine-tuned, k/20 |
| [8](week08/) | 12-08 → 12-14 | Rigorous comparison | ACT vs SmolVLA: paired CI, Cohen's h, robustness probe |
| [9](week09/) | 12-15 → 12-21 | World models | TD-MPC2 learning curve (3 seeds) vs paper |
| [10](week10/) | 12-22 → 12-28 | World-action models | SmolWAM on LIBERO per suite, on the V100 |
| [11](week11/) | 12-29 → 01-04 | WAM on the real arm | WAM k/20, paired against ACT and SmolVLA |
| [12](week12/) | 01-05 → 01-11 | Mobile manipulation and synthesis | Mobile pick-place k/n + `REPORT.md` |

**Parallel track:** [`signbridge/`](signbridge/). This is the Cyberwave Builders Cohort 3 project (NSL-commanded SO-101, confidence-gated, twin then real). It is scaffolded only, and gets filled in if accepted.

## Repo layout
```
README.md  PROGRESS.md  pyproject.toml
src/manip/           shared, tested code
  urdf.py, so101.py    reference URDF kinematics for the SO-101 (pinned URDF)
  eval/                TrialLog CSV, Wilson / Newcombe / bootstrap CIs, Cohen's h, Fisher / McNemar, report CLI
  v100/preflight.py    scans repos/configs for bf16 and FlashAttention-2 before V100 jobs
configs/v100_base.yaml shared V100 training defaults (fp16 AMP, SDPA, no TF32)
tests/               tests for src/manip (must always pass)
references/          CS223A course pack (PDFs gitignored), pinned SO-101 URDF
weekNN/              README.md (objectives, materials, exercises, artifact), notes/, code/, results/
signbridge/          parallel Cyberwave track
```

## Setup (Windows laptop, Git Bash or PowerShell)
```bash
python -m venv .venv
.venv/Scripts/activate          # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"         # numpy, scipy, matplotlib, pyyaml, pytest
pytest                          # shared-code tests: must be green
pytest week01                   # this week's exercises: red until you implement them
pip install -e ".[robot]"       # LeRobot + Feetech SDK, on the machine wired to the arm
```

## Evaluation (all weeks)
- Fix the trial count, the start conditions and the success criterion **before** running. Log every trial with `manip.eval.TrialLog`; aborted trials count as failures with a note.
- Report k/n with a Wilson 95% CI: `python -m manip.eval.report <csv>`.
- Compare policies with `--compare A B`. That gives the difference with Newcombe and bootstrap CIs, Cohen's h, and a Fisher p. When both policies were run at the same trial ids (the fixed `eval_positions.yaml` from Week 4), it automatically uses the paired bootstrap and an exact McNemar test instead.
- Scale: at n = 20, a 16/20 result has a CI of [0.58, 0.92]. Differences smaller than about 0.25 are usually not resolvable. Say so rather than over-reading them.

## V100 rules (remote Tesla V100 32 GB via the AfriLink SDK, backend "opentoken-a100")
The backend name says A100, but the card is a **V100 (sm_70)**.
1. **No native bf16.** Use fp16 autocast with `GradScaler`, and keep master weights in fp32. Models pretrained in bf16 (Gemma/SmolVLM backbones, DiTs) can overflow in fp16. If you see NaN or inf, fall back to fp32 for the offending module, or the whole model.
2. **No FlashAttention 2** (it needs sm_80+). Use `attn_implementation="sdpa"`, which runs the mem-efficient kernel on sm_70, or `"eager"`. Never install `flash-attn`.
3. **No TF32.** The flags are harmless but do nothing.
4. Before every job, run:
   ```bash
   python -m manip.v100.preflight <repo-or-config-dir> --gpu
   ```
   Every ERROR blocks the launch. Every REVIEW item, a .py line that mentions bf16 or FA2, needs a look to check the code path you run doesn't take it. Mark a reviewed line with `# preflight: ok`.
5. Keep at most the last 3 checkpoints on the shared disk. Record the exact command, commit SHA and precision in `weekNN/results/run.md`.

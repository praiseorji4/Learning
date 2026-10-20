# Progress

Status: `todo` · `in progress` · `done` · `blocked`. A week is `done` only when its artifact exists in `weekNN/results/` (see the rule in [README](README.md)).

| Week | Dates | Topic | Artifact | Result | Status | Done on | Blockers |
|---|---|---|---|---|---|---|---|
| 1 | 2026-10-20 → 10-26 | Transforms, DH, FK | [`week01/results/summary.md`](week01/results/) FK vs real arm, ≥ 10 poses | mean __ mm / max __ mm (after frame fit) | in progress | | |
| 2 | 2026-10-27 → 11-02 | Jacobians, IK | `week02/results/summary.md` reach 20 targets ≤ 5 mm | real __/20 [__, __]; sim __/20 | todo | | |
| 3 | 2026-11-03 → 11-09 | Trajectories, control | `week03/results/tracking.png` | RMS __ mm (line), lag __ ms | todo | | |
| 4 | 2026-11-10 → 11-16 | Manipulation systems | scripted k/20 + 50-demo dataset | scripted __/20 [__, __] | todo | | |
| 5 | 2026-11-17 → 11-23 | ACT | ACT k/20 | __/20 [__, __] | todo | | |
| 6 | 2026-11-24 → 11-30 | VLM grounding | grounding accuracy, ≥ 2 models | best __ [__, __] | todo | | |
| 7 | 2026-12-01 → 12-07 | VLAs, SmolVLA | SmolVLA k/20 | __/20 [__, __] | todo | | |
| 8 | 2026-12-08 → 12-14 | ACT vs SmolVLA | `week08/results/comparison.md` | Δ __ [__, __], h __, p __ | todo | | |
| 9 | 2026-12-15 → 12-21 | World models | TD-MPC2 curve, 3 seeds | final return __ vs paper __ | todo | | |
| 10 | 2026-12-22 → 12-28 | SmolWAM on LIBERO | per-suite success on V100 | avg __% (card 95.5%) | todo | | |
| 11 | 2026-12-29 → 01-04 | WAM on SO-101 | WAM k/20, paired vs ACT/SmolVLA | __/20 [__, __] | todo | | |
| 12 | 2027-01-05 → 01-11 | Mobile manipulation | mobile k/n + `REPORT.md` | __/__ [__, __] | todo | | |

## SignBridge (parallel, if accepted; dates TBD)
| Sprint | Artifact | Result | Status | Done on | Blockers |
|---|---|---|---|---|---|
| 1 Set up | on-Pi recogniser latency + per-class accuracy; twin moving via SDK | | waiting on acceptance | | Cyberwave decision |
| 2 Build | twin success over full protocol | | todo | | |
| 3 Break/improve | false-action vs threshold curve; τ chosen | | todo | | |
| 4 Ship | twin vs real success + false-action CIs; demo video; dataset | | todo | | |

## Log
- 2026-10-20: repo created. Week 1 materials, shared eval harness and V100 preflight are in place, and shared tests are green.

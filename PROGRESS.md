# Progress

Status: `todo` · `in progress` · `done` · `blocked`. A week is `done` only when its artifact exists in `weekNN/results/` (see the rule in [README](README.md)).

| Week | Dates | Topic | Artifact | Result | Status | Done on | Blockers |
|---|---|---|---|---|---|---|---|
| 1 | 2027-01-04 → 01-17 | Transforms, DH, FK | [`week01/results/summary.md`](week01/results/) FK vs real arm, ≥ 10 poses | mean __ mm / max __ mm (after frame fit) | in progress | | |
| 2 | 2027-01-18 → 01-31 | Jacobians, IK | `week02/results/summary.md` reach 20 targets ≤ 5 mm | real __/20 [__, __]; sim __/20 | todo | | |
| 3 | 2027-02-01 → 02-14 | Trajectories, control | `week03/results/tracking.png` | RMS __ mm (line), lag __ ms | todo | | |
| 4 | 2027-02-15 → 02-28 | Manipulation systems | scripted k/20 + 50-demo dataset | scripted __/20 [__, __] | todo | | |
| 5 | 2027-03-01 → 03-14 | ACT | ACT k/20 | __/20 [__, __] | todo | | |
| 6 | 2027-03-15 → 03-28 | VLM grounding | grounding accuracy, ≥ 2 models | best __ [__, __] | todo | | |
| 7 | 2027-03-29 → 04-11 | VLAs, SmolVLA | SmolVLA k/20 | __/20 [__, __] | todo | | |
| 8 | 2027-04-12 → 04-25 | ACT vs SmolVLA | `week08/results/comparison.md` | Δ __ [__, __], h __, p __ | todo | | |
| 9 | 2027-04-26 → 05-09 | World models | TD-MPC2 curve, 3 seeds | final return __ vs paper __ | todo | | |
| 10 | 2027-05-10 → 05-23 | SmolWAM on LIBERO | per-suite success on V100 | avg __% (card 95.5%) | todo | | |
| 11 | 2027-05-24 → 06-06 | WAM on SO-101 | WAM k/20, paired vs ACT/SmolVLA | __/20 [__, __] | todo | | |
| 12 | 2027-06-07 → 06-20 | Mobile manipulation | mobile k/n + `REPORT.md` | __/__ [__, __] | todo | | |

## SignBridge (parallel, if accepted; dates TBD)
| Sprint | Artifact | Result | Status | Done on | Blockers |
|---|---|---|---|---|---|
| 1 Set up | on-Pi recogniser latency + per-class accuracy; twin moving via SDK | | waiting on acceptance | | Cyberwave decision |
| 2 Build | twin success over full protocol | | todo | | |
| 3 Break/improve | false-action vs threshold curve; τ chosen | | todo | | |
| 4 Ship | twin vs real success + false-action CIs; demo video; dataset | | todo | | |

## Log
- 2026-10-20: repo created. Week 1 materials, shared eval harness and V100 preflight are in place, and shared tests are green.

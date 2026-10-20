# Week 4 — Manipulation systems, scripted pick-and-place, demonstration collection

**Dates:** Tue 2026-11-10 → Mon 2026-11-16
**Artifacts (required):**
1. Scripted pick-and-place success over **20 trials**, with a Wilson CI (`results/trials.csv` + `results/summary.md`).
2. **50 teleoperated demonstrations** of the same task, recorded as a LeRobot dataset with its name and Hub/local path in `results/dataset.md`.

## Objectives
1. Build an end-to-end pipeline from perception to a grasp pose to IK to a gripper action, using your Week 1–3 code. Know where each failure comes from.
2. Calibrate a camera to the arm. Use a fixed overhead camera and do hand-eye or table-plane calibration so pixels map to frame M.
3. Fix *one* task specification that Weeks 5–8 reuse unchanged: object, start region, goal region, and success criterion.
4. Collect clean, diverse teleop demos with the leader arm, and know what makes demos learnable.

## The task (fix it this week, then don't change it)
`pick_place_cube`: pick a ~3 cm cube from a 20×20 cm start region and place it in a 10×10 cm target square.

**Success** means the cube is fully inside the square and the arm returns to home within 30 s.

Write the 20 evaluation start positions down now in `code/eval_positions.yaml` (grid cells, with photos). Every later week evaluates on exactly these. That makes the comparisons **paired**.

## Materials
| What | Where |
|---|---|
| Tedrake, *Robotic Manipulation* ch. 1–5 (pick and place, geometric pose estimation, grasping) | [manipulation.csail.mit.edu](https://manipulation.csail.mit.edu/) |
| LeRobot: imitation learning on real robots (record, replay, push dataset) | [huggingface.co/docs/lerobot/il_robots](https://huggingface.co/docs/lerobot/il_robots) |
| LeRobot SO-101 setup and calibration | [huggingface.co/docs/lerobot/so101](https://huggingface.co/docs/lerobot/so101) |
| OpenCV camera calibration and ArUco | [docs.opencv.org](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html) |

## Exercises
**E1 — Perception to frame M.** Calibrate the camera intrinsics, then a table-plane homography using ArUco markers at known grid positions. Locate the cube by colour threshold, or by your YOLO model. Report the localisation error at 10 known positions.

**E2 — Scripted policy.** Create `code/scripted_pick_place.py`. The sequence is: detect, then pre-grasp above, descend, close, lift, move, release, home. Use your IK and trajectory code. Log 20 trials over the `eval_positions.yaml` positions with `TrialLog` (`policy="scripted"`, `env="real"`). Classify each failure as perception, IK, grasp or placement.

**E3 — Teleop demos.** Run `lerobot-record` with the leader/follower pair and the overhead (plus optional wrist) camera:
- 50 episodes, with start positions spread over the start region.
- Give every episode the same language instruction. Weeks 7–8 need it.
- Before you record, write the demo protocol (episode length, reset procedure, what counts as a bad demo) in `notes/`.

## Done when
- [ ] Scripted k/20 [CI], with a failure breakdown, is in `results/summary.md`.
- [ ] The 50-episode dataset is recorded and replays correctly (`lerobot-replay` on 3 episodes).
- [ ] `PROGRESS.md` is updated.

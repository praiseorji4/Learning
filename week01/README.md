# Week 1 — Spatial transforms, DH, forward kinematics (SO-101)

**Dates:** Tue 2026-10-27 → Mon 2026-11-02
**Artifact (required):** `results/fk_validation.csv`, `results/fk_error.png` and `results/summary.md`, comparing *your* DH FK with tool positions measured on the real SO-101 follower over **≥ 10 poses**, reported as mean / max error in mm.

## Objectives
By the end of the week you can:
1. Compose and invert rigid transforms, and convert URDF `rpy` to a rotation matrix without looking it up.
2. Assign Craig modified-DH frames to a real arm whose CAD-derived axes are not idealised. The SO-101 has link offsets, a sub-mm lateral offset and a 2.8° wrist twist.
3. Derive ^{base}T_{tool}(q) symbolically, implement it, and show it matches the URDF reference to 0.1 mm / 1 mrad.
4. Validate FK against the physical arm, and tell apart error from your fixture (grid placement) and error from the model (offsets, signs, lengths).

## Materials
`CS` = [`../references/CS223A/IntroToRoboticsAllMaterials/IntroductionToRobotics/materials/aiircs223a/`](../references/CS223A/IntroToRoboticsAllMaterials/IntroductionToRobotics/materials/aiircs223a/) (local copy; the PDFs are gitignored)

| What | Where | Why |
|---|---|---|
| CS223A lectures 1–5 (Khatib) | Video: [Stanford Engineering Everywhere CS223A](https://see.stanford.edu/Course/CS223A). Transcripts: `CS/transcripts/IntroductionToRobotics-Lecture01..05.html` | L2–3 cover spatial descriptions and transforms; L4–5 cover DH and FK |
| Handout 2, *Kinematics-1* | `CS/handout2_Kinematics-1.pdf` | modified-DH convention, frame-assignment rules |
| Handout 3, *Kinematics-2* | `CS/handout3_Kinematics-2.pdf` | FK examples (RRR, Stanford arm) |
| Homework 1 (L3) and Homework 2 (L4–5) | `CS/homework1.pdf`, `CS/homework2.pdf`; solutions in `CS/solution1.pdf`, `CS/solution2.pdf` | attempt before reading the solutions |
| Craig, *Introduction to Robotics*, ch. 2–3 | your copy | reference: §2 transforms, §3.4–3.6 link frames and DH |
| SO-101 URDF (pinned) | [`../references/urdf/so101_new_calib.urdf`](../references/urdf/so101_new_calib.urdf), upstream [TheRobotStudio/SO-ARM100](https://github.com/TheRobotStudio/SO-ARM100/blob/a758567c3978dfeefe282ede0500085a48fe8f78/Simulation/SO101/so101_new_calib.urdf) | ground truth for the geometry |
| LeRobot SO-101 guide | [huggingface.co/docs/lerobot/so101](https://huggingface.co/docs/lerobot/so101) | port discovery, calibration (the 0° = mid-range convention) |
| Optional: *Modern Robotics* ch. 3–4 | [hades.mech.northwestern.edu/…/Modern_Robotics](https://hades.mech.northwestern.edu/index.php/Modern_Robotics) | product-of-exponentials view, which you'll meet again in Week 2 |

## Plan for the week
> **New: CS223A lessons.** Before the exercises, work through the 8 picture-first lessons in Study Studio (sidebar → **CS223A Lessons**): lessons 1–7 before E1–E3, lesson 8 before E4b. See [`lessons/README.md`](lessons/README.md) and the day-by-day table in [`GUIDE.md`](../GUIDE.md#5-week-1-day-by-day).

| Day | Work |
|---|---|
| Tue–Wed | L1–L3 and handout 2; do HW1. Then E1. |
| Thu | L4–L5 and handout 3; do HW2. Then E2 and E3 on paper. |
| Fri | E4: code `transforms.py`, then `fk.py`, until the tests pass. |
| Sat | E5 and E6 on the arm: joint-map check, then ≥ 10 measured poses. |
| Sun–Mon | Buffer. Debug the error budget, write `results/summary.md` notes, update `PROGRESS.md`. |

## Exercises

**E1 — Transforms on paper.** In `notes/03_fk_derivation.md` §1, derive the closed form of the modified-DH link matrix. Also derive URDF `rpy` → R and the inverse of a homogeneous transform.

**E2 — Frame assignment.** Work through `notes/01_frames.md` and answer its four questions. Photograph the sketch.

**E3 — DH table.** Fill in `notes/02_dh_table.md`, writing every entry as an expression in URDF numbers. Add the two fixed transforms and the planar 3R formula.

**E4 — Code and tests.** Run these from the repo root with the venv active:
```bash
pytest week01/code/test_w01_transforms.py -q   # implement code/transforms.py
pytest week01/code/test_w01_fk.py -q           # implement code/fk.py; add >=3 HAND_CASES from notes/03
```
`test_w01_fk.py` compares your FK with `manip.so101.fk`, an independent URDF-walking reference. The comparison covers q = 0, ±80% of each joint limit, 50 random configs, and your hand cases. It also checks that each DH z_i is the URDF joint axis, which Week 2's Jacobian relies on.

**E5 — Joint map on the real arm.** Plug in the follower, run `lerobot-find-port`, and calibrate it if you haven't already (`lerobot-calibrate --robot.type=so101_follower ...`). Then, for each joint:
1. Start at the calibration middle pose and move only that joint by about +30°.
2. Compare the LeRobot reading's sign with the rotation your frame drawing predicts for positive q.
3. Fix `sign`/`offset_deg` in `code/joint_map.yaml` and write down what you changed and why.

**E6 — Measure and validate (the artifact).**
1. Tape a printed mm grid with its origin under the shoulder_pan axis and +x along the arm at pan = 0. This is frame M; adjust `measure_frame` in `joint_map.yaml` if your mount differs.
2. Choose a repeatable tool point, either the jaw centre (= `gripper_frame_link`) or a jaw tip measured into `tool_point_m`.
3. Record ≥ 10 well-spread poses: near and far, left and right, on the table and on a block of known height, with the wrist flexed:
   ```bash
   python week01/code/record_poses.py --port <PORT> --id <follower_id>
   ```
4. Validate:
   ```bash
   python week01/code/validate_fk.py --fit-frame
   ```
   **Or use the app:** *Robot → Pose recorder* in Study Studio covers steps 3–4. It captures the averaged readings, shows the predicted point straight away, writes the same `poses.csv`, and runs the same validation.
   Before touching the arm, check the pipeline: `record_poses.py --dry-run` then `validate_fk.py --dry-run --use-reference --fit-frame`.

**How to read the result.** The STS3215 encoders give about 0.09°/count, which is about 0.6 mm of tool motion at 0.4 m reach. Ruler reading adds about 1 mm. So expect a few mm.
- A large **bias** with small scatter means the grid is misplaced. `--fit-frame` will absorb it.
- Error that grows with reach, or flips sign with a joint, means a joint offset or sign is wrong in `joint_map.yaml`.
- Error over 10 mm after the frame fit means something systematic is still wrong. Find it before you call the week done.

**Stretch.** Plot all DH frames in 3D at a few configs, using matplotlib quivers on `fk_frames(q)`. Compare your FK with LeRobot's own kinematics helper if your LeRobot version ships one.

## Done when
- [ ] `pytest week01 -q` is fully green, including ≥ 3 hand cases.
- [ ] `results/fk_validation.csv`, `results/fk_error.png` and `results/summary.md` come from the **real arm**, n ≥ 10.
- [ ] `notes/` holds the sketch, the DH table and the mistakes log.
- [ ] `PROGRESS.md` Week 1 row is updated with the mean and max error after the frame fit, the date, and any blockers.

## Results
Link `results/summary.md` here and add 2–3 sentences: what the error budget is dominated by, and what you would change for Week 2.

# Week 2 — Jacobians, singularities, inverse kinematics

**Dates:** Tue 2026-11-03 → Mon 2026-11-09
**Artifact (required):** Cartesian reaching on the real SO-101. Report the success rate over **20 fixed targets** (success = tool point within **5 mm** of target, measured in frame M) with a Wilson 95% CI. Produce it with `python -m manip.eval.report week02/results/trials.csv` and save the output as `results/summary.md`.

## Objectives
1. Build the geometric Jacobian of the SO-101 from your Week 1 `fk_frames`, and check it against finite differences.
2. Explain what a 5-DOF arm can and cannot reach. Pick a 5-D task space (position plus tool pitch and roll) and justify it.
3. Find and interpret the singularities (the wrist centre over the pan axis, a straight elbow), and map manipulability across the workspace.
4. Implement damped-least-squares IK with joint limits, and measure it both in simulation and on hardware.

## Materials
`CS` = `../references/CS223A/IntroToRoboticsAllMaterials/IntroductionToRobotics/materials/aiircs223a/`

| What | Where |
|---|---|
| CS223A lectures 5–9: Jacobian, explicit form and propagation, singularities, statics | [SEE CS223A](https://see.stanford.edu/Course/CS223A); `CS/transcripts/…Lecture05..09.html` |
| Handout 4, *Jacobian* | `CS/handout4_Jacobian.pdf` |
| Homework 3 (L6–8), Homework 4 (L8–10) | `CS/homework3.pdf`, `CS/homework4.pdf` + solutions |
| *Modern Robotics* ch. 5 (velocity kinematics) and ch. 6 (inverse kinematics) | [Modern Robotics](https://hades.mech.northwestern.edu/index.php/Modern_Robotics) |
| Buss, *Introduction to Inverse Kinematics with Jacobian Transpose, Pseudoinverse and Damped Least Squares* | search the title (a short note; the DLS derivation) |

## Exercises
**E1 — Jacobian.** Create `code/jacobian.py` with `J(q) -> (6, 5)`, giving linear velocity over angular velocity in base_link, built from the z_i and origins in `fk_frames`. Test it against central finite differences of `fk` at 50 random configs (tolerance 1e-6), and against `manip.so101` frames.

**E2 — Task space and singularities.**
- In `notes/`, write out the 5×5 task Jacobian for (x, y, z, pitch, roll).
- Solve det = 0 symbolically for the planar block.
- Plot the Yoshikawa manipulability √det(JJᵀ) over an x–z slice at pan = 0. Save it as `results/manipulability.png`.

**E3 — IK solver.** Create `code/ik.py`:
- Signature: `ik(target_pos, target_pitch=None, q0, λ, max_iter, tol)`.
- Use DLS with adaptive λ near singularities, and clamp to joint limits.
- Tests: 200 targets from FK of random q (so each is reachable) must converge to under 0.1 mm in sim. Unreachable targets must return the closest point with a flag, not diverge.

**E4 — Real reaching (the artifact).**
1. Fix 20 targets on your grid (spread in reach, height and side) in `code/targets.yaml` before you run anything.
2. For each target: solve IK, convert to LeRobot degrees with the inverse `joint_map`, and send with `max_relative_target` set as a safety limit. Wait until settled, then measure the tool point.
3. Log every trial with `manip.eval.TrialLog`:
   - `policy="dls_ik"`, `task="reach20"`, `env="real"`, `success = err ≤ 5 mm`.
   - Also log `env="sim"`, the IK solution checked through the reference FK. Comparing the two separates IK failure from hardware and model error.

## Done when
- [ ] Jacobian and IK tests are green.
- [ ] `results/manipulability.png` exists.
- [ ] `results/trials.csv` holds 20 real and 20 sim trials, and `results/summary.md` holds the report table.
- [ ] `PROGRESS.md` is updated: real success k/20 [CI], sim k/20, and median error.

# Week 3 — Trajectories, joint- and operational-space control (dynamics skimmed)

**Dates:** Tue 2026-11-10 → Mon 2026-11-16
**Artifact (required):** trajectory following on the real SO-101. Produce `results/tracking.png`, which plots commanded vs measured joint and Cartesian paths, and `results/summary.md`, which gives the RMS and max tracking error for three trajectories: joint-space quintic, Cartesian straight line, and a Cartesian circle.

## Reality check about the hardware
The STS3215 servos run their **own position loop**. LeRobot writes P=16 and D=32 at connect time, and there is no torque interface. On the real arm you therefore control kinematically: you stream joint or Cartesian setpoints at a fixed rate. Operational-space control (OSC) and computed torque need torque control, so you learn and test them **in simulation**, using the official SO-101 MuJoCo model (`so101_new_calib.xml` + `scene.xml` in [SO-ARM100/Simulation/SO101](https://github.com/TheRobotStudio/SO-ARM100/tree/a758567c3978dfeefe282ede0500085a48fe8f78/Simulation/SO101)).

## Objectives
1. Generate smooth trajectories: cubic and quintic joint polynomials, and Cartesian lines and arcs with trapezoidal timing. Respect velocity and acceleration limits.
2. Know the structure of the manipulator equations M(q)q̈ + C + g = τ and what Lagrange gives you. Skim only; don't derive the SO-101 dynamics by hand.
3. Implement joint PD + gravity compensation, and OSC (Khatib), on the MuJoCo SO-101. Compare them on the same Cartesian task.
4. Implement resolved-rate Cartesian control (q̇ = J⁺ẋ) on the real arm, streaming setpoints. Quantify the tracking error and the latency.

## Materials
`CS` = `../references/CS223A/IntroToRoboticsAllMaterials/IntroductionToRobotics/materials/aiircs223a/`

| What | Where |
|---|---|
| CS223A L10 (trajectory), L11–12 (dynamics, skim), L13–16 (control, OSC) | [SEE CS223A](https://see.stanford.edu/Course/CS223A); `CS/transcripts/` |
| Handouts 6 *Trajectory*, 7 *Dynamics* (skim), 8 *Control* | `CS/handout6_Trajectory.pdf`, `CS/handout7_Dynamics.pdf`, `CS/handout8_Control.pdf` |
| Homework 6 (L14–15) | `CS/homework6.pdf` + solution |
| *Modern Robotics* ch. 9 (trajectories) and ch. 11 (control) | [Modern Robotics](https://hades.mech.northwestern.edu/index.php/Modern_Robotics) |
| MuJoCo Python docs | [mujoco.readthedocs.io](https://mujoco.readthedocs.io/en/stable/python.html) |

## Exercises
**E1 — Trajectory generators.** Create `code/traj.py` with quintic joint interpolation and Cartesian line/circle generators with trapezoidal timing. Write tests for the boundary conditions and the velocity limits.

**E2 — Simulation controllers.** In `code/sim_control.py`, load the MJCF in MuJoCo. Run the same Cartesian line with:
- joint PD + g(q), tracking an IK'd joint trajectory, and
- OSC, F = Λ(ẍ_d + Kp e + Kd ė) + μ + p, mapped through τ = Jᵀ F.

Plot both. In `notes/`, explain why OSC tracks the straight line better and when it would not.

**E3 — Real arm (the artifact).** Create `code/stream.py`, which streams setpoints at 30–50 Hz through `SO101Follower.send_action` and logs time-stamped commanded and measured joints. Run the three trajectories. Compute the Cartesian error through your FK. Estimate the lag by cross-correlating the commanded and measured signals.

## Done when
- [ ] `results/tracking.png` and `results/summary.md` contain RMS and max error per trajectory and the estimated lag.
- [ ] The simulation PD-vs-OSC plot is saved in `results/`.
- [ ] `PROGRESS.md` is updated.

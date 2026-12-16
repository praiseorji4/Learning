# Week 12 — Mobile manipulation and synthesis

**Dates:** Tue 2027-01-12 → Mon 2027-01-18
**Artifacts (required):**
1. The SO-101 mounted on one of the ROS 2 mobile bases, running the Week 11 policy after a navigation leg. Report the success over **≥ 10 trials** of "drive to the table, then pick and place" with a Wilson CI, broken down by navigation failure vs manipulation failure.
2. `REPORT.md` at the repo root: a 3–4 page write-up of the programme, with the results table from every week and the own-question answer.

## Objectives
1. Integrate manipulation with your strong stack: ROS 2 navigation, EKF localisation, and on-robot perception.
2. Measure how much the base's pose error (from your EKF) degrades a policy trained from a fixed mount, and what fixes it: re-localising with the Week 6 grounding, or a visual servo to a fiducial before handing over.
3. Answer one question of your own with data. Examples:
   - Does the WAM's predicted future flag failures early enough to abort?
   - How many demos does SmolVLA need to match ACT?
   - How much base-pose error can each policy tolerate?

## Design notes
- **Bridge.** LeRobot runs in Python outside ROS. Wrap the policy in a ROS 2 node, or bridge `SO101Follower` through a topic. Keep the policy loop rate the same as on the bench.
- **Handover.** Navigate to a pre-grasp pose, then do a fine alignment step (an ArUco on the table and your Week 4 homography), then start the policy.
- **Logging.** Use the same `TrialLog`. Use `task="mobile_pick_place"` and record the navigation outcome in `notes`, or as a second CSV with the same schema.

## Exercises
**E1 — Mount and calibrate.** Mount the arm and re-run the Week 1 FK validation (5 poses) on the base to catch mounting errors.

**E2 — Integration.** Run nav plus handover plus policy end to end. Make 3 dry runs before the counted trials.

**E3 — Own question.** Pre-register the question in `notes/prereg.md`, run it, and analyse it with `manip.eval.report`.

**E4 — `REPORT.md`.** Cover the results per week, what transferred and what didn't, and the next steps for the group project.

## Done when
- [ ] The mobile k/n [CI] with a failure breakdown is in `results/summary.md`.
- [ ] `REPORT.md` is written.
- [ ] Every row of `PROGRESS.md` is closed out.

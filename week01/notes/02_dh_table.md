# 02 — SO-101 modified-DH table

Fill this in from your frame sketch (`01_frames.md`). Write each entry as an **expression in URDF numbers**, not as a rounded decimal. For example, write `hypot(0.11257, 0.028)`, not `0.116`. The tests allow 0.1 mm and 1 mrad, so rounding offsets to 3 decimal places can fail at full reach.

| i | joint | α_{i−1} [rad] | a_{i−1} [m] | d_i [m] | θ_i | offset_i (θ_i = q_i + offset_i) | derived from (URDF origin) |
|---|---|---|---|---|---|---|---|
| 1 | shoulder_pan  |   |   |   | q1 + |   |   |
| 2 | shoulder_lift |   |   |   | q2 + |   |   |
| 3 | elbow_flex    |   |   |   | q3 + |   |   |
| 4 | wrist_flex    |   |   |   | q4 + |   |   |
| 5 | wrist_roll    |   |   |   | q5 + |   |   |

## Fixed transforms
- `T_BASE_DH0` (base_link → {0}): rotation `____`, translation `____`
- `T_DH5_TOOL` ({5} → gripper_frame_link): rotation `____`, translation `____`

## Sanity checks before coding
- [ ] Planar sub-chain (joints 2–4): with q1 = q5 = 0, the tool's x–z position should follow the 3-link planar formula built from a2, a3 and the offsets. Write that formula below.
- [ ] Reach at q = 0: `|p_tool − p_pan_axis|` ≈ ____ m. Compare with `manip.so101.fk([0]*5)`.
- [ ] Workspace limits: the URDF `<limit>` values in degrees for each joint. Note the elbow comment about a 5° calibration offset.

## Planar formula

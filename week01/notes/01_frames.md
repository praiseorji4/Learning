# 01 — Frame assignment on the SO-101 (paper first)

Convention: **Craig modified DH**, the one used in CS223A (handout 2, Kinematics-1).

> ^{i-1}T_i = Rx(α_{i-1}) · Dx(a_{i-1}) · Rz(θ_i) · Dz(d_i)

## Inputs
- Joint axes come from `references/urdf/so101_new_calib.urdf`. Use only the `<joint>` origins and axes, not `<inertial>` or `<visual>`.
- Chain: `base_link → shoulder_pan → shoulder_lift → elbow_flex → wrist_flex → wrist_roll → (fixed) gripper_frame_link`.
- At q = 0 the arm is in the LeRobot calibration "middle" pose. Locate each joint origin and axis in base_link at that pose. You can do this by hand from the origins, then check with:
  ```python
  from manip import so101
  F = so101.robot().fk_frames([0]*5, "base_link", "gripper_frame_link")
  F["elbow_flex@axis"]   # joint frame before motion; the axis is URDF <axis> in this frame
  ```

## Checklist (tick each one on paper)
- [ ] Sketch the arm side-on and top-down at q = 0, roughly to scale.
- [ ] Draw each joint axis line. Give z_i the same direction as the URDF `<axis>` so that θ_i = q_i + offset_i.
- [ ] Classify each consecutive pair of axes: intersecting, parallel, or skew. Record the common normal for each.
- [ ] Frame {i} origin: where the common normal between axes i and i+1 meets axis i.
- [ ] x_i: along that common normal, pointing from axis i to axis i+1.
- [ ] Frame {0}: coincides with {1} when q1 = 0.
- [ ] Frame {5}: choose x_5 so that θ_5 offset = 0 at q = 0.
- [ ] Note what is left over. The base_link → {0} transform and the {5} → gripper_frame_link transform become `T_BASE_DH0` and `T_DH5_TOOL` in `code/fk.py`.

## Questions to answer here (short)
1. Which axes are parallel? What does that imply about α and about which d values are free?
2. Is the wrist-roll axis coplanar with the shoulder-lift, elbow and wrist-flex origins? Find the size of the offset and the URDF origin that shows it.
3. The `wrist_roll` origin has rpy pitch 0.0486795 rad. Is that a rotation about the roll axis (then it becomes a θ offset or tool-frame rotation) or a tilt of the axis itself? Prove it.
4. Is `gripper_frame_link` on the roll axis? How far off is it, and in which direction?

## Sketch
Photograph the paper sketch and save it as `notes/frames_sketch.jpg`.

![frames](frames_sketch.jpg)

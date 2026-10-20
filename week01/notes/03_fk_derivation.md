# 03 — FK derivation and hand-computed checks

## 1. The link transform
Derive the closed form of ^{i-1}T_i = Rx(α)·Dx(a)·Rz(θ)·Dz(d) by multiplying the four matrices by hand. Copy the result into `transforms.dh_modified`.

```
^{i-1}T_i =
[                ]
[                ]
[                ]
[ 0   0   0   1  ]
```

## 2. Chain
^{base}T_{tool}(q) = T_BASE_DH0 · ^0T_1(q1) · ^1T_2(q2) · ^2T_3(q3) · ^3T_4(q4) · ^4T_5(q5) · T_DH5_TOOL

Simplify the parallel-axis block ^1T_4 symbolically: write c23 = cos(θ2+θ3) and so on. That is the planar 3R arm.

```
^1T_4 =
```

## 3. Check at q = 0
Expected tool position (from `manip.so101.fk(np.zeros(5))`): ≈ (0.3914, 0.0000, 0.2265) m.
Your symbolic result evaluated at q = 0: ( ____ , ____ , ____ )

## 4. Hand-computed cases (≥ 3) → `code/test_w01_fk.py::HAND_CASES`
Compute these on paper with a calculator, before you run any code. Pick configurations that isolate different parts of the chain.

| # | q (rad) [pan, lift, elbow, wflex, wroll] | tool position by hand (m) | what it exercises |
|---|---|---|---|
| 1 | | | pan only |
| 2 | | | lift + elbow folding (planar block) |
| 3 | | | wrist flex ±90°, roll ≠ 0 (tool offset off the roll axis) |

## 5. What went wrong, and the fix
Record every mistake the tests caught. These notes are what you'll reuse in Week 2.

# SignBridge: parallel track (Cyberwave Builders Program, Cohort 3)

**Status:** applied; awaiting decision. Cohort dates TBD. This folder is a scaffold, to be filled in only if accepted. It reuses the main programme's kinematics (Weeks 1–3) and the shared eval harness (`manip.eval`).

## Concept
An SO-101 arm that deaf users command in **Nigerian Sign Language (NSL)**.
1. The existing static-sign NSL recogniser runs on a **Raspberry Pi 5 with Cyberwave Edge Core**.
2. It maps 8–10 signs to commands.
3. Each command drives the arm **through its Cyberwave digital twin**.
4. Every command is tested on the twin first, then deployed unchanged to the real arm.

**Safety:** a low-confidence sign triggers a **confirmation step** instead of motion.

**Metrics:** task success rate and **false-action rate**, each measured on the twin *and* on the hardware. See [`eval_protocol.md`](eval_protocol.md).

## Positioning (do not overclaim)
- **Closest prior work: SignVLA**, from UCL. There is a [Feb 2026 version, arXiv:2602.22514](https://arxiv.org/abs/2602.22514) (gloss-free, finger-spelling interface) and a [June 2026 version, arXiv:2606.20857](https://arxiv.org/abs/2606.20857) (attention-LSTM on hand landmarks, feeding a downstream VLA). Sign-to-action alone is therefore **not novel**.
- **Our differentiators:**
  1. Nigerian Sign Language;
  2. **edge-only** deployment on a Pi 5, with no cloud in the control loop;
  3. **confidence-gated actions with a measured false-action rate**, on both the twin and the hardware.
- **Not yet verified:** whether any robot work on NSL exists. **Do not write "first".** That claim waits for TODO(lit-check), which covers:
  - Google Scholar, arXiv and IEEE Xplore, searching "Nigerian Sign Language" combined with robot, robotic, manipulator, or human-robot interaction;
  - African sign language combined with robot;
  - AfricaNLP and Deep Learning Indaba workshop proceedings;
  - UNILAG, OAU and FUTA theses.

## Reuse from the main programme
| Need | Comes from |
|---|---|
| Command → arm motion (e.g. "left", "up", "home", "give") | Week 1 `fk.py`, Week 2 IK (Cartesian targets), Week 3 trajectory generator |
| Twin vs real comparison, success and false-action CIs | `manip.eval` (`TrialLog` with `env="twin"` / `env="real"`, `python -m manip.eval.report --metric false_action`) |
| Camera/perception on-robot | Week 6 (grounding), useful for object-relative commands such as "give me the cup" |
| fp16/V100 discipline, if the recogniser is retrained remotely | `manip.v100.preflight`, `configs/v100_base.yaml` |

## Command set (fill in during sprint 1)
| # | NSL sign | Command | Motion primitive | Preconditions | Consequence if wrong |
|---|---|---|---|---|---|
| 1 | | STOP / hold | zero velocity, torque hold | always available | none (safe) |
| 2 | | HOME | joint-space move to home | | low |
| 3 | | … | | | |

Rules:
- STOP is never gated.
- Every motion command is gated.
- Rank the commands by consequence. High-consequence commands (gripper open while holding, fast moves) get a stricter threshold.

## Sprint plan (mirrors the programme's 4 weeks)
| Sprint | Cyberwave phase | Artifact (required, as in the main programme) |
|---|---|---|
| [`sprint1-setup/`](sprint1-setup/) | set up | Pi 5 + Edge Core + twin running. The recogniser runs on the Pi and reports **on-device latency and per-class accuracy** on a held-out signer set (CSV + confusion matrix). The SO-101 twin moves through the SDK. |
| [`sprint2-build/`](sprint2-build/) | build | The full sign → gate → twin → arm loop for all 8–10 commands. **Twin success rate** over the fixed protocol, with Wilson CIs. |
| [`sprint3-break-improve/`](sprint3-break-improve/) | break and improve | Adversarial conditions: lighting, a second signer, non-command gestures, near-miss signs. A **false-action rate vs confidence-threshold curve**, and a threshold chosen from it, with the reasoning. |
| [`sprint4-ship/`](sprint4-ship/) | ship | Hardware run of the frozen system. **Twin vs real** success and false-action rates with CIs (paired where clips are replayed). Demo video, open dataset (with consent and licence), and `eval_protocol.md` published. |

## Open items (unknown until onboarding, so don't guess)
- Cyberwave SDK, Edge Core API and twin interface: record the real calls in `sprint1-setup/notes/` once there is early access. No code is written against an assumed API.
- Hardware from the catalogue: SO-101 (already owned), or Piper/UGV Beast for the "longer term" mobile variant.
- Dataset consent form and licence for the signers. Decide this before recording anyone.

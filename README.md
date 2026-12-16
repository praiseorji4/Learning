# Manipulation → Robot Learning: a 12-week programme on the SO-101

> **New here, or feeling lost? Read [`GUIDE.md`](GUIDE.md).** It covers how to start the app, what to do each day, and how to do everything else. The app shows the same guide under **Guide**.

A self-study programme that goes from classical manipulator theory to a world-action model running on a real low-cost arm, and then on a mobile manipulator. It feeds the group's physical-AI project, where our group owns the robot platform, on-robot perception, and real-world evaluation.

**Start:** Tue 2026-10-27. Week N runs from 2026-10-27 + 7(N−1) days for 7 days. Track progress in [`PROGRESS.md`](PROGRESS.md).

## The rule
**Every week ends with one concrete artifact:** code that passes its tests, a plot, or a measured success rate with a CI. A week with only reading does not count as done. Each week's README names its artifact in the first lines.

## Plan
| Week | Dates | Topic | Artifact |
|---|---|---|---|
| [1](week01/) | 10-27 → 11-02 | Spatial transforms, DH, FK | DH FK validated against the real SO-101 (mm error, ≥ 10 poses) |
| [2](week02/) | 11-03 → 11-09 | Jacobians, singularities, IK | Cartesian reach success, 20 targets, Wilson CI |
| [3](week03/) | 11-10 → 11-16 | Trajectories, joint/operational-space control | Real tracking error plot; PD vs OSC in MuJoCo |
| [4](week04/) | 11-17 → 11-23 | Manipulation systems, demos | Scripted pick-place k/20 + 50 teleop demos |
| [5](week05/) | 11-24 → 11-30 | Imitation learning: ACT | ACT k/20 on hardware (V100, fp16) |
| [6](week06/) | 12-01 → 12-07 | VLMs and grounding | Zero-shot grounding accuracy on the arm camera |
| [7](week07/) | 12-08 → 12-14 | VLAs: RT-2 → SmolVLA | SmolVLA fine-tuned, k/20 |
| [8](week08/) | 12-15 → 12-21 | Rigorous comparison | ACT vs SmolVLA: paired CI, Cohen's h, robustness probe |
| [9](week09/) | 12-22 → 12-28 | World models | TD-MPC2 learning curve (3 seeds) vs paper |
| [10](week10/) | 12-29 → 01-04 | World-action models | SmolWAM on LIBERO per suite, on the V100 |
| [11](week11/) | 01-05 → 01-11 | WAM on the real arm | WAM k/20, paired against ACT and SmolVLA |
| [12](week12/) | 01-12 → 01-18 | Mobile manipulation and synthesis | Mobile pick-place k/n + `REPORT.md` |

**Parallel track:** [`signbridge/`](signbridge/). This is the Cyberwave Builders Cohort 3 project (NSL-commanded SO-101, confidence-gated, twin then real). It is scaffolded only, and gets filled in if accepted.

## Robotics Study Studio (the app)
A local web app on top of this repo. You can study, take notes, run the exercise tests, drive the SO-101 (or a simulated one), run evaluations and ask a tutor, all in one place.

**One-time setup** (from the repo root):
```bash
.venv/Scripts/activate
pip install -e ".[dev,studio]"      # server dependencies
python -m studio setup              # downloads the SO-101 meshes (pinned) and indexes the PDFs
python -m studio setup manim        # 3Blue1Brown's ManimGL, for the lesson animations (see below)
cd studio-ui && npm install && npm run build && cd ..
```
**Every day:** run `python -m studio`. It opens <http://127.0.0.1:8765>.

| Area | What it does |
|---|---|
| Dashboard | 12-week timeline, the next step to take, study time and streak, SignBridge status. A week can only be marked done once its artifact files exist and its tests pass; marking it done writes the row in `PROGRESS.md` and shows you the change first. |
| Week pages | Overview, Materials, Exercises, Notes, Results. Materials open Craig, *Modern Robotics* and the CS223A handouts at the exact section, and homework solutions unlock only after you've attempted the problems. Exercises show their live tests. |
| Lessons | Tutor-led lessons in two tracks: **CS223A** (Week 1 kinematics, picture first) and **Learn ManimGL** (3Blue1Brown's manim, read from its source). The tutor writes the lesson code into the track's folder; you open a ManimGL scene in a live window or render it to a video that plays inside the lesson. |
| Library / Reader | pdf.js reader with the table of contents, section list, search, bookmarks and highlights. It remembers where you stopped. Select text to **Ask tutor**, **Add to notes** (quote plus a clickable page citation) or **Highlight**. CS223A lecture transcripts are readable and searchable. |
| Notes | Markdown with LaTeX and a live preview. Paste or drop photos of your paper derivations. Autosaves to `weekNN/notes/`. If a note was also edited in VS Code, it asks you which version to keep. |
| Tests | One click runs pytest. Each failure gets a plain-language reason ("not started: implement `rotx`", or the error in mm/mrad). Watch mode re-runs tests when you save. History is kept. |
| Robot | 3D SO-101 from the official URDF and meshes, with joint sliders. Overlays show **your** DH frames against the URDF reference, the tool error in mm/mrad, the workspace cloud and frame M. Connect the real arm (LeRobot) or a simulated one. Motion is off by default, enabling it requires typing `MOVE`, and it is speed-limited and clamped to joint limits. **STOP / Esc** cuts torque. The **Pose recorder** produces the Week 1 artifact. |
| Evaluation | Trial sessions with a locked trial count, Success/Fail/False-action buttons (keys S/F/X, 10 s undo with U), and a live Wilson CI. Results and comparisons show the paired or unpaired difference CI, Cohen's h and the p-value, and export to markdown. Also the V100 preflight checker. |
| Tutor (Ctrl+/) | Claude, through **your Claude Code login (subscription)**, with no API key. It knows the page, exercise, selection, test results and arm state you're looking at. It's read-only: it can read the repo but can't edit files or move the arm. It gives hints first and cites book pages as clickable links. |

### ManimGL (3Blue1Brown's manim) for lesson visuals
From CS223A Lesson 2, the lesson visuals are animations made with [ManimGL](https://github.com/3b1b/manim), the engine behind 3Blue1Brown's videos.
- `python -m studio setup manim` clones it into `third_party/manim/` at a pinned commit and installs it into `.venv`. It also checks FFmpeg and LaTeX (MiKTeX: it installs the `cm-super` fonts ManimGL needs) and does a test render. Add `--with-videos` to also clone [3b1b/videos](https://github.com/3b1b/videos) for study (CC BY-NC-SA: don't publish it).
- `.\manimgl file.py Scene` (from the repo root) runs a scene: a live window, or `-w -l` for a 480p video next to the file in `media/<file>/`. It uses Direct3D 12 on Windows: Intel's Vulkan driver draws 3D and flat shapes wrongly together.
- `src/manip/anim/` is the drawing toolkit for robotics scenes (frames, live matrices, sliders, turn arcs, arms, camera views). Its rules are in [`STYLE.md`](src/manip/anim/STYLE.md), with one example scene per piece in `gallery.py`.
- `learn_manim/lessons/` is the Learn ManimGL track.

Keyboard: **Ctrl+K** command palette (try `craig 3.4` or `mr 245`), **Ctrl+/** tutor, **Esc** stop the arm.

Privacy and safety:
- The server listens on 127.0.0.1 only, and every API call needs a per-launch token.
- The textbooks stay on this laptop and are gitignored.
- App-only state (bookmarks, test history, tutor chats) lives in `.studio/`, which is gitignored. Your notes, results and trial CSVs stay in the repo.

Tests: run `pytest` for the backend, `cd studio-ui && npm test` for the components, and `npx playwright test` for the end-to-end smoke test, which uses a fake tutor and doesn't touch your subscription.

## Repo layout
```
README.md  PROGRESS.md  pyproject.toml
src/manip/           shared, tested code
  urdf.py, so101.py    reference URDF kinematics for the SO-101 (pinned URDF)
  eval/                TrialLog CSV, Wilson / Newcombe / bootstrap CIs, Cohen's h, Fisher / McNemar, report CLI
  v100/preflight.py    scans repos/configs for bf16 and FlashAttention-2 before V100 jobs
  anim/                ManimGL drawing toolkit for lesson scenes (STYLE.md, gallery.py)
  manim_run.py         the `.\manimgl` launcher
src/studio/          Study Studio server;  studio-ui/  its screens
configs/v100_base.yaml shared V100 training defaults (fp16 AMP, SDPA, no TF32)
tests/               tests for src/manip (must always pass)
references/          CS223A course pack (PDFs gitignored), pinned SO-101 URDF
weekNN/              README.md (objectives, materials, exercises, artifact), notes/, code/, results/
week01/lessons/      CS223A lesson track (tutor prompt, lesson list, lesson scripts, progress)
learn_manim/lessons/ Learn ManimGL lesson track
third_party/         ManimGL source clone (gitignored; `python -m studio setup manim`)
custom_config.yml    ManimGL settings for this repo
signbridge/          parallel Cyberwave track
```

## Setup (Ubuntu laptop)
```bash
cd ~/Documents/Learning
uv venv --python 3.12 .venv                                   # its own Python, never ROS's 3.14
uv pip install --python .venv/bin/python -e ".[dev,studio]"
(cd studio-ui && npm ci && npm run build)
sudo apt install cm-super texlive-fonts-extra                 # once, for ManimGL's LaTeX
./studio setup manim                                          # ManimGL, pinned; test render
./studio                                                      # every day: opens http://127.0.0.1:8765
env -u PYTHONPATH .venv/bin/python -m pytest                  # tests (ROS's PYTHONPATH breaks pytest)
```
`./studio` and `./manimgl` clear ROS's `PYTHONPATH` themselves.

## Sharing with the Command Center hub
The hub (hub.kaelithrg.com) carries the plan on the laptop and the phone. `./studio sync` connects the two, using the key in `~/Command_Center/.env`.
- `./studio sync check` lists what is missing. Every unit needs an artifact, every paper needs its unit, why it is read there and what it feeds, and every lesson needs a pre-quiz.
- `./studio sync push --dry-run` shows what would change on the hub. Without `--dry-run` it writes the weeks (as units), lessons and papers. Ticks, status and due dates set on the hub are kept.
- `./studio sync pull` writes hub progress back into the Status column of `PROGRESS.md`, and logs lessons finished on the phone in each track's `lessons/progress.md`.

Units of the other tracks live in `~/Command_Center/units/<track>/<id>.yaml`, in the same format as a `week.yaml`.

While `./studio` runs, exercise ticks, lesson status and pre-quiz guesses go to the hub and come back from it about every 30 seconds, so the phone and the laptop agree. Changes made offline wait in `.studio/studio.db` and go up once the hub answers. `STUDIO_HUB=off ./studio` keeps everything on the laptop.

## Setup (Windows laptop, Git Bash or PowerShell)
```bash
python -m venv .venv
.venv/Scripts/activate          # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"         # numpy, scipy, matplotlib, pyyaml, pytest
pytest                          # shared-code tests: must be green
pytest week01                   # this week's exercises: red until you implement them
pip install -e ".[robot]"       # LeRobot + Feetech SDK, on the machine wired to the arm
```

## Evaluation (all weeks)
- Fix the trial count, the start conditions and the success criterion **before** running. Log every trial with `manip.eval.TrialLog`; aborted trials count as failures with a note.
- Report k/n with a Wilson 95% CI: `python -m manip.eval.report <csv>`.
- Compare policies with `--compare A B`. That gives the difference with Newcombe and bootstrap CIs, Cohen's h, and a Fisher p. When both policies were run at the same trial ids (the fixed `eval_positions.yaml` from Week 4), it automatically uses the paired bootstrap and an exact McNemar test instead.
- Scale: at n = 20, a 16/20 result has a CI of [0.58, 0.92]. Differences smaller than about 0.25 are usually not resolvable. Say so rather than over-reading them.

## V100 rules (remote Tesla V100 32 GB via the AfriLink SDK, backend "opentoken-a100")
The backend name says A100, but the card is a **V100 (sm_70)**.
1. **No native bf16.** Use fp16 autocast with `GradScaler`, and keep master weights in fp32. Models pretrained in bf16 (Gemma/SmolVLM backbones, DiTs) can overflow in fp16. If you see NaN or inf, fall back to fp32 for the offending module, or the whole model.
2. **No FlashAttention 2** (it needs sm_80+). Use `attn_implementation="sdpa"`, which runs the mem-efficient kernel on sm_70, or `"eager"`. Never install `flash-attn`.
3. **No TF32.** The flags are harmless but do nothing.
4. Before every job, run:
   ```bash
   python -m manip.v100.preflight <repo-or-config-dir> --gpu
   ```
   Every ERROR blocks the launch. Every REVIEW item, a .py line that mentions bf16 or FA2, needs a look to check the code path you run doesn't take it. Mark a reviewed line with `# preflight: ok`.
5. Keep at most the last 3 checkpoints on the shared disk. Record the exact command, commit SHA and precision in `weekNN/results/run.md`.

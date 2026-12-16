# Guide: how to use all of this

You don't need to understand everything here today. **Read sections 1–3 (about 5 minutes).** The rest is reference for when you need it.

---

## 1. Start here

**What this is.** A 12-week self-study programme, from robot arm maths to robot learning on your SO-101. Everything happens in one local app, **Study Studio**. It runs on your laptop and opens in your browser.

**Start the app.** Open a terminal (Command Prompt) in the `Learning` folder and type:

```bat
studio
```

Or double-click `studio.cmd` in the `Learning` folder. Either way it uses the project's own Python, the one in `.venv`, so you don't need to activate anything.

**On Ubuntu**, open a terminal in `~/Documents/Learning` and type `./studio`. It also clears ROS's `PYTHONPATH`, so it works even in a shell where ROS's `setup.bash` is sourced.

The browser opens at <http://127.0.0.1:8765>. Leave the terminal open while you study, and press `Ctrl+C` in it when you're done.

> Why not `python -m studio`? Plain `python` is your system Python, which doesn't have the app installed, so it fails with "No module named studio". `.venv\Scripts\python -m studio` works too.

**Your first three clicks**
1. **Dashboard** → the **Today** card. It shows at most three things to do today, in order.
2. Click the first item. In Week 1 that's usually a **CS223A Lesson**.
3. If you get stuck anywhere, click **Ask tutor** (top right, or `Ctrl+/`).

That's the whole habit: **open the app → do the Today items → stop.**

---

## 2. The three places, and what lives where

| Place | What you do there | Think of it as |
|---|---|---|
| **Study Studio** (browser) | read books, follow lessons, take notes, run tests, use the robot, ask the tutor | your desk |
| **VS Code** | write your exercise code (`week01/code/*.py`) | your workshop |
| **The repo folders** | where your work is saved; the app reads and writes them | your filing cabinet |

The folders that matter:

| Folder / file | What's in it | Who writes it |
|---|---|---|
| `weekNN/README.md` | the week's plan in full | already written |
| `weekNN/notes/` | your notes (markdown + math + photos) | you, via the app |
| `weekNN/code/` | exercise code and its tests | you, in VS Code |
| `weekNN/results/` | the week's **artifact**: plots, CSVs, summaries | your scripts / the app |
| `week01/lessons/` | CS223A lesson scripts + the tutor's memory (`progress.md`) | the lesson tutor, and you |
| `learn_manim/lessons/` | the Learn ManimGL lessons (same layout) | the lesson tutor, and you |
| `…/lessons/media/` | rendered lesson videos and stills | the app, when you press Render |
| `PROGRESS.md` | one row per week: status, result, date | the app, when you mark a week done |
| `references/` | Craig, Modern Robotics, CS223A handouts, the SO-101 model | already there, never edited |

You never need to touch `.studio/` (app settings, bookmarks, tutor chats), `src/` (the app and the shared code), `studio-ui/` (the app's screens) or `third_party/` (3Blue1Brown's ManimGL source: read it, don't edit it).

---

## 3. A normal study session (60–120 minutes)

1. **Open the app** → Dashboard → **Today**.
2. **Do one item.** Don't open five things at once. One lesson, *or* one reading, *or* one exercise.
3. **When stuck for more than 10 minutes**, ask the tutor. The **Ask** buttons next to lessons, readings, exercises and failing tests send the right context automatically.
4. **Before you stop (5 minutes):**
   - tick the exercise checkbox if it's finished (Week page → Exercises);
   - click **Write 3 lines in today's log** on the Today card, and write what you did, what confused you, and what's next.
5. Close the app (`Ctrl+C` in the terminal).

**Rule of thumb:** if you feel overwhelmed, do the first Today item for 25 minutes and nothing else.

---

## 4. A normal week

Every week has the same shape, and every week ends with one **artifact**: code that passes its tests, a plot, or a measured number. Reading on its own doesn't count.

| Phase | What it means | Where |
|---|---|---|
| 1. Learn | one pass per topic, lesson by lesson: pre-quiz → section video → Craig → lecture minutes → studio lesson (see **…do a CS223A lesson**) | **Lessons** (each lesson's checklist) |
| 2. Derive on paper | work it out by hand first, then photograph it | **Notes** (attach the photo) |
| 3. Code + tests | fill in the TODOs until the tests pass | VS Code + Week page → **Exercises** → *Run tests* |
| 4. Hardware | try it on the SO-101 (or the simulated arm) | **Robot** |
| 5. Artifact | produce the file the week asks for | Week page → **Results** |
| 6. Mark done | writes the row in `PROGRESS.md` | Week page → **Overview** → *Mark week done* |

**Sunday review (15 minutes):** read your daily log, update the week's status (Overview → Status), and write any blocker down.

**If a week slips:** that's normal. Set its status to *Blocked* or leave it *In progress*, and write why in **Blockers**. The dashboard keeps showing the oldest unfinished week as your next step.

---

## 5. Week 1, day by day

Week 1 is about **frames, rotations and forward kinematics (FK)**. The eight CS223A lessons build the picture you need, and then the exercises apply it to the SO-101. From Lesson 2, the lesson pictures are **3Blue1Brown-style animations** (ManimGL) instead of matplotlib plots: see **…watch a lesson animation** in section 6.

| Day | Do this | In the app |
|---|---|---|
| 1 | Lessons 1–2 (frames; rotations about x, y, z) | **Lessons** → open Lesson 1 → its checklist |
| 2 | Lessons 3–4 (dot product; one point in two frames) | Lessons |
| 3 | Lessons 5–6 (degrees of freedom; composing rotations) · try CS223A Homework 1 | Lessons · Materials → HW 1 |
| 4 | Lesson 7 (4×4 transforms) · **E1** transforms on paper | Lessons · Notes |
| 5 | Lesson 8 (planar arm FK) · **E2** frame assignment · **E3** DH table | Lessons · Notes (photo of the sketch) |
| 6 | **E4a/E4b**: code `transforms.py` and `fk.py` until the tests pass. Use the 3D overlay to debug | VS Code · Exercises · Robot |
| 7 | **E5** joint signs on the real arm · **E6** record ≥ 10 poses → Validate → mark Week 1 done | Robot → Pose recorder |

Each lesson here means its whole unit: pre-quiz, section video, the Craig section, the lecture minutes, then the studio lesson (about 1–2 hours in all). You no longer read Craig or watch whole lectures separately: the units cover them.

Started late, or the lessons take longer? Shift the whole table. Doing the lessons properly matters more than the calendar.

---

## 6. How to …

### …do a CS223A lesson
Each lesson is a **unit**: every source does one job, so you learn the topic once instead of three times.

| # | Step | Time | Its job |
|---|---|---|---|
| 1 | **Pre-quiz** (3 questions, not graded) | 2 min | guessing first makes you notice the answers when you read |
| 2 | **Section video** (3Blue1Brown-style, captions) | 2–4 min | the picture, before any notation |
| 3 | **Craig section** (the main text) | 20–40 min | the notation and derivations |
| 4 | **Lecture minutes** only, at 1.25–1.5× | 10–25 min | Khatib's second angle on the same section |
| 5 | **Studio lesson** | 20–40 min | a 3-question diagnostic, then predict, run, break it, check questions |
| 6 | **Warm-ups** | next lesson | retrieval: the tutor's 2 warm-up questions and your saved confusions |

1. Sidebar → **Lessons** → open the next lesson. The right-hand **Before the lesson** card is its checklist, in order. Click each item: the pre-quiz, the video, the Craig link (opens the Reader at the page), the lecture minutes (the player starts there; times are estimates, marked ≈).
2. After each item press its circle (**Mark read** / **Mark watched**) and write **one line**: your takeaway, and anything that confused you. The tutor reads these, so be specific.
3. Press **Start lesson**. The tutor begins with **Step 0, the diagnostic**: at most 3 questions on what you covered (plus the warm-ups from last lesson). What you get right becomes a 3-line recap; what you miss gets the full step. **Predict, Run, Check, Break it and the check questions always run**: that's the stress testing. Say **"full lesson"** any time to get every step. Skipping steps 1–4 still works; the diagnostic just finds more gaps.
3. When the tutor writes a file (e.g. `lesson_02_elementary_rotations.py`), it appears in the right-hand **Files** panel. **Read it**, then run it:
   - Lesson 1 (matplotlib): **Run** opens a window with the 3D plot on your desktop.
   - From Lesson 2 (ManimGL animations): **Open live window**, or **Render video** to watch it inside the lesson. See the next section.

   Tell the tutor what you saw. If something went wrong, just say so: the tutor reads the error output itself.
4. Steps continue: symbols → checks → "break it" → two check questions.
5. When it's finished, press **Mark lesson done**. The tutor records what you got right and wrong in `week01/lessons/progress.md` and asks you about it at the start of the next lesson. If that entry is missing, the app says so and offers to ask the tutor to write it.

One lesson per sitting. If you have to stop mid-lesson, come back and press **Continue**; the conversation is saved.

### …watch a lesson animation (ManimGL)
ManimGL is the animation engine 3Blue1Brown makes his videos with. Each animation is a **scene** in the lesson's `.py` file.

| You want to… | Press |
|---|---|
| Play with it: turn the view, drag a slider | **Open live window**. A window opens on your desktop. Drag to orbit, scroll to zoom, `r` to reset the view, drag a slider's knob to change its angle. **Ctrl+Q** (or closing the window) ends it. |
| Watch it as a video inside the lesson | **Render video** (480p, about half a minute). **HD** makes a sharper 720p one, which takes longer. The video then plays in **Videos** on the right, and in the chat wherever the tutor put it. |
| Just see the last frame | **Still** |

- A file can hold several scenes: pick one in **Scene** first.
- When the tutor changes a scene, press **Re-render** (or **Render video**) again.
- The first render after a restart is slower, because LaTeX prepares the maths symbols.
- Videos live in `week01/lessons/media/`. They aren't saved in git. To keep one as a result, copy it into `week01/results/`; the **Results** tab plays videos.
- From a terminal in the `Learning` folder: `.\manimgl week01/lessons/lesson_02_elementary_rotations.py SceneName` (add `-w -l` to write a video).

### …watch a section video
Short 3Blue1Brown-style videos for Craig Chapter 2 (§2.2–2.8), with on-screen captions instead of a voice. They're in each lesson's checklist, and in the Reader: the **Sections** tab shows a clapperboard next to every section that has one.
- The first time, press **Render video** (a few minutes; one video renders at a time). After that it just plays.
- Pause any time: each caption stays up long enough to read, and the picture usually waits for it.
- The scene files are in `videos/craig/` (`videos.yaml` lists them); the mp4s go to `videos/craig/media/`. From a terminal: `.venv\Scripts\python -m studio render-videos` renders all of them (`--id angle-sets` for one, `--quality high` for 1080p).
- The tutor can show a video in a lesson too, with a manim block whose file starts with `/videos/craig/`.

### …do the Learn ManimGL track (optional)
A side track of 7 short lessons that teach ManimGL itself by reading its real source code, building the frames and matrices the CS223A lessons use. Sidebar → **Lessons** → the **Learn ManimGL** tab. It works exactly like a CS223A lesson, except step 4 is **Source**: the tutor shows you the lines in `third_party/manim/` that made what you just saw, and **Source to read** on the right opens those files. Do it in spare sessions; the CS223A lessons don't wait for it.

### …read a book section
- Week page → **Materials** → **Open p. 81** (for example). The Reader opens at that page.
- Or press `Ctrl+K` and type `craig 3.4` or `mr 5.3`, then Enter.
- In the Reader, the **Sections** tab lists every section, with a tick on the ones you've marked read. Hover a section and press its circle to **mark it read** (with a one-line takeaway); the clapperboard opens its videos. **Select text** to get *Ask tutor*, *Add to notes* (a quote plus a clickable page link) or *Highlight*.

### …take notes with math
- Sidebar → **Notes**, or a Week page → **Notes** tab. Pick a note or click the **+** icon for a new one.
- Write math between dollar signs: `$\theta_1$` inline, or on its own lines:
  ```
  $$
  {}^{0}T_{1} = R_x(\alpha_0)\,D_x(a_0)\,R_z(\theta_1)\,D_z(d_1)
  $$
  ```
- The right half shows the rendered result. Notes save automatically (watch for **Saved**).

### …add a photo of paper work
In a note, click **Photo**, or paste (`Ctrl+V`) or drag an image in. It's saved in `weekNN/notes/img/`, and a link is inserted. Then **Check with tutor** asks the tutor to look at the note and the photo.

### …run tests and understand a failure
- Week page → **Exercises** → **Run tests** (right column).
- Each test shows a plain reason:
  - **not started**: a function is still a TODO; the message names it;
  - **fail**: wrong answer; the message often gives the error in mm or mrad;
  - **error**: the code can't run (a typo or import problem).
- Click the arrow on a row for full details, or the speech-bubble icon to ask the tutor about *that* test.
- Switch on **Watch** and the tests re-run every time you save in VS Code.

### …debug your forward kinematics with the 3D robot
- Sidebar → **Robot** → **3D twin**. Move the sliders.
- **Blue dot** = the correct tool position (from the official model). **Orange dot** = where *your* `fk.py` puts it. The red line between them is your error; the bar under the 3D view shows it in mm and mrad.
- Turn on **Your DH frames {0}…{5}** to see your frames drawn on the arm. A frame that points the wrong way is usually the bug.

### …connect the arm
- **Robot** → **Connect** → *Real arm* → choose the port (the likely one has a ★) → enter the calibration id → **Connect**. Torque starts **off**, so the arm is floppy and you can move it by hand.
- No arm with you? Choose **Simulated**. Everything works the same way, and the sliders stand in for your hand.
- **Esc** or the red **STOP** button cuts torque at any time.
- Moving the arm from the app is disabled until you switch **Motion commands** on and type `MOVE`. You won't need that in Week 1.

### …record poses for the Week 1 artifact
**Robot** → **Pose recorder**. Then:
1. Pose the arm by hand.
2. Press **Capture**.
3. Type the x, y and z you measured on the grid, in mm.
4. Press **Save**.
5. Repeat until you have 10 or more poses.
6. Press **Validate FK → artifact**.

To try the whole flow first with made-up data, use **Try the pipeline on synthetic data**.

### …mark a week done
Week page → **Overview** → **Mark week done**. The button only works when the artifact files exist and the required tests pass; hover over it to see what's missing. You type your headline result, see the exact change to `PROGRESS.md`, then confirm.

### …ask the tutor well
The tutor can read your files (notes, code, results, the robot model) but **can't change anything**, except lesson files in Lesson mode. It gives **hints first**. Ask for the full answer only after you've tried.

| Good questions | Weak questions |
|---|---|
| "My E4b test says 3.2 mm error at q=[0, 0.8, 0, 0, 0]. Which DH row should I suspect?" | "Fix my code" |
| "Why is α between shoulder-lift and elbow zero?" | "Explain DH" |
| "Check the photo of my frame sketch — are my z-axes along the joint axes?" | "Is this right?" (with nothing attached) |

The tutor uses your Claude subscription through Claude Code. Each answer takes 10–40 seconds and counts toward your plan's usage.

---

## 7. Safe to ignore for now

| Feature | When you'll need it |
|---|---|
| **Evaluation** → trial sessions, Results, Compare | Week 2 (reaching success rate) onward |
| **Evaluation** → V100 preflight | Week 5, before the first training job on the V100 |
| **Motion commands** on the Robot page | Week 2 (inverse kinematics) |
| Weeks 2–12 pages | When you get there; their code is written at the start of each week |
| SignBridge card | Only if the Cyberwave application is accepted |
| **Learn ManimGL** lessons | Whenever you have a spare session; the CS223A lessons explain ManimGL as they go |

---

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| **"No module named studio"** | You used the system Python. Type `studio` (or `.venv\Scripts\python -m studio`) in the `Learning` folder |
| The browser says **"The UI isn't built yet"** | `cd studio-ui`, `npm install`, `npm run build`, then reload |
| **"address already in use"** when starting | The app is already running in another terminal. Use that tab, or close the other terminal |
| Page says **offline** (top bar) | The terminal running `python -m studio` was closed. Start it again |
| Tutor: **"Claude Code not found"** | Install Claude Code (the VS Code extension is enough), or set its path in **Settings** |
| Tutor answers with a **login** error | Open a terminal, run `claude` once and sign in, then try again |
| Tutor is **slow** | Normal for longer answers (up to about a minute). **Settings** → Effort *low* makes it faster |
| Robot: **"LeRobot is not installed"** | `pip install -e ".[robot]"` (needed only for the real arm) |
| Robot: **"has no calibration"** | Run `lerobot-calibrate --robot.type=so101_follower --robot.port=COMx --robot.id=<id>` once |
| 3D robot not showing | Run `python -m studio setup` once (it downloads the arm model files) |
| A book says **PDF not found** | The file is missing from `references/CS223A/`, or was renamed |
| Lesson **Run** shows an error | Tell the tutor in the same lesson: it reads the error output itself. Working out errors is part of learning |
| **"ManimGL isn't installed"** or **No module named manimlib** | Run `studio setup manim` once (about a minute; it also checks FFmpeg and LaTeX) |
| **Render** fails with **SVG has no content to measure** | LaTeX is missing its fonts: run `studio setup manim` again (it installs MiKTeX's `cm-super`) |
| The first render is slow, or a MiKTeX window pops up | MiKTeX is installing a LaTeX package. Let it finish; `studio setup manim` turns the pop-ups off |
| Animations look wrong (flat 3D arrows, half-drawn shapes) | Use `.\manimgl` or the app's buttons, not plain `manimgl`: they pick the graphics mode that works on this laptop |
| `manimgl` is not recognised (PowerShell) | Type `.\manimgl` (with `.\`) in the `Learning` folder |
| The live window doesn't appear | Check the taskbar; it opens in the top-right corner. **Close the live window** in the app stops it |

**Settings → Diagnostics** shows a green tick or a warning for each part.

---

## 9. Words you'll see

| Word | Meaning |
|---|---|
| **Artifact** | The one concrete thing a week must produce: passing code, a plot, or a measured number |
| **Frame** | A set of three perpendicular arrows (x, y, z) at a point. Used to describe positions and directions |
| **Rotation matrix ᴬᵦR** | A 3×3 matrix whose columns are frame B's arrows written in frame A |
| **Homogeneous transform** | A 4×4 matrix holding a rotation *and* a translation |
| **FK (forward kinematics)** | Joint angles in → tool position and orientation out |
| **DH (modified, Craig)** | A standard recipe for placing one frame per joint, using four numbers per link (α, a, d, θ) |
| **URDF** | The official file describing the SO-101's geometry. The app uses it as the "correct answer" |
| **Frame M** | Your measuring grid on the table: origin under the base's turning axis, x pointing along the arm |
| **Torque on/off** | On: motors hold their position. Off: the arm is floppy and you can move it by hand |
| **Digital twin** | The 3D model mirroring the real arm live |
| **Wilson CI** | The range a success rate probably lies in, given how few trials you ran (Week 2+) |
| **False action** | The arm moved when it shouldn't have (SignBridge, Week 2+) |
| **ManimGL** | 3Blue1Brown's own animation engine (the "3b1b manim"). Its code is in `third_party/manim/` |
| **Scene** | One animation in a lesson file: a class with a `construct()` method that says what appears and moves |
| **Render** | Turning a scene into a video file (or a still picture) instead of a live window |

---

## 10. Keyboard shortcuts

| Keys | Does |
|---|---|
| `Ctrl+K` | Jump anywhere: weeks, books (`craig 3.4`, `mr 87`), actions |
| `Ctrl+/` | Open or close the tutor |
| `Esc` | STOP the arm (when connected) |
| `Ctrl+S` | Save the current note (it also autosaves) |
| `S` / `F` / `X` / `U` | In an evaluation session: success / fail / false action / undo |

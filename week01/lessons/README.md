# CS223A lessons — 3D rigid-body kinematics, picture first

Eight short lessons that build up to forward kinematics, the foundation for Week 1. Each lesson follows the prompt you wrote in [`TUTOR_PROMPT.md`](TUTOR_PROMPT.md):

> picture → **you predict** → run the code → symbols → checks → break it → 2 check questions

One lesson per session. The tutor waits for your prediction before showing code.

## How to do a lesson
1. In Study Studio, open **Lessons** in the sidebar and press **Start** on the next lesson.
2. Read step 1 (the picture), then type your prediction and press Enter.
3. When the tutor writes a lesson file, use the right-hand panel:
   - Lesson 1 is a matplotlib script: **Run** opens its window on your desktop.
   - From Lesson 2, the visuals are **ManimGL** animations (3Blue1Brown's manim). **Open live window** shows the scene in a window you can orbit (drag), zoom (scroll) and reset (`r`); **Ctrl+Q** closes it. **Render video** makes an mp4 that plays right in the lesson.

   From a terminal in the repo root:
   ```bash
   python week01/lessons/lesson_01_frames.py
   .\manimgl week01/lessons/lesson_02_elementary_rotations.py SceneName        # live window
   .\manimgl week01/lessons/lesson_02_elementary_rotations.py SceneName -w -l  # 480p video
   ```
4. Answer the two check questions at the end, then press **Mark lesson done**.

## What's in this folder
| File | What it is |
|---|---|
| `TUTOR_PROMPT.md` | Your tutoring prompt. It is verbatim except for the setup section, which is adapted to this repo (marked `adapted`). |
| `lessons.yaml` | The 8 lessons with their book readings. |
| `progress.md` | The tutor's memory: what you got right and wrong, and questions to revisit. |
| `helpers.py`, `lesson_0N_*.py` | Written by the tutor during the lessons. Read every line. `helpers.py` holds the maths (plain numpy); the scenes import it and only draw. |
| `media/` | Rendered videos and stills, `media/<lesson file>/<Scene>.mp4`. Not saved in git. |

The drawing pieces the scenes use (`Frame3D`, `LiveMatrix`, `AngleSlider`, `TurnArc`, …) are in [`src/manip/anim/`](../../src/manip/anim/STYLE.md).

The tutor can write files **only in this folder**. Everywhere else in the repo it can read but not change anything.

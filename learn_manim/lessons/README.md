# Learn ManimGL: 3Blue1Brown's manim, from its own source

Seven short lessons that teach **ManimGL**, the engine 3Blue1Brown's videos are made with, by reading its real code in [`third_party/manim/`](../../third_party/manim/). Every lesson builds something the CS223A lessons use: frames, rotations, live matrices, 3D camera moves. The last one is CS223A Lesson 6's "same two rotations in both orders" animation.

It's a side track. Do it in spare sessions alongside Week 1. The CS223A lessons don't wait for it, because the tutor explains each ManimGL name the first time it appears there.

> picture → **you predict** → run the scene → **find the source lines that did it** → check → break it → 2 check questions

## How to do a lesson
1. In Study Studio: **Lessons** → the **Learn ManimGL** tab → **Start**.
2. Predict, then run the scene the tutor writes: **Open live window** (drag to orbit, scroll to zoom, `r` resets, **Ctrl+Q** closes), or **Render video** to watch it in the lesson.
3. The Source step opens real files from `third_party/manim/manimlib/`. Click them in **Source to read** on the right to read along.

From a terminal in the repo root:
```bash
.\manimgl learn_manim/lessons/lesson_01_first_scene.py SceneName          # live window
.\manimgl learn_manim/lessons/lesson_01_first_scene.py SceneName -w -l    # 480p video in media/
```
Only in a real terminal (not from Studio) can you try ManimGL's interactive mode: add `-e LINE` to drop into an IPython shell at that line, then type `checkpoint_paste()` after copying code. Lesson 1 shows it.

## What's in this folder
| File | What it is |
|---|---|
| `TUTOR_PROMPT.md` | How the tutor teaches this track (same learning style as the CS223A prompt). |
| `lessons.yaml` | The 7 lessons and the source files each one reads. |
| `progress.md` | The tutor's memory: what you got right and wrong. |
| `lesson_0N_*.py` | Written by the tutor during the lessons. Read every line. |
| `media/` | Rendered videos and stills. Not saved in git. |

The tutor can write files **only in this folder**.

## Want more examples?
- `third_party/manim/example_scenes.py`: 3b1b's own short examples (`.\manimgl third_party/manim/example_scenes.py OpeningManimExample`).
- `studio setup manim --with-videos` also clones [3b1b/videos](https://github.com/3b1b/videos) into `third_party/videos/`: the real code behind his videos. It's licensed CC BY-NC-SA, so read it and learn from it, but don't publish it.
- `src/manip/anim/gallery.py`: one scene per toolkit piece.

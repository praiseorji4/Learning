# Writing ManimGL lesson scenes

How to write a scene for this repo with **ManimGL**, 3Blue1Brown's own manim (`third_party/manim`, package `manimlib`). Read it before writing a scene. Check anything not covered here against the real source in `third_party/manim/manimlib/`. Don't rely on memory: most manim examples online are for **Manim Community**, a different library with different names.

## Running a scene

| What | How |
|---|---|
| Live window (drag to orbit, scroll to zoom, `r` resets the view, **Ctrl+Q** closes) | Studio **Run**, or `.\manimgl week01/lessons/lesson_02_x.py SceneName` |
| Video (480p draft) | Studio **Render**, or add `-w -l` (`-m` = 720p for keeps) |
| Still image of the last frame | add `-s -w` → `<Scene>.png` |
| Where output goes | `<lesson folder>/media/<file stem>/<Scene>.mp4` / `.png` (gitignored) |

`.\manimgl` (repo root) is a wrapper around `manimgl`. It puts the scene file's folder on `sys.path`, so `from helpers import …` works. It runs from the repo root so `custom_config.yml` applies, and it uses Direct3D 12 on Windows, because Intel's Vulkan driver draws 3D and flat shapes wrongly together.

## A lesson scene, skeleton

```python
from manimlib import *                                   # all of ManimGL
from manip.anim import LessonScene, Frame3D, LiveMatrix, AngleSlider, TurnArc, robot_view
from helpers import Rz, check_rotation                   # YOUR maths, in numpy

def check():
    """Step 5 checks: run at import, so a wrong matrix stops the scene before anything is drawn."""
    check_rotation(Rz(np.pi / 2))
    assert np.allclose(Rz(np.pi / 2) @ [1, 0, 0], [0, 1, 0])

check()

class TurnAboutZ(LessonScene):
    def construct(self):
        robot_view(self.frame)                            # camera: a little to the side, z up
        theta = AngleSlider(r"\theta", value=0)           # drag it in the live window
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(lambda: Rz(theta.get_radians()))
        M = LiveMatrix(lambda: Rz(theta.get_radians()))  # columns coloured like B's arrows
        self.add(A, B, M, theta)
        self.play(theta.animate_to(90), run_time=3)       # a video can't be dragged: move it here
        self.wait()
```

## Rules

1. **The toolkit draws, the lesson computes.** Rotation matrices, transforms and FK come from the lesson's own numpy code (`helpers.py`). `manip.anim` only draws what it's given. Never import `Rx/Ry/Rz` from the toolkit; they aren't there on purpose.
2. **Subclass `LessonScene`** (from `manip.anim`). It's ManimGL's `InteractiveScene`, except that dragging orbits the camera, sliders get the drag when you grab them, and Frame3D labels face the camera.
3. **`helpers.py` never imports manimlib.** It stays plain numpy, so tests and other lessons can use it.
4. **Checks go in a module-level `check()`**, called at import: numpy/scipy asserts as before.
5. **One idea per scene, 20 seconds or less.** Several scenes per file is fine; Studio asks which one to run. Keep files to about 120 lines, with a comment above every non-obvious line. Explain each new ManimGL name the first time it appears.
6. **Every scene must also work as a video.** Anything you'd drag in the live window, also animate in `construct()` (`theta.animate_to(…)`, `tracker.animate.set_value(…)`).
7. **Never use `self.embed()`, `-e` or `checkpoint_paste()` in files run from Studio.** They need a real terminal; Studio's runs have no keyboard input, so they would hang or exit. They're fine when you run `.\manimgl` yourself in a terminal.
8. **Don't name lesson files after Python or manimlib modules** (`scene.py`, `constants.py`, `math.py`, …). The lesson folder goes first on `sys.path`.
9. **Layout:** `.arrange()`, `.next_to()`, `.to_corner()`, `.to_edge()`. Use plain coordinates only for points that come from the maths. Use `.fix_in_frame()` for anything that should stay on screen while the camera moves (titles, matrices, equations).
10. **Text:** `Tex(r"...")` with raw strings for maths. Colour symbols with `t2c={"x": RED}`. `Text("...")` is for plain words.

## ManimGL is not Manim Community

| Manim Community (don't) | ManimGL (do) |
|---|---|
| `MathTex(...)` | `Tex(...)` (always maths mode) |
| `Create(mob)` | `ShowCreation(mob)` |
| `self.set_camera_orientation(phi=…, theta=…)`, `ThreeDScene` camera methods | `self.frame.reorient(theta_deg, phi_deg)`, `self.play(self.frame.animate.reorient(…))` |
| `Arrow3D(...)` | doesn't exist: use `Frame3D` / `SolidArrow` (cylinder + cone) |
| `DEGREES` | `DEG` (`DEGREES` still works) |
| `self.add_fixed_in_frame_mobjects(m)` | `m.fix_in_frame()` |
| `always_redraw(lambda: …)` | `always_redraw` exists too, but prefer `mob.add_updater(lambda m: …)` or toolkit `.follow()` |
| `config.frame_height` | `FRAME_HEIGHT` |
| `manim -pql file.py Scene` | `.\manimgl file.py Scene -w -l` |

When unsure whether a name exists, search for it:

```
third_party/manim/manimlib/__init__.py        what `from manimlib import *` gives you
third_party/manim/manimlib/mobject/           shapes (geometry.py, three_dimensions.py, matrix.py, numbers.py, interactive.py)
third_party/manim/manimlib/animation/         animations (creation.py, transform.py, rotation.py, indication.py)
third_party/manim/example_scenes.py           3b1b's own examples
```

## Toolkit (`src/manip/anim/`)

| Piece | What it draws | Example |
|---|---|---|
| `Frame3D(R, origin, name, faded, labels)` | red/green/blue arrows along R's columns | `B = Frame3D(R, name="B")`, `B.set_pose(R2)`, `B.follow(get_R)` |
| `Frame2D(angle, origin, name)` | flat x/y frame for planar scenes | `Frame2D(np.pi/6, name="1")` |
| `SolidArrow(start, end, color)` | one 3D arrow | |
| `LiveMatrix(get_R, label=…)` | matrix pinned to a corner, numbers follow get_R | `M.column(0)`, `M.highlight_column(0)` |
| `AngleSlider(symbol, value, min_value, max_value)` | draggable slider + readout, degrees | `.get_value()`, `.get_radians()`, `.animate_to(deg)` |
| `TurnArc(axis, get_angle, radius, height)` | curved arrow showing the turn's direction | right-hand rule: z: x→y, x: y→z, y: z→x |
| `PlanarArm(get_points)` | links + joints + tool from FK points | |
| `TransformChain(get_Ts)` | a small frame at each 4×4 | |
| `robot_view / top_view / side_view(self.frame)` | named camera angles | `ROBOT_VIEW`, `TOP_VIEW`, `SIDE_VIEW` = `(theta, phi)` |
| `matrix_tex(R)`, `fmt_num(x)` | LaTeX text for a matrix / number | `Tex(r"R = " + matrix_tex(R))` |

`src/manip/anim/gallery.py` has one working scene per piece. Copy from it.

## Useful ManimGL animations

`ShowCreation`, `Write`, `FadeIn`/`FadeOut`, `Transform`, `ReplacementTransform`, `TransformMatchingTex`, `Rotate(mob, angle, axis=…, about_point=…)`, `Indicate`, `Flash`, `LaggedStart(*anims, lag_ratio=0.2)`, `mob.animate.shift(…)`. Use `run_time=` to change length.

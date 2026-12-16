"""A 3-second scene that `studio setup manim` renders to check that everything ManimGL needs works:
shapes and animation, LaTeX (Tex), 3D surfaces with the camera, and FFmpeg (writing the video).

    .\\manimgl src\\manip\\anim\\smoke.py SmokeTest -w -l
"""
from manimlib import *

from manip.anim import Frame3D, LessonScene, robot_view
from manip.anim.texutil import matrix_tex


class SmokeTest(LessonScene):
    def construct(self):
        # 2D shapes and an animation between them
        square = Square(side_length=1.5).set_stroke(BLUE, 4)
        self.play(ShowCreation(square), run_time=0.5)
        self.play(Transform(square, Circle(radius=0.75).set_stroke(YELLOW, 4)), run_time=0.5)
        # LaTeX
        tex = Tex(r"{}^{A}_{B}R = " + matrix_tex(np.eye(3), 0)).to_corner(UL).fix_in_frame()
        self.play(Write(tex), run_time=0.5)
        # 3D: a frame made of cylinders and cones, seen from the robot view
        self.play(FadeOut(square), run_time=0.25)
        robot_view(self.frame)
        self.add(Frame3D(name="A"))
        self.wait(1)

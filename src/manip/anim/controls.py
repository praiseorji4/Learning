"""AngleSlider: a draggable angle slider for the live window (ManimGL's LinearNumberSlider + a readout).

    theta = AngleSlider(r"\theta", value=30)
    self.add(theta)                                      # bottom-left, stays put while the camera moves
    B.follow(lambda: Rz(theta.get_radians()))            # the frame follows the slider
    self.play(theta.animate_to(90), run_time=2)          # in a rendered video, move it yourself

In the live window you drag the knob. A video can't be dragged, so scenes also animate the slider
with animate_to(): the same scene then works both ways.
"""
from __future__ import annotations

from manimlib import DEG, DL, GREY_A, RIGHT, DecimalNumber, Group, LinearNumberSlider, Tex


class AngleSlider(Group):
    def __init__(self, symbol=r"\theta", value=0.0, min_value=-180, max_value=180, step=1,
                 width=3.0, font_size=30, corner=DL, color=GREY_A):
        # The slider itself: a bar with a knob. It is also a ValueTracker: it holds a number.
        self.slider = LinearNumberSlider(
            value=value, min_value=min_value, max_value=max_value, step=step,
            rounded_rect_kwargs=dict(height=0.075, width=width, corner_radius=0.0375),
        )
        self.label = Tex(symbol + "=", font_size=font_size).set_color(color)
        # The number shown next to the slider, in degrees (whole numbers)
        self.readout = DecimalNumber(value, num_decimal_places=0, unit=r"^\circ", font_size=font_size)
        self.readout.add_updater(lambda m: m.set_value(self.slider.get_value()))
        super().__init__(self.label, self.slider, self.readout)
        self.arrange(RIGHT, buff=0.25)
        # Drawn on the screen, not in the 3D scene
        self.fix_in_frame()
        self.to_corner(corner)

    def get_value(self) -> float:
        """The angle in degrees."""
        return float(self.slider.get_value())

    def get_radians(self) -> float:
        """The angle in radians (what numpy's cos and sin want)."""
        return self.get_value() * DEG

    def set_value(self, degrees: float):
        self.slider.set_value(degrees)
        return self

    def animate_to(self, degrees: float):
        """An animation that slides the knob to `degrees`: self.play(theta.animate_to(90))."""
        return self.slider.animate.set_value(degrees)

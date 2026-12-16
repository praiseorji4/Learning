"""LessonScene: ManimGL's InteractiveScene with mouse controls that suit 3D lessons.

What changes from a plain InteractiveScene, in the live window:
  * drag with the mouse  -> orbit the camera around (like the matplotlib 3D plots).
    Plain ManimGL slides the view instead, and orbits only while you hold `d`.
  * dragging a slider    -> moves the slider, not the camera.
  * scroll               -> zoom (unchanged).   r -> back to the start view.   Ctrl+Q -> close.
And for anything you add: a piece that wants the camera (Frame3D's labels, which turn to face you)
is handed it automatically.

None of this changes a rendered video: a video only shows what construct() does.
"""
from __future__ import annotations

from manimlib import InteractiveScene
from manimlib.event_handler import EVENT_DISPATCHER


class LessonScene(InteractiveScene):
    # Don't slide the view when the mouse drags; on_mouse_drag below orbits instead.
    drag_to_pan = False
    # How fast a drag turns the camera (ManimGL's own `d`+mouse orbit uses 0.5 too).
    orbit_sensitivity = 0.5

    def add(self, *mobjects, **kwargs):
        """Add as usual, then give the camera to every piece that has an attach_camera method."""
        super().add(*mobjects, **kwargs)
        for mob in mobjects:
            # get_family() is the mobject plus everything inside it, at every level
            for part in mob.get_family():
                hook = getattr(part, "attach_camera", None)
                if callable(hook):
                    hook(self.frame)
        return self

    def on_mouse_drag(self, point, d_point, buttons, modifiers):
        # Let ManimGL hand the drag to any slider under the mouse first
        super().on_mouse_drag(point, d_point, buttons, modifiers)
        # The dispatcher keeps a list of the draggable things the press landed on: a slider, if any
        if EVENT_DISPATCHER.draggable_object_listners:
            return
        # Measure the drag in screen directions (right, up), whatever way the camera faces
        drag = self.frame.to_fixed_frame_point(d_point, relative=True) * self.orbit_sensitivity
        # Left-right swings the camera around z; up-down tips it (kept between straight down and level-below)
        self.frame.increment_theta(-drag[0])
        self.frame.increment_phi(drag[1])

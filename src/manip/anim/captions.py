"""SectionScene: a LessonScene for the textbook section videos (videos/<book>/), with on-screen captions.

The section videos have no voice. Captions do the talking, like subtitles: one short line at the bottom
of the screen, replaced by the next one, held long enough to read (texutil.reading_time).

    class TurnAboutZ(SectionScene):
        def construct(self):
            self.section_title(r"\\S 2.2", "Frames")           # small, top-left, for the whole video
            self.caption("A frame is three arrows at right angles.")   # fade in, then wait to read it
            self.play(ShowCreation(arrows), *self.say("Red is $x$, green $y$, blue $z$."))
            self.wait_to_read()                                 # hold the line said with an animation
            self.caption(None)                                  # clear it

Captions are LaTeX text (TexText): words as they are, maths between $...$. Colour a word or symbol with
t2c (it matches substrings, so colour whole words like {"red arrow": RED}, never a bare "x").
"""
from __future__ import annotations

from manimlib import DOWN, FRAME_WIDTH, UL, UP, WHITE, BackgroundRectangle, FadeIn, FadeOut, Tex, TexText, VGroup

from manip.anim.lesson_scene import LessonScene
from manip.anim.texutil import reading_time


class SectionScene(LessonScene):
    caption_size = 30
    # Section videos show one or two frames at a time: zoom in so they fill the screen (1 = ManimGL's default)
    zoom = 0.72
    # The point the camera looks at and orbits around: a little up z, so a frame standing on the floor sits
    # in the middle of the screen, clear of the captions
    look_at = (0.0, 0.0, 0.6)
    # Seconds a caption takes to fade in or out
    caption_fade = 0.35

    def setup(self):
        super().setup()
        self.frame.scale(self.zoom)
        self.frame.move_to(self.look_at)
        self.current_caption = None
        self.caption_text = ""

    # --- captions -------------------------------------------------------------------------------------
    def make_caption(self, text: str, t2c: dict | None = None) -> VGroup:
        """The caption mobject: the text over a dark strip, pinned to the bottom of the screen."""
        words = TexText(text, font_size=self.caption_size, t2c=t2c or {})
        words.set_max_width(FRAME_WIDTH - 1.2)
        # A dark strip behind the words keeps them readable over 3D arrows
        strip = BackgroundRectangle(words, buff=0.12, fill_opacity=0.8)
        group = VGroup(strip, words)
        group.to_edge(DOWN, buff=0.25)
        group.fix_in_frame()
        return group

    def say(self, text: str | None, t2c: dict | None = None) -> list:
        """Animations that swap the caption to `text` (None clears it), to play together with others:
        self.play(ShowCreation(arrow), *self.say("..."))"""
        anims = []
        if self.current_caption is not None:
            anims.append(FadeOut(self.current_caption, shift=0.15 * UP))
        self.current_caption = None
        self.caption_text = text or ""
        if text:
            self.current_caption = self.make_caption(text, t2c)
            anims.append(FadeIn(self.current_caption, shift=0.15 * UP))
        return anims

    def caption(self, text: str | None, hold: float | None = None, t2c: dict | None = None) -> None:
        """Show `text` as the caption (replacing the last), then wait long enough to read it."""
        anims = self.say(text, t2c)
        if anims:
            self.play(*anims, run_time=self.caption_fade)
        if text:
            self.wait(reading_time(text) if hold is None else hold)

    def wait_to_read(self, extra: float = 0.0) -> None:
        """Wait for the caption shown by say() to be read (an animation already used some of the time)."""
        if self.caption_text:
            self.wait(max(0.5, reading_time(self.caption_text) - 1.0) + extra)

    # --- titles ----------------------------------------------------------------------------------------
    def section_title(self, ref: str, title: str) -> VGroup:
        """A small title in the top-left corner that stays for the whole scene, e.g. "§2.3 Mappings"."""
        ref_tex = Tex(ref, font_size=26).set_color(WHITE).set_opacity(0.7)
        name = TexText(title, font_size=26).set_opacity(0.85)
        name.next_to(ref_tex, buff=0.2)
        group = VGroup(ref_tex, name).to_corner(UL, buff=0.3).fix_in_frame()
        self.add(group)
        return group

"""NarratedScene: a SectionScene that speaks. Each sentence is one voice clip (Piper, offline) and one caption.

    class Pointers(NarratedScene):
        def construct(self):
            self.narrate("A box holds a value. `p` holds the address of the box.", ShowCreation(arrow))

narrate() cuts the text into sentences (manip.anim.voice_text). For each one it makes the clip with the `piper`
command (cached in <scene folder>/voice/<sha1>.wav, so a re-render costs nothing), shows the caption, plays any
animations given with the first sentence, and waits until the clip has finished. It notes where each clip starts
on the scene's clock. tear_down() writes those notes to media/<stem>/<Scene>.voice.json, and
studio.services.videos.add_voice() lays the clips under the joined video.

Set up once (see videos/microros/README.md):
    uv tool install piper-tts --python 3.12
    cd ~/.local/share/piper && ~/.local/share/uv/tools/piper-tts/bin/python -m piper.download_voices en_US-lessac-medium
"""
from __future__ import annotations

import hashlib
import inspect
import json
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from manip.anim.captions import SectionScene
from manip.anim.voice_text import caption_tex, sentences, spoken
from manip.manim_run import _first_script, media_dir_for

VOICE_MODEL = Path(os.environ.get("PIPER_VOICE", Path.home() / ".local/share/piper/en_US-lessac-medium.onnx"))


def synthesize(text: str, cache: Path) -> Path:
    """The clip for one sentence, made by Piper the first time and reused after."""
    cache.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(f"{VOICE_MODEL.name}\n{text}".encode()).hexdigest()[:16]
    wav = cache / f"{key}.wav"
    if wav.exists():
        return wav
    piper = shutil.which("piper") or str(Path.home() / ".local/bin/piper")
    if not VOICE_MODEL.exists():
        raise FileNotFoundError(f"Piper voice not found: {VOICE_MODEL} (see videos/microros/README.md)")
    tmp = wav.with_suffix(".tmp.wav")
    subprocess.run([piper, "-m", str(VOICE_MODEL), "-f", str(tmp)], input=text, text=True, check=True,
                   capture_output=True)
    tmp.replace(wav)
    return wav


def clip_seconds(wav: Path) -> float:
    with wave.open(str(wav)) as w:
        return w.getnframes() / w.getframerate()


def _scene_file(cls) -> Path:
    """The scene's .py file. ManimGL loads it under a made-up module name, so look at the command line first."""
    i = _first_script(sys.argv)
    if i is not None:
        return Path(sys.argv[i]).resolve()
    return Path(inspect.getfile(cls)).resolve()


class NarratedScene(SectionScene):
    # Seconds of quiet after each sentence, so the captions don't rush
    voice_gap = 0.35

    def setup(self):
        super().setup()
        self.voice_events: list[dict] = []
        self._scene_file = _scene_file(type(self))

    def make_caption(self, text: str, t2c: dict | None = None):
        """As SectionScene's, with two guards. The "basic" LaTeX template, which needs no extra packages. And
        ManimGL's leftover working.dvi removed first: when a compile fails, ManimGL quietly reuses the last DVI
        it made, which puts some older caption on screen. Without the file, a failure stops the render."""
        from manimlib import DOWN, FRAME_WIDTH, BackgroundRectangle, TexText, VGroup
        from manimlib.config import manim_config
        (Path(manim_config.directories.latex_cache) / "working.dvi").unlink(missing_ok=True)
        words = TexText(text, font_size=self.caption_size, t2c=t2c or {}, template="basic")
        words.set_max_width(FRAME_WIDTH - 1.2)
        strip = BackgroundRectangle(words, buff=0.12, fill_opacity=0.8)
        group = VGroup(strip, words)
        group.to_edge(DOWN, buff=0.25)
        group.fix_in_frame()
        return group

    def narrate(self, text: str, *anims, run_time: float = 1.0, t2c: dict | None = None) -> None:
        """Speak `text` sentence by sentence with matching captions. Animations play with the first sentence."""
        cache = self._scene_file.parent / "voice"
        for i, sentence in enumerate(sentences(text)):
            wav = synthesize(spoken(sentence), cache)
            need = clip_seconds(wav) + self.voice_gap
            self.voice_events.append({"t": round(self.time, 3), "wav": str(wav)})
            if i == 0 and anims:
                self.play(*anims, *self.say(caption_tex(sentence), t2c), run_time=run_time)
                used = run_time
            else:
                self.play(*self.say(caption_tex(sentence), t2c), run_time=self.caption_fade)
                used = self.caption_fade
            if need > used:
                self.wait(need - used)

    def tear_down(self):
        out = media_dir_for(self._scene_file) / f"{type(self).__name__}.voice.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.voice_events), encoding="utf-8")
        super().tear_down()

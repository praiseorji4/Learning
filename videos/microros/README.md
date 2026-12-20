# micro-ROS lesson videos

One narrated video per lesson. Each sentence of narration is a voice clip and a caption.
The voice comes from Piper, a text-to-speech program that runs on the laptop with no internet.

## Set up the voice, once

1. Install Piper as a command, in its own Python 3.12:

       uv tool install piper-tts --python 3.12

   This puts `piper` in `~/.local/bin`. Check it with `piper --help`.

2. Download one voice, en_US-lessac-medium (about 63 MB), into `~/.local/share/piper`:

       mkdir -p ~/.local/share/piper && cd ~/.local/share/piper
       ~/.local/share/uv/tools/piper-tts/bin/python -m piper.download_voices en_US-lessac-medium

   You get `en_US-lessac-medium.onnx` and its `.onnx.json`. To use another voice, set
   `PIPER_VOICE=/path/to/voice.onnx` before rendering.

3. Try it:

       echo "Hello from the board." | piper -m ~/.local/share/piper/en_US-lessac-medium.onnx -f /tmp/hello.wav

## Render

From the Learning folder:

    env -u PYTHONPATH .venv/bin/python -m studio render-videos --id microros-l0
    env -u PYTHONPATH .venv/bin/python -m studio render-videos --id microros-l1

Each scene is rendered with ManimGL. The scenes are then joined, and the clips are laid under them at the
times the scenes noted. The result is `media/<file>/<file>_full.mp4`, which the lesson page plays.
The clips are cached in `voice/`, which git ignores, so a second render doesn't make them again.

## How a scene speaks

    class Pointers(NarratedScene):
        def construct(self):
            self.narrate("A pointer is a box that holds an address.", FadeIn(p))

`narrate()` is in `src/manip/anim/voice.py`. Code between backticks is shown in typewriter type and read
out as words by `src/manip/anim/voice_text.py`, so `&pub` is read as "address of pub".

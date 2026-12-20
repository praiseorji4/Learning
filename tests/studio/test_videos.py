"""Narrated section videos: each scene's voice clips placed on the joined video's timeline."""
from studio.services import videos


def test_clips_are_placed_after_the_scenes_before_them():
    durations = [10.0, 4.5, 6.0]
    sidecars = [
        [{"t": 0.4, "wav": "a.wav"}, {"t": 5.0, "wav": "b.wav"}],
        None,  # a scene with no narration: it only adds its length
        [{"t": 1.25, "wav": "c.wav"}],
    ]
    assert videos.voice_plan(durations, sidecars) == [(400, "a.wav"), (5000, "b.wav"), (15750, "c.wav")]


def test_no_sidecars_means_no_voice():
    assert videos.voice_plan([3.0, 4.0], [None, []]) == []


def test_the_mix_command_delays_each_clip_and_keeps_the_picture(tmp_path):
    cmd = videos.mux_command("ffmpeg", tmp_path / "in.mp4", [(400, "a.wav"), (5000, "b.wav")], tmp_path / "out.mp4")
    joined = " ".join(map(str, cmd))
    assert "adelay=400|400" in joined and "adelay=5000|5000" in joined
    assert "amix=inputs=2" in joined and "normalize=0" in joined
    assert cmd[cmd.index("-c:v") + 1] == "copy" and str(tmp_path / "out.mp4") == str(cmd[-1])

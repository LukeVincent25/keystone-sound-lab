import os

from engine.detect import detect_backends
from engine.render import render_blueprint
from theory.compile import compile_all


def test_backends_include_internal_dsp_and_ffmpeg():
    backends = detect_backends()
    assert backends["internal_dsp"] is True
    assert backends["ffmpeg"]


def test_smoke_render_each_rig(tmp_path):
    manifest = compile_all(str(tmp_path / "bp"))
    # One short preview per rig is enough to prove the MIDI/CC contract renders.
    for item in manifest:
        wav = tmp_path / f"{item['id']}.wav"
        info = render_blueprint(
            os.path.join(tmp_path / "bp", f"{item['id']}_blueprint.json"),
            str(wav),
            preview_sec=6.0,
        )
        assert wav.is_file()
        assert wav.stat().st_size > 1000
        assert info["rig"]
        assert info["duration_sec"] == 6.0

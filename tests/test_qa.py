import numpy as np
import soundfile as sf

from qa.audit import analyze_track, audit_paths


def _write(path, audio, sr=44100):
    sf.write(path, audio, sr)


def test_qa_rejects_clipped_static_tone(tmp_path):
    sr = 44100
    t = np.arange(sr * 12) / sr
    tone = 1.2 * np.sin(2 * np.pi * 220 * t)
    stereo = np.stack([tone, tone], axis=1).astype(np.float32)
    path = tmp_path / "bad.wav"
    _write(path, stereo, sr)
    result = analyze_track(str(path))
    assert result["pass"] is False
    assert result["issues"]


def test_qa_detects_pauses_and_metrics_on_constructed_master(tmp_path):
    sr = 44100
    dur = 24.0
    n = int(sr * dur)
    t = np.arange(n) / sr
    # Evolving bright/dark bed + mono sub + stereo highs.
    cutoff_lfo = 0.5 + 0.5 * np.sin(2 * np.pi * t / 3.5)
    tone = np.sin(2 * np.pi * (180 + 1400 * cutoff_lfo) * t)
    sub = 0.35 * np.sin(2 * np.pi * 55 * t)
    left = 0.22 * tone + sub + 0.08 * np.sin(2 * np.pi * 2400 * t)
    right = 0.22 * tone * 0.7 + sub + 0.08 * np.sin(2 * np.pi * 3100 * t + 0.7)
    stereo = np.stack([left, right], axis=1).astype(np.float32)
    # Three unmistakable vacuums.
    for start in (7.0, 12.0, 16.0):
        a = int(start * sr)
        b = int((start + 0.7) * sr)
        stereo[a:b] *= 0.001
    peak = np.max(np.abs(stereo))
    stereo *= 0.25 / peak
    path = tmp_path / "goodish.wav"
    _write(path, stereo, sr)
    result = analyze_track(str(path))
    assert result["pauses"] >= 3
    assert result["subCorr"] >= 0.94
    assert result["clipped"] == 0
    # Constructed audio may miss LUFS/evolution gates; the detector itself must run.
    assert "lufs" in result
    report = audit_paths([str(path)])
    assert "tracks" in report

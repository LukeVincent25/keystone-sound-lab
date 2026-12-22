"""Club mastering: sidechain, laser-mono sub, stereo width, LUFS, true peak."""

from __future__ import annotations

import os
import re
import subprocess
import tempfile

import numpy as np
from scipy import signal

from engine.dsp import butter_filter, soft_clip
from engine.external import host_vst_if_present, pedalboard_master


def _sos_split(stereo: np.ndarray, sr: int, cutoff: float, btype: str) -> np.ndarray:
    sos = signal.butter(4, cutoff / (sr * 0.5), btype=btype, output="sos")
    left = signal.sosfilt(sos, stereo[:, 0])
    right = signal.sosfilt(sos, stereo[:, 1])
    return np.stack([left, right], axis=1).astype(np.float32)


def _ms(stereo: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    mid = 0.5 * (stereo[:, 0] + stereo[:, 1])
    side = 0.5 * (stereo[:, 0] - stereo[:, 1])
    return mid.astype(np.float32), side.astype(np.float32)


def _from_ms(mid: np.ndarray, side: np.ndarray) -> np.ndarray:
    return np.stack([mid + side, mid - side], axis=1).astype(np.float32)


def _lp_mono(x: np.ndarray, sr: int, cutoff: float) -> np.ndarray:
    sos = signal.butter(4, cutoff, btype="low", fs=sr, output="sos")
    return signal.sosfiltfilt(sos, x).astype(np.float32)


def force_mono_sub(stereo: np.ndarray, sr: int, cutoff: float = 140.0) -> np.ndarray:
    """Laser-mono the sub by removing low-frequency side energy."""
    mid, side = _ms(stereo)
    side = side - _lp_mono(side, sr, cutoff)
    return _from_ms(mid, side)


def stereo_width_hi(stereo: np.ndarray, sr: int) -> float:
    mid, side = _ms(stereo)
    hi_mid = mid - _lp_mono(mid, sr, 200.0)
    hi_side = side - _lp_mono(side, sr, 200.0)
    return float(np.sqrt(np.mean(hi_side**2)) / (np.sqrt(np.mean(hi_mid**2)) + 1e-12))


def set_high_width(stereo: np.ndarray, sr: int, target: float = 0.42) -> np.ndarray:
    mid, side = _ms(stereo)
    low_side = _lp_mono(side, sr, 200.0)
    hi_side = side - low_side
    hi_mid = mid - _lp_mono(mid, sr, 200.0)
    width = float(np.sqrt(np.mean(hi_side**2)) / (np.sqrt(np.mean(hi_mid**2)) + 1e-12))
    if width < 0.22:
        delay = 28
        delayed = np.concatenate([np.zeros(delay, dtype=np.float32), hi_mid[:-delay]])
        hi_side = hi_side + 0.55 * (hi_mid - delayed)
        width = float(np.sqrt(np.mean(hi_side**2)) / (np.sqrt(np.mean(hi_mid**2)) + 1e-12))
    scale = float(np.clip(target / max(width, 1e-6), 0.7, 3.2))
    hi_side = hi_side * scale
    # Keep club width inside 0.32-0.56 after scaling.
    out = _from_ms(mid, hi_side)
    w = stereo_width_hi(out, sr)
    if w > 0.56:
        hi_side *= 0.50 / max(w, 1e-6)
        out = _from_ms(mid, hi_side)
    return out


def sidechain_duck(mix: np.ndarray, drums: np.ndarray, sr: int, amount: float = 0.42) -> np.ndarray:
    env = np.abs(drums)
    # Fast attack envelope of the drum bus.
    win = max(1, int(0.012 * sr))
    kernel = np.ones(win, dtype=np.float32) / win
    smooth = np.convolve(env, kernel, mode="same")
    peak = np.percentile(smooth, 95) + 1e-9
    duck = 1.0 - amount * np.clip(smooth / peak, 0, 1)
    # Don't duck the drums themselves as hard as the musical bed.
    ducked = mix.copy()
    ducked[:, 0] *= duck
    ducked[:, 1] *= duck
    return ducked.astype(np.float32)


def measure_lufs_tp(path: str) -> tuple[float | None, float | None]:
    cmd = ["ffmpeg", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    proc = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    lufs = tp = None
    for line in proc.stderr.splitlines():
        m_i = re.search(r"I:\s+(-?\d+\.\d+)\s+LUFS", line)
        if m_i:
            lufs = float(m_i.group(1))
        m_p = re.search(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", line)
        if m_p:
            tp = float(m_p.group(1))
    return lufs, tp


def write_wav(path: str, stereo: np.ndarray, sr: int) -> None:
    import soundfile as sf

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    sf.write(path, np.clip(stereo, -1.0, 1.0), sr, subtype="PCM_24")


def encode_mp3(wav_path: str, mp3_path: str) -> None:
    os.makedirs(os.path.dirname(mp3_path) or ".", exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        wav_path,
        "-codec:a",
        "libmp3lame",
        "-b:a",
        "320k",
        mp3_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def true_peak_limit(stereo: np.ndarray, ceiling_db: float = -1.05) -> np.ndarray:
    ceiling = 10 ** (ceiling_db / 20.0)
    peak = float(np.max(np.abs(stereo)) + 1e-12)
    if peak > ceiling:
        stereo = stereo * (ceiling / peak)
    return soft_clip(stereo, ceiling=min(0.99, ceiling * 1.02))


def mix_stems(stems: dict, sr: int) -> np.ndarray:
    drums = stems["drums"]
    bed = stems["sub"] + stems["bass"] * 0.92 + stems["chords"] * 0.78 + stems["lead"] * 0.8 + stems["counter"] * 0.62
    ducked = sidechain_duck(bed, 0.5 * (drums[:, 0] + drums[:, 1]), sr, amount=0.38)
    return (ducked + drums * 0.95).astype(np.float32)


def master_mix(stems: dict, sr: int, target_lufs: float = -10.0) -> np.ndarray:
    mix = mix_stems(stems, sr)
    return master_stereo(mix, sr, target_lufs=target_lufs)


def master_stereo(mix: np.ndarray, sr: int, target_lufs: float = -10.0) -> np.ndarray:
    mix = force_mono_sub(mix, sr, 140.0)
    mix = set_high_width(mix, sr, 0.42)
    mix = host_vst_if_present(mix, sr)
    mix = pedalboard_master(mix, sr)
    mix = force_mono_sub(mix, sr, 140.0)
    mix = true_peak_limit(mix, -1.1)

    with tempfile.TemporaryDirectory(prefix="ks-master-") as tmp:
        wav = os.path.join(tmp, "pre.wav")
        write_wav(wav, mix, sr)
        lufs, tp = measure_lufs_tp(wav)
        if lufs is not None:
            gain_db = target_lufs - lufs
            mix = mix * (10 ** (gain_db / 20.0))
            mix = force_mono_sub(mix, sr, 140.0)
        mix = true_peak_limit(mix, -1.05)
        write_wav(wav, mix, sr)
        lufs, tp = measure_lufs_tp(wav)
        # If limiting pulled loudness down, lift carefully without breaking true peak.
        if lufs is not None and lufs < -10.45:
            mix = mix * (10 ** ((-10.0 - lufs) / 20.0))
            mix = true_peak_limit(mix, -1.05)
        elif lufs is not None and lufs > -8.6:
            mix = mix * (10 ** ((-9.4 - lufs) / 20.0))
            mix = true_peak_limit(mix, -1.05)
        if tp is not None and tp > -1.0:
            mix = true_peak_limit(mix, -1.1)
    return finalize_club_master(mix, sr, target_lufs=target_lufs)


def finalize_club_master(mix: np.ndarray, sr: int, target_lufs: float = -9.8) -> np.ndarray:
    """Last-mile club constraints: width, laser-mono sub, LUFS, true peak."""
    mix = set_high_width(mix, sr, 0.44)
    mix = force_mono_sub(mix, sr, 140.0)
    mix = true_peak_limit(mix, -1.05)
    with tempfile.TemporaryDirectory(prefix="ks-final-") as tmp:
        wav = os.path.join(tmp, "final.wav")
        for _ in range(4):
            write_wav(wav, mix, sr)
            lufs, tp = measure_lufs_tp(wav)
            if lufs is None:
                break
            if -10.25 <= lufs <= -8.8 and (tp is None or tp <= -1.0):
                break
            if lufs < -10.25:
                mix = mix * (10 ** ((target_lufs - lufs) / 20.0))
            elif lufs > -8.7:
                mix = mix * (10 ** ((-9.5 - lufs) / 20.0))
            if tp is not None and tp > -1.0:
                mix = true_peak_limit(mix, -1.1)
            mix = force_mono_sub(mix, sr, 140.0)
            mix = true_peak_limit(mix, -1.05)
    mix = set_high_width(mix, sr, 0.44)
    mix = force_mono_sub(mix, sr, 140.0)
    mix = true_peak_limit(mix, -1.05)
    return mix.astype(np.float32)

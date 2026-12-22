"""Distinct club drum engines — one kit architecture per sound-world rig."""

from __future__ import annotations

import numpy as np

from engine.dsp import butter_filter, env_adsr, midi_hz, noise, osc_sine, tanh_drive


def _place(buf: np.ndarray, sig: np.ndarray, start: int) -> None:
    if start >= len(buf):
        return
    end = min(len(buf), start + len(sig))
    if end > start:
        buf[start:end] += sig[: end - start]


def kick_909(sr: int, punch: float = 1.0, rumble: float = 0.0) -> np.ndarray:
    n = int(0.42 * sr)
    t = np.arange(n) / sr
    freq = 48 + 140 * np.exp(-t * 28)
    body = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 7.5)
    click = noise(n, 9) * np.exp(-t * 90) * 0.35
    sig = tanh_drive((body * 1.3 + click) * punch, 0.35)
    if rumble > 0:
        rum = butter_filter(noise(n, 3), sr, (30, 90), "band") * np.exp(-t * 3.2) * rumble
        sig = sig + rum
    return sig.astype(np.float32)


def kick_dnb(sr: int) -> np.ndarray:
    n = int(0.28 * sr)
    t = np.arange(n) / sr
    freq = 52 + 180 * np.exp(-t * 42)
    body = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 11)
    click = butter_filter(noise(n, 11), sr, 2500, "high") * np.exp(-t * 70) * 0.4
    return tanh_drive(body * 1.4 + click, 0.45).astype(np.float32)


def kick_jungle_sub(sr: int) -> np.ndarray:
    n = int(0.36 * sr)
    t = np.arange(n) / sr
    freq = 42 + 90 * np.exp(-t * 24)
    body = np.sin(2 * np.pi * np.cumsum(freq) / sr) * np.exp(-t * 6.5)
    return (body * 1.25).astype(np.float32)


def snare_909(sr: int, metal: float = 0.2) -> np.ndarray:
    n = int(0.28 * sr)
    t = np.arange(n) / sr
    tone = osc_sine(185, n, sr) * np.exp(-t * 16) * 0.55
    nse = butter_filter(noise(n, 21), sr, 1800, "high") * np.exp(-t * 12)
    metal_n = butter_filter(noise(n, 22), sr, (4000, 9000), "band") * np.exp(-t * 18) * metal
    return (tone + nse * 0.9 + metal_n).astype(np.float32)


def snare_dnb(sr: int) -> np.ndarray:
    n = int(0.22 * sr)
    t = np.arange(n) / sr
    tone = osc_sine(210, n, sr) * np.exp(-t * 22) * 0.4
    nse = butter_filter(noise(n, 31), sr, 2200, "high") * np.exp(-t * 18)
    crack = butter_filter(noise(n, 32), sr, 5000, "high") * np.exp(-t * 40) * 0.5
    return tanh_drive(tone + nse + crack, 0.3).astype(np.float32)


def hat(sr: int, open_: bool = False, metallic: float = 0.4) -> np.ndarray:
    n = int((0.22 if open_ else 0.06) * sr)
    t = np.arange(n) / sr
    nse = butter_filter(noise(n, 41 if open_ else 42), sr, 7000, "high")
    metal = np.sin(2 * np.pi * 8450 * t) * 0.15 * metallic + np.sin(2 * np.pi * 6230 * t) * 0.1
    decay = 8 if open_ else 38
    return ((nse * 0.7 + metal) * np.exp(-t * decay)).astype(np.float32)


def rim(sr: int) -> np.ndarray:
    n = int(0.05 * sr)
    t = np.arange(n) / sr
    return (osc_sine(820, n, sr) * np.exp(-t * 50) * 0.5 + noise(n, 51) * np.exp(-t * 70) * 0.2).astype(np.float32)


def clap(sr: int) -> np.ndarray:
    n = int(0.24 * sr)
    t = np.arange(n) / sr
    nse = butter_filter(noise(n, 61), sr, 1200, "high")
    env = np.exp(-t * 14) + 0.6 * np.exp(-np.maximum(0, t - 0.012) * 18) + 0.4 * np.exp(-np.maximum(0, t - 0.024) * 20)
    return (nse * env * 0.7).astype(np.float32)


def shaker(sr: int) -> np.ndarray:
    n = int(0.08 * sr)
    t = np.arange(n) / sr
    return (butter_filter(noise(n, 71), sr, 5000, "high") * np.exp(-t * 28) * 0.35).astype(np.float32)


def metal_hit(sr: int) -> np.ndarray:
    n = int(0.35 * sr)
    t = np.arange(n) / sr
    freqs = (347, 521, 778, 1103, 1489)
    sig = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (6 + i)) for i, f in enumerate(freqs))
    return (sig * 0.18).astype(np.float32)


def amen_slice(sr: int, kind: int) -> np.ndarray:
    """Synthetic sliced-break transient used by the jungle engine."""
    n = int(0.18 * sr)
    t = np.arange(n) / sr

    def _fit(sig: np.ndarray) -> np.ndarray:
        if len(sig) >= n:
            return sig[:n]
        return np.pad(sig, (0, n - len(sig)))

    if kind % 3 == 0:
        sig = _fit(kick_jungle_sub(sr)) * 0.8 + _fit(snare_dnb(sr)) * 0.35
    elif kind % 3 == 1:
        sig = _fit(snare_dnb(sr)) * 0.9 + _fit(hat(sr, False, 0.8))
    else:
        sig = _fit(hat(sr, True, 0.7)) * 0.8 + _fit(rim(sr)) * 0.4
    return (sig * np.exp(-t * 2.5)).astype(np.float32)


KIT_FUNCS = {
    "acid_techno": {
        36: lambda sr: kick_909(sr, 1.15, rumble=0.55),
        38: lambda sr: snare_909(sr, 0.45),
        39: clap,
        37: rim,
        42: lambda sr: hat(sr, False, 0.7),
        46: lambda sr: hat(sr, True, 0.85),
        49: lambda sr: metal_hit(sr),
    },
    "jumpup_dnb": {
        36: kick_dnb,
        38: snare_dnb,
        37: rim,
        42: lambda sr: hat(sr, False, 0.35),
        46: lambda sr: hat(sr, True, 0.4),
        49: lambda sr: hat(sr, True, 0.5),
    },
    "color_bass": {
        36: lambda sr: kick_909(sr, 1.25, rumble=0.2),
        38: lambda sr: snare_909(sr, 0.15),
        39: clap,
        37: rim,
        42: lambda sr: hat(sr, False, 0.25),
        46: lambda sr: hat(sr, True, 0.3),
    },
    "tech_house": {
        36: lambda sr: kick_909(sr, 1.05, rumble=0.12),
        38: lambda sr: snare_909(sr, 0.1),
        39: clap,
        37: rim,
        42: lambda sr: hat(sr, False, 0.2),
        46: lambda sr: hat(sr, True, 0.25),
        70: shaker,
    },
    "hyper_trance": {
        36: lambda sr: kick_909(sr, 1.2, rumble=0.08),
        38: lambda sr: snare_909(sr, 0.2),
        39: clap,
        37: rim,
        42: lambda sr: hat(sr, False, 0.3),
        46: lambda sr: hat(sr, True, 0.35),
    },
    "jungle_reese": {
        36: kick_jungle_sub,
        38: snare_dnb,
        37: rim,
        42: lambda sr: hat(sr, False, 0.55),
        46: lambda sr: hat(sr, True, 0.6),
        39: clap,
    },
}


def render_drums(notes, n: int, sr: int, bpm: float, rig: str) -> np.ndarray:
    buf = np.zeros(n, dtype=np.float32)
    kit = KIT_FUNCS.get(rig, KIT_FUNCS["tech_house"])
    cache = {}
    spb = 60.0 / bpm
    extra_latin = rig == "tech_house"
    extra_jungle = rig == "jungle_reese"
    for i, note in enumerate(notes):
        start = int(round(note.beat * spb * sr))
        key = note.pitch if note.pitch in kit else 42
        if extra_jungle and note.pitch in (38, 42, 46):
            sig = amen_slice(sr, i + note.pitch)
        else:
            if key not in cache:
                cache[key] = kit[key](sr)
            sig = cache[key]
        gain = (note.vel / 127.0) * 0.95
        _place(buf, sig * gain, start)
        if extra_latin and note.pitch == 42 and (i % 3 == 0):
            if 70 not in cache:
                cache[70] = shaker(sr)
            _place(buf, cache[70] * gain * 0.55, start + int(0.03 * sr))
        if rig == "acid_techno" and note.pitch == 38 and i % 8 == 0:
            _place(buf, metal_hit(sr) * 0.35, start)
    peak = np.max(np.abs(buf)) + 1e-9
    if peak > 1.0:
        buf *= 0.95 / peak
    return buf

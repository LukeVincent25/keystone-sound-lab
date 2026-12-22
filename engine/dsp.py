"""High-resolution modular oscillators, filters, and nonlinear processors."""

from __future__ import annotations

import numpy as np
from scipy import signal

SR_DEFAULT = 44100


def midi_hz(pitch: float) -> float:
    return 440.0 * (2.0 ** ((pitch - 69.0) / 12.0))


def time_vector(n: int, sr: int) -> np.ndarray:
    return np.arange(n, dtype=np.float32) / float(sr)


def env_adsr(n: int, sr: int, attack: float, decay: float, sustain: float, release: float, hold: float | None = None) -> np.ndarray:
    env = np.zeros(n, dtype=np.float32)
    a = max(1, int(attack * sr))
    d = max(1, int(decay * sr))
    r = max(1, int(release * sr))
    hold_n = n - r if hold is None else min(n, int(hold * sr))
    hold_n = max(a + d, min(n, hold_n))
    i = 0
    a_end = min(n, a)
    env[i:a_end] = np.linspace(0.0, 1.0, a_end - i, dtype=np.float32)
    i = a_end
    d_end = min(n, i + d)
    if d_end > i:
        env[i:d_end] = np.linspace(1.0, sustain, d_end - i, dtype=np.float32)
    i = d_end
    s_end = min(n, hold_n)
    if s_end > i:
        env[i:s_end] = sustain
    if n > s_end:
        env[s_end:] = np.linspace(env[s_end - 1] if s_end else sustain, 0.0, n - s_end, dtype=np.float32)
    return env


def osc_sine(freq, n: int, sr: int, phase: float = 0.0) -> np.ndarray:
    t = time_vector(n, sr)
    if np.isscalar(freq):
        return np.sin(2 * np.pi * float(freq) * t + phase).astype(np.float32)
    ph = phase + 2 * np.pi * np.cumsum(np.asarray(freq, dtype=np.float32)) / sr
    return np.sin(ph).astype(np.float32)


def osc_saw(freq, n: int, sr: int) -> np.ndarray:
    t = time_vector(n, sr)
    if np.isscalar(freq):
        return (2.0 * ((float(freq) * t) % 1.0) - 1.0).astype(np.float32)
    ph = np.cumsum(np.asarray(freq, dtype=np.float32)) / sr
    return (2.0 * (ph % 1.0) - 1.0).astype(np.float32)


def osc_square(freq, n: int, sr: int, pw: float = 0.5) -> np.ndarray:
    t = time_vector(n, sr)
    if np.isscalar(freq):
        ph = (float(freq) * t) % 1.0
    else:
        ph = np.cumsum(np.asarray(freq, dtype=np.float32)) / sr % 1.0
    return np.where(ph < pw, 1.0, -1.0).astype(np.float32)


def osc_triangle(freq, n: int, sr: int) -> np.ndarray:
    saw = osc_saw(freq, n, sr)
    return (2.0 * np.abs(saw) - 1.0).astype(np.float32)


def wavetable_morph(freq, n: int, sr: int, morph: np.ndarray | float) -> np.ndarray:
    sine = osc_sine(freq, n, sr)
    saw = osc_saw(freq, n, sr)
    square = osc_square(freq, n, sr, 0.38)
    folded = np.sin(np.pi * saw * 1.7)
    if np.isscalar(morph):
        m = float(morph)
        a = np.clip(m * 3.0, 0, 1)
        b = np.clip(m * 3.0 - 1.0, 0, 1)
        c = np.clip(m * 3.0 - 2.0, 0, 1)
        return ((1 - a) * sine + (a - b) * saw + (b - c) * square + c * folded).astype(np.float32)
    m = np.clip(np.asarray(morph, dtype=np.float32), 0, 1)
    a = np.clip(m * 3.0, 0, 1)
    b = np.clip(m * 3.0 - 1.0, 0, 1)
    c = np.clip(m * 3.0 - 2.0, 0, 1)
    return ((1 - a) * sine + (a - b) * saw + (b - c) * square + c * folded).astype(np.float32)


def fm_2op(freq, n: int, sr: int, ratio: float, index) -> np.ndarray:
    t = time_vector(n, sr)
    car_f = float(freq) if np.isscalar(freq) else np.asarray(freq, dtype=np.float32)
    mod = osc_sine(car_f * ratio if np.isscalar(car_f) else car_f * ratio, n, sr)
    idx = float(index) if np.isscalar(index) else np.asarray(index, dtype=np.float32)
    if np.isscalar(car_f):
        phase = 2 * np.pi * car_f * t + idx * mod
        return np.sin(phase).astype(np.float32)
    phase = 2 * np.pi * np.cumsum(car_f) / sr + idx * mod
    return np.sin(phase).astype(np.float32)


def fm_4op(freq: float, n: int, sr: int, index, ratios=(1.0, 2.0, 3.01, 0.5)) -> np.ndarray:
    t = time_vector(n, sr)
    idx = float(index) if np.isscalar(index) else np.asarray(index, dtype=np.float32)
    op4 = np.sin(2 * np.pi * freq * ratios[3] * t)
    op3 = np.sin(2 * np.pi * freq * ratios[2] * t + (0.6 + 0.8 * idx) * op4)
    op2 = np.sin(2 * np.pi * freq * ratios[1] * t + (0.9 + 1.4 * idx) * op3)
    op1 = np.sin(2 * np.pi * freq * ratios[0] * t + (1.2 + 2.2 * idx) * op2)
    return op1.astype(np.float32)


def noise(n: int, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.uniform(-1.0, 1.0, n).astype(np.float32)


def tanh_drive(x: np.ndarray, drive) -> np.ndarray:
    d = 1.0 + 6.0 * (float(drive) if np.isscalar(drive) else np.asarray(drive, dtype=np.float32))
    return np.tanh(x * d).astype(np.float32)


def wavefold(x: np.ndarray, amount) -> np.ndarray:
    a = 1.0 + 4.0 * (float(amount) if np.isscalar(amount) else np.asarray(amount, dtype=np.float32))
    return np.sin(x * a * np.pi * 0.5).astype(np.float32)


def one_pole_lp(x: np.ndarray, cutoff, sr: int) -> np.ndarray:
    if np.isscalar(cutoff):
        c = float(np.clip(cutoff, 20.0, sr * 0.45))
        a = np.exp(-2 * np.pi * c / sr)
        return signal.lfilter([1 - a], [1, -a], x).astype(np.float32)
    y = np.empty_like(x)
    z = 0.0
    block = 64
    cutoff = np.asarray(cutoff, dtype=np.float32)
    for i in range(0, len(x), block):
        sl = slice(i, min(len(x), i + block))
        c = float(np.clip(np.mean(cutoff[sl]), 20.0, sr * 0.45))
        a = np.exp(-2 * np.pi * c / sr)
        out, zf = signal.lfilter([1 - a], [1, -a], x[sl], zi=[z])
        y[sl] = out
        z = float(zf[0])
    return y.astype(np.float32)


def resonant_lp(x: np.ndarray, cutoff, res, sr: int) -> np.ndarray:
    """Time-varying Chamberlin-style SVF processed in short blocks."""
    y = np.empty_like(x)
    lp = bp = 0.0
    block = 48
    cutoff_arr = np.full(len(x), float(cutoff), dtype=np.float32) if np.isscalar(cutoff) else np.asarray(cutoff, dtype=np.float32)
    res_arr = np.full(len(x), float(res), dtype=np.float32) if np.isscalar(res) else np.asarray(res, dtype=np.float32)
    for i in range(0, len(x), block):
        sl = slice(i, min(len(x), i + block))
        fc = float(np.clip(np.mean(cutoff_arr[sl]), 30.0, sr * 0.42))
        q = float(np.clip(0.15 + 0.82 * np.mean(res_arr[sl]), 0.12, 0.97))
        f = 2.0 * np.sin(np.pi * fc / sr)
        f = min(f, 0.95)
        chunk = x[sl]
        out = np.empty_like(chunk)
        for k, sample in enumerate(chunk):
            lp = lp + f * bp
            hp = sample - lp - q * bp
            bp = bp + f * hp
            out[k] = lp
        y[sl] = out
    peak = np.max(np.abs(y)) + 1e-9
    if peak > 1.8:
        y *= 1.8 / peak
    return y.astype(np.float32)


def resonant_lp_fast(x: np.ndarray, cutoff, res, sr: int) -> np.ndarray:
    """Faster biquad morphing low-pass with block-rate coefficient updates."""
    y = np.empty_like(x)
    zi = np.zeros(2, dtype=np.float64)
    block = 64
    cutoff_arr = np.full(len(x), float(cutoff), dtype=np.float32) if np.isscalar(cutoff) else np.asarray(cutoff, dtype=np.float32)
    res_arr = np.full(len(x), float(res), dtype=np.float32) if np.isscalar(res) else np.asarray(res, dtype=np.float32)
    nyq = sr * 0.5
    for i in range(0, len(x), block):
        sl = slice(i, min(len(x), i + block))
        fc = float(np.clip(np.mean(cutoff_arr[sl]), 40.0, nyq * 0.9))
        q = float(np.clip(0.55 + 8.5 * np.mean(res_arr[sl]), 0.5, 12.0))
        b, a = signal.iirpeak(fc / nyq, q) if fc < nyq * 0.85 else ([1.0, 0.0, 0.0], [1.0, 0.0, 0.0])
        # Blend a resonant peak into a lowpass so cutoff sweeps remain musical.
        bl, al = signal.butter(2, fc / nyq, btype="low")
        mixed_b = 0.72 * np.array(bl) + 0.28 * np.pad(np.array(b), (0, max(0, len(bl) - len(b))))[: len(bl)]
        mixed_a = al
        out, zi = signal.lfilter(mixed_b, mixed_a, x[sl], zi=zi[:2] if len(zi) >= 2 else np.zeros(2))
        y[sl] = out
        if len(zi) < 2:
            zi = np.pad(zi, (0, 2 - len(zi)))
    return y.astype(np.float32)


def butter_filter(x: np.ndarray, sr: int, cutoff, btype: str = "low", order: int = 2) -> np.ndarray:
    nyq = sr * 0.5
    if isinstance(cutoff, (tuple, list)):
        wn = [float(c) / nyq for c in cutoff]
    else:
        wn = float(cutoff) / nyq
    sos = signal.butter(order, wn, btype=btype, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def comb_resonator(x: np.ndarray, freq: float, feedback, sr: int) -> np.ndarray:
    delay = max(2, int(sr / max(40.0, freq)))
    y = np.array(x, dtype=np.float32, copy=True)
    fb = 0.25 + 0.7 * (float(feedback) if np.isscalar(feedback) else np.asarray(feedback, dtype=np.float32))
    if np.isscalar(fb):
        for i in range(delay, len(y)):
            y[i] += float(fb) * y[i - delay]
    else:
        for i in range(delay, len(y)):
            y[i] += float(fb[i]) * y[i - delay]
    peak = np.max(np.abs(y)) + 1e-9
    return (y / peak * 0.9).astype(np.float32)


def stereo_spread(mono: np.ndarray, width) -> np.ndarray:
    n = len(mono)
    delay = 18
    delayed = np.concatenate([np.zeros(delay, dtype=np.float32), mono[:-delay]])
    w = float(width) if np.isscalar(width) else np.asarray(width, dtype=np.float32)
    left = mono * (1.0 - 0.15 * w) + delayed * (0.35 * w)
    right = mono * (1.0 - 0.15 * w) - delayed * (0.35 * w)
    return np.stack([left, right], axis=1).astype(np.float32)


def pan_stereo(mono: np.ndarray, pan: float) -> np.ndarray:
    pan = float(np.clip(pan, -1.0, 1.0))
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    return np.stack([mono * l, mono * r], axis=1).astype(np.float32)


def mix_at(buf: np.ndarray, sig: np.ndarray, start: int) -> None:
    if start >= len(buf) or start < 0:
        return
    end = min(len(buf), start + len(sig))
    buf[start:end] += sig[: end - start]


def soft_clip(x: np.ndarray, ceiling: float = 0.98) -> np.ndarray:
    return (np.tanh(x / ceiling) * ceiling).astype(np.float32)

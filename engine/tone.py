"""Rig-specific spectral tilt so catalog tracks stay timbrally distinct."""

from __future__ import annotations

import numpy as np
from scipy import signal


def _peak(stereo: np.ndarray, sr: int, freq: float, gain_db: float, q: float = 0.9) -> np.ndarray:
    if abs(gain_db) < 0.05:
        return stereo
    w0 = freq / (sr * 0.5)
    b, a = signal.iirpeak(w0, q)
    # Convert a unity peak into a gain bump/cut around the band.
    wet = np.stack([signal.lfilter(b, a, stereo[:, 0]), signal.lfilter(b, a, stereo[:, 1])], axis=1)
    amt = 10 ** (gain_db / 20.0) - 1.0
    return (stereo + amt * wet).astype(np.float32)


def _shelf_high(stereo: np.ndarray, sr: int, freq: float, gain_db: float) -> np.ndarray:
    sos = signal.butter(2, freq, btype="high", fs=sr, output="sos")
    air = np.stack([signal.sosfilt(sos, stereo[:, 0]), signal.sosfilt(sos, stereo[:, 1])], axis=1)
    amt = 10 ** (gain_db / 20.0) - 1.0
    return (stereo + amt * air).astype(np.float32)


RIG_TILT = {
    "acid_techno": [("peak", 1800, 2.4), ("peak", 3200, 1.8), ("air", 7000, 1.2)],
    "jumpup_dnb": [("peak", 250, 1.6), ("peak", 2800, 2.6), ("air", 8000, 1.5)],
    "color_bass": [("peak", 180, 3.2), ("peak", 520, 2.8), ("air", 6500, -2.4)],
    "tech_house": [("peak", 140, 1.4), ("peak", 900, 2.2), ("air", 9000, -1.2)],
    "hyper_trance": [("peak", 400, -1.8), ("peak", 3500, 2.0), ("air", 7500, 3.4)],
    "jungle_reese": [("peak", 90, 2.0), ("peak", 700, 1.5), ("air", 5000, -1.6)],
    "piano_liquid_dnb": [("peak", 2800, 2.8), ("air", 7000, 2.2), ("peak", 180, -1.4)],
    "fm_cyberfunk_slap": [("peak", 900, 3.0), ("peak", 2200, 2.2), ("air", 8000, -1.5)],
    "hyper_trance_festival": [("peak", 400, -1.8), ("peak", 3500, 2.0), ("air", 7500, 3.4)],
    "chrome_relay_funk": [("peak", 700, 2.4), ("peak", 1800, 1.6), ("air", 6500, -1.0)],
    "prism_piano_trance": [("peak", 500, -1.2), ("peak", 4200, 2.4), ("air", 8500, 2.8)],
    "blackout_piano_dnb": [("peak", 2500, 2.2), ("air", 7500, 1.8), ("peak", 160, -1.0)],
    "kinetix_fm_house": [("peak", 1100, 2.6), ("peak", 2400, 1.4), ("air", 9000, -1.2)],
    "volt_funk_r2": [("peak", 900, 3.0), ("peak", 2200, 2.0), ("air", 8000, -1.4)],
    "chrome_slap": [("peak", 500, 2.2), ("peak", 1600, 2.6), ("air", 7000, -0.8)],
    "static_groove": [("peak", 300, 1.8), ("peak", 1200, 2.4), ("air", 6000, -1.6)],
    "circuit_breaker": [("peak", 1800, 2.8), ("peak", 4200, 1.6), ("air", 9000, 1.2)],
    "aurelia_trance": [("peak", 350, -1.4), ("peak", 2800, 2.2), ("air", 8000, 3.0)],
    "solar_flare": [("peak", 700, -1.0), ("peak", 4500, 2.6), ("air", 10000, 2.4)],
    "midnight_ascent": [("peak", 1200, 1.4), ("peak", 5200, 2.8), ("air", 7500, 1.6)],
    "ivory_current": [("peak", 2400, 2.6), ("air", 7000, 2.4), ("peak", 180, -1.2)],
    "glass_harbor": [("peak", 800, 1.8), ("peak", 3200, 2.0), ("air", 6500, 1.0)],
    "lantern_breaks": [("peak", 200, 1.2), ("peak", 1800, 2.2), ("air", 5500, -0.6)],
}


def apply_rig_tone(stereo: np.ndarray, sr: int, rig: str) -> np.ndarray:
    out = stereo.astype(np.float32)
    for kind, freq, gain in RIG_TILT.get(rig, []):
        if kind == "peak":
            out = _peak(out, sr, freq, gain)
        else:
            out = _shelf_high(out, sr, freq, gain)
    return out

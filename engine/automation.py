"""Time-varying CC automation curves used by every synth rig."""

from __future__ import annotations

from typing import Iterable, List, Sequence

import numpy as np

from engine.midi_io import CCEvent


def cc_curve(events: Sequence[CCEvent], cc: int, n: int, sr: int, bpm: float, default: float) -> np.ndarray:
    pts = [(e.beat, e.val / 127.0) for e in events if e.cc == cc]
    if not pts:
        return np.full(n, default, dtype=np.float32)
    pts.sort()
    beats = np.array([p[0] for p in pts], dtype=np.float64)
    vals = np.array([p[1] for p in pts], dtype=np.float64)
    t = np.arange(n, dtype=np.float64) / sr
    beat_t = t * (bpm / 60.0)
    curve = np.interp(beat_t, beats, vals, left=vals[0], right=vals[-1])
    return curve.astype(np.float32)


def gate_from_ccs(events: Sequence[CCEvent], cc: int, n: int, sr: int, bpm: float) -> np.ndarray:
    return cc_curve(events, cc, n, sr, bpm, 0.0)


def pause_mask(pauses: Iterable[dict], n: int, sr: int, bpm: float, fade_ms: float = 8.0) -> np.ndarray:
    mask = np.ones(n, dtype=np.float32)
    fade = max(1, int(sr * fade_ms / 1000.0))
    spb = 60.0 / bpm
    for pause in pauses:
        start = int(round(float(pause["start_beat"]) * spb * sr))
        dur = int(round(float(pause["dur_beats"]) * spb * sr))
        end = min(n, start + dur)
        start = max(0, start)
        if end <= start:
            continue
        mask[start:end] = 0.0
        a0 = max(0, start - fade)
        if start > a0:
            mask[a0:start] *= np.linspace(1.0, 0.0, start - a0, dtype=np.float32)
        b1 = min(n, end + fade)
        if b1 > end:
            mask[end:b1] *= np.linspace(0.0, 1.0, b1 - end, dtype=np.float32)
    return mask


def section_energy_curve(sections: List[dict], n: int, sr: int, bpm: float) -> np.ndarray:
    curve = np.zeros(n, dtype=np.float32)
    bar = 0
    spb = 60.0 / bpm
    for sec in sections:
        start = int(bar * 4 * spb * sr)
        bar += int(sec["bars"])
        end = min(n, int(bar * 4 * spb * sr))
        if end > start:
            curve[start:end] = float(sec.get("energy", 0.7))
    if curve.max() == 0:
        curve[:] = 0.7
    return curve

"""Salamander Grand Piano v3 sampler (CC BY 3.0, Alexander Holm)."""

from __future__ import annotations

import os
import re

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from engine.midi_io import NoteEvent
from engine.sample_paths import salamander_root

SR = 48000
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def _midi(name: str) -> int:
    match = re.match(r"([A-G])(#?)(-?\d)$", name)
    if not match:
        raise ValueError(name)
    return 12 * (int(match.group(3)) + 1) + NOTE[match.group(1)] + (1 if match.group(2) else 0)


class Salamander:
    def __init__(self, root: str | None = None, sr: int = SR):
        self.root = root or salamander_root()
        self.sr = sr
        self.layers: dict[int, dict[int, str]] = {}
        for fn in os.listdir(self.root):
            match = re.match(r"([A-G]#?-?\d)v(\d+)\.flac$", fn)
            if not match:
                continue
            self.layers.setdefault(int(match.group(2)), {})[_midi(match.group(1))] = os.path.join(self.root, fn)
        if not self.layers:
            raise FileNotFoundError(f"No Salamander note samples in {self.root}")
        self.vels = sorted(self.layers)
        self.cache: dict[str, np.ndarray] = {}

    def _load(self, path: str) -> np.ndarray:
        if path not in self.cache:
            audio, sr = sf.read(path, always_2d=True)
            if sr != self.sr:
                audio = resample_poly(audio, self.sr, sr, axis=0)
            if audio.shape[1] == 1:
                audio = np.repeat(audio, 2, axis=1)
            self.cache[path] = audio.astype(np.float32)
        return self.cache[path]

    def note(self, midi: int, velocity: int = 90, dur: float = 1.0, release: float = 0.35) -> np.ndarray:
        target = 1 + (velocity / 127.0) * (max(self.vels) - 1)
        layer = min(self.vels, key=lambda v: abs(v - target))
        roots = self.layers[layer]
        root = min(roots, key=lambda r: abs(r - midi))
        audio = self._load(roots[root])
        ratio = 2 ** ((midi - root) / 12.0)
        n_out = int((dur + release) * self.sr)
        idx = np.arange(n_out) * ratio
        idx = idx[idx < len(audio) - 1]
        i0 = idx.astype(int)
        frac = (idx - i0)[:, None]
        out = audio[i0] * (1 - frac) + audio[i0 + 1] * frac
        t = np.arange(len(out)) / self.sr
        env = np.ones(len(out))
        rel = t > dur
        env[rel] = np.exp(-(t[rel] - dur) / max(release / 4.0, 1e-3))
        gain = 0.35 + 0.65 * (velocity / 127.0)
        return (out * env[:, None] * gain).astype(np.float32)


def render_salamander_stem(notes: list[NoteEvent], duration: float, bpm: float, sr: int = SR) -> np.ndarray:
    piano = Salamander(sr=sr)
    buf = np.zeros((int(round(duration * sr)), 2), dtype=np.float32)
    spb = 60.0 / bpm
    for note in notes:
        start = note.beat * spb
        dur = max(0.05, note.dur * spb)
        if start >= duration:
            continue
        audio = piano.note(int(note.pitch), int(note.vel), dur)
        s = int(start * sr)
        e = min(len(buf), s + len(audio))
        if e > s:
            buf[s:e] += audio[: e - s]
    peak = float(np.max(np.abs(buf))) + 1e-9
    if peak > 0.95:
        buf *= 0.95 / peak
    return buf

"""FluidSynth stem renderer for acoustic/physical GM programs and drum kits."""

from __future__ import annotations

import os
import struct
import subprocess
import tempfile

import numpy as np
import soundfile as sf

from engine.midi_io import NoteEvent
from engine.paths import soundfont_path


def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _write_midi(path: str, bpm: float, notes: list[NoteEvent], program: int | None, channel: int) -> None:
    ppq = 480
    tempo_us = int(round(60_000_000 / bpm))
    t0 = bytearray()
    t0 += _vlq(0) + b"\xFF\x51\x03" + tempo_us.to_bytes(3, "big")
    t0 += _vlq(0) + b"\xFF\x2F\x00"
    events = []
    if program is not None:
        events.append((0, 0, bytes([0xC0 | (channel & 0x0F), program & 0x7F])))
    for note in notes:
        t_on = max(0, int(round(note.beat * ppq)))
        t_off = max(t_on + 1, int(round((note.beat + note.dur) * ppq)))
        events.append((t_on, 2, bytes([0x90 | channel, note.pitch & 0x7F, max(1, min(127, int(note.vel)))])))
        events.append((t_off, 1, bytes([0x80 | channel, note.pitch & 0x7F, 0])))
    events.sort(key=lambda e: (e[0], e[1]))
    body = bytearray()
    last = 0
    for tick, _, msg in events:
        body += _vlq(tick - last) + msg
        last = tick
    body += _vlq(0) + b"\xFF\x2F\x00"
    chunks = [
        b"MTrk" + struct.pack(">I", len(t0)) + bytes(t0),
        b"MTrk" + struct.pack(">I", len(body)) + bytes(body),
    ]
    with open(path, "wb") as fh:
        fh.write(b"MThd" + struct.pack(">IHHH", 6, 1, 2, ppq))
        for chunk in chunks:
            fh.write(chunk)


def render_fluid_stem(
    notes: list[NoteEvent],
    bpm: float,
    duration: float,
    sr: int = 48000,
    program: int | None = 0,
    drums: bool = False,
) -> np.ndarray:
    sf2 = soundfont_path()
    if not sf2:
        raise FileNotFoundError("No SF2 soundfont found")
    channel = 9 if drums else 0
    with tempfile.TemporaryDirectory(prefix="ks-fluid-") as tmp:
        mid = os.path.join(tmp, "stem.mid")
        wav = os.path.join(tmp, "stem.wav")
        _write_midi(mid, bpm, notes, None if drums else program, channel)
        proc = subprocess.run(
            ["fluidsynth", "-ni", "-g", "0.8", "-r", str(sr), "-F", wav, sf2, mid],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode != 0 or not os.path.isfile(wav):
            raise RuntimeError(f"FluidSynth render failed: {proc.stderr[-300:]}")
        audio, file_sr = sf.read(wav, dtype="float32", always_2d=True)
        if file_sr != sr:
            raise RuntimeError(f"FluidSynth sample rate {file_sr} != {sr}")
    n = int(round(duration * sr))
    out = np.zeros((n, 2), dtype=np.float32)
    m = min(n, len(audio))
    out[:m] = audio[:m, :2]
    return out

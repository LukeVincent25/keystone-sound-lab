"""Optional FluidSynth + SF2 acoustic/physical-model layer."""

from __future__ import annotations

import os
import struct
import subprocess
import tempfile
from typing import Iterable, List, Sequence

import numpy as np

from engine.detect import find_soundfont
from engine.midi_io import NoteEvent


def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def write_program_midi(path: str, bpm: float, notes: Sequence[NoteEvent], program: int, channel: int = 0) -> None:
    ppq = 480
    tempo_us = int(round(60_000_000 / bpm))
    t0 = bytearray()
    t0 += _vlq(0) + b"\xFF\x51\x03" + tempo_us.to_bytes(3, "big")
    t0 += _vlq(0) + b"\xFF\x2F\x00"
    events = [(0, 0, bytes([0xC0 | (channel & 0x0F), program & 0x7F]))]
    for note in notes:
        t_on = max(0, int(round(note.beat * ppq)))
        t_off = max(t_on + 1, int(round((note.beat + note.dur) * ppq)))
        events.append((t_on, 2, bytes([0x90 | channel, note.pitch & 0x7F, max(1, min(127, note.vel))])))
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
    header = b"MThd" + struct.pack(">IHHH", 6, 1, 2, ppq)
    with open(path, "wb") as fh:
        fh.write(header)
        for chunk in chunks:
            fh.write(chunk)


def render_sf2(notes: Sequence[NoteEvent], bpm: float, duration_sec: float, sr: int, program: int) -> np.ndarray | None:
    sf2 = find_soundfont()
    if not sf2 or not notes:
        return None
    try:
        import soundfile as sf
    except Exception:
        return None
    with tempfile.TemporaryDirectory(prefix="ks-sf2-") as tmp:
        mid = os.path.join(tmp, "layer.mid")
        wav = os.path.join(tmp, "layer.wav")
        write_program_midi(mid, bpm, notes, program)
        cmd = [
            "fluidsynth",
            "-ni",
            "-g",
            "0.6",
            "-r",
            str(sr),
            "-F",
            wav,
            sf2,
            mid,
        ]
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0 or not os.path.isfile(wav):
            return None
        audio, file_sr = sf.read(wav, always_2d=True)
        if file_sr != sr:
            return None
        n = int(duration_sec * sr)
        if audio.shape[1] == 1:
            audio = np.repeat(audio, 2, axis=1)
        out = np.zeros((n, 2), dtype=np.float32)
        m = min(n, len(audio))
        out[:m] = audio[:m, :2]
        return out

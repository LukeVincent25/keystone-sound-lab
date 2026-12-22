"""Type-1 Standard MIDI File reader for the 6-track Keystone contract."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class NoteEvent:
    beat: float
    dur: float
    pitch: int
    vel: int
    channel: int


@dataclass
class CCEvent:
    beat: float
    cc: int
    val: int
    channel: int


@dataclass
class MidiTrack:
    name: str
    notes: List[NoteEvent] = field(default_factory=list)
    ccs: List[CCEvent] = field(default_factory=list)


@dataclass
class MidiSong:
    ppq: int
    bpm: float
    tracks: List[MidiTrack]


def _read_vlq(data: bytes, i: int) -> Tuple[int, int]:
    value = 0
    while True:
        b = data[i]
        i += 1
        value = (value << 7) | (b & 0x7F)
        if b < 0x80:
            return value, i


def parse_smf(path: str) -> MidiSong:
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:4] != b"MThd":
        raise ValueError(f"Not a MIDI file: {path}")
    header_len, fmt, ntrks, ppq = struct.unpack(">IHHH", data[4:14])
    if ppq <= 0:
        raise ValueError("SMPTE MIDI timing is not supported")
    i = 8 + header_len
    tracks: List[MidiTrack] = []
    bpm = 120.0
    for _ in range(ntrks):
        if data[i : i + 4] != b"MTrk":
            raise ValueError("Corrupt MIDI track header")
        length = struct.unpack(">I", data[i + 4 : i + 8])[0]
        body = data[i + 8 : i + 8 + length]
        i += 8 + length
        track, tempo = _parse_track(body, ppq)
        if tempo:
            bpm = tempo
        tracks.append(track)
    return MidiSong(ppq=ppq, bpm=bpm, tracks=tracks)


def _parse_track(body: bytes, ppq: int) -> Tuple[MidiTrack, float | None]:
    i = 0
    tick = 0
    running = 0
    name = ""
    tempo_bpm = None
    ons: Dict[Tuple[int, int], List[Tuple[int, int]]] = {}
    notes: List[NoteEvent] = []
    ccs: List[CCEvent] = []
    while i < len(body):
        delta, i = _read_vlq(body, i)
        tick += delta
        status = body[i]
        if status == 0xFF:
            i += 1
            meta = body[i]
            i += 1
            ln, i = _read_vlq(body, i)
            payload = body[i : i + ln]
            i += ln
            if meta == 0x2F:
                break
            if meta == 0x03:
                name = payload.decode("ascii", "ignore")
            elif meta == 0x51 and ln == 3:
                us = int.from_bytes(payload, "big")
                if us:
                    tempo_bpm = 60_000_000 / us
            continue
        if status in (0xF0, 0xF7):
            i += 1
            ln, i = _read_vlq(body, i)
            i += ln
            continue
        if status & 0x80:
            running = status
            i += 1
        else:
            status = running
        kind = status & 0xF0
        ch = status & 0x0F
        if kind in (0xC0, 0xD0):
            i += 1
            continue
        a = body[i]
        b = body[i + 1]
        i += 2
        beat = tick / ppq
        if kind == 0x90 and b > 0:
            ons.setdefault((ch, a), []).append((tick, b))
        elif kind in (0x80, 0x90):
            stack = ons.get((ch, a))
            if stack:
                t_on, vel = stack.pop(0)
                notes.append(
                    NoteEvent(
                        beat=t_on / ppq,
                        dur=max(1, tick - t_on) / ppq,
                        pitch=a,
                        vel=vel,
                        channel=ch,
                    )
                )
        elif kind == 0xB0:
            ccs.append(CCEvent(beat=beat, cc=a, val=b, channel=ch))
    notes.sort(key=lambda n: (n.beat, n.pitch))
    ccs.sort(key=lambda c: c.beat)
    return MidiTrack(name=name, notes=notes, ccs=ccs), tempo_bpm


def song_by_name(song: MidiSong) -> Dict[str, MidiTrack]:
    named = {t.name: t for t in song.tracks if t.name}
    return named

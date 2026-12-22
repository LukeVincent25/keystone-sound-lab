#!/usr/bin/env python3
"""
Keystone Rave Music Theory, Groove & Multi-Engine MIDI/CC Blueprint Engine.
Generates radically distinct, festival-grade MIDI + CC automation + pause-cue
blueprints for real Linux synth engines (Surge XT, Vital, Odin2, Dexed, FluidSynth, SuperCollider).
Pure Python stdlib — zero external dependencies.
"""

import json
import math
import os
import struct
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple, Optional

PPQ = 480

SCALES: Dict[str, List[int]] = {
    "natural_minor": [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "phrygian": [0, 1, 3, 5, 7, 8, 10],
    "phrygian_dominant": [0, 1, 4, 5, 7, 8, 10],
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor_pentatonic": [0, 3, 5, 7, 10],
}

NOTE_TO_PC = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
    "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
}

# Genre groove templates: per-16th-step (timing_offset_beats, velocity_scale)
GROOVES: Dict[str, List[Tuple[float, float]]] = {
    "hard_techno_drive": [
        (0.000, 1.00), (0.000, 0.72), (0.006, 0.92), (0.000, 0.78),
        (0.000, 0.98), (0.000, 0.74), (0.008, 0.95), (0.000, 0.80),
        (0.000, 1.00), (0.000, 0.72), (0.006, 0.92), (0.000, 0.82),
        (0.000, 0.98), (0.000, 0.76), (0.008, 0.96), (0.004, 0.85),
    ],
    "dnb_neuro_shuffle": [
        (0.000, 1.00), (0.000, 0.65), (0.012, 0.82), (0.008, 0.55),
        (0.000, 0.98), (0.000, 0.60), (0.014, 0.76), (0.018, 0.48),
        (0.000, 0.88), (0.018, 0.50), (0.006, 0.94), (0.008, 0.62),
        (0.000, 0.98), (0.000, 0.65), (0.012, 0.78), (0.016, 0.54),
    ],
    "dubstep_halftime_pocket": [
        (0.000, 1.00), (0.000, 0.70), (0.018, 0.85), (0.010, 0.75),
        (0.000, 0.88), (0.000, 0.68), (0.020, 0.90), (0.012, 0.78),
        (-0.004, 1.00), (0.000, 0.66), (0.016, 0.88), (0.012, 0.72),
        (0.000, 0.90), (0.000, 0.70), (0.020, 0.92), (0.014, 0.82),
    ],
    "house_mpc_58": [
        (0.000, 1.00), (0.032, 0.74), (0.000, 0.92), (0.036, 0.78),
        (0.000, 0.98), (0.032, 0.72), (0.000, 0.95), (0.036, 0.80),
        (0.000, 1.00), (0.032, 0.74), (0.000, 0.92), (0.036, 0.78),
        (0.000, 0.98), (0.032, 0.72), (0.000, 0.96), (0.036, 0.84),
    ],
    "trance_hyper_tight": [
        (0.000, 1.00), (0.000, 0.80), (0.004, 0.92), (0.000, 0.84),
        (0.000, 0.98), (0.000, 0.80), (0.004, 0.94), (0.000, 0.86),
        (0.000, 1.00), (0.000, 0.80), (0.004, 0.92), (0.000, 0.85),
        (0.000, 0.98), (0.000, 0.82), (0.004, 0.95), (0.000, 0.88),
    ],
}

def degree_to_midi(root_pc: int, scale_name: str, degree: int, octave: int = 3, chromatic_offset: int = 0) -> int:
    """Convert 0-indexed scale degree (can be negative or >=7) to MIDI note."""
    sc = SCALES[scale_name]
    n = len(sc)
    oct_shift, idx = divmod(degree, n)
    return 12 * (octave + 1 + oct_shift) + root_pc + sc[idx] + chromatic_offset

def voice_lead(prev_chord: Optional[List[int]], raw_chord: List[int], center: int = 60) -> List[int]:
    """Invert chord to minimize semitone motion from prev_chord around center."""
    if not prev_chord:
        out = list(raw_chord)
        while sum(out) / len(out) < center - 6:
            out = [n + 12 for n in out]
        while sum(out) / len(out) > center + 6:
            out = [n - 12 for n in out]
        return sorted(out)
    prev_mean = sum(prev_chord) / len(prev_chord)
    best = sorted(raw_chord)
    best_cost = 1e9
    for shift in (-12, 0, 12):
        base = [n + shift for n in raw_chord]
        for inv in range(len(base)):
            cand = sorted(base[inv:] + [n + 12 for n in base[:inv]])
            mean_diff = abs(sum(cand) / len(cand) - center)
            voice_diff = sum(min(abs(c - p) for p in prev_chord) for c in cand)
            cost = voice_diff + 0.6 * mean_diff
            if cost < best_cost:
                best_cost = cost
                best = cand
    return best

@dataclass
class MidiNote:
    beat: float
    dur: float
    pitch: int
    vel: int
    channel: int = 0

@dataclass
class MidiCC:
    beat: float
    cc: int
    val: int
    channel: int = 0

@dataclass
class PauseWindow:
    name: str
    start_bar: float
    start_beat: float
    dur_beats: float
    dur_sec: float
    style: str  # "vacuum_pre_drop", "mid_drop_pocket", "fakeout_stop", "tape_stop"

def _vlq(n: int) -> bytes:
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))

def write_smf(path: str, bpm: float, tracks: Dict[str, Tuple[List[MidiNote], List[MidiCC]]]) -> None:
    """Write a Type-1 Standard MIDI File with tempo map, notes, and CC modulation."""
    chunks = []
    # Track 0: tempo & meta
    tempo_us = int(round(60_000_000 / bpm))
    t0 = bytearray()
    t0 += _vlq(0) + b"\xFF\x51\x03" + tempo_us.to_bytes(3, "big")
    t0 += _vlq(0) + b"\xFF\x58\x04\x04\x02\x18\x08"
    t0 += _vlq(0) + b"\xFF\x2F\x00"
    chunks.append(b"MTrk" + struct.pack(">I", len(t0)) + bytes(t0))

    for name, (notes, ccs) in tracks.items():
        events: List[Tuple[int, int, bytes]] = []
        name_bytes = name.encode("ascii", "ignore")[:40]
        events.append((0, 0, b"\xFF\x03" + _vlq(len(name_bytes)) + name_bytes))
        for cc in ccs:
            tick = max(0, int(round(cc.beat * PPQ)))
            val = max(0, min(127, int(cc.val)))
            events.append((tick, 1, bytes([0xB0 | (cc.channel & 0x0F), cc.cc & 0x7F, val])))
        for note in notes:
            t_on = max(0, int(round(note.beat * PPQ)))
            t_off = max(t_on + 1, int(round((note.beat + note.dur) * PPQ)))
            p = max(0, min(127, int(note.pitch)))
            v = max(1, min(127, int(note.vel)))
            ch = note.channel & 0x0F
            events.append((t_on, 2, bytes([0x90 | ch, p, v])))
            events.append((t_off, 0, bytes([0x80 | ch, p, 0])))
        events.sort(key=lambda e: (e[0], e[1]))
        body = bytearray()
        last_tick = 0
        for tick, _, msg in events:
            body += _vlq(tick - last_tick) + msg
            last_tick = tick
        body += _vlq(0) + b"\xFF\x2F\x00"
        chunks.append(b"MTrk" + struct.pack(">I", len(body)) + bytes(body))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), PPQ)
    with open(path, "wb") as f:
        f.write(header)
        for c in chunks:
            f.write(c)

def in_pause(beat: float, pauses: List[PauseWindow]) -> bool:
    for p in pauses:
        if p.start_beat - 1e-6 <= beat < p.start_beat + p.dur_beats - 1e-6:
            return True
    return False

def add_cc_curve(ccs: List[MidiCC], start_beat: float, dur_beats: float, cc_num: int,
                 v0: int, v1: int, steps: int = 16, shape: str = "exp", channel: int = 0) -> None:
    for i in range(steps + 1):
        t = i / steps
        if shape == "exp":
            u = t * t
        elif shape == "sine":
            u = 0.5 - 0.5 * math.cos(math.pi * t)
        elif shape == "saw_wave":
            u = 0.5 + 0.5 * math.sin(2 * math.pi * t * 2)
        else:
            u = t
        val = int(round(v0 + (v1 - v0) * u))
        ccs.append(MidiCC(start_beat + t * dur_beats, cc_num, max(0, min(127, val)), channel))

def build_track_blueprint(spec: dict, out_dir: str) -> dict:
    """Compile one full festival rave track into multi-track MIDI + CC + pause JSON."""
    bpm = spec["bpm"]
    spb = 60.0 / bpm
    root_pc = NOTE_TO_PC[spec["root"]]
    scale = spec["scale"]
    groove = GROOVES[spec["groove"]]
    sections = spec["sections"]

    # Build explicit pause windows
    pauses: List[PauseWindow] = []
    for p in spec["pauses"]:
        sb = p["bar"] * 4.0 + p.get("beat_offset", 0.0)
        db = p["dur_beats"]
        pauses.append(PauseWindow(
            name=p["name"], start_bar=p["bar"], start_beat=sb,
            dur_beats=db, dur_sec=round(db * spb, 3), style=p["style"]
        ))

    tracks: Dict[str, Tuple[List[MidiNote], List[MidiCC]]] = {
        "drums": ([], []),
        "sub_bass": ([], []),
        "melodic_bass": ([], []),
        "chords_pad": ([], []),
        "lead_melody": ([], []),
        "counter_melody": ([], []),
    }

    total_bars = sum(s["bars"] for s in sections)
    cur_bar = 0
    prev_chord = None
    motifs_used = set()

    for sec in sections:
        s_bars = sec["bars"]
        energy = sec["energy"]
        motif_id = sec.get("motif", "A")
        motifs_used.add(motif_id)
        sec_root = NOTE_TO_PC[sec.get("mod_root", spec["root"])]
        sec_scale = sec.get("mod_scale", scale)
        prog = spec["progressions"][sec.get("prog", "main")]
        bass_pat = spec["bass_motifs"][motif_id]
        lead_pat = spec["lead_motifs"][motif_id]
        counter_pat = spec["counter_motifs"].get(motif_id, [])
        drum_mode = sec["drum_mode"]

        # Continuous mid-melody CC modulation across the section (every 2 bars)
        for b_off in range(0, s_bars, 2):
            b0 = (cur_bar + b_off) * 4.0
            # Filter cutoff CC74 + Wavetable/FM morph CC1 + Resonance CC71 + Drive CC11
            phase = (b_off // 2) % 4
            c_lo = int(38 + energy * 32 + phase * 6)
            c_hi = min(124, c_lo + int(28 + energy * 24))
            add_cc_curve(tracks["melodic_bass"][1], b0, 8.0, 74, c_lo, c_hi, steps=16, shape="sine", channel=2)
            add_cc_curve(tracks["melodic_bass"][1], b0, 8.0, 1, 20 + phase * 18, 95 + int(energy * 25), steps=16, shape="exp", channel=2)
            add_cc_curve(tracks["lead_melody"][1], b0, 8.0, 74, 48 + phase * 10, min(127, 92 + int(energy * 32)), steps=16, shape="sine", channel=4)
            add_cc_curve(tracks["lead_melody"][1], b0, 8.0, 71, 28 + phase * 8, 72 + int(energy * 24), steps=12, shape="saw_wave", channel=4)
            add_cc_curve(tracks["lead_melody"][1], b0, 8.0, 11, 64, 122 if energy > 0.7 else 96, steps=16, shape="exp", channel=4)

        for local_bar in range(s_bars):
            bar = cur_bar + local_bar
            b0 = bar * 4.0
            chord_deg, chord_qual, chrom = prog[local_bar % len(prog)]

            # Chords / Pad (voice-led)
            if sec.get("chords_on", True) and local_bar % 2 == 0 and not in_pause(b0, pauses):
                intervals = {
                    "min7": [0, 2, 4, 6],
                    "min9": [0, 2, 4, 6, 8],
                    "maj7": [0, 2, 4, 6],
                    "sus4": [0, 3, 4, 7],
                    "phryg_bII": [0, 2, 4, 6],
                    "dom7": [0, 2, 4, 6],
                }[chord_qual]
                raw = [degree_to_midi(sec_root, sec_scale, chord_deg + iv, octave=3, chromatic_offset=chrom) for iv in intervals]
                voiced = voice_lead(prev_chord, raw, center=60)
                prev_chord = voiced
                # Trim chord duration before any pause inside these 2 bars
                dur = 7.75
                for p in pauses:
                    if b0 < p.start_beat < b0 + dur:
                        dur = max(0.25, p.start_beat - b0 - 0.05)
                for n in voiced:
                    tracks["chords_pad"][0].append(MidiNote(b0, dur, n, int(68 + energy * 32), channel=3))

            # Sub bass (<115 Hz, strict mono, root-locked) + Syncopated Melodic Mid-Bass
            if sec.get("bass_on", True):
                for step, deg_off, dur_steps, vel_s, glide in bass_pat:
                    g_off, g_vel = groove[step % 16]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    dur = dur_steps * 0.25 * 0.92
                    # Trim before any upcoming pause
                    for p in pauses:
                        if nb < p.start_beat < nb + dur:
                            dur = max(0.08, p.start_beat - nb - 0.02)
                    sub_pitch = degree_to_midi(sec_root, sec_scale, chord_deg, octave=1, chromatic_offset=chrom)
                    while sub_pitch > 45:
                        sub_pitch -= 12
                    while sub_pitch < 33:
                        sub_pitch += 12
                    mel_pitch = degree_to_midi(sec_root, sec_scale, chord_deg + deg_off, octave=2, chromatic_offset=chrom)
                    vel = min(127, int(vel_s * g_vel * (88 + energy * 34)))
                    tracks["sub_bass"][0].append(MidiNote(nb, dur, sub_pitch, vel, channel=1))
                    tracks["melodic_bass"][0].append(MidiNote(nb, dur, mel_pitch, vel, channel=2))
                    if glide:
                        tracks["melodic_bass"][1].append(MidiCC(nb, 65, 127, channel=2))
                        tracks["melodic_bass"][1].append(MidiCC(nb + dur, 65, 0, channel=2))

            # Evolving Lead Melody
            if sec.get("lead_on", True):
                bar_shift = (local_bar // 4) % 2  # subtle octave/contour lift in 2nd half
                for step, deg_off, dur_steps, vel_s in lead_pat:
                    g_off, g_vel = groove[step % 16]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    dur = dur_steps * 0.25 * 0.90
                    for p in pauses:
                        if nb < p.start_beat < nb + dur:
                            dur = max(0.08, p.start_beat - nb - 0.02)
                    p_midi = degree_to_midi(sec_root, sec_scale, chord_deg + deg_off, octave=4 + (1 if bar_shift and energy > 0.85 else 0), chromatic_offset=chrom)
                    vel = min(127, int(vel_s * g_vel * (84 + energy * 38)))
                    tracks["lead_melody"][0].append(MidiNote(nb, dur, p_midi, vel, channel=4))

            # Evolving Counter-Melody (call & response)
            if sec.get("counter_on", False) and counter_pat:
                for step, deg_off, dur_steps, vel_s in counter_pat:
                    g_off, g_vel = groove[step % 16]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    dur = dur_steps * 0.25 * 0.88
                    p_midi = degree_to_midi(sec_root, sec_scale, chord_deg + deg_off, octave=5, chromatic_offset=chrom)
                    vel = min(127, int(vel_s * g_vel * (74 + energy * 36)))
                    tracks["counter_melody"][0].append(MidiNote(nb, dur, p_midi, vel, channel=5))

            # Genre-authentic drums (GM map: 36 kick, 38 snare, 37 ghost/rim, 42 CHH, 46 OHH, 49 crash)
            if drum_mode != "none":
                for step in range(16):
                    g_off, g_vel = groove[step]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    if drum_mode == "four_on_floor":
                        if step in (0, 4, 8, 12):
                            tracks["drums"][0].append(MidiNote(nb, 0.2, 36, int(118 * g_vel), channel=9))
                        if step in (4, 12) and energy >= 0.6:
                            tracks["drums"][0].append(MidiNote(nb, 0.2, 38, int(108 * g_vel), channel=9))
                        if step in (2, 6, 10, 14):
                            tracks["drums"][0].append(MidiNote(nb, 0.18, 46, int(96 * g_vel), channel=9))
                        elif step % 2 == 1 and energy >= 0.7:
                            tracks["drums"][0].append(MidiNote(nb, 0.1, 42, int(72 * g_vel), channel=9))
                    elif drum_mode == "dnb_two_step":
                        if step in (0, 10) or (local_bar % 4 == 3 and step == 9):
                            tracks["drums"][0].append(MidiNote(nb, 0.2, 36, int(122 * g_vel), channel=9))
                        if step in (4, 12) or (local_bar % 4 == 3 and step == 14):
                            tracks["drums"][0].append(MidiNote(nb, 0.2, 38, int(118 * g_vel), channel=9))
                        if step in (7, 9, 15):
                            tracks["drums"][0].append(MidiNote(nb, 0.12, 37, int(64 * g_vel), channel=9))
                        if step % 2 == 0:
                            tracks["drums"][0].append(MidiNote(nb, 0.1, 42, int(84 * g_vel), channel=9))
                    elif drum_mode == "halftime_dubstep":
                        if step in (0, 6) or (local_bar % 2 == 1 and step == 14):
                            tracks["drums"][0].append(MidiNote(nb, 0.25, 36, int(124 * g_vel), channel=9))
                        if step == 8:
                            tracks["drums"][0].append(MidiNote(nb, 0.25, 38, int(124 * g_vel), channel=9))
                        if step % 2 == 0:
                            tracks["drums"][0].append(MidiNote(nb, 0.12, 42, int(86 * g_vel), channel=9))
                        if step == 12 and energy >= 0.8:
                            tracks["drums"][0].append(MidiNote(nb, 0.2, 46, int(92 * g_vel), channel=9))
                    elif drum_mode == "minimal_perc":
                        if step in (2, 6, 10, 14):
                            tracks["drums"][0].append(MidiNote(nb, 0.12, 42, int(74 * g_vel), channel=9))
                        if step in (7, 15):
                            tracks["drums"][0].append(MidiNote(nb, 0.12, 37, int(66 * g_vel), channel=9))

        cur_bar += s_bars

    os.makedirs(out_dir, exist_ok=True)
    mid_path = os.path.join(out_dir, f"{spec['id']}.mid")
    json_path = os.path.join(out_dir, f"{spec['id']}_blueprint.json")
    write_smf(mid_path, bpm, tracks)

    summary = {
        "id": spec["id"],
        "title": spec["title"],
        "genre": spec["genre"],
        "bpm": bpm,
        "key": f"{spec['root']} {scale}",
        "structure_archetype": spec["structure_archetype"],
        "total_bars": total_bars,
        "duration_sec": round(total_bars * 4 * spb, 2),
        "recommended_engines": spec["recommended_engines"],
        "vocal_rule": spec["vocal_rule"],
        "motifs_count": len(motifs_used),
        "pauses": [asdict(p) for p in pauses],
        "midi_file": mid_path,
        "track_stats": {
            k: {"notes": len(v[0]), "cc_events": len(v[1])}
            for k, v in tracks.items()
        },
        "sections": sections,
    }
    with open(json_path, "w") as f:
        json.dump(summary, f, indent=2)
    return summary

# 5 Radically Distinct Festival Rave Blueprints
RAVE_SPECS = [
    {
        "id": "rave_bp_01_hard_techno",
        "title": "Cathode Ritual",
        "genre": "Hard Acid Techno × Schranz Warehouse",
        "bpm": 148,
        "root": "F",
        "scale": "phrygian",
        "groove": "hard_techno_drive",
        "structure_archetype": "Cold-Drop Opener → Industrial Strip-Back → Fakeout Slam → Phrygian Peak",
        "recommended_engines": ["Surge XT (303 Acid + Rumble Sub)", "Odin2 (Industrial FM Hoovers)", "Real 909/Schranz Kit"],
        "vocal_rule": "100% pure instrumental",
        "progressions": {
            "main": [(0, "min7", 0), (0, "min7", 0), (1, "phryg_bII", 0), (6, "min7", 0)],
            "tension": [(1, "phryg_bII", 0), (4, "sus4", 0), (1, "phryg_bII", 0), (0, "min7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 2, 1.0, False), (3, 0, 2, 0.9, True), (6, 1, 2, 0.95, False), (10, 0, 3, 1.0, True), (14, 6, 2, 0.9, False)],
            "A2": [(0, 0, 2, 1.0, False), (2, 7, 2, 0.92, True), (6, 1, 2, 1.0, False), (9, 4, 2, 0.9, True), (12, 0, 2, 1.0, False), (14, 1, 2, 0.95, True)],
            "B": [(0, 0, 6, 0.9, True), (8, 1, 6, 0.95, True)],
            "C": [(0, 0, 1.5, 1.0, False), (2, 0, 1.5, 0.9, False), (4, 1, 2, 1.0, True), (7, 4, 2, 0.95, False), (10, 7, 2, 1.0, True), (13, 1, 3, 1.0, True)],
        },
        "lead_motifs": {
            "A": [(0, 0, 2, 0.9), (3, 1, 2, 0.95), (6, 4, 3, 1.0), (10, 3, 2, 0.9), (14, 1, 2, 0.95)],
            "A2": [(0, 4, 2, 0.95), (3, 5, 2, 1.0), (6, 7, 3, 1.0), (10, 4, 2, 0.92), (13, 1, 3, 1.0)],
            "B": [(0, 7, 6, 0.85), (8, 8, 6, 0.92)],
            "C": [(0, 7, 2, 1.0), (2, 8, 2, 0.95), (5, 7, 2, 1.0), (8, 4, 2, 0.95), (10, 1, 3, 1.0), (14, 0, 2, 1.0)],
        },
        "counter_motifs": {
            "A2": [(4, 7, 2, 0.8), (12, 8, 2, 0.85)],
            "C": [(3, 11, 2, 0.85), (11, 8, 3, 0.9)],
        },
        "sections": [
            {"name": "cold_drop_opener", "bars": 16, "energy": 0.90, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "stripback_groove", "bars": 16, "energy": 0.65, "motif": "A2", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": False, "counter_on": True},
            {"name": "phrygian_tension_break", "bars": 16, "energy": 0.45, "motif": "B", "prog": "tension", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "fakeout_slam_drop", "bars": 32, "energy": 1.00, "motif": "C", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "warehouse_outro", "bars": 16, "energy": 0.55, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "opener_pocket_cut", "bar": 15, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "pre_drop_vacuum", "bar": 47, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
            {"name": "fakeout_stop_and_slam", "bar": 56, "beat_offset": 0.0, "dur_beats": 2.0, "style": "fakeout_stop"},
            {"name": "final_peak_breath", "bar": 71, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        ],
    },
    {
        "id": "rave_bp_02_neuro_dancefloor_dnb",
        "title": "Kinetic Fracture",
        "genre": "Neurofunk × Melodic Dancefloor DnB",
        "bpm": 174,
        "root": "E",
        "scale": "natural_minor",
        "groove": "dnb_neuro_shuffle",
        "structure_archetype": "Atmospheric Intro → Half-Time Fakeout → 174 Double-Time Neuro Drop → Relative-Major Lift",
        "recommended_engines": ["Vital / Surge XT (Morphing Reese + Neuro Foghorn)", "FluidSynth (Grand Piano Breakdown)", "Layered DnB Break Kit"],
        "vocal_rule": "Optional 1-bar natural human whisper strictly in pre-drop vacuum (0 st shift), else pure instrumental",
        "progressions": {
            "main": [(0, "min9", 0), (5, "maj7", 0), (2, "maj7", 0), (6, "sus4", 0)],
            "lift": [(2, "maj7", 0), (6, "sus4", 0), (0, "min9", 0), (3, "min7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 5, 1.0, True), (6, 4, 2, 0.9, True), (10, 2, 4, 0.98, False), (14, 6, 2, 0.92, True)],
            "A2": [(0, 0, 3, 1.0, False), (4, 7, 2, 0.95, True), (7, 4, 3, 0.92, True), (10, 2, 3, 1.0, False), (14, 1, 2, 0.95, True)],
            "B": [(0, 0, 8, 0.85, True), (8, 5, 8, 0.9, True)],
            "C": [(0, 0, 3, 1.0, True), (3, 2, 3, 0.96, True), (6, 4, 2, 1.0, False), (10, 7, 3, 1.0, True), (13, 5, 3, 0.95, True)],
        },
        "lead_motifs": {
            "A": [(0, 4, 3, 0.88), (4, 6, 3, 0.92), (8, 7, 4, 0.95), (12, 4, 4, 0.88)],
            "A2": [(0, 7, 2, 0.96), (3, 6, 2, 0.92), (6, 4, 3, 0.98), (10, 2, 3, 0.95), (14, 4, 2, 0.92)],
            "B": [(0, 9, 4, 0.9), (6, 7, 4, 0.92), (10, 4, 6, 0.88)],
            "C": [(0, 7, 2, 1.0), (2, 9, 2, 1.0), (5, 11, 3, 1.0), (8, 9, 2, 0.95), (10, 7, 3, 0.98), (14, 6, 2, 0.95)],
        },
        "counter_motifs": {
            "A2": [(2, 9, 2, 0.78), (11, 7, 3, 0.84)],
            "C": [(0, 4, 2, 0.82), (6, 7, 2, 0.88), (12, 11, 4, 0.9)],
        },
        "sections": [
            {"name": "piano_atmo_intro", "bars": 16, "energy": 0.40, "motif": "B", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
            {"name": "halftime_fakeout_drop", "bars": 16, "energy": 0.85, "motif": "A", "prog": "main", "drum_mode": "halftime_dubstep", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "neuro_174_drop_1", "bars": 32, "energy": 1.00, "motif": "A2", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "liquid_breakdown", "bars": 16, "energy": 0.45, "motif": "B", "prog": "lift", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "euphoric_neuro_drop_2", "bars": 32, "energy": 1.00, "motif": "C", "prog": "lift", "mod_root": "G", "mod_scale": "major", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "roller_outro", "bars": 16, "energy": 0.50, "motif": "A", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "fakeout_pre_drop_vacuum", "bar": 15, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
            {"name": "double_time_switch_cut", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
            {"name": "drop1_mid_pocket", "bar": 47, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "drop2_modulation_vacuum", "bar": 79, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
        ],
    },
    {
        "id": "rave_bp_03_color_bass_dubstep",
        "title": "Prism Leviathan",
        "genre": "Melodic Color-Bass × Heavy Festival Dubstep",
        "bpm": 146,
        "root": "D",
        "scale": "harmonic_minor",
        "groove": "dubstep_halftime_pocket",
        "structure_archetype": "Call-and-Response Bass Solo → Heavy Halftime → Harp/Choir Bridge → Melodic Color-Bass Finale",
        "recommended_engines": ["Surge XT (Comb-Resonator Color Bass + Wavetable Growls)", "FluidSynth (Concert Harp + Brass)", "Heavy Sub/Snare Kit"],
        "vocal_rule": "100% pure instrumental",
        "progressions": {
            "main": [(0, "min9", 0), (5, "maj7", 0), (3, "min7", 0), (4, "dom7", 0)],
            "color": [(5, "maj7", 0), (6, "sus4", 0), (0, "min9", 0), (2, "maj7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 3, 1.0, True), (4, 3, 2, 0.92, True), (6, 4, 2, 1.0, False), (10, 5, 3, 0.98, True), (14, 6, 2, 1.0, True)],
            "A2": [(0, 0, 2, 1.0, False), (2, 7, 2, 0.96, True), (5, 4, 3, 1.0, True), (10, 3, 2, 0.95, False), (12, 1, 2, 0.98, True), (14, 0, 2, 1.0, False)],
            "B": [(0, 0, 12, 0.85, True)],
            "C": [(0, 0, 3, 1.0, True), (3, 4, 3, 0.98, True), (6, 7, 2, 1.0, False), (10, 5, 3, 1.0, True), (13, 4, 3, 0.96, True)],
        },
        "lead_motifs": {
            "A": [(0, 7, 3, 0.9), (6, 6, 2, 0.95), (10, 4, 4, 0.98)],
            "A2": [(0, 7, 2, 1.0), (3, 8, 2, 0.96), (6, 11, 2, 1.0), (10, 9, 3, 0.95), (14, 7, 2, 0.96)],
            "B": [(0, 4, 4, 0.85), (4, 7, 4, 0.9), (8, 9, 4, 0.92), (12, 11, 4, 0.95)],
            "C": [(0, 11, 2, 1.0), (2, 9, 2, 0.98), (4, 7, 3, 1.0), (8, 9, 3, 0.98), (12, 7, 4, 1.0)],
        },
        "counter_motifs": {
            "A2": [(8, 4, 2, 0.86), (12, 7, 2, 0.9)],
            "C": [(2, 4, 2, 0.88), (6, 5, 2, 0.9), (10, 7, 4, 0.92)],
        },
        "sections": [
            {"name": "harp_tension_intro", "bars": 12, "energy": 0.42, "motif": "B", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
            {"name": "bass_solo_call_response", "bars": 4, "energy": 0.82, "motif": "A", "prog": "main", "drum_mode": "none", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
            {"name": "heavy_halftime_drop_1", "bars": 24, "energy": 1.00, "motif": "A2", "prog": "main", "drum_mode": "halftime_dubstep", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "orchestral_color_bridge", "bars": 16, "energy": 0.48, "motif": "B", "prog": "color", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "color_bass_finale", "bars": 24, "energy": 1.00, "motif": "C", "prog": "color", "drum_mode": "halftime_dubstep", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "sub_decay_outro", "bars": 8, "energy": 0.35, "motif": "B", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "pre_solo_breath", "bar": 11, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
            {"name": "pre_drop1_dead_air", "bar": 15, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
            {"name": "drop1_bar8_pocket", "bar": 23, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "drop2_tape_stop", "bar": 55, "beat_offset": 1.0, "dur_beats": 3.0, "style": "tape_stop"},
            {"name": "finale_fakeout_cut", "bar": 67, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
        ],
    },
    {
        "id": "rave_bp_04_peak_melodic_house",
        "title": "Mirage Afterhours",
        "genre": "Peak-Time Melodic Tech-House × Acid Groove",
        "bpm": 128,
        "root": "A",
        "scale": "dorian",
        "groove": "house_mpc_58",
        "structure_archetype": "3-Act Progressive Journey (Hypnotic Groove → Bass-Only Strip → Euphoric Dorian Peak)",
        "recommended_engines": ["Dexed (FM Pluck + Rhodes)", "Surge XT (Moog Sub + Juno Chorus Pad)", "909/Shaker House Kit"],
        "vocal_rule": "100% pure instrumental",
        "progressions": {
            "main": [(0, "min9", 0), (3, "dom7", 0), (5, "min7", 0), (6, "maj7", 0)],
            "peak": [(3, "dom7", 0), (4, "min7", 0), (0, "min9", 0), (6, "maj7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 2, 0.95, False), (3, 0, 2, 0.9, False), (6, 2, 2, 0.96, True), (10, 3, 2, 0.92, False), (14, 4, 2, 0.98, True)],
            "A2": [(0, 0, 2, 1.0, False), (3, 4, 2, 0.94, True), (6, 3, 2, 0.96, False), (9, 2, 2, 0.92, True), (12, 0, 2, 1.0, False), (14, 6, 2, 0.95, True)],
            "B": [(0, 0, 6, 0.88, True), (8, 3, 6, 0.92, True)],
            "C": [(0, 0, 2, 1.0, False), (2, 7, 2, 0.95, True), (6, 4, 2, 1.0, False), (10, 3, 3, 0.96, True), (14, 2, 2, 0.98, False)],
        },
        "lead_motifs": {
            "A": [(2, 4, 2, 0.85), (6, 6, 2, 0.9), (10, 7, 3, 0.92), (14, 4, 2, 0.86)],
            "A2": [(0, 7, 2, 0.94), (3, 9, 2, 0.96), (6, 7, 2, 0.92), (10, 6, 3, 0.96), (14, 4, 2, 0.92)],
            "B": [(0, 9, 4, 0.9), (6, 7, 4, 0.92), (12, 6, 4, 0.88)],
            "C": [(0, 9, 2, 1.0), (3, 11, 2, 1.0), (6, 9, 3, 0.98), (10, 7, 2, 0.96), (12, 6, 2, 0.96), (14, 4, 2, 0.95)],
        },
        "counter_motifs": {
            "A2": [(4, 9, 2, 0.8), (12, 11, 2, 0.84)],
            "C": [(2, 7, 2, 0.86), (8, 9, 2, 0.9), (14, 11, 2, 0.92)],
        },
        "sections": [
            {"name": "act1_hypnotic_club_groove", "bars": 16, "energy": 0.72, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "act2_bass_only_strip", "bars": 8, "energy": 0.60, "motif": "A2", "prog": "main", "drum_mode": "minimal_perc", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
            {"name": "act2_acid_lock", "bars": 24, "energy": 0.92, "motif": "A2", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "act3_dorian_bloom", "bars": 16, "energy": 0.48, "motif": "B", "prog": "peak", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "act3_euphoric_peak", "bars": 24, "energy": 1.00, "motif": "C", "prog": "peak", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "dj_mix_outro", "bars": 8, "energy": 0.55, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "strip_entry_cut", "bar": 15, "beat_offset": 3.0, "dur_beats": 1.0, "style": "mid_drop_pocket"},
            {"name": "act2_slam_vacuum", "bar": 23, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
            {"name": "act3_peak_dead_air", "bar": 63, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
            {"name": "peak_bar16_pocket", "bar": 79, "beat_offset": 2.5, "dur_beats": 1.5, "style": "mid_drop_pocket"},
        ],
    },
    {
        "id": "rave_bp_05_hyper_trance_rave",
        "title": "Helios Overdrive",
        "genre": "Hyper-Trance × Euphoric Hard-Rave Anthem",
        "bpm": 152,
        "root": "G",
        "scale": "natural_minor",
        "groove": "trance_hyper_tight",
        "structure_archetype": "Anthem Synth Hook Intro → Rolling Psy-Bass → Key-Modulated (+2 st) Festival Finale",
        "recommended_engines": ["Surge XT / Vital (Supersaw Anthem + Rolling Psy-Bass)", "Dexed (Glassy Bell Arp)", "Punchy Trance/Hardstyle Kit"],
        "vocal_rule": "100% pure instrumental",
        "progressions": {
            "main": [(0, "min7", 0), (5, "maj7", 0), (2, "maj7", 0), (6, "sus4", 0)],
            "anthem": [(5, "maj7", 0), (6, "sus4", 0), (0, "min9", 0), (2, "maj7", 0)],
        },
        "bass_motifs": {
            "A": [(1, 0, 1, 0.9, False), (2, 0, 1, 0.95, False), (3, 0, 1, 1.0, False), (5, 0, 1, 0.9, False), (6, 4, 1, 0.96, False), (7, 0, 1, 1.0, False), (9, 0, 1, 0.9, False), (10, 2, 1, 0.96, False), (11, 0, 1, 1.0, False), (13, 0, 1, 0.92, False), (14, 6, 1, 0.98, False), (15, 7, 1, 1.0, False)],
            "A2": [(1, 0, 1, 0.92, False), (2, 7, 1, 0.98, False), (3, 0, 1, 1.0, False), (5, 0, 1, 0.92, False), (6, 4, 1, 0.98, False), (7, 5, 1, 1.0, False), (9, 0, 1, 0.92, False), (10, 7, 1, 1.0, False), (11, 4, 1, 0.96, False), (13, 2, 1, 0.95, False), (14, 6, 1, 1.0, False), (15, 7, 1, 1.0, False)],
            "B": [(0, 0, 8, 0.85, True), (8, 4, 8, 0.9, True)],
            "C": [(1, 0, 1, 0.95, False), (2, 7, 1, 1.0, False), (3, 4, 1, 0.98, False), (5, 0, 1, 0.95, False), (6, 7, 1, 1.0, False), (7, 9, 1, 1.0, False), (9, 0, 1, 0.95, False), (10, 7, 1, 1.0, False), (11, 5, 1, 0.98, False), (13, 4, 1, 0.98, False), (14, 6, 1, 1.0, False), (15, 7, 1, 1.0, False)],
        },
        "lead_motifs": {
            "A": [(0, 7, 3, 0.95), (3, 6, 3, 0.92), (6, 4, 2, 0.96), (8, 7, 4, 1.0), (12, 9, 4, 0.98)],
            "A2": [(0, 9, 2, 0.98), (2, 11, 2, 1.0), (4, 9, 2, 0.96), (6, 7, 2, 0.96), (8, 6, 3, 0.98), (11, 7, 3, 1.0), (14, 4, 2, 0.95)],
            "B": [(0, 7, 4, 0.9), (4, 9, 4, 0.94), (8, 11, 4, 0.98), (12, 9, 4, 0.95)],
            "C": [(0, 11, 2, 1.0), (2, 12, 2, 1.0), (4, 14, 4, 1.0), (8, 11, 2, 0.98), (10, 9, 2, 0.98), (12, 7, 4, 1.0)],
        },
        "counter_motifs": {
            "A2": [(0, 4, 2, 0.84), (4, 7, 2, 0.86), (8, 9, 2, 0.88), (12, 7, 2, 0.86)],
            "C": [(0, 7, 2, 0.9), (4, 9, 2, 0.92), (8, 11, 2, 0.94), (12, 14, 4, 0.96)],
        },
        "sections": [
            {"name": "bell_hook_intro", "bars": 16, "energy": 0.55, "motif": "A", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
            {"name": "rolling_psy_drop_1", "bars": 24, "energy": 0.95, "motif": "A2", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "euphoric_clouds_break", "bars": 16, "energy": 0.45, "motif": "B", "prog": "anthem", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "modulated_festival_finale", "bars": 32, "energy": 1.00, "motif": "C", "prog": "anthem", "mod_root": "A", "mod_scale": "natural_minor", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "afterglow_outro", "bars": 8, "energy": 0.45, "motif": "A", "prog": "anthem", "mod_root": "A", "mod_scale": "natural_minor", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
        ],
        "pauses": [
            {"name": "intro_to_drop1_vacuum", "bar": 15, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
            {"name": "drop1_bar16_pocket", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "key_mod_vacuum_drop", "bar": 55, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
            {"name": "finale_fakeout_slam", "bar": 71, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
        ],
    },
]

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "daw-tracks", "rave-blueprints")
    manifest = []
    for spec in RAVE_SPECS:
        s = build_track_blueprint(spec, out_dir)
        manifest.append(s)
        total_notes = sum(v["notes"] for v in s["track_stats"].values())
        total_cc = sum(v["cc_events"] for v in s["track_stats"].values())
        pause_secs = [p["dur_sec"] for p in s["pauses"]]
        print(f"[OK] {s['id']} | {s['title']} ({s['bpm']} BPM, {s['key']}, {s['duration_sec']}s) | motifs={s['motifs_count']} | pauses={len(pause_secs)} {pause_secs}s | notes={total_notes} | cc={total_cc}")
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

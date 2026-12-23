"""Compile feedback-pass specs into the 6-channel MIDI/CC contract."""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict
from typing import Dict, Iterable, List, Optional, Tuple

from theory.rave_theory_engine import (
    GROOVES,
    NOTE_TO_PC,
    MidiCC,
    MidiNote,
    PauseWindow,
    add_cc_curve,
    degree_to_midi,
    in_pause,
    voice_lead,
    write_smf,
)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_OUT = os.path.join(REPO_ROOT, "theory", "feedback", "blueprints")

REQUIRED_TRACKS = (
    "drums",
    "sub_bass",
    "melodic_bass",
    "chords_pad",
    "lead_melody",
    "counter_melody",
)

CHANNEL_CONTRACT = {
    "drums": 9,
    "sub_bass": 1,
    "melodic_bass": 2,
    "chords_pad": 3,
    "lead_melody": 4,
    "counter_melody": 5,
}

REQUIRED_CCS = (1, 11, 65, 71, 74)

FEEDBACK_GROOVES: Dict[str, List[Tuple[float, float]]] = {
    **GROOVES,
    "midtempo_funk_pocket": [
        (0.000, 1.00), (0.018, 0.62), (0.008, 0.88), (0.022, 0.58),
        (0.000, 0.96), (0.020, 0.64), (0.010, 0.92), (0.024, 0.60),
        (0.000, 1.00), (0.016, 0.66), (0.006, 0.90), (0.022, 0.62),
        (0.000, 0.98), (0.020, 0.68), (0.012, 0.94), (0.026, 0.70),
    ],
    "liquid_roller": [
        (0.000, 1.00), (0.000, 0.58), (0.010, 0.80), (0.014, 0.52),
        (0.000, 0.96), (0.000, 0.56), (0.012, 0.74), (0.016, 0.48),
        (0.000, 0.90), (0.016, 0.50), (0.008, 0.92), (0.010, 0.60),
        (0.000, 0.98), (0.000, 0.62), (0.012, 0.76), (0.018, 0.54),
    ],
    "hardstyle_drive": [
        (0.000, 1.00), (0.000, 0.78), (0.002, 0.94), (0.000, 0.82),
        (0.000, 0.98), (0.000, 0.80), (0.003, 0.95), (0.000, 0.84),
        (0.000, 1.00), (0.000, 0.78), (0.002, 0.94), (0.000, 0.83),
        (0.000, 0.98), (0.000, 0.81), (0.003, 0.96), (0.000, 0.86),
    ],
}

CHORD_INTERVALS = {
    "min7": [0, 2, 4, 6],
    "min9": [0, 2, 4, 6, 8],
    "maj7": [0, 2, 4, 6],
    "sus4": [0, 3, 4, 7],
    "phryg_bII": [0, 2, 4, 6],
    "dom7": [0, 2, 4, 6],
}


def _trim_duration(nb: float, dur: float, pauses: List[PauseWindow], floor: float = 0.08) -> float:
    for pause in pauses:
        if nb < pause.start_beat < nb + dur:
            dur = max(floor, pause.start_beat - nb - 0.02)
    return dur


def _bake_channel_ccs(
    ccs: List[MidiCC],
    start_beat: float,
    dur_beats: float,
    channel: int,
    energy: float,
    phase: int,
    include_glide: bool,
) -> None:
    c_lo = int(36 + energy * 30 + phase * 7)
    c_hi = min(124, c_lo + int(26 + energy * 26))
    add_cc_curve(ccs, start_beat, dur_beats, 74, c_lo, c_hi, steps=16, shape="sine", channel=channel)
    add_cc_curve(ccs, start_beat, dur_beats, 71, 24 + phase * 9, 70 + int(energy * 28), steps=12, shape="saw_wave", channel=channel)
    add_cc_curve(ccs, start_beat, dur_beats, 1, 18 + phase * 16, 92 + int(energy * 28), steps=16, shape="exp", channel=channel)
    add_cc_curve(ccs, start_beat, dur_beats, 11, 58 + phase * 6, 120 if energy > 0.7 else 94, steps=16, shape="exp", channel=channel)
    if include_glide:
        # Portamento windows every bar so slap slides stay playable.
        bars = max(1, int(round(dur_beats / 4.0)))
        for bar in range(bars):
            b0 = start_beat + bar * 4.0
            ccs.append(MidiCC(b0 + 1.5, 65, 127, channel))
            ccs.append(MidiCC(b0 + 2.25, 65, 0, channel))
    else:
        ccs.append(MidiCC(start_beat, 65, 0, channel))


def _place_drums(notes: List[MidiNote], drum_mode: str, nb: float, step: int, local_bar: int, energy: float, g_vel: float) -> None:
    vel = lambda base: int(min(127, base * g_vel))
    if drum_mode == "four_on_floor":
        if step in (0, 4, 8, 12):
            notes.append(MidiNote(nb, 0.2, 36, vel(118), channel=9))
        if step in (4, 12) and energy >= 0.6:
            notes.append(MidiNote(nb, 0.2, 38, vel(108), channel=9))
        if step in (2, 6, 10, 14):
            notes.append(MidiNote(nb, 0.18, 46, vel(96), channel=9))
        elif step % 2 == 1 and energy >= 0.7:
            notes.append(MidiNote(nb, 0.1, 42, vel(72), channel=9))
    elif drum_mode == "hardstyle":
        if step in (0, 4, 8, 12):
            notes.append(MidiNote(nb, 0.22, 36, vel(124), channel=9))
        if step in (4, 12):
            notes.append(MidiNote(nb, 0.2, 39, vel(112), channel=9))
        if step in (2, 6, 10, 14):
            notes.append(MidiNote(nb, 0.16, 46, vel(100), channel=9))
        if energy >= 0.85 and step in (7, 15):
            notes.append(MidiNote(nb, 0.1, 42, vel(78), channel=9))
    elif drum_mode == "dnb_two_step":
        if step in (0, 10) or (local_bar % 4 == 3 and step == 9):
            notes.append(MidiNote(nb, 0.2, 36, vel(122), channel=9))
        if step in (4, 12) or (local_bar % 4 == 3 and step == 14):
            notes.append(MidiNote(nb, 0.2, 38, vel(118), channel=9))
        if step in (7, 9, 15):
            notes.append(MidiNote(nb, 0.12, 37, vel(64), channel=9))
        if step % 2 == 0:
            notes.append(MidiNote(nb, 0.1, 42, vel(84), channel=9))
    elif drum_mode == "liquid_dnb":
        if step in (0, 10) or (local_bar % 8 == 7 and step == 6):
            notes.append(MidiNote(nb, 0.18, 36, vel(116), channel=9))
        if step in (4, 12):
            notes.append(MidiNote(nb, 0.18, 38, vel(110), channel=9))
        if step in (3, 7, 11, 15):
            notes.append(MidiNote(nb, 0.1, 37, vel(58), channel=9))
        if step % 2 == 0:
            notes.append(MidiNote(nb, 0.1, 42, vel(76), channel=9))
        if step in (6, 14) and energy >= 0.7:
            notes.append(MidiNote(nb, 0.14, 46, vel(70), channel=9))
    elif drum_mode == "halftime_dubstep":
        if step in (0, 6) or (local_bar % 2 == 1 and step == 14):
            notes.append(MidiNote(nb, 0.25, 36, vel(124), channel=9))
        if step == 8:
            notes.append(MidiNote(nb, 0.25, 38, vel(124), channel=9))
        if step % 2 == 0:
            notes.append(MidiNote(nb, 0.12, 42, vel(86), channel=9))
        if step == 12 and energy >= 0.8:
            notes.append(MidiNote(nb, 0.2, 46, vel(92), channel=9))
    elif drum_mode == "midtempo_funk":
        if step in (0, 6, 10) or (local_bar % 4 == 3 and step == 14):
            notes.append(MidiNote(nb, 0.18, 36, vel(120), channel=9))
        if step in (4, 12):
            notes.append(MidiNote(nb, 0.16, 38, vel(114), channel=9))
        if step in (7, 15):
            notes.append(MidiNote(nb, 0.1, 37, vel(62), channel=9))
        if step % 2 == 0:
            notes.append(MidiNote(nb, 0.08, 42, vel(80), channel=9))
        elif energy >= 0.75:
            notes.append(MidiNote(nb, 0.07, 42, vel(54), channel=9))
        if step in (2, 10) and energy >= 0.85:
            notes.append(MidiNote(nb, 0.12, 46, vel(72), channel=9))
    elif drum_mode == "minimal_perc":
        if step in (2, 6, 10, 14):
            notes.append(MidiNote(nb, 0.12, 42, vel(74), channel=9))
        if step in (7, 15):
            notes.append(MidiNote(nb, 0.12, 37, vel(66), channel=9))


def build_feedback_blueprint(spec: dict, out_dir: str) -> dict:
    bpm = spec["bpm"]
    spb = 60.0 / bpm
    root_pc = NOTE_TO_PC[spec["root"]]
    scale = spec["scale"]
    groove = FEEDBACK_GROOVES[spec["groove"]]
    sections = spec["sections"]

    pauses: List[PauseWindow] = []
    for pause in spec["pauses"]:
        start_beat = pause["bar"] * 4.0 + pause.get("beat_offset", 0.0)
        dur_beats = pause["dur_beats"]
        pauses.append(
            PauseWindow(
                name=pause["name"],
                start_bar=pause["bar"],
                start_beat=start_beat,
                dur_beats=dur_beats,
                dur_sec=round(dur_beats * spb, 3),
                style=pause["style"],
            )
        )

    tracks: Dict[str, Tuple[List[MidiNote], List[MidiCC]]] = {
        name: ([], []) for name in REQUIRED_TRACKS
    }

    total_bars = sum(section["bars"] for section in sections)
    cur_bar = 0
    prev_chord = None
    motifs_used = set()

    for section in sections:
        s_bars = section["bars"]
        energy = section["energy"]
        motif_id = section.get("motif", "A")
        motifs_used.add(motif_id)
        sec_root = NOTE_TO_PC[section.get("mod_root", spec["root"])]
        sec_scale = section.get("mod_scale", scale)
        prog = spec["progressions"][section.get("prog", "main")]
        bass_pat = spec["bass_motifs"][motif_id]
        lead_pat = spec["lead_motifs"][motif_id]
        counter_pat = spec["counter_motifs"].get(motif_id, [])
        drum_mode = section["drum_mode"]

        for b_off in range(0, s_bars, 2):
            b0 = (cur_bar + b_off) * 4.0
            phase = (b_off // 2) % 4
            window = min(8.0, (s_bars - b_off) * 4.0)
            _bake_channel_ccs(tracks["melodic_bass"][1], b0, window, 2, energy, phase, include_glide=True)
            _bake_channel_ccs(tracks["lead_melody"][1], b0, window, 4, energy, phase, include_glide=False)
            _bake_channel_ccs(tracks["counter_melody"][1], b0, window, 5, max(0.35, energy - 0.1), phase, include_glide=False)
            _bake_channel_ccs(tracks["chords_pad"][1], b0, window, 3, max(0.3, energy - 0.15), phase, include_glide=False)

        for local_bar in range(s_bars):
            bar = cur_bar + local_bar
            b0 = bar * 4.0
            chord_deg, chord_qual, chrom = prog[local_bar % len(prog)]

            if section.get("chords_on", True) and local_bar % 2 == 0 and not in_pause(b0, pauses):
                intervals = CHORD_INTERVALS[chord_qual]
                raw = [
                    degree_to_midi(sec_root, sec_scale, chord_deg + iv, octave=3, chromatic_offset=chrom)
                    for iv in intervals
                ]
                voiced = voice_lead(prev_chord, raw, center=60)
                prev_chord = voiced
                dur = _trim_duration(b0, 7.75, pauses, floor=0.25)
                for pitch in voiced:
                    tracks["chords_pad"][0].append(MidiNote(b0, dur, pitch, int(68 + energy * 32), channel=3))

            if section.get("bass_on", True):
                for step, deg_off, dur_steps, vel_s, glide in bass_pat:
                    g_off, g_vel = groove[step % 16]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    dur = _trim_duration(nb, dur_steps * 0.25 * 0.92, pauses)
                    sub_pitch = degree_to_midi(sec_root, sec_scale, chord_deg, octave=1, chromatic_offset=chrom)
                    while sub_pitch > 45:
                        sub_pitch -= 12
                    while sub_pitch < 33:
                        sub_pitch += 12
                    mel_pitch = degree_to_midi(
                        sec_root, sec_scale, chord_deg + deg_off, octave=2, chromatic_offset=chrom
                    )
                    vel = min(127, int(vel_s * g_vel * (88 + energy * 34)))
                    tracks["sub_bass"][0].append(MidiNote(nb, dur, sub_pitch, vel, channel=1))
                    tracks["melodic_bass"][0].append(MidiNote(nb, dur, mel_pitch, vel, channel=2))
                    if glide:
                        tracks["melodic_bass"][1].append(MidiCC(nb, 65, 127, channel=2))
                        tracks["melodic_bass"][1].append(MidiCC(nb + dur, 65, 0, channel=2))
                    # Note-to-note cutoff spice on the slap / mid-bass.
                    spice = 48 + int(40 * (0.5 + 0.5 * math.sin(nb * 1.7)))
                    tracks["melodic_bass"][1].append(MidiCC(nb, 74, spice, channel=2))

            if section.get("lead_on", True):
                bar_shift = (local_bar // 4) % 2
                for step, deg_off, dur_steps, vel_s in lead_pat:
                    g_off, g_vel = groove[step % 16]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    dur = _trim_duration(nb, dur_steps * 0.25 * 0.90, pauses)
                    pitch = degree_to_midi(
                        sec_root,
                        sec_scale,
                        chord_deg + deg_off,
                        octave=4 + (1 if bar_shift and energy > 0.85 else 0),
                        chromatic_offset=chrom,
                    )
                    vel = min(127, int(vel_s * g_vel * (84 + energy * 38)))
                    tracks["lead_melody"][0].append(MidiNote(nb, dur, pitch, vel, channel=4))
                    spice = 52 + int(48 * (0.5 + 0.5 * math.cos(nb * 2.1)))
                    tracks["lead_melody"][1].append(MidiCC(nb, 74, min(127, spice), channel=4))
                    tracks["lead_melody"][1].append(MidiCC(nb, 1, min(127, 30 + int(energy * 70)), channel=4))

            if section.get("counter_on", False) and counter_pat:
                for step, deg_off, dur_steps, vel_s in counter_pat:
                    g_off, g_vel = groove[step % 16]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    dur = _trim_duration(nb, dur_steps * 0.25 * 0.88, pauses)
                    pitch = degree_to_midi(sec_root, sec_scale, chord_deg + deg_off, octave=5, chromatic_offset=chrom)
                    vel = min(127, int(vel_s * g_vel * (74 + energy * 36)))
                    tracks["counter_melody"][0].append(MidiNote(nb, dur, pitch, vel, channel=5))
                    tracks["counter_melody"][1].append(MidiCC(nb, 74, 60 + int(energy * 40), channel=5))

            if drum_mode != "none":
                for step in range(16):
                    g_off, g_vel = groove[step]
                    nb = b0 + step * 0.25 + g_off
                    if in_pause(nb, pauses):
                        continue
                    _place_drums(tracks["drums"][0], drum_mode, nb, step, local_bar, energy, g_vel)

        cur_bar += s_bars

    os.makedirs(out_dir, exist_ok=True)
    mid_name = f"{spec['id']}.mid"
    json_name = f"{spec['id']}_blueprint.json"
    mid_path = os.path.join(out_dir, mid_name)
    json_path = os.path.join(out_dir, json_name)
    write_smf(mid_path, bpm, tracks)

    summary = {
        "id": spec["id"],
        "title": spec["title"],
        "genre": spec["genre"],
        "bpm": bpm,
        "key": spec.get("key_label") or f"{spec['root']} {scale}",
        "structure_archetype": spec["structure_archetype"],
        "total_bars": total_bars,
        "duration_sec": round(total_bars * 4 * spb, 2),
        "recommended_engines": spec["recommended_engines"],
        "preset_palette": spec["preset_palette"],
        "vocal_rule": spec["vocal_rule"],
        "motifs_count": len(motifs_used),
        "motifs": sorted(motifs_used),
        "pauses": [asdict(pause) for pause in pauses],
        "midi_file": mid_name,
        "rig": spec["rig"],
        "role": spec.get("role", "lineup"),
        "replaces": spec.get("replaces"),
        "feedback_notes": spec.get("feedback_notes", ""),
        "channel_contract": CHANNEL_CONTRACT,
        "cc_contract": {
            "74": "cutoff",
            "71": "resonance",
            "1": "morph",
            "11": "drive",
            "65": "glide",
        },
        "track_stats": {key: {"notes": len(val[0]), "cc_events": len(val[1])} for key, val in tracks.items()},
        "sections": sections,
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    return summary


def compile_spec(spec: dict, out_dir: str = DEFAULT_OUT) -> dict:
    return build_feedback_blueprint(spec, out_dir)


def compile_all(out_dir: str = DEFAULT_OUT, spec_ids: Optional[Iterable[str]] = None) -> List[dict]:
    from theory.feedback.catalog import all_feedback_specs

    specs = all_feedback_specs()
    if spec_ids:
        wanted = set(spec_ids)
        specs = [spec for spec in specs if spec["id"] in wanted]
    os.makedirs(out_dir, exist_ok=True)
    manifest = [compile_spec(spec, out_dir) for spec in specs]
    man_path = os.path.join(out_dir, "manifest.json")
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    catalog_path = os.path.join(os.path.dirname(out_dir), "catalog.json")
    from theory.feedback.catalog import write_catalog

    write_catalog(manifest, catalog_path)
    return manifest

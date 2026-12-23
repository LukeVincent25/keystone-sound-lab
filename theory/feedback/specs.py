"""Authoritative feedback-pass song specs."""

from __future__ import annotations

from copy import deepcopy
from typing import List

VOCAL_INSTRUMENTAL = "100% pure instrumental — no synthetic, robotic, formant-shifted, or talk-box vocals"


def _palette(**lanes):
    return lanes


VOLT_FUNK_REVISED = {
    "id": "v3-01",
    "title": "Volt Funk Protocol",
    "genre": "FM Cyber-Funk × Midtempo Slap-Bass",
    "bpm": 108,
    "root": "D",
    "scale": "phrygian",
    "key_label": "D Phrygian",
    "groove": "midtempo_funk_pocket",
    "rig": "tech_house",
    "role": "revised",
    "replaces": "v3-01",
    "structure_archetype": (
        "Cold Slap Tease → Cyber-Funk Drop 1 → Slap-Bass Strip → Glassy FM Breakdown → "
        "Clean Octave Slap Drop 2 → Call-and-Response Fill → DJ Outro"
    ),
    "recommended_engines": [
        "Surge XT (4-op FM slap bass + glassy FM keys)",
        "Odin2 (cyber FM lead, no formant/talk path)",
        "FluidSynth (GM Clavinet stabs)",
        "Midtempo funk kit",
    ],
    "preset_palette": _palette(
        sub_bass={"engine": "surge_xt", "preset": "patches_factory/Basses/Deep Sub.fxp"},
        melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Classic FM Slap.fxp"},
        chords_pad={"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Pads/Glass Keys.fxp"},
        lead_melody={"engine": "odin2", "note": "Odin2 4-op FM cyber lead, formant/talk modules off"},
        counter_melody={"engine": "fluidsynth", "gm_program": 7, "note": "Clavinet funk stabs"},
        drums={"engine": "internal_kit", "note": "Midtempo funk kit: dry kick, tight snare, 16th hats"},
    ),
    "vocal_rule": VOCAL_INSTRUMENTAL,
    "feedback_notes": (
        "Revised v3-01. Drop 2 is a clean instrumental octave slap-bass. "
        "The original 'Octave Talk-Bass Switch-Up' layer is removed."
    ),
    "progressions": {
        "main": [(0, "min7", 0), (1, "phryg_bII", 0), (0, "min7", 0), (6, "min7", 0)],
        "glass": [(1, "phryg_bII", 0), (3, "min7", 0), (4, "sus4", 0), (0, "min7", 0)],
        "peak": [(0, "min7", 0), (4, "sus4", 0), (1, "phryg_bII", 0), (5, "min7", 0)],
    },
    "bass_motifs": {
        "A": [(0, 0, 1, 1.0, False), (3, 0, 1, 0.86, False), (4, 7, 1, 0.98, True), (7, 1, 1, 0.9, False), (10, 0, 1, 1.0, False), (12, 4, 1, 0.92, True), (14, 7, 1, 0.96, False)],
        "A2": [(0, 0, 1, 1.0, False), (2, 7, 1, 0.94, True), (4, 0, 1, 0.98, False), (6, 4, 1, 0.9, False), (8, 0, 1, 1.0, False), (10, 1, 1, 0.92, True), (12, 7, 1, 0.98, False), (14, 4, 1, 0.9, True)],
        "B": [(0, 0, 2, 0.92, True), (4, 7, 1, 0.96, False), (6, 4, 2, 0.9, True), (10, 1, 1, 0.94, False), (12, 0, 2, 1.0, True)],
        "C": [(0, 0, 1, 1.0, False), (2, 7, 1, 1.0, True), (4, 0, 1, 0.96, False), (5, 12, 1, 0.98, True), (8, 0, 1, 1.0, False), (10, 7, 1, 0.98, False), (12, 4, 1, 0.94, True), (14, 1, 1, 0.96, False)],
        "D": [(0, 0, 1, 0.98, False), (3, 4, 1, 0.9, True), (6, 7, 1, 0.96, False), (8, 0, 1, 1.0, False), (11, 1, 1, 0.92, True), (14, 7, 2, 0.98, False)],
    },
    "lead_motifs": {
        "A": [(0, 7, 2, 0.9), (4, 8, 2, 0.94), (8, 4, 2, 0.92), (12, 1, 2, 0.9)],
        "A2": [(0, 4, 1, 0.94), (3, 7, 1, 0.96), (6, 8, 2, 1.0), (10, 7, 1, 0.94), (12, 4, 2, 0.92), (15, 1, 1, 0.9)],
        "B": [(0, 8, 4, 0.86), (6, 7, 4, 0.9), (12, 4, 4, 0.88)],
        "C": [(0, 12, 1, 1.0), (2, 8, 1, 0.96), (4, 7, 2, 0.98), (8, 12, 1, 1.0), (10, 8, 1, 0.96), (12, 4, 2, 0.94), (15, 1, 1, 0.92)],
        "D": [(2, 7, 2, 0.92), (6, 8, 2, 0.96), (10, 4, 2, 0.94), (14, 1, 2, 0.9)],
    },
    "counter_motifs": {
        "A2": [(2, 12, 1, 0.78), (9, 8, 1, 0.82), (14, 7, 1, 0.8)],
        "C": [(1, 4, 1, 0.84), (7, 8, 1, 0.88), (13, 12, 1, 0.9)],
        "D": [(0, 8, 2, 0.86), (8, 12, 2, 0.9)],
    },
    "sections": [
        {"name": "cold_slap_tease", "bars": 8, "energy": 0.74, "motif": "A", "prog": "main", "drum_mode": "midtempo_funk", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "drop1_cyber_funk_groove", "bars": 16, "energy": 0.96, "motif": "A2", "prog": "main", "drum_mode": "midtempo_funk", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "slap_bass_strip", "bars": 8, "energy": 0.70, "motif": "B", "prog": "main", "drum_mode": "minimal_perc", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        {"name": "glassy_fm_breakdown", "bars": 16, "energy": 0.46, "motif": "B", "prog": "glass", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "drop2_clean_octave_slap", "bars": 24, "energy": 1.00, "motif": "C", "prog": "peak", "drum_mode": "midtempo_funk", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "call_response_fill", "bars": 8, "energy": 0.82, "motif": "D", "prog": "peak", "drum_mode": "midtempo_funk", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "cyber_funk_outro", "bars": 8, "energy": 0.52, "motif": "A", "prog": "main", "drum_mode": "midtempo_funk", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
    ],
    "pauses": [
        {"name": "tease_vacuum", "bar": 7, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
        {"name": "drop1_pocket", "bar": 15, "beat_offset": 2.0, "dur_beats": 1.5, "style": "mid_drop_pocket"},
        {"name": "pre_drop2_dead_air", "bar": 47, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
        {"name": "drop2_pocket", "bar": 63, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "fill_fakeout", "bar": 71, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
    ],
}


CHROME_RELAY = {
    "id": "fb-01",
    "title": "Chrome Relay",
    "genre": "FM Cyber-Funk × Midtempo Slap-Bass",
    "bpm": 114,
    "root": "C",
    "scale": "phrygian",
    "key_label": "C Phrygian",
    "groove": "midtempo_funk_pocket",
    "rig": "tech_house",
    "role": "new",
    "structure_archetype": (
        "Instant Pocket Opener → Half-Time Fakeout → Slap Drop 1 → Clav/Rhodes Break → "
        "Octave Slap Peak → Relay Outro"
    ),
    "recommended_engines": [
        "FluidSynth (GM Slap Bass 1 + Rhodes)",
        "Surge XT (FM stab bass + Juno chorus pad)",
        "Odin2 (wavetable funk lead)",
        "Dry midtempo kit",
    ],
    "preset_palette": _palette(
        sub_bass={"engine": "surge_xt", "preset": "patches_factory/Basses/Sine Sub.fxp"},
        melodic_bass={"engine": "fluidsynth", "gm_program": 36, "note": "Slap Bass 1, clean instrumental pops"},
        chords_pad={"engine": "fluidsynth", "gm_program": 4, "note": "Electric Piano Rhodes"},
        lead_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Leads/FM Relay Lead.fxp"},
        counter_melody={"engine": "odin2", "note": "Odin2 wavetable funk answer phrases"},
        drums={"engine": "internal_kit", "note": "Dry pocket kit with rim ghosts"},
    ),
    "vocal_rule": VOCAL_INSTRUMENTAL,
    "feedback_notes": "New cyber-funk song related to Volt Funk, different key, tempo, palette, and form.",
    "progressions": {
        "main": [(0, "min7", 0), (1, "phryg_bII", 0), (3, "min7", 0), (6, "min7", 0)],
        "break": [(3, "min9", 0), (4, "sus4", 0), (1, "phryg_bII", 0), (0, "min7", 0)],
        "peak": [(0, "min7", 0), (6, "min7", 0), (1, "phryg_bII", 0), (4, "sus4", 0)],
    },
    "bass_motifs": {
        "A": [(0, 0, 1, 1.0, False), (2, 0, 1, 0.84, False), (4, 7, 1, 0.98, True), (7, 4, 1, 0.9, False), (8, 0, 1, 1.0, False), (11, 1, 1, 0.92, True), (14, 7, 1, 0.96, False)],
        "A2": [(0, 0, 2, 0.96, True), (4, 7, 2, 0.94, False), (8, 0, 2, 1.0, True), (12, 4, 2, 0.92, False)],
        "B": [(0, 0, 3, 0.88, True), (6, 4, 2, 0.9, False), (10, 7, 2, 0.94, True), (14, 1, 2, 0.9, False)],
        "C": [(0, 0, 1, 1.0, False), (1, 7, 1, 0.98, True), (4, 0, 1, 0.96, False), (6, 12, 1, 1.0, True), (8, 4, 1, 0.94, False), (10, 7, 1, 0.98, False), (12, 0, 1, 1.0, False), (14, 1, 1, 0.94, True)],
        "D": [(0, 0, 2, 0.9, False), (4, 4, 1, 0.88, True), (8, 7, 2, 0.92, False), (12, 0, 2, 0.96, True)],
    },
    "lead_motifs": {
        "A": [(2, 4, 1, 0.88), (4, 7, 2, 0.94), (8, 8, 1, 0.92), (11, 7, 1, 0.9), (14, 4, 2, 0.92)],
        "A2": [(0, 7, 4, 0.9), (8, 8, 4, 0.94)],
        "B": [(0, 9, 3, 0.86), (4, 7, 3, 0.9), (8, 4, 3, 0.88), (12, 1, 4, 0.9)],
        "C": [(0, 12, 1, 1.0), (3, 8, 1, 0.96), (6, 7, 2, 0.98), (10, 12, 1, 1.0), (12, 8, 2, 0.96), (15, 4, 1, 0.94)],
        "D": [(0, 4, 2, 0.86), (6, 7, 2, 0.9), (12, 1, 4, 0.88)],
    },
    "counter_motifs": {
        "A": [(6, 12, 1, 0.76), (13, 8, 1, 0.8)],
        "C": [(2, 4, 1, 0.84), (7, 8, 1, 0.88), (11, 12, 1, 0.9)],
        "D": [(4, 8, 2, 0.82), (12, 12, 2, 0.86)],
    },
    "sections": [
        {"name": "instant_pocket_opener", "bars": 16, "energy": 0.80, "motif": "A", "prog": "main", "drum_mode": "midtempo_funk", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "halftime_fakeout", "bars": 8, "energy": 0.72, "motif": "A", "prog": "main", "drum_mode": "halftime_dubstep", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "slap_drop_1", "bars": 20, "energy": 0.98, "motif": "A2", "prog": "main", "drum_mode": "midtempo_funk", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "clav_rhodes_break", "bars": 12, "energy": 0.44, "motif": "B", "prog": "break", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "octave_slap_peak", "bars": 20, "energy": 1.00, "motif": "C", "prog": "peak", "mod_root": "F", "mod_scale": "phrygian", "drum_mode": "midtempo_funk", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "relay_outro", "bars": 8, "energy": 0.50, "motif": "D", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": False, "counter_on": True},
    ],
    "pauses": [
        {"name": "opener_pocket", "bar": 15, "beat_offset": 2.5, "dur_beats": 1.5, "style": "mid_drop_pocket"},
        {"name": "fakeout_vacuum", "bar": 23, "beat_offset": 1.5, "dur_beats": 2.5, "style": "fakeout_stop"},
        {"name": "drop1_cut", "bar": 35, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "pre_peak_dead_air", "bar": 55, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
        {"name": "peak_tape_stop", "bar": 67, "beat_offset": 2.0, "dur_beats": 2.0, "style": "tape_stop"},
    ],
}


NOVA_CIRCUIT = {
    "id": "fb-02",
    "title": "Nova Circuit",
    "genre": "Hyper-Trance × Hardstyle Festival Anthem",
    "bpm": 150,
    "root": "A",
    "scale": "natural_minor",
    "key_label": "A minor → C major",
    "groove": "hardstyle_drive",
    "rig": "hyper_trance",
    "role": "new",
    "structure_archetype": (
        "Cold Supersaw Hook → Rolling Drop 1 → Bell/Piano Breakdown → "
        "C-Major Key-Lift Drop 2 → Anthem Fill → Afterglow Outro"
    ),
    "recommended_engines": [
        "Surge XT (rolling psy-bass + 96-osc supersaw)",
        "Odin2 (festival anthem lead)",
        "FluidSynth (glockenspiel / tubular bells)",
        "Hardstyle/trance kit",
    ],
    "preset_palette": _palette(
        sub_bass={"engine": "surge_xt", "preset": "patches_factory/Basses/Trance Sub.fxp"},
        melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Basses/Rolling Psy Bass.fxp"},
        chords_pad={"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Leads/96 Osc Supersaw.fxp"},
        lead_melody={"engine": "odin2", "note": "Odin2 stereo unison festival lead"},
        counter_melody={"engine": "fluidsynth", "gm_program": 9, "note": "Glockenspiel hook answers"},
        drums={"engine": "internal_kit", "note": "Hardstyle kick + clap stack"},
    ),
    "vocal_rule": VOCAL_INSTRUMENTAL,
    "feedback_notes": "New hyper-trance festival track in the Solar Euphoria lane, different key and form.",
    "progressions": {
        "main": [(0, "min7", 0), (5, "maj7", 0), (2, "maj7", 0), (6, "sus4", 0)],
        "anthem": [(5, "maj7", 0), (6, "sus4", 0), (0, "min9", 0), (2, "maj7", 0)],
        "lift": [(0, "maj7", 0), (4, "maj7", 0), (5, "min7", 0), (3, "maj7", 0)],
    },
    "bass_motifs": {
        "A": [(1, 0, 1, 0.9, False), (2, 0, 1, 0.95, False), (3, 0, 1, 1.0, False), (5, 0, 1, 0.9, False), (6, 4, 1, 0.96, False), (7, 0, 1, 1.0, False), (9, 0, 1, 0.9, False), (10, 2, 1, 0.96, False), (11, 0, 1, 1.0, False), (13, 0, 1, 0.92, False), (14, 6, 1, 0.98, False), (15, 7, 1, 1.0, False)],
        "A2": [(1, 0, 1, 0.92, False), (2, 7, 1, 0.98, False), (3, 0, 1, 1.0, False), (5, 0, 1, 0.92, False), (6, 4, 1, 0.98, False), (7, 5, 1, 1.0, False), (9, 0, 1, 0.92, False), (10, 7, 1, 1.0, False), (11, 4, 1, 0.96, False), (13, 2, 1, 0.95, False), (14, 6, 1, 1.0, False), (15, 7, 1, 1.0, False)],
        "B": [(0, 0, 8, 0.85, True), (8, 4, 8, 0.9, True)],
        "C": [(1, 0, 1, 0.95, False), (2, 7, 1, 1.0, False), (3, 4, 1, 0.98, False), (5, 0, 1, 0.95, False), (6, 7, 1, 1.0, False), (7, 9, 1, 1.0, False), (9, 0, 1, 0.95, False), (10, 7, 1, 1.0, False), (11, 5, 1, 0.98, False), (13, 4, 1, 0.98, False), (14, 6, 1, 1.0, False), (15, 7, 1, 1.0, False)],
        "D": [(0, 7, 2, 0.94, False), (4, 4, 2, 0.92, False), (8, 7, 2, 0.96, False), (12, 9, 2, 0.98, False), (14, 7, 2, 1.0, False)],
    },
    "lead_motifs": {
        "A": [(0, 7, 3, 0.95), (3, 6, 3, 0.92), (6, 4, 2, 0.96), (8, 7, 4, 1.0), (12, 9, 4, 0.98)],
        "A2": [(0, 9, 2, 0.98), (2, 11, 2, 1.0), (4, 9, 2, 0.96), (6, 7, 2, 0.96), (8, 6, 3, 0.98), (11, 7, 3, 1.0), (14, 4, 2, 0.95)],
        "B": [(0, 7, 4, 0.9), (4, 9, 4, 0.94), (8, 11, 4, 0.98), (12, 9, 4, 0.95)],
        "C": [(0, 11, 2, 1.0), (2, 12, 2, 1.0), (4, 14, 4, 1.0), (8, 11, 2, 0.98), (10, 9, 2, 0.98), (12, 7, 4, 1.0)],
        "D": [(0, 14, 2, 1.0), (4, 12, 2, 0.98), (8, 11, 2, 0.96), (12, 9, 4, 0.98)],
    },
    "counter_motifs": {
        "A2": [(0, 4, 2, 0.84), (4, 7, 2, 0.86), (8, 9, 2, 0.88), (12, 7, 2, 0.86)],
        "C": [(0, 7, 2, 0.9), (4, 9, 2, 0.92), (8, 11, 2, 0.94), (12, 14, 4, 0.96)],
        "D": [(2, 11, 2, 0.88), (10, 14, 2, 0.92)],
    },
    "sections": [
        {"name": "cold_supersaw_hook", "bars": 16, "energy": 0.58, "motif": "A", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
        {"name": "rolling_drop_1", "bars": 24, "energy": 0.96, "motif": "A2", "prog": "main", "drum_mode": "hardstyle", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "bell_piano_breakdown", "bars": 16, "energy": 0.44, "motif": "B", "prog": "anthem", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "c_major_keylift_drop_2", "bars": 32, "energy": 1.00, "motif": "C", "prog": "lift", "mod_root": "C", "mod_scale": "major", "drum_mode": "hardstyle", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "anthem_fill", "bars": 16, "energy": 0.90, "motif": "D", "prog": "lift", "mod_root": "C", "mod_scale": "major", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "afterglow_outro", "bars": 8, "energy": 0.42, "motif": "A", "prog": "anthem", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
    ],
    "pauses": [
        {"name": "hook_to_drop_vacuum", "bar": 15, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
        {"name": "drop1_pocket", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "keylift_dead_air", "bar": 55, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
        {"name": "drop2_fakeout", "bar": 71, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
        {"name": "fill_tape_stop", "bar": 95, "beat_offset": 2.0, "dur_beats": 2.0, "style": "tape_stop"},
    ],
}


IVORY_UNDERTOW = {
    "id": "fb-03",
    "title": "Ivory Undertow",
    "genre": "Acoustic Piano × Liquid Melodic DnB",
    "bpm": 174,
    "root": "C#",
    "scale": "natural_minor",
    "key_label": "C# minor → E major",
    "groove": "liquid_roller",
    "rig": "jumpup_dnb",
    "role": "new",
    "structure_archetype": (
        "Piano Intro → Rolling Build → Liquid Drop 1 → Harp/Piano Bridge → "
        "E-Major Drop 2 → Counter Fill → Piano Resolve"
    ),
    "recommended_engines": [
        "FluidSynth (Acoustic Grand Piano + Concert Harp)",
        "Surge XT (liquid sub + soft Reese)",
        "Odin2 (air pad / glass counter)",
        "Liquid DnB kit",
    ],
    "preset_palette": _palette(
        sub_bass={"engine": "surge_xt", "preset": "patches_factory/Basses/Liquid Sub.fxp"},
        melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Vospi/Basses/Soft Liquid Reese.fxp"},
        chords_pad={"engine": "fluidsynth", "gm_program": 0, "note": "Acoustic Grand Piano"},
        lead_melody={"engine": "fluidsynth", "gm_program": 46, "note": "Orchestral Harp answers over piano"},
        counter_melody={"engine": "odin2", "note": "Odin2 glass air counter-melody"},
        drums={"engine": "internal_kit", "note": "Liquid two-step with ghost rims"},
    ),
    "vocal_rule": VOCAL_INSTRUMENTAL,
    "feedback_notes": "New piano-led liquid DnB in the Glass Meridian lane, different key and modulation.",
    "progressions": {
        "main": [(0, "min9", 0), (5, "maj7", 0), (2, "maj7", 0), (6, "sus4", 0)],
        "bridge": [(3, "min7", 0), (6, "maj7", 0), (0, "min9", 0), (4, "sus4", 0)],
        "lift": [(0, "maj7", 0), (3, "maj7", 0), (5, "min7", 0), (4, "sus4", 0)],
    },
    "bass_motifs": {
        "A": [(0, 0, 5, 1.0, True), (6, 4, 2, 0.9, True), (10, 2, 4, 0.96, False), (14, 6, 2, 0.92, True)],
        "A2": [(0, 0, 3, 1.0, False), (4, 7, 2, 0.95, True), (7, 4, 3, 0.92, True), (10, 2, 3, 1.0, False), (14, 1, 2, 0.94, True)],
        "B": [(0, 0, 8, 0.84, True), (8, 5, 8, 0.88, True)],
        "C": [(0, 0, 3, 1.0, True), (3, 2, 3, 0.96, True), (6, 4, 2, 1.0, False), (10, 7, 3, 1.0, True), (13, 5, 3, 0.95, True)],
        "D": [(0, 0, 4, 0.94, True), (6, 4, 2, 0.9, False), (10, 7, 4, 0.96, True), (14, 2, 2, 0.92, False)],
    },
    "lead_motifs": {
        "A": [(0, 4, 3, 0.88), (4, 6, 3, 0.92), (8, 7, 4, 0.95), (12, 4, 4, 0.88)],
        "A2": [(0, 7, 2, 0.96), (3, 6, 2, 0.92), (6, 4, 3, 0.98), (10, 2, 3, 0.95), (14, 4, 2, 0.92)],
        "B": [(0, 9, 4, 0.9), (6, 7, 4, 0.92), (10, 4, 6, 0.88)],
        "C": [(0, 7, 2, 1.0), (2, 9, 2, 1.0), (5, 11, 3, 1.0), (8, 9, 2, 0.95), (10, 7, 3, 0.98), (14, 6, 2, 0.95)],
        "D": [(0, 11, 3, 0.94), (4, 9, 3, 0.92), (8, 7, 3, 0.96), (12, 4, 4, 0.9)],
    },
    "counter_motifs": {
        "A2": [(2, 9, 2, 0.78), (11, 7, 3, 0.84)],
        "C": [(0, 4, 2, 0.82), (6, 7, 2, 0.88), (12, 11, 4, 0.9)],
        "D": [(1, 12, 2, 0.86), (9, 9, 2, 0.88)],
    },
    "sections": [
        {"name": "piano_intro", "bars": 16, "energy": 0.40, "motif": "B", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
        {"name": "rolling_build", "bars": 8, "energy": 0.68, "motif": "A", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "liquid_drop_1", "bars": 32, "energy": 0.98, "motif": "A2", "prog": "main", "drum_mode": "liquid_dnb", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "harp_piano_bridge", "bars": 16, "energy": 0.44, "motif": "B", "prog": "bridge", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "e_major_drop_2", "bars": 32, "energy": 1.00, "motif": "C", "prog": "lift", "mod_root": "E", "mod_scale": "major", "drum_mode": "liquid_dnb", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "counter_fill", "bars": 8, "energy": 0.78, "motif": "D", "prog": "lift", "mod_root": "E", "mod_scale": "major", "drum_mode": "liquid_dnb", "chords_on": True, "bass_on": True, "lead_on": False, "counter_on": True},
        {"name": "piano_resolve", "bars": 8, "energy": 0.38, "motif": "B", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
    ],
    "pauses": [
        {"name": "build_dead_air", "bar": 23, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
        {"name": "drop1_pocket", "bar": 39, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "bridge_breath", "bar": 71, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
        {"name": "drop2_fakeout", "bar": 87, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
        {"name": "fill_tape_stop", "bar": 111, "beat_offset": 2.0, "dur_beats": 2.0, "style": "tape_stop"},
    ],
}


PRISM_COLLAPSE_REWORK = {
    "id": "v4_03_prism_collapse",
    "title": "Prism Collapse",
    "genre": "Piano/Harp × Hyper-Trance Festival",
    "bpm": 150,
    "root": "G",
    "scale": "natural_minor",
    "key_label": "G minor → Bb major",
    "groove": "trance_hyper_tight",
    "rig": "hyper_trance",
    "role": "reworked",
    "replaces": "v4_03_prism_collapse",
    "structure_archetype": (
        "Piano/Harp Motif → Tape-Stop Vacuum → Trance Drop 1 → Brand-New Bridge → "
        "Fakeout Slam → Bb-Major Festival Drop 2 → Harp Outro"
    ),
    "recommended_engines": [
        "FluidSynth (Grand Piano + Concert Harp)",
        "Surge XT (supersaw + rolling trance bass)",
        "Odin2 (festival lead)",
        "Trance/hardstyle kit",
    ],
    "preset_palette": _palette(
        sub_bass={"engine": "surge_xt", "preset": "patches_factory/Basses/Festival Sub.fxp"},
        melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Trance Roller.fxp"},
        chords_pad={"engine": "fluidsynth", "gm_program": 0, "note": "Acoustic Grand Piano"},
        lead_melody={"engine": "fluidsynth", "gm_program": 46, "note": "Orchestral Harp motif"},
        counter_melody={"engine": "odin2", "note": "Odin2 festival counter lead"},
        drums={"engine": "internal_kit", "note": "Hyper-trance / hardstyle kit"},
    ),
    "vocal_rule": VOCAL_INSTRUMENTAL,
    "feedback_notes": (
        "Reworked away from color-bass/riddim into the liked hyper-trance / piano lane. "
        "Original comb-growl color-bass identity is dropped."
    ),
    "progressions": {
        "main": [(0, "min9", 0), (5, "maj7", 0), (2, "maj7", 0), (6, "sus4", 0)],
        "bridge": [(3, "min7", 0), (6, "sus4", 0), (0, "min9", 0), (4, "dom7", 0)],
        "lift": [(0, "maj7", 0), (3, "maj7", 0), (5, "min7", 0), (4, "sus4", 0)],
    },
    "bass_motifs": {
        "A": [(0, 0, 2, 0.96, False), (4, 4, 2, 0.94, False), (8, 0, 2, 1.0, False), (12, 7, 2, 0.96, True)],
        "A2": [(1, 0, 1, 0.92, False), (2, 7, 1, 0.98, False), (3, 0, 1, 1.0, False), (5, 0, 1, 0.92, False), (6, 4, 1, 0.98, False), (7, 5, 1, 1.0, False), (9, 0, 1, 0.92, False), (10, 7, 1, 1.0, False), (11, 4, 1, 0.96, False), (13, 2, 1, 0.95, False), (14, 6, 1, 1.0, False), (15, 7, 1, 1.0, False)],
        "B": [(0, 0, 8, 0.84, True), (8, 4, 8, 0.88, True)],
        "C": [(1, 0, 1, 0.95, False), (2, 7, 1, 1.0, False), (3, 4, 1, 0.98, False), (5, 0, 1, 0.95, False), (6, 7, 1, 1.0, False), (7, 9, 1, 1.0, False), (9, 0, 1, 0.95, False), (10, 7, 1, 1.0, False), (11, 5, 1, 0.98, False), (13, 4, 1, 0.98, False), (14, 6, 1, 1.0, False), (15, 7, 1, 1.0, False)],
        "D": [(0, 4, 2, 0.9, False), (4, 7, 2, 0.94, False), (8, 9, 2, 0.96, False), (12, 7, 4, 0.98, True)],
    },
    "lead_motifs": {
        "A": [(0, 7, 3, 0.92), (4, 4, 3, 0.9), (8, 9, 4, 0.96), (12, 7, 4, 0.94)],
        "A2": [(0, 9, 2, 0.98), (2, 11, 2, 1.0), (4, 9, 2, 0.96), (6, 7, 2, 0.96), (8, 6, 3, 0.98), (11, 7, 3, 1.0), (14, 4, 2, 0.95)],
        "B": [(0, 4, 4, 0.86), (4, 7, 4, 0.92), (8, 9, 4, 0.94), (12, 11, 4, 0.96)],
        "C": [(0, 11, 2, 1.0), (2, 12, 2, 1.0), (4, 14, 4, 1.0), (8, 11, 2, 0.98), (10, 9, 2, 0.98), (12, 7, 4, 1.0)],
        "D": [(0, 7, 2, 0.9), (4, 9, 2, 0.94), (8, 11, 4, 0.96)],
    },
    "counter_motifs": {
        "A2": [(0, 4, 2, 0.84), (8, 9, 2, 0.88)],
        "C": [(2, 7, 2, 0.9), (6, 11, 2, 0.92), (12, 14, 4, 0.96)],
        "D": [(0, 12, 2, 0.86), (8, 9, 2, 0.9)],
    },
    "sections": [
        {"name": "piano_harp_intro", "bars": 16, "energy": 0.44, "motif": "B", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
        {"name": "trance_drop_1", "bars": 24, "energy": 0.98, "motif": "A2", "prog": "main", "drum_mode": "hardstyle", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "new_melody_bridge", "bars": 16, "energy": 0.46, "motif": "B", "prog": "bridge", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "fakeout_slam", "bars": 8, "energy": 0.78, "motif": "A", "prog": "bridge", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "bb_major_festival_drop_2", "bars": 32, "energy": 1.00, "motif": "C", "prog": "lift", "mod_root": "Bb", "mod_scale": "major", "drum_mode": "hardstyle", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "harp_outro", "bars": 12, "energy": 0.36, "motif": "D", "prog": "main", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": True},
    ],
    "pauses": [
        {"name": "tape_stop_silence_drop1", "bar": 15, "beat_offset": 2.0, "dur_beats": 2.0, "style": "tape_stop"},
        {"name": "drop1_mid_pocket", "bar": 27, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "fakeout_slam_vacuum", "bar": 63, "beat_offset": 1.5, "dur_beats": 2.5, "style": "fakeout_stop"},
        {"name": "drop2_final_breath", "bar": 79, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "outro_breath", "bar": 95, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
    ],
}


def _aligned_blackout() -> dict:
    return {
        "id": "v4_01_blackout_siren",
        "title": "Blackout Siren",
        "genre": "Festival Dancefloor / Jump-Up DnB",
        "bpm": 174,
        "root": "F",
        "scale": "natural_minor",
        "key_label": "F natural_minor",
        "groove": "dnb_neuro_shuffle",
        "rig": "jumpup_dnb",
        "role": "aligned",
        "structure_archetype": "Cold Siren Intro → 4-Bar Sub-Only Fakeout → Melodic Drop 1 → Piano Breakdown → Key-Lift Drop 2 (Ab Major)",
        "recommended_engines": [
            "Surge XT (808er Than 808 + Neuro bass)",
            "FluidSynth (Acoustic Grand Piano breakdown)",
            "Odin2 (stereo unison rave lead)",
            "Club DnB Kit",
        ],
        "preset_palette": _palette(
            sub_bass={"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Basses/808er Than 808.fxp"},
            melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Altenberg/Basses/Neuro.fxp"},
            chords_pad={"engine": "fluidsynth", "gm_program": 0, "note": "Acoustic Grand Piano breakdown + Surge pad"},
            lead_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Giana Brotherz/Basses/Wobbler.fxp"},
            counter_melody={"engine": "odin2", "note": "Odin2 stereo unison rave lead"},
        ),
        "vocal_rule": VOCAL_INSTRUMENTAL,
        "feedback_notes": "Aligned v4 blueprint included for engine render. Instrumental only.",
        "progressions": {
            "main": [(0, "min9", 0), (5, "maj7", 0), (2, "maj7", 0), (6, "sus4", 0)],
            "lift": [(2, "maj7", 0), (6, "sus4", 0), (0, "min9", 0), (3, "min7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 5, 1.0, True), (6, 4, 2, 0.92, True), (10, 2, 4, 0.98, False), (14, 6, 2, 0.94, True)],
            "A2": [(0, 0, 3, 1.0, False), (4, 7, 2, 0.96, True), (7, 4, 3, 0.94, True), (10, 2, 3, 1.0, False), (14, 1, 2, 0.96, True)],
            "B": [(0, 0, 8, 0.86, True), (8, 5, 8, 0.92, True)],
            "C": [(0, 0, 3, 1.0, True), (3, 2, 3, 0.98, True), (6, 4, 2, 1.0, False), (10, 7, 3, 1.0, True), (13, 5, 3, 0.96, True)],
        },
        "lead_motifs": {
            "A": [(0, 4, 3, 0.9), (4, 6, 3, 0.94), (8, 7, 4, 0.98), (12, 4, 4, 0.9)],
            "A2": [(0, 7, 2, 0.98), (3, 6, 2, 0.94), (6, 4, 3, 1.0), (10, 2, 3, 0.96), (14, 4, 2, 0.94)],
            "B": [(0, 9, 4, 0.9), (6, 7, 4, 0.92), (10, 4, 6, 0.88)],
            "C": [(0, 7, 2, 1.0), (2, 9, 2, 1.0), (5, 11, 3, 1.0), (8, 9, 2, 0.96), (10, 7, 3, 1.0), (14, 6, 2, 0.96)],
        },
        "counter_motifs": {
            "A2": [(2, 9, 2, 0.82), (11, 7, 3, 0.88)],
            "C": [(0, 4, 2, 0.86), (6, 7, 2, 0.9), (12, 11, 4, 0.94)],
        },
        "sections": [
            {"name": "cold_siren_intro", "bars": 12, "energy": 0.55, "motif": "A", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
            {"name": "sub_only_fakeout", "bars": 4, "energy": 0.78, "motif": "A", "prog": "main", "drum_mode": "none", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
            {"name": "melodic_drop_1", "bars": 32, "energy": 1.0, "motif": "A2", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "acoustic_piano_breakdown", "bars": 16, "energy": 0.42, "motif": "B", "prog": "lift", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
            {"name": "key_lift_drop_2", "bars": 32, "energy": 1.0, "motif": "C", "prog": "lift", "mod_root": "Ab", "mod_scale": "major", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "outro_roller", "bars": 12, "energy": 0.5, "motif": "A", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "pre_fakeout_breath", "bar": 11, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
            {"name": "fakeout_to_drop1_vacuum", "bar": 15, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
            {"name": "drop1_mid_pocket", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "key_lift_pre_drop_vacuum", "bar": 63, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
        ],
    }


def _aligned_warehouse() -> dict:
    return {
        "id": "v4_02_warehouse_909",
        "title": "Warehouse 909",
        "genre": "Peak-Time Acid / Hard Techno",
        "bpm": 144,
        "root": "C#",
        "scale": "phrygian",
        "key_label": "C# phrygian",
        "groove": "hard_techno_drive",
        "rig": "acid_techno",
        "role": "aligned",
        "structure_archetype": "Cold Kick/Rumble Start → Acid Unmute → Reverb-Cut Slam → Bass-Only Tribal Bridge → Warehouse Overdrive",
        "recommended_engines": [
            "Surge XT (Simple 808 + 303 acid)",
            "Odin2 (rave stabs via Golden Chord / acid bassline)",
            "Industrial 909 Kit",
        ],
        "preset_palette": _palette(
            sub_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Leads/Simple 808.fxp"},
            melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Everybody Needs A 303, Really.fxp"},
            chords_pad={"engine": "surge_xt", "preset": "patches_3rdparty/Inigo Kennedy/Atmospheres/Alone.fxp"},
            lead_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Leads/Golden Chord.fxp"},
            counter_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Basses/Acid Bassline 1 .fxp"},
        ),
        "vocal_rule": VOCAL_INSTRUMENTAL,
        "feedback_notes": "Aligned v4 blueprint included for engine render.",
        "progressions": {
            "main": [(0, "min7", 0), (0, "min7", 0), (1, "phryg_bII", 0), (6, "min7", 0)],
            "tension": [(1, "phryg_bII", 0), (4, "sus4", 0), (1, "phryg_bII", 0), (0, "min7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 2, 1.0, False), (3, 0, 2, 0.92, True), (6, 1, 2, 0.96, False), (10, 0, 3, 1.0, True), (14, 6, 2, 0.92, False)],
            "A2": [(0, 0, 2, 1.0, False), (2, 7, 2, 0.94, True), (6, 1, 2, 1.0, False), (9, 4, 2, 0.92, True), (12, 0, 2, 1.0, False), (14, 1, 2, 0.96, True)],
            "B": [(0, 0, 6, 0.92, True), (8, 1, 6, 0.96, True)],
            "C": [(0, 0, 1.5, 1.0, False), (2, 0, 1.5, 0.92, False), (4, 1, 2, 1.0, True), (7, 4, 2, 0.96, False), (10, 7, 2, 1.0, True), (13, 1, 3, 1.0, True)],
        },
        "lead_motifs": {
            "A": [(0, 0, 2, 0.9), (3, 1, 2, 0.95), (6, 4, 3, 1.0), (10, 3, 2, 0.9), (14, 1, 2, 0.95)],
            "A2": [(0, 4, 2, 0.96), (3, 5, 2, 1.0), (6, 7, 3, 1.0), (10, 4, 2, 0.94), (13, 1, 3, 1.0)],
            "B": [(0, 7, 6, 0.88), (8, 8, 6, 0.94)],
            "C": [(0, 7, 2, 1.0), (2, 8, 2, 0.96), (5, 7, 2, 1.0), (8, 4, 2, 0.96), (10, 1, 3, 1.0), (14, 0, 2, 1.0)],
        },
        "counter_motifs": {
            "A2": [(4, 7, 2, 0.84), (12, 8, 2, 0.88)],
            "C": [(3, 11, 2, 0.88), (11, 8, 3, 0.92)],
        },
        "sections": [
            {"name": "cold_rumble_opener", "bars": 16, "energy": 0.88, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "rave_stab_climax_1", "bars": 24, "energy": 1.0, "motif": "A2", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "tribal_bass_bridge", "bars": 16, "energy": 0.62, "motif": "B", "prog": "tension", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": False, "counter_on": False},
            {"name": "warehouse_overdrive", "bars": 32, "energy": 1.0, "motif": "C", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "dj_outro", "bars": 12, "energy": 0.55, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "hard_reverb_cut_slam", "bar": 15, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
            {"name": "climax1_pocket_cut", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "stutter_stop_1", "bar": 54, "beat_offset": 2.0, "dur_beats": 1.5, "style": "fakeout_stop"},
            {"name": "stutter_stop_2_slam", "bar": 55, "beat_offset": 2.0, "dur_beats": 2.0, "style": "vacuum_pre_drop"},
        ],
    }


def _aligned_kinetix() -> dict:
    return {
        "id": "v4_04_kinetix",
        "title": "Kinetix",
        "genre": "Peak-Hour Melodic Tech House",
        "bpm": 128,
        "root": "A",
        "scale": "dorian",
        "key_label": "A dorian",
        "groove": "house_mpc_58",
        "rig": "tech_house",
        "role": "aligned",
        "structure_archetype": "Instant DJ Groove → Main Festival Groove → Filter-Sweep Break → Stacked Stab Peak → DJ Mix Outro",
        "recommended_engines": [
            "Surge XT (Tight FM Bass + Fresh FM Bass + House Of Chords)",
            "Surge XT (Classic Organ Bass + FM Donk)",
            "909/Latin Perc Kit",
        ],
        "preset_palette": _palette(
            sub_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Rozzer/Basses/Tight FM Bass.fxp"},
            melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Bass/Fresh FM Bass.fxp"},
            chords_pad={"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Pads/House Of Chords.fxp"},
            lead_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Classic Organ Bass + Bonus Organ.fxp"},
            counter_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Basses/FM Donk.fxp"},
        ),
        "vocal_rule": VOCAL_INSTRUMENTAL,
        "feedback_notes": "Aligned v4 blueprint. Original 1-bar silence trimmed to 1.41s to keep pauses inside 0.4–1.5s.",
        "progressions": {
            "main": [(0, "min9", 0), (3, "dom7", 0), (5, "min7", 0), (6, "maj7", 0)],
            "peak": [(3, "dom7", 0), (4, "min7", 0), (0, "min9", 0), (6, "maj7", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 2, 0.96, False), (3, 0, 2, 0.92, False), (6, 2, 2, 0.98, True), (10, 3, 2, 0.94, False), (14, 4, 2, 1.0, True)],
            "A2": [(0, 0, 2, 1.0, False), (3, 4, 2, 0.95, True), (6, 3, 2, 0.98, False), (9, 2, 2, 0.94, True), (12, 0, 2, 1.0, False), (14, 6, 2, 0.96, True)],
            "B": [(0, 0, 6, 0.88, True), (8, 3, 6, 0.92, True)],
            "C": [(0, 0, 2, 1.0, False), (2, 7, 2, 0.96, True), (6, 4, 2, 1.0, False), (10, 3, 3, 0.98, True), (14, 2, 2, 1.0, False)],
        },
        "lead_motifs": {
            "A": [(2, 4, 2, 0.88), (6, 6, 2, 0.92), (10, 7, 3, 0.94), (14, 4, 2, 0.88)],
            "A2": [(0, 7, 2, 0.96), (3, 9, 2, 0.98), (6, 7, 2, 0.94), (10, 6, 3, 0.98), (14, 4, 2, 0.94)],
            "B": [(0, 9, 4, 0.9), (6, 7, 4, 0.92), (12, 6, 4, 0.9)],
            "C": [(0, 9, 2, 1.0), (3, 11, 2, 1.0), (6, 9, 3, 0.98), (10, 7, 2, 0.98), (12, 6, 2, 0.98), (14, 4, 2, 0.96)],
        },
        "counter_motifs": {
            "A2": [(4, 9, 2, 0.84), (12, 11, 2, 0.88)],
            "C": [(2, 7, 2, 0.88), (8, 9, 2, 0.92), (14, 11, 2, 0.94)],
        },
        "sections": [
            {"name": "instant_dj_groove", "bars": 16, "energy": 0.78, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "main_festival_groove", "bars": 24, "energy": 0.94, "motif": "A2", "prog": "main", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "filter_sweep_breakdown", "bars": 16, "energy": 0.46, "motif": "B", "prog": "peak", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "stacked_stab_peak", "bars": 28, "energy": 1.0, "motif": "C", "prog": "peak", "drum_mode": "four_on_floor", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "dj_mix_outro", "bars": 8, "energy": 0.55, "motif": "A", "prog": "main", "drum_mode": "four_on_floor", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "two_beat_drum_out_pocket", "bar": 15, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "groove_mid_cut", "bar": 31, "beat_offset": 2.5, "dur_beats": 1.5, "style": "mid_drop_pocket"},
            {"name": "pre_peak_dead_air", "bar": 55, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
            {"name": "peak_bar16_pocket", "bar": 71, "beat_offset": 2.5, "dur_beats": 1.5, "style": "mid_drop_pocket"},
        ],
    }


def _aligned_riftwalker() -> dict:
    return {
        "id": "v4_05_riftwalker",
        "title": "Riftwalker",
        "genre": "Dark Atmospheric Jungle / Liquid-Neuro Roller",
        "bpm": 170,
        "root": "D",
        "scale": "natural_minor",
        "key_label": "D natural_minor",
        "groove": "dnb_neuro_shuffle",
        "rig": "jungle_reese",
        "role": "aligned",
        "structure_archetype": "Dark Rain/Sub Intro → Evolving Reese Drop → Jazz-Chord Rhodes Bridge → Half-Time Switch → Rolling Jungle Finale",
        "recommended_engines": [
            "Surge XT (From Subs To Reeses + Primitive Reese)",
            "FluidSynth (Electric Piano Rhodes)",
            "Surge XT (Shimmer Glimmer + Taped Plucks)",
        ],
        "preset_palette": _palette(
            sub_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Bass/From Subs To Reeses & Back Again.fxp"},
            melodic_bass={"engine": "surge_xt", "preset": "patches_3rdparty/Vospi/Basses/Primitive Reese.fxp"},
            chords_pad={"engine": "fluidsynth", "gm_program": 4, "note": "Electric Piano Rhodes jazz chords + Surge shimmer pad"},
            lead_melody={"engine": "surge_xt", "preset": "patches_3rdparty/Bluelight/Pads/Shimmer Glimmer Goes Dirt.fxp"},
            counter_melody={"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Plucks/Taped Plucks.fxp"},
        ),
        "vocal_rule": VOCAL_INSTRUMENTAL,
        "feedback_notes": "Aligned v4 blueprint included for engine render.",
        "progressions": {
            "main": [(0, "min9", 0), (6, "maj7", 0), (5, "maj7", 0), (4, "min7", 0)],
            "jazz": [(3, "min9", 0), (6, "dom7", 0), (2, "maj7", 0), (0, "min9", 0)],
        },
        "bass_motifs": {
            "A": [(0, 0, 5, 1.0, True), (6, 3, 2, 0.92, True), (10, 4, 4, 0.98, True), (14, 6, 2, 0.94, True)],
            "A2": [(0, 0, 3, 1.0, True), (4, 5, 2, 0.96, True), (7, 4, 3, 0.94, True), (10, 2, 3, 1.0, False), (14, 0, 2, 0.96, True)],
            "B": [(0, 0, 8, 0.85, True), (8, 3, 8, 0.9, True)],
            "C": [(0, 0, 3, 1.0, True), (3, 4, 3, 0.98, True), (6, 7, 2, 1.0, True), (10, 5, 3, 1.0, True), (13, 3, 3, 0.96, True)],
        },
        "lead_motifs": {
            "A": [(0, 4, 4, 0.88), (6, 6, 4, 0.92), (10, 7, 6, 0.95)],
            "A2": [(0, 7, 3, 0.95), (4, 6, 3, 0.92), (8, 4, 4, 0.96), (12, 2, 4, 0.94)],
            "B": [(0, 9, 4, 0.9), (6, 7, 4, 0.92), (12, 4, 4, 0.88)],
            "C": [(0, 7, 2, 0.98), (3, 9, 3, 1.0), (6, 11, 4, 1.0), (10, 9, 3, 0.96), (14, 7, 2, 0.96)],
        },
        "counter_motifs": {
            "A2": [(2, 9, 2, 0.8), (10, 7, 3, 0.84)],
            "C": [(0, 4, 2, 0.84), (6, 7, 2, 0.88), (12, 9, 4, 0.92)],
        },
        "sections": [
            {"name": "rain_sub_intro", "bars": 16, "energy": 0.42, "motif": "B", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": False, "counter_on": False},
            {"name": "evolving_reese_drop_1", "bars": 32, "energy": 0.96, "motif": "A2", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "jazz_rhodes_bridge", "bars": 16, "energy": 0.45, "motif": "B", "prog": "jazz", "drum_mode": "none", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "halftime_switch", "bars": 8, "energy": 0.85, "motif": "A", "prog": "main", "drum_mode": "halftime_dubstep", "chords_on": False, "bass_on": True, "lead_on": True, "counter_on": False},
            {"name": "rolling_jungle_finale", "bars": 32, "energy": 1.0, "motif": "C", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
            {"name": "atmo_outro", "bars": 12, "energy": 0.45, "motif": "B", "prog": "main", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": False, "lead_on": False, "counter_on": False},
        ],
        "pauses": [
            {"name": "intro_breath_cutout", "bar": 15, "beat_offset": 2.5, "dur_beats": 1.5, "style": "vacuum_pre_drop"},
            {"name": "drop1_bar16_pocket", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
            {"name": "halftime_entry_vacuum", "bar": 63, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
            {"name": "switch_to_finale_cut", "bar": 71, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
        ],
    }


FEEDBACK_SPECS: List[dict] = [
    VOLT_FUNK_REVISED,
    CHROME_RELAY,
    NOVA_CIRCUIT,
    IVORY_UNDERTOW,
    PRISM_COLLAPSE_REWORK,
    _aligned_blackout(),
    _aligned_warehouse(),
    _aligned_kinetix(),
    _aligned_riftwalker(),
]


def all_feedback_specs() -> List[dict]:
    return [deepcopy(spec) for spec in FEEDBACK_SPECS]

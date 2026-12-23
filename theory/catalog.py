"""Track catalog: specialist blueprints plus the jungle sound-world rig."""

from __future__ import annotations

from copy import deepcopy
from typing import Dict, List

from theory.rave_theory_engine import RAVE_SPECS

# Maps each compiled blueprint to a radically distinct synth/drum rig.
RIG_BY_BLUEPRINT: Dict[str, str] = {
    "rave_bp_01_hard_techno": "acid_techno",
    "rave_bp_02_neuro_dancefloor_dnb": "jumpup_dnb",
    "rave_bp_03_color_bass_dubstep": "color_bass",
    "rave_bp_04_peak_melodic_house": "tech_house",
    "rave_bp_05_hyper_trance_rave": "hyper_trance",
    "rave_bp_06_jungle_liquid_neuro": "jungle_reese",
}

SITE_META: Dict[str, dict] = {
    "rave_bp_01_hard_techno": {
        "id": "v4-01",
        "filename": "01_cathode_ritual_acid_techno.mp3",
        "theme": {"primary": "#ff2d55", "secondary": "#ffe66d", "bg": "#090407"},
        "defaultEngine": "tunnel",
        "collection": "v4_rave",
    },
    "rave_bp_02_neuro_dancefloor_dnb": {
        "id": "v4-02",
        "filename": "02_kinetic_fracture_neuro_dnb.mp3",
        "theme": {"primary": "#00f5d4", "secondary": "#7c5cff", "bg": "#04090a"},
        "defaultEngine": "matrix",
        "collection": "v4_rave",
    },
    "rave_bp_03_color_bass_dubstep": {
        "id": "v4-03",
        "filename": "03_prism_leviathan_color_bass.mp3",
        "theme": {"primary": "#c77dff", "secondary": "#80ffdb", "bg": "#07040e"},
        "defaultEngine": "nebula",
        "collection": "v4_rave",
    },
    "rave_bp_04_peak_melodic_house": {
        "id": "v4-04",
        "filename": "04_mirage_afterhours_tech_house.mp3",
        "theme": {"primary": "#f4a261", "secondary": "#2a9d8f", "bg": "#0a0704"},
        "defaultEngine": "scope",
        "collection": "v4_rave",
    },
    "rave_bp_05_hyper_trance_rave": {
        "id": "v4-05",
        "filename": "05_helios_overdrive_hyper_trance.mp3",
        "theme": {"primary": "#ffd166", "secondary": "#ef476f", "bg": "#0a0704"},
        "defaultEngine": "eclipse",
        "collection": "v4_rave",
    },
    "rave_bp_06_jungle_liquid_neuro": {
        "id": "v4-06",
        "filename": "06_obsidian_canopy_jungle_reese.mp3",
        "theme": {"primary": "#84cc16", "secondary": "#22d3ee", "bg": "#050904"},
        "defaultEngine": "tunnel",
        "collection": "v4_rave",
    },
}

JUNGLE_SPEC = {
    "id": "rave_bp_06_jungle_liquid_neuro",
    "title": "Obsidian Canopy",
    "genre": "Dark Atmospheric Jungle × Liquid-Neuro Roller",
    "bpm": 170,
    "root": "C",
    "scale": "natural_minor",
    "groove": "dnb_neuro_shuffle",
    "structure_archetype": "Mist Intro → Amen Fakeout → Liquid Roller → Neuro Reese Drop → Half-Time Vacuum",
    "recommended_engines": [
        "Internal Reese + notch engine",
        "FluidSynth (lush string/pad bed)",
        "Sliced jungle break kit",
    ],
    "vocal_rule": "100% pure instrumental",
    "progressions": {
        "main": [(0, "min9", 0), (5, "maj7", 0), (3, "min7", 0), (6, "sus4", 0)],
        "dark": [(0, "min7", 0), (1, "phryg_bII", 0), (0, "min7", 0), (4, "sus4", 0)],
    },
    "bass_motifs": {
        "A": [(0, 0, 6, 1.0, True), (8, 4, 4, 0.94, True), (13, 2, 3, 0.96, True)],
        "A2": [(0, 0, 3, 1.0, True), (4, 7, 3, 0.95, True), (8, 5, 3, 0.98, True), (12, 3, 4, 0.96, True)],
        "B": [(0, 0, 8, 0.86, True), (8, 6, 8, 0.9, True)],
        "C": [(0, 0, 2, 1.0, True), (3, 2, 2, 0.96, True), (6, 4, 3, 1.0, True), (10, 7, 3, 0.98, True), (14, 5, 2, 1.0, True)],
    },
    "lead_motifs": {
        "A": [(0, 7, 4, 0.86), (6, 4, 3, 0.9), (10, 9, 4, 0.92)],
        "A2": [(0, 4, 2, 0.94), (3, 7, 2, 0.96), (7, 9, 3, 0.98), (12, 7, 3, 0.94)],
        "B": [(0, 9, 6, 0.84), (8, 7, 6, 0.88)],
        "C": [(0, 11, 2, 1.0), (3, 9, 2, 0.96), (6, 7, 3, 0.98), (10, 4, 3, 0.95), (14, 7, 2, 1.0)],
    },
    "counter_motifs": {
        "A2": [(2, 11, 2, 0.78), (10, 9, 3, 0.82)],
        "C": [(1, 4, 2, 0.84), (8, 7, 2, 0.88), (13, 11, 3, 0.9)],
    },
    "sections": [
        {"name": "mist_pad_intro", "bars": 16, "energy": 0.38, "motif": "B", "prog": "dark", "drum_mode": "none", "chords_on": True, "bass_on": False, "lead_on": True, "counter_on": False},
        {"name": "amen_fakeout_roller", "bars": 16, "energy": 0.82, "motif": "A", "prog": "main", "drum_mode": "halftime_dubstep", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "liquid_jungle_drop", "bars": 32, "energy": 1.00, "motif": "A2", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "underwater_break", "bars": 16, "energy": 0.42, "motif": "B", "prog": "dark", "drum_mode": "minimal_perc", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False},
        {"name": "neuro_reese_drop_2", "bars": 32, "energy": 1.00, "motif": "C", "prog": "main", "mod_root": "Eb", "mod_scale": "natural_minor", "drum_mode": "dnb_two_step", "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": True},
        {"name": "canopy_outro", "bars": 16, "energy": 0.48, "motif": "A", "prog": "main", "drum_mode": "dnb_two_step", "chords_on": False, "bass_on": True, "lead_on": False, "counter_on": False},
    ],
    "pauses": [
        {"name": "intro_vacuum", "bar": 15, "beat_offset": 1.5, "dur_beats": 2.5, "style": "vacuum_pre_drop"},
        {"name": "fakeout_stop", "bar": 31, "beat_offset": 2.0, "dur_beats": 2.0, "style": "fakeout_stop"},
        {"name": "drop_pocket", "bar": 47, "beat_offset": 2.0, "dur_beats": 2.0, "style": "mid_drop_pocket"},
        {"name": "pre_drop2_dead_air", "bar": 79, "beat_offset": 1.0, "dur_beats": 3.0, "style": "vacuum_pre_drop"},
        {"name": "finale_tape_stop", "bar": 103, "beat_offset": 2.0, "dur_beats": 2.0, "style": "tape_stop"},
    ],
}


def all_specs() -> List[dict]:
    specs = [deepcopy(s) for s in RAVE_SPECS]
    specs.append(deepcopy(JUNGLE_SPEC))
    return specs


def spec_by_id(spec_id: str) -> dict:
    for spec in all_specs():
        if spec["id"] == spec_id:
            return spec
    raise KeyError(spec_id)

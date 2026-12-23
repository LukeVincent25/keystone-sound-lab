"""Showcase stem maps. Prism Collapse is rendered as hyper-trance, never color-bass."""

from __future__ import annotations

# Each stem records the real engine and preset that must render it.
# Color-bass / riddim / growl / wobble / comb presets are intentionally absent.

SHOWCASE = {
    "v4_01_blackout_siren": {
        "rig": "piano_liquid_dnb",
        "title": "Blackout Siren",
        "filename": "01_blackout_siren_piano_liquid_dnb.mp3",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Basses/808er Than 808.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Altenberg/Basses/Neuro.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 0, "preset": "Acoustic Grand Piano"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Leads/Golden Chord.fxp"},
            "counter_melody": {"engine": "odin2", "preset": "Odin2 default unison lead"},
        },
    },
    "v4_02_warehouse_909": {
        "rig": "acid_techno",
        "title": "Warehouse 909",
        "filename": "02_warehouse_909_acid_techno.mp3",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Leads/Simple 808.fxp"},
            "melodic_bass": {
                "engine": "surge_xt",
                "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Everybody Needs A 303, Really.fxp",
            },
            "chords_pad": {"engine": "surge_xt", "preset": "patches_3rdparty/Inigo Kennedy/Atmospheres/Alone.fxp"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Leads/JP8K Supersaw.fxp"},
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Basses/Acid Bassline 1.fxp"},
        },
    },
    "v4_03_prism_collapse": {
        "rig": "hyper_trance_festival",
        "title": "Prism Collapse",
        "filename": "03_prism_collapse_hyper_trance.mp3",
        "note": "Blueprint genre was color-bass; Luke rated alien color-bass/riddim 1 star, so this stem map is hyper-trance festival with piano, supersaw, and trance bass. No growl, comb, or wobble presets.",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Basses/Bonsai 808.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Rozzer/Basses/Trance Seq Bass.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 0, "preset": "Acoustic Grand Piano"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Leads/96 Osc Supersaw.fxp"},
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Argitoth/Leads/Trance Lead 1.fxp"},
        },
    },
    "v4_04_kinetix": {
        "rig": "fm_cyberfunk_slap",
        "title": "Kinetix",
        "filename": "04_kinetix_fm_cyberfunk_slap.mp3",
        "note": "Steered toward Luke's 5-star Volt Funk FM cyber-funk / slap-bass direction, with continuous CC motion so the bass does not sit static.",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Rozzer/Basses/Tight FM Bass.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/FM Slap.fxp"},
            "chords_pad": {"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Pads/House Of Chords.fxp"},
            "lead_melody": {
                "engine": "surge_xt",
                "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Classic Organ Bass + Bonus Organ.fxp",
            },
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Fresh FM Bass.fxp"},
        },
    },
    "v4_05_riftwalker": {
        "rig": "jungle_reese",
        "title": "Riftwalker",
        "filename": "05_riftwalker_jungle_reese.mp3",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {
                "engine": "surge_xt",
                "preset": "patches_3rdparty/Kinsey Dulcet/Basses/From Subs To Reeses & Back Again.fxp",
            },
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Vospi/Basses/Primitive Reese.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 4, "preset": "Electric Piano Rhodes"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Bluelight/Pads/Shimmer Glimmer Goes Dirt.fxp"},
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Plucks/Taped Plucks.fxp"},
        },
    },
}

EXCLUDED = {
    "prism_leviathan": "Unpublished alien color-bass / riddim lane. Luke rated Neon Leviathan 1 star.",
    "rave_bp_03_color_bass_dubstep": "Previous v4 color-bass showcase master. Not re-rendered.",
}

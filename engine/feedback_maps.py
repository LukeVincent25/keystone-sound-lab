"""Real-engine stem maps for the feedback composition lineup.

Catalog preset names that are absent from the installed Surge library are
replaced with verified factory or 3rd-party patches. Drum stems marked
internal_kit in the composition catalog are rendered by FluidSynth so the
showcase never falls back to internal oscillator DSP. Wobbler is not used:
Luke rated the riddim / color-bass lane 1 star.
"""

from __future__ import annotations

FEEDBACK_BLUEPRINT_DIR = "theory/feedback/blueprints"

FEEDBACK = {
    "v3-01": {
        "rig": "fm_cyberfunk_slap",
        "title": "Volt Funk Protocol",
        "filename": "v3-01_volt_funk_protocol_revised.mp3",
        "site_id": "v3-01",
        "site_asset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk.mp3",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/Deep End.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/FM Slap.fxp"},
            "chords_pad": {"engine": "surge_xt", "preset": "patches_3rdparty/Giana Brotherz/Keys/Glassy E-Piano.fxp"},
            "lead_melody": {"engine": "odin2", "preset": "Odin2 FM cyber lead, formant off"},
            "counter_melody": {"engine": "fluidsynth", "gm_program": 7, "preset": "Clavinet"},
        },
    },
    "fb-01": {
        "rig": "chrome_relay_funk",
        "title": "Chrome Relay",
        "filename": "fb-01_chrome_relay_cyberfunk.mp3",
        "site_id": "fb-01",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/E-Bass.fxp"},
            "melodic_bass": {"engine": "fluidsynth", "gm_program": 36, "preset": "Slap Bass 1"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 4, "preset": "Electric Piano Rhodes"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_factory/Leads/FM Is Growing On Me.fxp"},
            "counter_melody": {"engine": "odin2", "preset": "Odin2 wavetable funk answer, formant off"},
        },
    },
    "fb-02": {
        "rig": "hyper_trance_festival",
        "title": "Nova Circuit",
        "filename": "fb-02_nova_circuit_hyper_trance.mp3",
        "site_id": "fb-02",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/Rumble.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Stefan Singer/Basses/Sequenced Psy Bass.fxp"},
            "chords_pad": {"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Leads/96 Osc Supersaw.fxp"},
            "lead_melody": {"engine": "odin2", "preset": "Odin2 festival lead, formant off"},
            "counter_melody": {"engine": "fluidsynth", "gm_program": 9, "preset": "Glockenspiel"},
        },
    },
    "fb-03": {
        "rig": "piano_liquid_dnb",
        "title": "Ivory Undertow",
        "filename": "fb-03_ivory_undertow_piano_liquid_dnb.mp3",
        "site_id": "fb-03",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/Mellow.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Vospi/Basses/Primitive Reese.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 0, "preset": "Acoustic Grand Piano"},
            "lead_melody": {"engine": "fluidsynth", "gm_program": 46, "preset": "Orchestral Harp"},
            "counter_melody": {"engine": "odin2", "preset": "Odin2 glass air counter, formant off"},
        },
    },
    "v4_03_prism_collapse": {
        "rig": "prism_piano_trance",
        "title": "Prism Collapse",
        "filename": "v4-09_prism_collapse_piano_hyper_trance.mp3",
        "site_id": "v4-09",
        "note": "Reworked as piano/harp hyper-trance. Not rendered as color-bass.",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/Plain.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Rozzer/Basses/Trance Seq Bass.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 0, "preset": "Acoustic Grand Piano"},
            "lead_melody": {"engine": "fluidsynth", "gm_program": 46, "preset": "Orchestral Harp"},
            "counter_melody": {"engine": "odin2", "preset": "Odin2 festival counter, formant off"},
        },
    },
    "v4_01_blackout_siren": {
        "rig": "blackout_piano_dnb",
        "title": "Blackout Siren",
        "filename": "v4-07_blackout_siren_piano_dnb.mp3",
        "site_id": "v4-07",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Basses/808er Than 808.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Altenberg/Basses/Neuro.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 0, "preset": "Acoustic Grand Piano"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Leads/Golden Chord.fxp"},
            "counter_melody": {"engine": "odin2", "preset": "Odin2 unison rave lead, formant off"},
        },
    },
    "v4_02_warehouse_909": {
        "rig": "acid_techno",
        "title": "Warehouse 909",
        "filename": "v4-08_warehouse_909_acid_techno.mp3",
        "site_id": "v4-08",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Leads/Simple 808.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Everybody Needs A 303, Really.fxp"},
            "chords_pad": {"engine": "surge_xt", "preset": "patches_3rdparty/Inigo Kennedy/Atmospheres/Alone.fxp"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Leads/JP8K Supersaw.fxp"},
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Cybersoda/Basses/Acid Bassline 1.fxp"},
        },
    },
    "v4_04_kinetix": {
        "rig": "kinetix_fm_house",
        "title": "Kinetix",
        "filename": "v4-10_kinetix_fm_house.mp3",
        "site_id": "v4-10",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Rozzer/Basses/Tight FM Bass.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Fresh FM Bass.fxp"},
            "chords_pad": {"engine": "surge_xt", "preset": "patches_3rdparty/Damon Armani/Pads/House Of Chords.fxp"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/Classic Organ Bass + Bonus Organ.fxp"},
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Luna/Basses/FM Donk.fxp"},
        },
    },
    "v4_05_riftwalker": {
        "rig": "jungle_reese",
        "title": "Riftwalker",
        "filename": "v4-11_riftwalker_jungle_reese.mp3",
        "site_id": "v4-11",
        "stems": {
            "drums": {"engine": "fluidsynth", "drums": True, "preset": "FluidR3 GM drum kit"},
            "sub_bass": {"engine": "surge_xt", "preset": "patches_3rdparty/Kinsey Dulcet/Basses/From Subs To Reeses & Back Again.fxp"},
            "melodic_bass": {"engine": "surge_xt", "preset": "patches_factory/Basses/Rubber Bass.fxp"},
            "chords_pad": {"engine": "fluidsynth", "gm_program": 4, "preset": "Electric Piano Rhodes"},
            "lead_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/Bluelight/Pads/Shimmer Glimmer Goes Dirt.fxp"},
            "counter_melody": {"engine": "surge_xt", "preset": "patches_3rdparty/A.Liv/Plucks/Taped Plucks.fxp"},
        },
    },
}

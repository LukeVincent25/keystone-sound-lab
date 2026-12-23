import json
import os

from engine.midi_io import parse_smf, song_by_name
from theory.feedback.catalog import FEEDBACK_LINEUP, catalog_summary
from theory.feedback.compile import CHANNEL_CONTRACT, REQUIRED_CCS, REQUIRED_TRACKS, compile_all
from theory.feedback.specs import all_feedback_specs

FORBIDDEN_GENRE_TOKENS = (
    "color-bass",
    "color bass",
    "riddim",
    "talk-bass",
    "talk bass",
    "formant",
    "talk-box",
    "talkbox",
)


def test_feedback_lineup_ids_and_roles():
    specs = {spec["id"]: spec for spec in all_feedback_specs()}
    assert "v3-01" in specs
    assert specs["v3-01"]["bpm"] == 108
    assert specs["v3-01"]["scale"] == "phrygian"
    assert specs["v3-01"]["root"] == "D"
    assert specs["fb-01"]["role"] == "new"
    assert specs["fb-02"]["role"] == "new"
    assert specs["fb-03"]["role"] == "new"
    assert specs["v4_03_prism_collapse"]["role"] == "reworked"
    for aligned in (
        "v4_01_blackout_siren",
        "v4_02_warehouse_909",
        "v4_04_kinetix",
        "v4_05_riftwalker",
    ):
        assert specs[aligned]["role"] == "aligned"
    assert "rave-4" not in specs
    dropped = {item["id"] for item in catalog_summary()["dropped"]}
    assert "rave-4" in dropped


def test_no_color_bass_riddim_or_talk_bass_in_new_material():
    for spec in all_feedback_specs():
        blob = json.dumps(spec).lower()
        if spec["id"] == "v3-01":
            assert "talk-bass" not in spec["structure_archetype"].lower()
            assert "talk bass" not in spec["structure_archetype"].lower()
        for token in ("color-bass", "color bass", "riddim"):
            assert token not in spec["genre"].lower()
            assert token not in spec["structure_archetype"].lower()
        assert "instrumental" in spec["vocal_rule"].lower()
        assert "100%" in spec["vocal_rule"]
        if spec["role"] in {"new", "revised", "reworked"}:
            for token in ("color-bass", "color bass", "riddim", "talk-bass", "talk bass"):
                assert token not in spec["genre"].lower()
                assert token not in spec["structure_archetype"].lower()
                for section in spec["sections"]:
                    assert token not in section["name"].lower()


def test_distinct_structures_and_palettes():
    specs = all_feedback_specs()
    structures = [spec["structure_archetype"] for spec in specs]
    assert len(set(structures)) == len(structures)
    palettes = [json.dumps(spec["preset_palette"], sort_keys=True) for spec in specs]
    assert len(set(palettes)) == len(palettes)
    engines = []
    for spec in specs:
        engines.append(tuple(spec["recommended_engines"]))
        assert spec["preset_palette"]
        for lane in ("sub_bass", "melodic_bass", "chords_pad", "lead_melody", "counter_melody"):
            engine = spec["preset_palette"][lane]["engine"]
            assert engine in {"surge_xt", "odin2", "fluidsynth"}
    assert len(set(engines)) == len(engines)


def test_compile_feedback_blueprints_against_theory_contract(tmp_path):
    out_dir = tmp_path / "blueprints"
    manifest = compile_all(str(out_dir))
    assert [item["id"] for item in manifest] == FEEDBACK_LINEUP
    new_or_revised = {"v3-01", "fb-01", "fb-02", "fb-03", "v4_03_prism_collapse"}
    for item in manifest:
        assert 3 <= len(item["pauses"]) <= 5
        for pause in item["pauses"]:
            assert 0.4 <= pause["dur_sec"] <= 1.5
        if item["id"] in new_or_revised:
            assert item["motifs_count"] >= 4
            section_names = [section["name"] for section in item["sections"]]
            assert len(section_names) == len(set(section_names))
            assert len(section_names) >= 5
        midi = os.path.join(out_dir, f"{item['id']}.mid")
        song = parse_smf(midi)
        named = song_by_name(song)
        for track_name in REQUIRED_TRACKS:
            assert track_name in named
        for track_name, channel in CHANNEL_CONTRACT.items():
            track = named[track_name]
            if track.notes:
                assert all(note.channel == channel for note in track.notes)
        bass = named["melodic_bass"]
        lead = named["lead_melody"]
        bass_ccs = {cc.cc for cc in bass.ccs}
        lead_ccs = {cc.cc for cc in lead.ccs}
        for cc_num in REQUIRED_CCS:
            assert cc_num in bass_ccs
            assert cc_num in lead_ccs
        assert item["track_stats"]["melodic_bass"]["cc_events"] > 100
        assert item["track_stats"]["lead_melody"]["cc_events"] > 100
        blueprint_path = os.path.join(out_dir, f"{item['id']}_blueprint.json")
        with open(blueprint_path, encoding="utf-8") as fh:
            blueprint = json.load(fh)
        assert blueprint["preset_palette"]
        assert blueprint["channel_contract"]["drums"] == 9
        midi_rel = blueprint["midi_file"]
        assert os.path.isfile(os.path.join(out_dir, midi_rel))

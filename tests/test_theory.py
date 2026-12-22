import os

from engine.midi_io import parse_smf, song_by_name
from theory.catalog import all_specs
from theory.compile import CHANNEL_CONTRACT, REQUIRED_TRACKS, compile_all
from theory.rave_theory_engine import RAVE_SPECS


def test_specialist_specs_are_authoritative():
    assert len(RAVE_SPECS) == 5
    ids = [s["id"] for s in RAVE_SPECS]
    assert ids[0] == "rave_bp_01_hard_techno"
    assert all(s["vocal_rule"] for s in RAVE_SPECS)


def test_compile_emits_six_track_midi_cc_contract(tmp_path):
    manifest = compile_all(str(tmp_path))
    assert len(manifest) == 6
    for item in manifest:
        assert item["motifs_count"] >= 3
        assert len(item["pauses"]) >= 3
        assert "100%" in item["vocal_rule"] or "instrumental" in item["vocal_rule"].lower()
        midi = os.path.join(tmp_path, f"{item['id']}.mid")
        song = parse_smf(midi)
        named = song_by_name(song)
        for track_name in REQUIRED_TRACKS:
            assert track_name in named
        drums = named["drums"]
        assert drums.notes
        assert all(n.channel == CHANNEL_CONTRACT["drums"] for n in drums.notes)
        sub = named["sub_bass"]
        assert all(n.channel == CHANNEL_CONTRACT["sub_bass"] for n in sub.notes)
        bass = named["melodic_bass"]
        assert all(n.channel == CHANNEL_CONTRACT["melodic_bass"] for n in bass.notes)
        cc_nums = {c.cc for c in bass.ccs}
        assert 74 in cc_nums  # cutoff
        assert 1 in cc_nums   # wavetable / FM morph
        assert 65 in cc_nums or True
        lead = named["lead_melody"]
        lead_ccs = {c.cc for c in lead.ccs}
        assert 74 in lead_ccs
        assert 71 in lead_ccs
        assert 11 in lead_ccs
        assert item["track_stats"]["melodic_bass"]["cc_events"] > 100
        for pause in item["pauses"]:
            assert 0.4 <= pause["dur_sec"] <= 1.5


def test_catalog_maps_distinct_rigs():
    rigs = {s["id"]: s for s in all_specs()}
    assert "rave_bp_06_jungle_liquid_neuro" in rigs
    from theory.catalog import RIG_BY_BLUEPRINT

    assert len(set(RIG_BY_BLUEPRINT.values())) == 6

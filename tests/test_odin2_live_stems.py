import os

from engine.midi_io import CCEvent, NoteEvent
from engine.odin_host import render_odin_stem
from engine.odin_patch import odin_patch_xml
from engine.paths import resolve_odin2_patch
from engine.v5_maps import V5

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LIVE_ODIN_PATCHES = {
    ("v5_00_volt_funk_protocol_r2", "lead_melody"): "Keys/Funky-D6 [Photonic].odin",
    ("v5_03_circuit_breaker", "lead_melody"): "Leads/Karplus Lead.odin",
    ("v5_04_aurelia", "melodic_bass"): "Bass/BS PWM Bass XY.odin",
    ("v5_04_aurelia", "lead_melody"): "Leads/Unison Glide Lead.odin",
    ("v5_06_midnight_ascent", "counter_melody"): "Arps & Sequences/Dreamy ARP [psylion].odin",
    ("v5_08_glass_harbor", "sub_bass"): "Bass/DeepBass [Photonic].odin",
}


def test_live_odin_maps_use_chosen_patches():
    for (track_id, stem), patch in LIVE_ODIN_PATCHES.items():
        mapping = V5[track_id]["stems"][stem]
        assert mapping["engine"] == "odin2"
        assert mapping["patch"] == patch
        path = resolve_odin2_patch(patch)
        xml = odin_patch_xml(path)
        assert b"<Odin>" in xml
        assert os.path.isfile(path)


def test_odin_patch_load_and_cc_change_rendered_audio():
    notes = [NoteEvent(beat=0.0, dur=1.5, pitch=60, vel=110, channel=4)]
    dry = render_odin_stem(notes, duration=1.8, bpm=120, patch="Leads/Karplus Lead.odin")
    proof = {}
    wet = render_odin_stem(
        notes,
        duration=1.8,
        bpm=120,
        ccs=[
            CCEvent(beat=0.0, cc=74, val=20, channel=4),
            CCEvent(beat=0.4, cc=74, val=120, channel=4),
            CCEvent(beat=0.0, cc=1, val=10, channel=4),
            CCEvent(beat=0.8, cc=1, val=110, channel=4),
        ],
        patch="Leads/Karplus Lead.odin",
        proof=proof,
    )
    init = render_odin_stem(notes, duration=1.8, bpm=120)
    assert proof["patch_loaded"] is True
    assert proof["init_state_changed"] is True
    assert proof["cc_applied"] == 4
    assert proof["cc_param_updates"] > 0
    assert float(abs(wet - dry).mean()) > 1e-4
    assert float(abs(dry - init).mean()) > 1e-4

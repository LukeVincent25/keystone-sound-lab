from engine.midi_io import CCEvent
from engine.odin_patch import odin_patch_xml
from engine.paths import resolve_odin2_patch
from engine.v5_arrange import remap_solar_flare_ccs


def test_pm_bass_patch_converts_to_odin_xml():
    path = resolve_odin2_patch("Bass/PM Bass [XR].odin")
    xml = odin_patch_xml(path)
    assert b"<Odin>" in xml
    assert b"PM Bass" in xml
    assert b"fil1_freq" in xml or b"filter" in xml or b"PARAM" in xml


def test_solar_flare_drop_cc74_covers_full_range():
    events = [
        CCEvent(beat=64.0, cc=74, val=83, channel=4),
        CCEvent(beat=80.0, cc=74, val=117, channel=4),
        CCEvent(beat=20.0, cc=74, val=90, channel=4),
    ]
    remapped = remap_solar_flare_ccs("lead_melody", events, 4)
    drop_vals = [e.val for e in remapped if e.cc == 74 and e.beat >= 64]
    groove_vals = [e.val for e in remapped if e.cc == 74 and e.beat < 64]
    assert min(drop_vals) == 0
    assert max(drop_vals) == 127
    assert groove_vals == [90]
    assert any(e.cc == 1 for e in remapped)

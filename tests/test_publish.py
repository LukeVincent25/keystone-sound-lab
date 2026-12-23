import json
import os
import re
import shutil

from conftest import load_publish_module

_pub = load_publish_module()
FEEDBACK_HOOKS = _pub.FEEDBACK_HOOKS
PROTECTED_IDS = _pub.PROTECTED_IDS
publish = _pub.publish
verify_hooks = _pub.verify_hooks
normalize_pauses = _pub.normalize_pauses
apply_overlay = _pub.apply_overlay

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY_AND_V4_IDS = {
    "rave-1",
    "rave-2",
    "rave-3",
    "rave-4",
    "v3-01",
    "v3-02",
    "v3-03",
    "v3-04",
    "v3-05",
    "v3-06",
    "v3-07",
    "v3-08",
    "v4-01",
    "v4-02",
    "v4-03",
    "v4-04",
    "v4-05",
    "v4-06",
}
VISUALIZERS = ("drawTunnel", "drawMatrix", "drawEclipse", "drawNebula", "drawScope")
FEEDBACK_KEYS = (
    "keystone_feedback_v1",
    "keystone_gh_token_v1",
    "keystone_live_sync_v1",
)


def _html():
    return open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()


def _tracks(html=None):
    html = html if html is not None else _html()
    match = re.search(r"const TRACKS = (\[.*?\]);\nconst ENGINES", html, re.S)
    assert match, "TRACKS array missing"
    return json.loads(match.group(1))


def test_index_keeps_feedback_visualizer_and_legacy_ids():
    html = _html()
    missing = verify_hooks(html)
    assert missing == []
    ids = {t["id"] for t in _tracks(html)}
    for track_id in LEGACY_AND_V4_IDS:
        assert track_id in ids
        assert track_id in html
    for hook in FEEDBACK_HOOKS:
        assert hook in html
    assert "ks-record-btn" in html
    assert "ks-stars" in html
    assert "SpeechRecognition" in html
    for key in FEEDBACK_KEYS:
        assert key in html
    for viz in VISUALIZERS:
        assert viz in html
    assert "Shuffle" in html
    assert "Feedback Queue PR #1" in html


def test_archive_hides_one_star_lanes_but_keeps_ids_and_audio():
    tracks = {t["id"]: t for t in _tracks()}
    assert tracks["rave-4"]["archived"] is True
    assert tracks["v4-03"]["archived"] is True
    assert tracks["rave-4"]["asset"].endswith("04_neon_leviathan_color_dubstep.mp3")
    assert tracks["v4-03"]["asset"].endswith("03_prism_leviathan_color_bass.mp3")
    assert os.path.isfile(os.path.join(ROOT, "rave-swarm-v1", "04_neon_leviathan_color_dubstep.mp3"))
    assert os.path.isfile(os.path.join(ROOT, "rave-rnd-v4", "03_prism_leviathan_color_bass.mp3"))
    html = _html()
    assert 'f === "archive"' in html
    assert "t.archived" in html


def test_new_section_metadata_and_pauses_are_wired():
    html = _html()
    tracks = {t["id"]: t for t in _tracks(html)}
    assert "ks-new-section" in html
    assert "NEW_LANES" in html
    assert "cyber-funk" in html
    assert "hyper-trance" in html
    assert "piano-liquid-dnb" in html
    assert "Jump to drop" in html
    assert "Inspired by" in html
    assert tracks["v4-05"]["isNew"] is True
    assert tracks["v4-05"]["lane"] == "hyper-trance"
    assert tracks["v4-05"]["inspiredBy"] == "rave-3"
    for track_id in ("v4-01", "v4-02", "v4-04", "v4-05", "v4-06"):
        pauses = tracks[track_id].get("pauses") or []
        assert pauses, f"{track_id} missing pauses"
        for pause in pauses:
            assert "startSec" in pause and "endSec" in pause and "style" in pause
            assert pause["endSec"] > pause["startSec"]
    assert "ks-pause-gap" in html
    assert "pauseAt" in html
    assert "Revised" in html
    assert "previousAsset" in html
    assert "ks-rerate" in html


def test_normalize_pauses_from_blueprint_beats():
    pauses = normalize_pauses(
        [{"start_beat": 62.0, "dur_sec": 0.811, "style": "mid_drop_pocket"}],
        bpm=148,
    )
    assert len(pauses) == 1
    assert pauses[0]["style"] == "mid_drop_pocket"
    assert abs(pauses[0]["startSec"] - (62.0 * 60.0 / 148.0)) < 0.01
    already = normalize_pauses([{"startSec": 1.5, "endSec": 2.25, "style": "vacuum_pre_drop"}], bpm=120)
    assert already[0]["endSec"] == 2.25


def test_revision_requires_new_filename():
    kept = apply_overlay(
        [
            {
                "id": "v3-01",
                "asset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r2.mp3",
                "revision": 2,
                "previousAsset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk.mp3",
            }
        ],
        overlay={"archived": [], "tracks": {}},
    )
    assert kept[0]["revision"] == 2
    assert kept[0]["id"] == "v3-01"
    try:
        apply_overlay(
            [
                {
                    "id": "v3-01",
                    "asset": "./keystone-v3/01_volt_funk_same.mp3",
                    "revision": 2,
                    "previousAsset": "./keystone-v3/01_volt_funk_same.mp3",
                }
            ],
            overlay={"archived": [], "tracks": {}},
        )
        raise AssertionError("expected revision filename check to fail")
    except RuntimeError as exc:
        assert "new filename" in str(exc)


def _tiny_manifest(tmp_path, extra_site=None, filename="01_cathode_ritual_acid_techno.mp3"):
    src = os.path.join(ROOT, "rave-rnd-v4", "01_cathode_ritual_acid_techno.mp3")
    if not os.path.isfile(src):
        src = os.path.join(ROOT, "keystone-v3", "01_volt_funk_protocol_fm_cyberfunk.mp3")
    site = {
        "id": "v4-01",
        "filename": filename,
        "theme": {"primary": "#ff2d55", "secondary": "#ffe66d", "bg": "#090407"},
        "defaultEngine": "tunnel",
        "collection": "v4_rave",
        "isNew": True,
        "lane": "cyber-funk",
        "inspiredBy": "v3-01",
    }
    if extra_site:
        site.update(extra_site)
    manifest = {
        "audioDir": str(tmp_path),
        "tracks": [
            {
                "id": "rave_bp_01_hard_techno",
                "title": "Cathode Ritual",
                "genre": "Hard Acid Techno",
                "bpm": 148,
                "key": "F phrygian",
                "duration_sec": 12.0,
                "lufs": -10.0,
                "mp3": src,
                "site": site,
                "pauses": [
                    {
                        "name": "opener_pocket_cut",
                        "start_beat": 62.0,
                        "dur_sec": 0.811,
                        "style": "mid_drop_pocket",
                    }
                ],
                "sections": [{"name": "cold_drop_opener", "bars": 4}],
            }
        ],
    }
    man_path = tmp_path / "manifest.json"
    man_path.write_text(json.dumps(manifest), encoding="utf-8")
    return man_path


def test_dry_run_publish_preserves_catalog(tmp_path):
    man_path = _tiny_manifest(tmp_path)
    index_copy = tmp_path / "index.html"
    shutil.copy(os.path.join(ROOT, "index.html"), index_copy)
    result = publish(str(man_path), dry_run=True, index_path=str(index_copy))
    assert result["hooksOk"] is True
    html = index_copy.read_text(encoding="utf-8")
    # Dry-run must not rewrite the copied index.
    assert html == open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    ids = {t["id"] for t in _tracks(html)}
    for track_id in LEGACY_AND_V4_IDS:
        assert track_id in ids
    for key in FEEDBACK_KEYS:
        assert key in html
    assert "ks-record-btn" in html
    for viz in VISUALIZERS:
        assert viz in html


def test_publish_writes_optional_metadata_and_keeps_protected_hooks(tmp_path):
    man_path = _tiny_manifest(
        tmp_path,
        extra_site={
            "revision": 2,
            "previousAsset": "./rave-rnd-v4/01_cathode_ritual_acid_techno.mp3",
            "filename": "01_cathode_ritual_acid_techno_r2.mp3",
        },
        filename="01_cathode_ritual_acid_techno_r2.mp3",
    )
    index_copy = tmp_path / "index.html"
    shutil.copy(os.path.join(ROOT, "index.html"), index_copy)
    dest_r2 = os.path.join(ROOT, "rave-rnd-v4", "01_cathode_ritual_acid_techno_r2.mp3")
    try:
        result = publish(str(man_path), dry_run=False, index_path=str(index_copy))
    finally:
        if os.path.isfile(dest_r2):
            os.remove(dest_r2)
    assert result["hooksOk"] is True
    html = index_copy.read_text(encoding="utf-8")
    tracks = {t["id"]: t for t in _tracks(html)}
    for track_id in LEGACY_AND_V4_IDS:
        assert track_id in tracks
    assert tracks["v4-01"]["isNew"] is True
    assert tracks["v4-01"]["lane"] == "cyber-funk"
    assert tracks["v4-01"]["inspiredBy"] == "v3-01"
    assert tracks["v4-01"]["revision"] == 2
    assert tracks["v4-01"]["previousAsset"].endswith("01_cathode_ritual_acid_techno.mp3")
    assert tracks["v4-01"]["asset"].endswith("01_cathode_ritual_acid_techno_r2.mp3")
    assert tracks["v4-01"]["pauses"][0]["style"] == "mid_drop_pocket"
    assert tracks["rave-4"]["archived"] is True
    assert tracks["v4-03"]["archived"] is True
    missing = verify_hooks(html)
    assert missing == []
    for key in FEEDBACK_KEYS:
        assert key in html
    assert "ks-record-btn" in html
    assert "SpeechRecognition" in html
    for viz in VISUALIZERS:
        assert viz in html
    # Protected ratings UI and live pipe survive a real publish rewrite.
    assert "ks-stars" in html
    assert "KS_FB_KEY" in html
    assert "ksLiveModal" in html

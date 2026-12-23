import json
import os
import shutil

from conftest import load_publish_module

_pub = load_publish_module()
FEEDBACK_HOOKS = _pub.FEEDBACK_HOOKS
PROTECTED_IDS = _pub.PROTECTED_IDS
LIKED_IDS = _pub.LIKED_IDS
HIDDEN_IDS = _pub.HIDDEN_IDS
publish = _pub.publish
verify_hooks = _pub.verify_hooks

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _visible_ids(html):
    import re

    match = re.search(r"const TRACKS = (\[.*?\]);\nconst ENGINES", html, re.S)
    assert match, "TRACKS array missing"
    return [t["id"] for t in json.loads(match.group(1))]


def test_index_keeps_feedback_visualizer_and_legacy_ids():
    html = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    missing = verify_hooks(html)
    assert missing == []
    visible = _visible_ids(html)
    for track_id in PROTECTED_IDS:
        assert track_id in visible
    for track_id in LIKED_IDS:
        assert track_id in visible
    for track_id in HIDDEN_IDS:
        assert track_id not in visible
    for hook in FEEDBACK_HOOKS:
        assert hook in html
    assert "ks-record-btn" in html
    assert "drawTunnel" in html
    assert "ks-prompt" in html
    assert "KS_TAGS" in html


def test_dry_run_publish_preserves_catalog(tmp_path):
    # Build a tiny fake manifest that points at an existing v3 mp3 so dry-run can resolve audio.
    src = os.path.join(ROOT, "keystone-v3", "01_volt_funk_protocol_fm_cyberfunk.mp3")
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
                "site": {
                    "id": "v4-01",
                    "filename": "01_cathode_ritual_acid_techno.mp3",
                    "theme": {"primary": "#ff2d55", "secondary": "#ffe66d", "bg": "#090407"},
                    "defaultEngine": "tunnel",
                    "collection": "v4_rave",
                },
                "sections": [{"name": "cold_drop_opener", "bars": 4}],
            }
        ],
    }
    man_path = tmp_path / "manifest.json"
    man_path.write_text(json.dumps(manifest), encoding="utf-8")
    index_copy = tmp_path / "index.html"
    shutil.copy(os.path.join(ROOT, "index.html"), index_copy)
    catalog_copy = tmp_path / "catalog.json"
    shutil.copy(os.path.join(ROOT, "site", "catalog.json"), catalog_copy)
    before_index = index_copy.read_text(encoding="utf-8")
    before_catalog = catalog_copy.read_text(encoding="utf-8")
    result = publish(
        str(man_path),
        dry_run=True,
        index_path=str(index_copy),
        catalog_path=str(catalog_copy),
    )
    assert result["hooksOk"] is True
    html = index_copy.read_text(encoding="utf-8")
    # Dry-run must not rewrite the copied index or catalog.
    assert html == before_index
    assert catalog_copy.read_text(encoding="utf-8") == before_catalog
    visible = _visible_ids(html)
    for track_id in LIKED_IDS:
        assert track_id in visible
    for track_id in HIDDEN_IDS:
        assert track_id not in visible

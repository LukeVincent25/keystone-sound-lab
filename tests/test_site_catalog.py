import json
import os
import re
import shutil

from conftest import load_publish_module

_pub = load_publish_module()
publish = _pub.publish
apply_ops = _pub.apply_ops
load_catalog = _pub.load_catalog
render_index = _pub.render_index
visible_tracks = _pub.visible_tracks
verify_hooks = _pub.verify_hooks
LIKED_IDS = _pub.LIKED_IDS
HIDDEN_IDS = _pub.HIDDEN_IDS
FEEDBACK_HOOKS = _pub.FEEDBACK_HOOKS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
CATALOG = os.path.join(ROOT, "site", "catalog.json")


def _html():
    return open(INDEX, encoding="utf-8").read()


def _tracks(html=None):
    html = html if html is not None else _html()
    match = re.search(r"const TRACKS = (\[.*?\]);\nconst ENGINES", html, re.S)
    assert match, "TRACKS array missing from index.html"
    return json.loads(match.group(1))


def test_retired_and_unpublished_tracks_stay_hidden():
    catalog = load_catalog(CATALOG)
    visible = {t["id"] for t in _tracks()}
    catalog_ids = {t["id"] for t in catalog["tracks"]}

    listed = {t["id"] for t in _tracks() if not t.get("archived")}
    archived = {t["id"]: t for t in _tracks() if t.get("archived")}
    assert "rave-4" in catalog_ids
    assert "v4-03" in catalog_ids
    assert "rave-4" not in listed
    assert "v4-03" not in listed
    assert archived["rave-4"]["archived"] is True
    assert archived["v4-03"]["archived"] is True
    assert "rave-4" in visible
    assert "v4-03" in visible

    retired = next(t for t in catalog["tracks"] if t["id"] == "rave-4")
    unpublished = next(t for t in catalog["tracks"] if t["id"] == "v4-03")
    assert retired["listed"] is False
    assert retired["status"] == "retired"
    assert unpublished["listed"] is False
    assert unpublished["status"] == "unpublished"

    # Audio stays in the repo so a retired track can be restored later.
    assert os.path.isfile(os.path.join(ROOT, "rave-swarm-v1", "04_neon_leviathan_color_dubstep.mp3"))
    assert os.path.isfile(os.path.join(ROOT, "rave-rnd-v4", "03_prism_leviathan_color_bass.mp3"))


def test_liked_tracks_remain_with_stable_ids():
    visible = {t["id"]: t for t in _tracks()}
    assert visible["v3-01"]["title"] == "Volt Funk Protocol"
    assert visible["rave-3"]["title"] == "Solar Euphoria"
    assert visible["v3-02"]["title"] == "Glass Meridian"
    for track_id in LIKED_IDS:
        assert track_id in visible
    # Ratings and live feedback are keyed by these ids.
    html = _html()
    assert "fb[t.id]" in html or "fb[track.id]" in html
    assert "ksUpdate(track.id" in html
    assert '"v3-01"' in html
    assert '"rave-3"' in html
    assert '"v3-02"' in html


def test_feedback_and_voice_prompt_hooks_still_exist():
    html = _html()
    missing = verify_hooks(html, load_catalog(CATALOG))
    assert missing == []
    for hook in FEEDBACK_HOOKS:
        assert hook in html
    for hook in (
        "ks-record-btn",
        "ks-stars",
        "ks-prompt",
        "ks-feedback",
        "Record Prompt",
        "webkitSpeechRecognition",
        "Feedback Queue PR #1",
        "keystone_feedback_v1",
        "KS_FB_KEY",
        "ksLiveModal",
        "More Like This",
        "Cleaner Vocals",
        "Too Repetitive",
        "drawTunnel",
        "drawMatrix",
        "drawEclipse",
        "drawNebula",
        "drawScope",
        "Jump to section",
        "ks-play-btn",
        "ks-scrub",
    ):
        assert hook in html


def test_featured_showcase_is_first_and_volt_funk_updated_marker_waits_for_audio():
    html = _html()
    collections = json.loads(re.search(r"const COLLECTIONS = (\[.*?\]);", html).group(1))
    assert collections[0]["id"] == "v5"
    assert collections[0]["label"].startswith("Featured:")
    tracks = _tracks()
    assert tracks[0]["id"].startswith("v5-") or tracks[0]["id"] == "v3-01"
    volt = next(t for t in tracks if t["id"] == "v3-01")
    catalog = load_catalog(CATALOG)
    pending = next(t for t in catalog["tracks"] if t["id"] == "v3-01")
    # Revised Volt Funk audio is published under the stable v3-01 id.
    assert volt.get("updated") is True
    assert pending.get("revisionPending") is False
    assert pending.get("updated") is True
    assert "ks-updated" in html
    assert "Updated" in html
    visible_ids = {t["id"] for t in tracks if not t.get("archived")}
    catalog = load_catalog(CATALOG)
    catalog_by_id = {t["id"]: t for t in catalog["tracks"]}
    for track_id in ("v5-01", "v5-02", "v5-03", "v5-04", "v5-05", "v5-06", "v5-07", "v5-08", "v5-09"):
        assert track_id in visible_ids
        assert catalog_by_id[track_id].get("listed") is True
        assert catalog_by_id[track_id].get("status") == "published"
    assert catalog_by_id["v5-02"]["asset"].endswith("v5-02_static_groove_r2.mp3")
    assert catalog_by_id["v5-05"]["asset"].endswith("v5-05_solar_flare_r2.mp3")
    assert catalog_by_id["v5-02"]["isNew"] is True
    assert catalog_by_id["v5-05"]["isNew"] is True
    assert "revision" not in catalog_by_id["v5-02"]
    assert "previousAsset" not in catalog_by_id["v5-02"]
    assert "revision" not in catalog_by_id["v5-05"]
    assert "previousAsset" not in catalog_by_id["v5-05"]
    assert catalog_by_id["v5-02"]["lane"] == "cyber-funk"
    assert catalog_by_id["v5-02"]["inspiredBy"] == "v3-01"
    assert catalog_by_id["v5-05"]["lane"] == "hyper-trance"
    assert catalog_by_id["v5-05"]["inspiredBy"] == "rave-3"
    index_by_id = {t["id"]: t for t in tracks}
    assert index_by_id["v5-02"]["isNew"] is True
    assert index_by_id["v5-05"]["isNew"] is True
    assert "revision" not in index_by_id["v5-02"]
    assert "previousAsset" not in index_by_id["v5-02"]
    assert "revision" not in index_by_id["v5-05"]
    assert "previousAsset" not in index_by_id["v5-05"]
    assert "inspiredBy" not in catalog_by_id["v3-01"]
    for track_id in ("v4-01", "v4-02", "v4-04", "v4-05", "v4-06", "fb-01", "fb-02", "fb-03", "v4-07", "v4-08", "v4-09", "v4-10", "v4-11"):
        assert track_id not in visible_ids
    volt = catalog_by_id["v3-01"]
    assert volt["id"] == "v3-01"
    assert volt["asset"] == "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r3.mp3"
    assert volt["previousAsset"] == "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r2.mp3"
    assert volt["originalAsset"] == "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk.mp3"
    assert volt["revision"] == 3
    index_volt = next(t for t in tracks if t["id"] == "v3-01")
    assert index_volt["asset"] == "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r3.mp3"
    assert index_volt.get("previousAsset") == "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r2.mp3"
    assert index_volt.get("originalAsset") == "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk.mp3"
    assert index_volt.get("revision") == 3
    for track_id, asset, previous in (
        ("v5-03", "./v5-showcase/v5-03_circuit_breaker_r2.mp3", "./v5-showcase/v5-03_circuit_breaker.mp3"),
        ("v5-04", "./v5-showcase/v5-04_aurelia_r2.mp3", "./v5-showcase/v5-04_aurelia.mp3"),
        ("v5-06", "./v5-showcase/v5-06_midnight_ascent_r2.mp3", "./v5-showcase/v5-06_midnight_ascent.mp3"),
        ("v5-08", "./v5-showcase/v5-08_glass_harbor_r2.mp3", "./v5-showcase/v5-08_glass_harbor.mp3"),
    ):
        assert catalog_by_id[track_id]["asset"] == asset
        assert catalog_by_id[track_id]["previousAsset"] == previous
        assert catalog_by_id[track_id]["revision"] == 2
        index_track = next(t for t in tracks if t["id"] == track_id)
        assert index_track["asset"] == asset
        assert index_track.get("previousAsset") == previous


def test_manifest_can_replace_retire_and_restore_without_changing_ids(tmp_path):
    catalog = load_catalog(CATALOG)
    html = _html()

    replaced, summary = apply_ops(
        catalog,
        {
            "replace": [
                {
                    "id": "v3-01",
                    "title": "Volt Funk Protocol",
                    "asset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_revised.mp3",
                    "updated": True,
                }
            ]
        },
    )
    assert summary["replaced"] == ["v3-01"]
    volt = next(t for t in visible_tracks(replaced) if t["id"] == "v3-01")
    assert volt["id"] == "v3-01"
    assert volt["updated"] is True
    rendered = render_index(html, replaced)
    rendered_tracks = _tracks(rendered)
    rendered_volt = next(t for t in rendered_tracks if t["id"] == "v3-01")
    assert rendered_volt["updated"] is True
    assert rendered_volt["asset"].endswith("01_volt_funk_protocol_fm_cyberfunk_revised.mp3")

    retired, summary = apply_ops(catalog, {"retire": ["rave-3"]})
    assert "rave-3" not in {t["id"] for t in visible_tracks(retired)}
    restored, summary = apply_ops(retired, {"restore": ["rave-3"]})
    assert "rave-3" in {t["id"] for t in visible_tracks(restored)}
    assert next(t for t in visible_tracks(restored) if t["id"] == "rave-3")["title"] == "Solar Euphoria"


def test_v4_publish_manifest_does_not_relist_prism_leviathan(tmp_path):
    man_src = os.path.join(ROOT, "daw-tracks", "publish_manifest.json")
    index_copy = tmp_path / "index.html"
    catalog_copy = tmp_path / "catalog.json"
    shutil.copy(INDEX, index_copy)
    shutil.copy(CATALOG, catalog_copy)
    result = publish(
        man_src,
        dry_run=True,
        index_path=str(index_copy),
        catalog_path=str(catalog_copy),
    )
    assert result["hooksOk"] is True
    assert "v4-03" in result["hiddenIds"]
    assert "v4-03" not in result["visibleIds"]
    assert "rave-4" not in result["visibleIds"]
    for track_id in LIKED_IDS:
        assert track_id in result["visibleIds"]
    # Dry-run leaves the working copies unchanged.
    assert index_copy.read_text(encoding="utf-8") == open(INDEX, encoding="utf-8").read()

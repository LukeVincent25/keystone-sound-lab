import hashlib
import json
import os
import re
import shutil
import subprocess

from conftest import load_publish_module

_pub = load_publish_module()
FEEDBACK_HOOKS = _pub.FEEDBACK_HOOKS
PROTECTED_IDS = _pub.PROTECTED_IDS
VISIBLE_PROTECTED_IDS = _pub.VISIBLE_PROTECTED_IDS
LIKED_IDS = _pub.LIKED_IDS
HIDDEN_IDS = _pub.HIDDEN_IDS
HELD_IDS = _pub.HELD_IDS
publish = _pub.publish
verify_hooks = _pub.verify_hooks
normalize_pauses = _pub.normalize_pauses
apply_overlay = _pub.apply_overlay

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VISUALIZERS = ("drawTunnel", "drawMatrix", "drawEclipse", "drawNebula", "drawScope")
FEEDBACK_KEYS = (
    "keystone_feedback_v1",
    "keystone_gh_token_v1",
    "keystone_live_sync_v1",
)
VISIBLE_NEW = ("v5-01", "v5-02", "v5-03", "v5-04", "v5-05", "v5-06", "v5-07", "v5-08", "v5-09")
LANE_TAGS = {
    "v5-01": ("cyber-funk", "v3-01"),
    "v5-02": ("cyber-funk", "v3-01"),
    "v5-03": ("cyber-funk", "v3-01"),
    "v5-04": ("hyper-trance", "rave-3"),
    "v5-05": ("hyper-trance", "rave-3"),
    "v5-06": ("hyper-trance", "rave-3"),
    "v5-07": ("piano-liquid-dnb", "v3-02"),
    "v5-08": ("piano-liquid-dnb", "v3-02"),
    "v5-09": ("piano-liquid-dnb", "v3-02"),
}


def _html():
    return open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()


def _tracks(html=None):
    html = html if html is not None else _html()
    match = re.search(r"const TRACKS = (\[.*?\]);\nconst ENGINES", html, re.S)
    assert match, "TRACKS array missing"
    return json.loads(match.group(1))


def _listed(html=None):
    return [t for t in _tracks(html) if not t.get("archived")]


# Original Volt Funk Protocol bytes from main, used when CI has no origin/main ref.
ORIGINAL_VOLT_FUNK_SHA256 = "fcced95d009c389d324e65eff8aec16990ac9f3d214d005848ae53ec28440535"
ORIGINAL_VOLT_FUNK_PATH = "keystone-v3/01_volt_funk_protocol_fm_cyberfunk.mp3"


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git_show_bytes(ref_path):
    try:
        return subprocess.check_output(
            ["git", "show", ref_path],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def _main_original_volt_funk_bytes():
    """Return main's original Volt Funk MP3 without requiring a checked-out origin/main."""
    for ref in ("origin/main", "main"):
        data = _git_show_bytes(f"{ref}:{ORIGINAL_VOLT_FUNK_PATH}")
        if data:
            return data
    subprocess.run(
        ["git", "fetch", "--depth=1", "origin", "main"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    for ref in ("origin/main", "FETCH_HEAD"):
        data = _git_show_bytes(f"{ref}:{ORIGINAL_VOLT_FUNK_PATH}")
        if data:
            return data
    return None


def test_index_keeps_feedback_visualizer_and_legacy_ids():
    html = _html()
    missing = verify_hooks(html)
    assert missing == []
    listed_ids = {t["id"] for t in _listed(html)}
    player_ids = {t["id"] for t in _tracks(html)}
    for track_id in VISIBLE_PROTECTED_IDS:
        assert track_id in listed_ids
        assert track_id in html
    for track_id in PROTECTED_IDS:
        catalog = json.load(open(os.path.join(ROOT, "site", "catalog.json"), encoding="utf-8"))
        catalog_ids = {t["id"] for t in catalog["tracks"]}
        assert track_id in catalog_ids
        if track_id in HELD_IDS:
            assert track_id not in player_ids
        elif track_id in {"rave-4", "v4-03"}:
            assert track_id in player_ids
        else:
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
    assert 'KS_LP_REPO = "LukeVincent25/keystone-sound-lab"' in html or "LukeVincent25/keystone-sound-lab" in html
    assert "KS_LP_PR" in html


def test_archive_hides_one_star_lanes_but_keeps_ids_and_audio():
    tracks = {t["id"]: t for t in _tracks()}
    listed_ids = {t["id"] for t in _listed()}
    assert tracks["rave-4"]["archived"] is True
    assert tracks["v4-03"]["archived"] is True
    assert "rave-4" not in listed_ids
    assert "v4-03" not in listed_ids
    assert tracks["rave-4"]["asset"].endswith("04_neon_leviathan_color_dubstep.mp3")
    assert tracks["v4-03"]["asset"].endswith("03_prism_leviathan_color_bass.mp3")
    assert os.path.isfile(os.path.join(ROOT, "rave-swarm-v1", "04_neon_leviathan_color_dubstep.mp3"))
    assert os.path.isfile(os.path.join(ROOT, "rave-rnd-v4", "03_prism_leviathan_color_bass.mp3"))
    html = _html()
    assert 'f === "archive"' in html
    assert "t.archived" in html


def test_rebuilt_v5_tracks_are_listed_under_revision_filenames():
    catalog = json.load(open(os.path.join(ROOT, "site", "catalog.json"), encoding="utf-8"))
    catalog_ids = {t["id"] for t in catalog["tracks"]}
    listed_ids = {t["id"] for t in _listed()}
    player = {t["id"]: t for t in _tracks()}
    expected = {
        "v5-02": (
            "v5-showcase/v5-02_static_groove_r2.mp3",
            "v5-showcase/v5-02_static_groove.mp3",
            "cyber-funk",
            "v3-01",
        ),
        "v5-05": (
            "v5-showcase/v5-05_solar_flare_r2.mp3",
            "v5-showcase/v5-05_solar_flare.mp3",
            "hyper-trance",
            "rave-3",
        ),
    }
    for track_id, (asset, previous, lane, inspired) in expected.items():
        assert track_id in catalog_ids
        assert track_id in listed_ids
        assert track_id in player
        published = next(t for t in catalog["tracks"] if t["id"] == track_id)
        assert published["listed"] is True
        assert published["status"] == "published"
        assert published["isNew"] is True
        assert published["asset"].endswith(asset.split("/", 1)[1])
        assert "revision" not in published
        assert "previousAsset" not in published
        assert published["lane"] == lane
        assert published["inspiredBy"] == inspired
        assert player[track_id]["isNew"] is True
        assert player[track_id]["asset"].endswith(asset.split("/", 1)[1])
        assert "revision" not in player[track_id]
        assert "previousAsset" not in player[track_id]
        assert os.path.isfile(os.path.join(ROOT, asset))
        assert os.path.isfile(os.path.join(ROOT, previous))
        assert _sha256(os.path.join(ROOT, asset)) != _sha256(os.path.join(ROOT, previous))
    volt = next(t for t in catalog["tracks"] if t["id"] == "v3-01")
    assert "inspiredBy" not in volt
    assert "inspiredBy" not in player["v3-01"]
    assert volt["revision"] == 3
    assert volt["previousAsset"].endswith("01_volt_funk_protocol_fm_cyberfunk_r2.mp3")
    assert volt["originalAsset"].endswith("01_volt_funk_protocol_fm_cyberfunk.mp3")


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
    for track_id, (lane, inspired) in LANE_TAGS.items():
        assert tracks[track_id]["isNew"] is True
        assert tracks[track_id]["lane"] == lane
        assert tracks[track_id]["inspiredBy"] == inspired
        pauses = tracks[track_id].get("pauses") or []
        assert pauses, f"{track_id} missing pauses"
        for pause in pauses:
            assert "startSec" in pause and "endSec" in pause and "style" in pause
            assert pause["endSec"] > pause["startSec"]
        assert tracks[track_id]["asset"].startswith("./v5-showcase/")
    assert "ks-pause-gap" in html
    assert "pauseAt" in html
    assert html.count("const inFilter =") == 1
    assert 'if (t.archived) return f === "archive"' in html
    assert "Revised" in html
    assert "previousAsset" in html
    assert "ks-rerate" in html
    volt = tracks["v3-01"]
    assert volt["revision"] == 3
    assert volt["asset"].endswith("01_volt_funk_protocol_fm_cyberfunk_r3.mp3")
    assert volt["previousAsset"].endswith("01_volt_funk_protocol_fm_cyberfunk_r2.mp3")
    assert volt["originalAsset"].endswith("01_volt_funk_protocol_fm_cyberfunk.mp3")
    assert os.path.isfile(os.path.join(ROOT, "keystone-v3", "01_volt_funk_protocol_fm_cyberfunk_r3.mp3"))
    assert os.path.isfile(os.path.join(ROOT, "keystone-v3", "01_volt_funk_protocol_fm_cyberfunk_r2.mp3"))
    original = os.path.join(ROOT, ORIGINAL_VOLT_FUNK_PATH)
    assert _sha256(original) == ORIGINAL_VOLT_FUNK_SHA256
    main_bytes = _main_original_volt_funk_bytes()
    if main_bytes is not None:
        assert hashlib.sha256(main_bytes).hexdigest() == _sha256(original)
    revised = os.path.join(ROOT, "keystone-v3", "01_volt_funk_protocol_fm_cyberfunk_r3.mp3")
    previous = os.path.join(ROOT, "keystone-v3", "01_volt_funk_protocol_fm_cyberfunk_r2.mp3")
    assert _sha256(revised) != _sha256(original)
    assert _sha256(revised) != _sha256(previous)
    for track_id, asset, previous_asset in (
        ("v5-03", "v5-showcase/v5-03_circuit_breaker_r2.mp3", "v5-showcase/v5-03_circuit_breaker.mp3"),
        ("v5-04", "v5-showcase/v5-04_aurelia_r2.mp3", "v5-showcase/v5-04_aurelia.mp3"),
        ("v5-06", "v5-showcase/v5-06_midnight_ascent_r2.mp3", "v5-showcase/v5-06_midnight_ascent.mp3"),
        ("v5-08", "v5-showcase/v5-08_glass_harbor_r2.mp3", "v5-showcase/v5-08_glass_harbor.mp3"),
    ):
        assert tracks[track_id]["asset"].endswith(os.path.basename(asset))
        assert tracks[track_id]["previousAsset"].endswith(os.path.basename(previous_asset))
        assert os.path.isfile(os.path.join(ROOT, asset))
        assert os.path.isfile(os.path.join(ROOT, previous_asset))
    assert os.path.isfile(os.path.join(ROOT, "v5-showcase", "v5-02_static_groove.mp3"))
    assert os.path.isfile(os.path.join(ROOT, "v5-showcase", "v5-05_solar_flare.mp3"))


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
                "asset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r3.mp3",
                "revision": 3,
                "previousAsset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk_r2.mp3",
                "originalAsset": "./keystone-v3/01_volt_funk_protocol_fm_cyberfunk.mp3",
            }
        ],
        overlay={"archived": [], "tracks": {}},
    )
    assert kept[0]["revision"] == 3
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
    assert html == before_index
    assert catalog_copy.read_text(encoding="utf-8") == before_catalog
    listed_ids = {t["id"] for t in _listed(html)}
    for track_id in LIKED_IDS:
        assert track_id in listed_ids
    for track_id in HIDDEN_IDS:
        assert track_id not in listed_ids
    for key in FEEDBACK_KEYS:
        assert key in html
    assert "ks-record-btn" in html
    for viz in VISUALIZERS:
        assert viz in html
    for track_id in VISIBLE_NEW:
        assert track_id in listed_ids


def test_publish_writes_optional_metadata_and_keeps_protected_hooks(tmp_path):
    man_path = _tiny_manifest(
        tmp_path,
        extra_site={
            "id": "v5-01",
            "revision": 2,
            "previousAsset": "./v5-showcase/v5-01_chrome_slap.mp3",
            "filename": "v5-01_chrome_slap_r2.mp3",
            "asset": "./v5-showcase/v5-01_chrome_slap_r2.mp3",
            "collection": "v5_rave",
        },
        filename="v5-01_chrome_slap_r2.mp3",
    )
    index_copy = tmp_path / "index.html"
    catalog_copy = tmp_path / "catalog.json"
    shutil.copy(os.path.join(ROOT, "index.html"), index_copy)
    shutil.copy(os.path.join(ROOT, "site", "catalog.json"), catalog_copy)
    dest_r2 = os.path.join(ROOT, "rave-rnd-v4", "v5-01_chrome_slap_r2.mp3")
    try:
        result = publish(
            str(man_path),
            dry_run=False,
            index_path=str(index_copy),
            catalog_path=str(catalog_copy),
        )
    finally:
        if os.path.isfile(dest_r2):
            os.remove(dest_r2)
    assert result["hooksOk"] is True
    html = index_copy.read_text(encoding="utf-8")
    tracks = {t["id"]: t for t in _tracks(html)}
    listed_ids = {t["id"] for t in _listed(html)}
    for track_id in VISIBLE_PROTECTED_IDS:
        assert track_id in listed_ids
    assert tracks["v5-01"]["isNew"] is True
    assert tracks["v5-01"]["lane"] == "cyber-funk"
    assert tracks["v5-01"]["inspiredBy"] == "v3-01"
    assert tracks["v5-01"]["revision"] == 2
    assert tracks["v5-01"]["previousAsset"].endswith("v5-01_chrome_slap.mp3")
    assert tracks["rave-4"]["archived"] is True
    assert tracks["v4-03"]["archived"] is True
    assert tracks["v5-02"]["asset"].endswith("v5-02_static_groove_r2.mp3")
    assert tracks["v5-05"]["asset"].endswith("v5-05_solar_flare_r2.mp3")
    assert tracks["v5-02"]["isNew"] is True
    assert tracks["v5-05"]["isNew"] is True
    assert "revision" not in tracks["v5-02"]
    assert "previousAsset" not in tracks["v5-02"]
    assert "revision" not in tracks["v5-05"]
    assert "previousAsset" not in tracks["v5-05"]
    assert "inspiredBy" not in tracks["v3-01"]
    assert tracks["v3-01"]["revision"] == 3
    assert tracks["v3-01"]["previousAsset"].endswith("01_volt_funk_protocol_fm_cyberfunk_r2.mp3")
    assert tracks["v3-01"]["originalAsset"].endswith("01_volt_funk_protocol_fm_cyberfunk.mp3")
    missing = verify_hooks(html)
    assert missing == []
    for key in FEEDBACK_KEYS:
        assert key in html
    assert "ks-record-btn" in html
    assert "SpeechRecognition" in html
    for viz in VISUALIZERS:
        assert viz in html
    assert "ks-stars" in html
    assert "KS_FB_KEY" in html
    assert "ksLiveModal" in html

"""Data-driven catalog publisher for Keystone Sound Lab.

The source of truth is site/catalog.json. A manifest can add, replace, or
retire tracks; the publisher then writes TRACKS / COLLECTIONS into index.html
without rewriting ratings, the voice-prompt recorder, visualizers, or the
GitHub PR #1 live feedback pipe.
Optional catalog metadata (lane, inspiredBy, isNew, pauses, revision,
previousAsset, archived) is written onto each listed track so the listening
site can feature, hide, or revise songs without hand-editing index.html.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from copy import deepcopy
from typing import Any, Dict, Iterable, List, Optional, Tuple

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(REPO_ROOT, "index.html")
CATALOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog.json")
OVERLAY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_overlay.json")
V5_MANIFEST_PATH = os.path.join(REPO_ROOT, "theory", "v5", "manifest.json")
LANE_TAGS_PATH = os.path.join(REPO_ROOT, "engine", "masters", "v5", "lane_tags.json")

# Ratings are keyed by these ids. Keep them stable even when audio is replaced.
LIKED_IDS = ("v3-01", "rave-3", "v3-02")
PROTECTED_IDS = {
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
    "v4-03",
    "v5-01",
    "v5-02",
    "v5-03",
    "v5-04",
    "v5-05",
    "v5-06",
    "v5-07",
    "v5-08",
    "v5-09",
}
VISIBLE_PROTECTED_IDS = {
    "rave-1",
    "rave-2",
    "rave-3",
    "v3-01",
    "v3-02",
    "v3-03",
    "v3-04",
    "v3-05",
    "v3-06",
    "v3-07",
    "v3-08",
    "v5-01",
    "v5-02",
    "v5-03",
    "v5-04",
    "v5-05",
    "v5-06",
    "v5-07",
    "v5-08",
    "v5-09",
}
HIDDEN_IDS = {
    "rave-4",
    "v4-03",
    "v4-01",
    "v4-02",
    "v4-04",
    "v4-05",
    "v4-06",
}
ARCHIVE_PLAYER_IDS = {"rave-4", "v4-03"}
HELD_IDS = set()
PLAYER_FIELDS = (
    "id",
    "collection",
    "title",
    "subtitle",
    "asset",
    "bpm",
    "key",
    "durationSec",
    "lufs",
    "theme",
    "defaultEngine",
    "sections",
    "lyrics",
    "credits",
    "updated",
    "clipStart",
)
OPTIONAL_TRACK_KEYS = (
    "lane",
    "inspiredBy",
    "isNew",
    "pauses",
    "revision",
    "previousAsset",
    "originalAsset",
    "archived",
)
LANE_SLUG = {
    "Cyber-Funk": "cyber-funk",
    "Hyper-Trance": "hyper-trance",
    "Piano Liquid DnB": "piano-liquid-dnb",
    "cyber-funk": "cyber-funk",
    "hyper-trance": "hyper-trance",
    "piano-liquid-dnb": "piano-liquid-dnb",
}
NEW_LANES = (
    {"id": "cyber-funk", "label": "Cyber-Funk", "inspiredBy": "v3-01"},
    {"id": "hyper-trance", "label": "Hyper-Trance", "inspiredBy": "rave-3"},
    {"id": "piano-liquid-dnb", "label": "Piano Liquid DnB", "inspiredBy": "v3-02"},
)
FEEDBACK_HOOKS = [
    "keystone_feedback_v1",
    "keystone_gh_token_v1",
    "keystone_live_sync_v1",
    "ks-record-btn",
    "ks-stars",
    "Feedback Queue PR #1",
    "KS_FB_KEY",
    "ksLiveModal",
    "SpeechRecognition",
    "drawTunnel",
    "drawMatrix",
    "drawEclipse",
    "drawNebula",
    "drawScope",
    "ks-prompt",
]
IN_FILTER_JS = (
    'const inFilter = (t, f) => { if (t.archived) return f === "archive"; '
    'if (f === "archive") return false; if (f === "all") return true; '
    'if (f === "new") return !!t.isNew; if (f === "v3") return t.collection.startsWith("v3_"); '
    'if (f === "v4") return t.collection.startsWith("v4"); '
    'if (f === "v5") return t.collection.startsWith("v5"); return t.collection === f; };'
)


def load_catalog(path: str = CATALOG_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        catalog = json.load(fh)
    if not isinstance(catalog, dict) or "tracks" not in catalog:
        raise ValueError(f"Catalog must be an object with tracks: {path}")
    return catalog


def save_catalog(catalog: dict, path: str = CATALOG_PATH) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(catalog, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _track_map(catalog: dict) -> Dict[str, dict]:
    return {t["id"]: t for t in catalog.get("tracks", [])}


def _is_listed(track: dict) -> bool:
    if track.get("listed") is False:
        return False
    status = str(track.get("status") or "published")
    return status not in {"retired", "unpublished", "hidden"}


def visible_tracks(catalog: dict) -> List[dict]:
    featured = catalog.get("featuredCollection") or "v4"
    listed = [t for t in catalog.get("tracks", []) if _is_listed(t)]
    featured_tracks = [t for t in listed if _matches_collection(t, featured, catalog)]
    rest = [t for t in listed if t not in featured_tracks]
    return featured_tracks + rest


def player_track(track: dict) -> dict:
    out = {}
    for key in PLAYER_FIELDS:
        if key in track:
            out[key] = track[key]
    for key in OPTIONAL_TRACK_KEYS:
        if key in track and track[key] is not None:
            out[key] = track[key]
    if out.get("lane"):
        out["lane"] = LANE_SLUG.get(out["lane"], out["lane"])
    if out.get("pauses"):
        out["pauses"] = normalize_pauses(out.get("pauses"), out.get("bpm") or 120)
    out.setdefault("lyrics", [])
    out.setdefault("credits", [])
    out.setdefault("updated", False)
    _validate_revision(out)
    return out


def player_catalog_tracks(catalog: dict) -> List[dict]:
    tracks = [player_track(t) for t in visible_tracks(catalog)]
    seen = {t["id"] for t in tracks}
    for track in catalog.get("tracks") or []:
        if track["id"] in ARCHIVE_PLAYER_IDS and track["id"] not in seen:
            item = player_track(track)
            item["archived"] = True
            tracks.append(item)
    return tracks


def _matches_collection(track: dict, filt: str, catalog: Optional[dict] = None) -> bool:
    if filt == "all":
        return True
    collections = (catalog or {}).get("collections") or []
    spec = next((c for c in collections if c.get("id") == filt), None)
    match = (spec or {}).get("match") or filt
    collection = str(track.get("collection") or "")
    if match == "all":
        return True
    if isinstance(match, str) and match.startswith("prefix:"):
        return collection.startswith(match.split(":", 1)[1])
    if filt == "v3":
        return collection.startswith("v3_")
    if filt == "v4":
        return collection.startswith("v4")
    return collection == match or collection == filt


def collection_payload(catalog: dict, tracks: List[dict]) -> Tuple[list, dict]:
    listed = [t for t in tracks if not t.get("archived")]
    collections = []
    for spec in catalog.get("collections") or []:
        cid = spec["id"]
        if cid == "new":
            n = sum(1 for t in listed if t.get("isNew"))
        elif cid == "archive":
            n = sum(1 for t in tracks if t.get("archived"))
        elif cid == "all":
            n = len(listed)
        else:
            n = sum(1 for t in listed if _matches_collection(t, cid, catalog))
        label = spec.get("label") or cid
        if spec.get("featured") and not str(label).lower().startswith("featured"):
            label = "Featured: " + label
        collections.append({"id": cid, "label": f"{label} ({n})"})
    names = dict(catalog.get("collectionNames") or {})
    return collections, names


def _extract_tracks(html: str) -> list:
    match = re.search(r"const TRACKS = (\[.*?\]);\nconst ENGINES", html, re.S)
    if not match:
        raise ValueError("Could not find TRACKS array in index.html")
    return json.loads(match.group(1))


def _replace_tracks(html: str, tracks: list) -> str:
    payload = json.dumps(tracks, ensure_ascii=False, separators=(",", ":"))
    updated, n = re.subn(
        r"const TRACKS = \[.*?\];\nconst ENGINES",
        "const TRACKS = " + payload + ";\nconst ENGINES",
        html,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise ValueError("Could not replace TRACKS array in index.html")
    return updated


def _collection_block(collections: list, names: dict) -> str:
    return (
        "const COLLECTIONS = "
        + json.dumps(collections, ensure_ascii=False)
        + ";\nconst COLLECTION_NAME = "
        + json.dumps(names, ensure_ascii=False)
        + ";\n"
    )


def _replace_collections(html: str, catalog: dict, tracks: list) -> str:
    collections, names = collection_payload(catalog, tracks)
    html, n = re.subn(
        r"const COLLECTIONS = \[.*?\];\nconst COLLECTION_NAME = \{.*?\};\n",
        _collection_block(collections, names),
        html,
        count=1,
        flags=re.S,
    )
    if n != 1:
        raise ValueError("Could not replace COLLECTIONS in index.html")
    html, n_filter = re.subn(
        r"^const inFilter = .*$",
        IN_FILTER_JS,
        html,
        count=1,
        flags=re.M,
    )
    if n_filter != 1:
        raise ValueError("Could not replace inFilter in index.html")
    listed = [t for t in tracks if not t.get("archived")]
    n_tracks = len(listed)
    n_collections = len({t["collection"] for t in listed})
    html = re.sub(
        r"\d+ full-length tracks \\xB7 \d+ collections \\xB7 5 real-time audio-reactive visualizers",
        lambda _m: f"{n_tracks} full-length tracks \\xB7 {n_collections} collections \\xB7 5 real-time audio-reactive visualizers",
        html,
        count=1,
    )
    html = re.sub(
        r"\d+ full-length tracks · \d+ collections · 5 real-time audio-reactive visualizers",
        lambda _m: f"{n_tracks} full-length tracks · {n_collections} collections · 5 real-time audio-reactive visualizers",
        html,
        count=1,
    )
    return html


def normalize_pauses(raw, bpm: float) -> list:
    """Accept publisher {startSec,endSec,style} or blueprint {start_beat,dur_sec,style}."""
    if not raw:
        return []
    bpm = float(bpm or 120.0) or 120.0
    out = []
    for pause in raw:
        if not isinstance(pause, dict):
            continue
        style = pause.get("style") or pause.get("name") or "pause"
        if pause.get("startSec") is not None and pause.get("endSec") is not None:
            start = float(pause["startSec"])
            end = float(pause["endSec"])
        else:
            start_beat = pause.get("start_beat")
            if start_beat is None and pause.get("start_bar") is not None:
                start_beat = float(pause["start_bar"]) * 4.0
            if start_beat is None:
                continue
            start = float(start_beat) * 60.0 / bpm
            if pause.get("dur_sec") is not None:
                dur = float(pause["dur_sec"])
            elif pause.get("dur_beats") is not None:
                dur = float(pause["dur_beats"]) * 60.0 / bpm
            else:
                continue
            end = start + dur
        if end <= start:
            continue
        out.append({"startSec": round(start, 3), "endSec": round(end, 3), "style": style})
    return out


def _asset_basename(path: Optional[str]) -> str:
    if not path:
        return ""
    return os.path.basename(str(path).split("?")[0])


def _validate_revision(track: dict) -> None:
    revision = track.get("revision")
    previous = track.get("previousAsset")
    if not revision and not previous:
        return
    if revision and not previous:
        raise RuntimeError(f"Revised track {track.get('id')} is missing previousAsset")
    if previous and _asset_basename(track.get("asset")) == _asset_basename(previous):
        raise RuntimeError(
            f"Revised track {track.get('id')} must use a new filename so cached MP3s are not served"
        )


def load_overlay(path: str = OVERLAY_PATH) -> dict:
    if not os.path.isfile(path):
        return {"archived": [], "held": [], "tracks": {}}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        return {"archived": [], "held": [], "tracks": {}}
    data.setdefault("archived", [])
    data.setdefault("held", [])
    data.setdefault("tracks", {})
    return data


def apply_overlay(tracks: list, overlay: Optional[dict] = None) -> list:
    overlay = overlay if overlay is not None else load_overlay()
    archived = set(overlay.get("archived") or [])
    extras = overlay.get("tracks") or {}
    out = []
    for track in tracks:
        item = dict(track)
        extra = extras.get(item["id"]) or {}
        for key in OPTIONAL_TRACK_KEYS:
            if key in extra and extra[key] is not None:
                item[key] = extra[key]
        if item.get("lane"):
            item["lane"] = LANE_SLUG.get(item["lane"], item["lane"])
        if item.get("pauses"):
            item["pauses"] = normalize_pauses(item.get("pauses"), item.get("bpm") or 120)
        if item["id"] in archived or extra.get("archived"):
            item["archived"] = True
        _validate_revision(item)
        out.append(item)
    return out


def _v5_manifest_tags() -> Dict[str, dict]:
    tags = {}
    if os.path.isfile(V5_MANIFEST_PATH):
        with open(V5_MANIFEST_PATH, encoding="utf-8") as fh:
            items = json.load(fh)
        for item in items if isinstance(items, list) else []:
            tid = item.get("site_id") or item.get("id")
            if not tid:
                continue
            tags[tid] = {
                "lane": LANE_SLUG.get(item.get("lane") or "", item.get("lane")),
                "inspiredBy": item.get("inspiredBy"),
                "pauses": normalize_pauses(item.get("pauses"), item.get("bpm") or 120),
            }
    if os.path.isfile(LANE_TAGS_PATH):
        with open(LANE_TAGS_PATH, encoding="utf-8") as fh:
            payload = json.load(fh)
        for item in payload.get("tracks") or []:
            tid = item.get("id")
            if not tid:
                continue
            current = tags.get(tid) or {}
            current["lane"] = LANE_SLUG.get(item.get("lane") or current.get("lane") or "", item.get("lane") or current.get("lane"))
            current["inspiredBy"] = item.get("inspiredBy") or current.get("inspiredBy")
            if item.get("pauses"):
                current["pauses"] = normalize_pauses(item.get("pauses"), 120)
            if "listed" in item:
                current["listed"] = item.get("listed")
            tags[tid] = current
    return tags


def apply_v5_tags(catalog: dict) -> dict:
    tags = _v5_manifest_tags()
    overlay = load_overlay()
    held = set(HELD_IDS) | set(overlay.get("held") or [])
    archived = set(ARCHIVE_PLAYER_IDS) | set(overlay.get("archived") or [])
    unpublished = catalog.setdefault("unpublishedIds", [])
    for track in catalog.get("tracks") or []:
        tid = track["id"]
        meta = tags.get(tid) or {}
        extra = (overlay.get("tracks") or {}).get(tid) or {}
        if meta.get("lane") and not track.get("lane"):
            track["lane"] = meta["lane"]
        inspired = meta.get("inspiredBy")
        if inspired and inspired != tid and not track.get("inspiredBy"):
            track["inspiredBy"] = inspired
        if track.get("inspiredBy") == tid:
            track.pop("inspiredBy", None)
        if meta.get("pauses") and not track.get("pauses"):
            track["pauses"] = meta["pauses"]
        for key in OPTIONAL_TRACK_KEYS:
            if key in extra and extra[key] is not None:
                track[key] = extra[key]
        if track.get("lane"):
            track["lane"] = LANE_SLUG.get(track["lane"], track["lane"])
        if tid in held or meta.get("listed") is False:
            track["listed"] = False
            if tid in held or str(track.get("status") or "") == "unpublished":
                track["status"] = "unpublished"
            track["isNew"] = False
            if tid not in unpublished and tid in held:
                unpublished.append(tid)
        if tid in archived:
            track["listed"] = False
            track["archived"] = True
        if tid.startswith("v5-") and track.get("listed") is not False and tid not in held:
            track["isNew"] = True
        _validate_revision(track)
    return catalog


def _sections_from_blueprint(item: dict) -> list:
    bpm = float(item["bpm"])
    spb = 60.0 / bpm
    t = 0.0
    sections = []
    for sec in item.get("sections", []):
        dur = int(sec["bars"]) * 4 * spb
        sections.append([sec["name"].replace("_", " ").title(), round(t, 2), round(t + dur, 2)])
        t += dur
    return sections


def track_from_manifest_item(item: dict, lufs: float, duration: float) -> dict:
    site = item.get("site") or {}
    filename = site.get("filename") or f"{item['id']}.mp3"
    asset = site.get("asset") or item.get("asset") or f"./rave-rnd-v4/{filename}"
    track = {
        "id": site.get("id") or item.get("id"),
        "collection": site.get("collection") or item.get("collection") or "v4_rave",
        "title": item.get("title") or site.get("title"),
        "subtitle": item.get("genre") or item.get("subtitle") or site.get("subtitle") or "Rave R&D v4",
        "asset": asset,
        "bpm": item["bpm"],
        "key": item.get("key", ""),
        "durationSec": round(float(duration), 2),
        "lufs": round(float(lufs), 2),
        "theme": site.get("theme") or item.get("theme") or {"primary": "#ffd166", "secondary": "#00f5d4", "bg": "#05050a"},
        "defaultEngine": site.get("defaultEngine") or item.get("defaultEngine") or "tunnel",
        "sections": item.get("siteSections") or item.get("playerSections") or _sections_from_blueprint(item),
        "lyrics": item.get("lyrics") or [],
        "credits": item.get("credits") or [],
        "listed": True,
        "status": "published",
        "updated": bool(item.get("updated") or site.get("updated")),
    }
    for key in OPTIONAL_TRACK_KEYS:
        if key in item and item[key] is not None:
            track[key] = item[key]
        if key in site and site[key] is not None:
            track[key] = site[key]
    if track.get("lane"):
        track["lane"] = LANE_SLUG.get(track["lane"], track["lane"])
    pauses = normalize_pauses(site.get("pauses") or item.get("pauses"), item.get("bpm") or 120)
    if pauses:
        track["pauses"] = pauses
    _validate_revision(track)
    return track


def _normalize_incoming_track(item: dict) -> dict:
    if "site" in item or "genre" in item or "duration_sec" in item:
        lufs = item.get("lufs", -10.0)
        duration = item.get("duration_sec") or item.get("durationSec") or 0
        track = track_from_manifest_item(item, lufs=lufs, duration=duration)
    else:
        track = deepcopy(item)
        track.setdefault("listed", True)
        track.setdefault("status", "published")
        track.setdefault("updated", False)
        track.setdefault("lyrics", [])
        track.setdefault("credits", [])
    if not track.get("id"):
        raise ValueError("Track is missing id")
    return track


def _upsert_track(catalog: dict, incoming: dict, replace: bool = False) -> str:
    tracks = catalog.setdefault("tracks", [])
    by_id = _track_map(catalog)
    tid = incoming["id"]
    if tid in by_id:
        current = by_id[tid]
        merged = dict(current)
        for key, value in incoming.items():
            if value is not None:
                merged[key] = value
        # Keep the original id even when audio is replaced.
        merged["id"] = tid
        asset_changed = bool(incoming.get("asset") and incoming.get("asset") != current.get("asset"))
        if incoming.get("updated") is True or asset_changed:
            merged["updated"] = True
            merged.pop("revisionPending", None)
        elif "updated" in incoming:
            merged["updated"] = bool(incoming.get("updated"))
        for i, track in enumerate(tracks):
            if track["id"] == tid:
                tracks[i] = merged
                break
        return "replace"
    tracks.append(incoming)
    return "add"


def retire_track(catalog: dict, track_id: str, reason: str = "") -> None:
    track = _track_map(catalog).get(track_id)
    if not track:
        raise KeyError(f"Unknown track id: {track_id}")
    track["listed"] = False
    track["status"] = "retired"
    if reason:
        track["retiredReason"] = reason
    retired = catalog.setdefault("retiredIds", [])
    if track_id not in retired:
        retired.append(track_id)


def restore_track(catalog: dict, track_id: str) -> None:
    track = _track_map(catalog).get(track_id)
    if not track:
        raise KeyError(f"Unknown track id: {track_id}")
    track["listed"] = True
    track["status"] = "published"
    catalog["retiredIds"] = [i for i in catalog.get("retiredIds", []) if i != track_id]
    catalog["unpublishedIds"] = [i for i in catalog.get("unpublishedIds", []) if i != track_id]


def apply_ops(catalog: dict, ops: dict) -> Tuple[dict, dict]:
    """Apply add / replace / retire / restore operations to a catalog copy."""
    catalog = deepcopy(catalog)
    summary = {"added": [], "replaced": [], "retired": [], "restored": [], "skipped": []}

    for track_id in ops.get("retire") or []:
        retire_track(catalog, track_id)
        summary["retired"].append(track_id)
    for track_id in ops.get("restore") or []:
        restore_track(catalog, track_id)
        summary["restored"].append(track_id)

    for item in ops.get("replace") or []:
        incoming = _normalize_incoming_track(item)
        if incoming["id"] not in _track_map(catalog):
            raise KeyError(f"Cannot replace missing track id: {incoming['id']}")
        if incoming.get("updated") is None:
            incoming["updated"] = True
        _upsert_track(catalog, incoming, replace=True)
        summary["replaced"].append(incoming["id"])

    for item in ops.get("add") or []:
        incoming = _normalize_incoming_track(item)
        action = _upsert_track(catalog, incoming, replace=False)
        summary["added" if action == "add" else "replaced"].append(incoming["id"])

    return catalog, summary


def _manifest_items(manifest: Any) -> Tuple[List[dict], Optional[str], dict]:
    if isinstance(manifest, list):
        return manifest, None, {}
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a list or object")
    ops = {
        "add": list(manifest.get("add") or []),
        "replace": list(manifest.get("replace") or []),
        "retire": list(manifest.get("retire") or []),
        "restore": list(manifest.get("restore") or []),
    }
    items = list(manifest.get("tracks") or [])
    audio_dir = manifest.get("audioDir")
    return items, audio_dir, ops


def _hidden_ids(catalog: dict) -> set:
    hidden = set(HIDDEN_IDS)
    hidden.update(catalog.get("retiredIds") or [])
    hidden.update(catalog.get("unpublishedIds") or [])
    for track in catalog.get("tracks") or []:
        if not _is_listed(track):
            hidden.add(track["id"])
    return hidden


def verify_hooks(html: str, catalog: Optional[dict] = None) -> List[str]:
    missing = [hook for hook in FEEDBACK_HOOKS if hook not in html]
    player = _extract_tracks(html)
    player_ids = {t["id"] for t in player}
    listed_ids = {t["id"] for t in player if not t.get("archived")}
    catalog_ids = {t["id"] for t in (catalog or {}).get("tracks") or []}
    for track_id in VISIBLE_PROTECTED_IDS:
        if track_id not in listed_ids and f'"id":"{track_id}"' not in html and f'"id": "{track_id}"' not in html:
            missing.append(f"track:{track_id}")
    for track_id in PROTECTED_IDS:
        in_html = track_id in player_ids or f'"id":"{track_id}"' in html or f'"id": "{track_id}"' in html
        in_catalog = (not catalog_ids) or track_id in catalog_ids
        if not in_html and not in_catalog:
            missing.append(f"protected:{track_id}")
        if track_id in HELD_IDS and track_id in listed_ids:
            missing.append(f"held-listed:{track_id}")
        if track_id in ARCHIVE_PLAYER_IDS and track_id in listed_ids:
            missing.append(f"archive-listed:{track_id}")
    hidden = _hidden_ids(catalog) if catalog else set(HIDDEN_IDS)
    for track_id in hidden:
        match = next((t for t in player if t["id"] == track_id), None)
        if match and not match.get("archived"):
            missing.append(f"hidden-listed:{track_id}")
        if track_id in HELD_IDS and track_id in player_ids:
            missing.append(f"held-listed:{track_id}")
    for track_id in LIKED_IDS:
        if track_id not in listed_ids:
            missing.append(f"liked:{track_id}")
    return missing


def render_index(html: str, catalog: dict) -> str:
    catalog = apply_v5_tags(catalog)
    tracks = apply_overlay(player_catalog_tracks(catalog))
    html = _replace_tracks(html, tracks)
    html = _replace_collections(html, catalog, tracks)
    return html


def _resolve_audio(item: dict, audio_dir: Optional[str], manifest_path: str) -> Tuple[str, str]:
    site = item.get("site") or {}
    filename = site.get("filename") or os.path.basename(item.get("mp3") or item.get("asset") or f"{item['id']}.mp3")
    candidates = []
    if item.get("mp3"):
        mp3 = item["mp3"]
        candidates.append(mp3 if os.path.isabs(mp3) else os.path.join(REPO_ROOT, mp3))
        candidates.append(mp3)
    if audio_dir:
        base = audio_dir if os.path.isabs(audio_dir) else os.path.join(REPO_ROOT, audio_dir)
        candidates.append(os.path.join(base, filename))
    candidates.append(os.path.join(os.path.dirname(os.path.abspath(manifest_path)), filename))
    candidates.append(os.path.join(REPO_ROOT, "rave-rnd-v4", filename))
    src = next((c for c in candidates if c and os.path.isfile(c)), candidates[0] if candidates else filename)
    return src, filename


def publish(
    manifest_path: Optional[str] = None,
    dry_run: bool = False,
    index_path: str = INDEX_PATH,
    catalog_path: str = CATALOG_PATH,
) -> dict:
    catalog = apply_v5_tags(load_catalog(catalog_path))
    html = open(index_path, encoding="utf-8").read()
    existing = _extract_tracks(html)
    published = []
    ops_summary = {"added": [], "replaced": [], "retired": [], "restored": [], "skipped": []}
    dest_dir = os.path.join(REPO_ROOT, "rave-rnd-v4")

    if manifest_path:
        with open(manifest_path, encoding="utf-8") as fh:
            manifest = json.load(fh)
        items, audio_dir, ops = _manifest_items(manifest)
        if any(ops.values()):
            catalog, ops_summary = apply_ops(catalog, ops)
        hidden = _hidden_ids(catalog)
        if items and not dry_run:
            os.makedirs(dest_dir, exist_ok=True)
        for item in items:
            incoming = _normalize_incoming_track(item)
            tid = incoming["id"]
            src, filename = _resolve_audio(item, audio_dir, manifest_path)
            dest = os.path.join(dest_dir, filename)
            if os.path.isfile(src) and not dry_run and os.path.abspath(src) != os.path.abspath(dest):
                shutil.copy2(src, dest)
            published.append({"id": tid, "src": src, "dest": dest})
            if tid in hidden or incoming.get("listed") is False or incoming.get("status") in {"retired", "unpublished"}:
                # Keep catalog metadata, but do not list unpublished/retired tracks.
                if tid in _track_map(catalog):
                    current = _track_map(catalog)[tid]
                    current["listed"] = False
                    if current.get("status") not in {"retired", "unpublished"}:
                        current["status"] = "unpublished" if tid in (catalog.get("unpublishedIds") or []) else "retired"
                ops_summary["skipped"].append(tid)
                continue
            if not os.path.isfile(src) and not os.path.isfile(os.path.join(REPO_ROOT, incoming.get("asset", "").lstrip("./"))):
                # Allow catalog-only metadata updates when audio already lives in the repo.
                asset_path = os.path.join(REPO_ROOT, str(incoming.get("asset") or "").lstrip("./"))
                if not os.path.isfile(asset_path):
                    raise FileNotFoundError(f"Verified MP3 missing for {tid}: {src}")
            action = _upsert_track(catalog, incoming, replace=tid in _track_map(catalog))
            ops_summary["added" if action == "add" else "replaced"].append(tid)

    # Enforce hide lists even if a manifest tried to republish them.
    hidden = _hidden_ids(catalog)
    for track in catalog.get("tracks") or []:
        if track["id"] in hidden:
            track["listed"] = False
            if track["id"] in (catalog.get("retiredIds") or []) or track["id"] == "rave-4":
                track["status"] = "retired"
            elif track.get("status") != "retired":
                track["status"] = track.get("status") or "unpublished"

    html2 = render_index(html, catalog)
    missing = verify_hooks(html2, catalog)
    if missing:
        raise RuntimeError(f"Publish would break required hooks/IDs: {missing}")
    visible_ids = {t["id"] for t in visible_tracks(catalog)}
    catalog_ids = {t["id"] for t in catalog.get("tracks") or []}
    for pid in VISIBLE_PROTECTED_IDS:
        if pid not in visible_ids:
            raise RuntimeError(f"Protected track id lost: {pid}")
    for pid in PROTECTED_IDS:
        if pid not in catalog_ids:
            raise RuntimeError(f"Protected track id missing from catalog: {pid}")
    for hid in hidden:
        if hid in visible_ids:
            raise RuntimeError(f"Hidden track id leaked into catalog: {hid}")

    if not dry_run:
        with open(index_path, "w", encoding="utf-8") as fh:
            fh.write(html2)
        if manifest_path or os.path.abspath(catalog_path) == os.path.abspath(CATALOG_PATH):
            save_catalog(catalog, catalog_path)

    return {
        "dryRun": dry_run,
        "published": published,
        "trackCount": len(visible_tracks(catalog)),
        "visibleIds": [t["id"] for t in visible_tracks(catalog)],
        "hiddenIds": sorted(hidden),
        "protectedIds": sorted(PROTECTED_IDS),
        "likedIds": list(LIKED_IDS),
        "hooksOk": True,
        "existingBefore": len(existing),
        "ops": ops_summary,
        "featuredCollection": catalog.get("featuredCollection") or "v4",
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Publish the Keystone Sound Lab catalog from site/catalog.json")
    parser.add_argument("manifest", nargs="?", default=None, help="Optional publish or ops manifest")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--index", default=INDEX_PATH)
    parser.add_argument("--catalog", default=CATALOG_PATH)
    parser.add_argument("--retire", action="append", default=[], help="Retire a track id without listing it")
    parser.add_argument("--restore", action="append", default=[], help="Restore a retired track id")
    args = parser.parse_args(argv)

    if args.retire or args.restore:
        catalog = load_catalog(args.catalog)
        catalog, _summary = apply_ops(catalog, {"retire": args.retire, "restore": args.restore})
        if not args.dry_run:
            save_catalog(catalog, args.catalog)
        # Render from the updated in-memory catalog by writing a temp catalog if dry-run.
        if args.dry_run:
            result = publish(None, dry_run=True, index_path=args.index, catalog_path=args.catalog)
        else:
            result = publish(None, dry_run=False, index_path=args.index, catalog_path=args.catalog)
        print(json.dumps(result, indent=2))
        return 0

    result = publish(args.manifest, dry_run=args.dry_run, index_path=args.index, catalog_path=args.catalog)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

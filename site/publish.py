"""Idempotent publisher for verified Rave R&D v4 MP3s.

Updates TRACKS, COLLECTIONS, COLLECTION_NAME, and the header track count
without rewriting the feedback pipe, visualizers, or existing track IDs.
Optional catalog metadata (lane, inspiredBy, isNew, pauses, revision,
previousAsset, archived) is written onto each track so the listening site
can feature, hide, or revise songs without hand-editing index.html.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from typing import List, Optional

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(REPO_ROOT, "index.html")
OVERLAY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "catalog_overlay.json")
BLUEPRINT_DIR = os.path.join(REPO_ROOT, "daw-tracks", "rave-blueprints")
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
    "v4-01",
    "v4-02",
    "v4-03",
    "v4-04",
    "v4-05",
    "v4-06",
}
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
]
OPTIONAL_TRACK_KEYS = (
    "lane",
    "inspiredBy",
    "isNew",
    "pauses",
    "revision",
    "previousAsset",
    "archived",
)
NEW_LANES = (
    {"id": "cyber-funk", "label": "Cyber-Funk", "inspiredBy": "v3-01"},
    {"id": "hyper-trance", "label": "Hyper-Trance", "inspiredBy": "rave-3"},
    {"id": "piano-liquid-dnb", "label": "Piano Liquid DnB", "inspiredBy": "v3-02"},
)


def _extract_tracks(html: str) -> list:
    match = re.search(r"const TRACKS = (\[.*?\]);\nconst ENGINES", html, re.S)
    if not match:
        raise ValueError("Could not find TRACKS array in index.html")
    return json.loads(match.group(1))


def _replace_tracks(html: str, tracks: list) -> str:
    payload = json.dumps(tracks, ensure_ascii=False, separators=(",", ":"))
    return re.sub(
        r"const TRACKS = \[.*?\];\nconst ENGINES",
        "const TRACKS = " + payload + ";\nconst ENGINES",
        html,
        count=1,
        flags=re.S,
    )


def _visible_tracks(tracks: list) -> list:
    return [t for t in tracks if not t.get("archived")]


def _collection_block(tracks: list) -> str:
    visible = _visible_tracks(tracks)
    n_all = len(visible)
    n_new = sum(1 for t in visible if t.get("isNew"))
    n_v4 = sum(1 for t in visible if str(t.get("collection", "")).startswith("v4"))
    n_v3 = sum(1 for t in visible if str(t.get("collection", "")).startswith("v3_"))
    n_rave = sum(1 for t in visible if t.get("collection") == "rave")
    n_bass = sum(1 for t in visible if t.get("collection") == "v3_bass")
    n_house = sum(1 for t in visible if t.get("collection") == "v3_house")
    n_dnb = sum(1 for t in visible if t.get("collection") == "v3_dnb")
    n_archive = sum(1 for t in tracks if t.get("archived"))
    collections = [
        {"id": "all", "label": f"All ({n_all})"},
        {"id": "new", "label": f"New ({n_new})"},
        {"id": "v4", "label": f"Featured: Rave R&D v4 ({n_v4})"},
        {"id": "v3", "label": f"Bespoke v3 ({n_v3})"},
        {"id": "rave", "label": f"Rave Swarm v1 ({n_rave})"},
        {"id": "v3_bass", "label": f"FM, Comb & Brass Bass ({n_bass})"},
        {"id": "v3_house", "label": f"UKG, Wavefolder & Prog ({n_house})"},
        {"id": "v3_dnb", "label": f"Piano DnB & Raw Amen ({n_dnb})"},
    ]
    if n_archive:
        collections.append({"id": "archive", "label": f"Archive ({n_archive})"})
    names = {
        "v4_rave": "Rave R&D v4",
        "rave": "Rave Swarm v1",
        "v3_bass": "Keystone v3 · FM, Comb & Brass Bass",
        "v3_house": "Keystone v3 · UKG, Wavefolder & Prog",
        "v3_dnb": "Keystone v3 · Piano DnB & Raw Amen",
    }
    block = (
        "const COLLECTIONS = "
        + json.dumps(collections, ensure_ascii=False)
        + ";\nconst COLLECTION_NAME = "
        + json.dumps(names, ensure_ascii=False)
        + ";\n"
    )
    return block


def _replace_collections(html: str, tracks: list) -> str:
    html = re.sub(
        r"const COLLECTIONS = \[.*?\];\nconst COLLECTION_NAME = \{.*?\};\n",
        _collection_block(tracks),
        html,
        count=1,
        flags=re.S,
    )
    html = re.sub(
        r"const inFilter = \(t, f\) => \{.*?\};|const inFilter = \(t, f\) => .*?;",
        'const inFilter = (t, f) => { if (t.archived) return f === "archive"; if (f === "archive") return false; if (f === "all") return true; if (f === "new") return !!t.isNew; if (f === "v3") return t.collection.startsWith("v3_"); if (f === "v4") return t.collection.startsWith("v4"); return t.collection === f; };',
        html,
        count=1,
        flags=re.S,
    )
    visible = _visible_tracks(tracks)
    n = len(visible)
    collections = len({t["collection"] for t in visible})
    repl = f"{n} full-length tracks \\xB7 {collections} collections \\xB7 5 real-time audio-reactive visualizers"
    html = re.sub(
        r"\d+ full-length tracks \\xB7 \d+ collections \\xB7 5 real-time audio-reactive visualizers",
        lambda _m: repl,
        html,
        count=1,
    )
    html = re.sub(
        r"\d+ full-length tracks · \d+ collections · 5 real-time audio-reactive visualizers",
        lambda _m: f"{n} full-length tracks · {collections} collections · 5 real-time audio-reactive visualizers",
        html,
        count=1,
    )
    return html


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


def _blueprint_for(item: dict) -> dict:
    bp_id = item.get("id") or ""
    path = os.path.join(BLUEPRINT_DIR, f"{bp_id}_blueprint.json")
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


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


def _pauses_for_item(item: dict) -> list:
    site = item.get("site") or {}
    raw = site.get("pauses") or item.get("pauses")
    if not raw:
        raw = _blueprint_for(item).get("pauses")
    return normalize_pauses(raw, item.get("bpm") or 120.0)


def _copy_optional(dst: dict, src: dict) -> None:
    if not src:
        return
    for key in OPTIONAL_TRACK_KEYS:
        if key in src and src[key] is not None:
            dst[key] = src[key]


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
        return {"archived": [], "tracks": {}}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        return {"archived": [], "tracks": {}}
    data.setdefault("archived", [])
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
        _copy_optional(item, extra)
        if item.get("pauses"):
            item["pauses"] = normalize_pauses(item.get("pauses"), item.get("bpm") or 120)
        if item["id"] in archived or extra.get("archived"):
            item["archived"] = True
        _validate_revision(item)
        out.append(item)
    return out


def track_from_manifest_item(item: dict, lufs: float, duration: float) -> dict:
    site = item.get("site") or {}
    filename = site.get("filename") or f"{item['id']}.mp3"
    track = {
        "id": site.get("id") or item["id"],
        "collection": site.get("collection") or "v4_rave",
        "title": item["title"],
        "subtitle": item.get("genre") or item.get("subtitle") or "Rave R&D v4",
        "asset": f"./rave-rnd-v4/{filename}",
        "bpm": item["bpm"],
        "key": item.get("key", ""),
        "durationSec": round(float(duration), 2),
        "lufs": round(float(lufs), 2),
        "theme": site.get("theme") or {"primary": "#ffd166", "secondary": "#00f5d4", "bg": "#05050a"},
        "defaultEngine": site.get("defaultEngine") or "tunnel",
        "sections": _sections_from_blueprint(item),
        "lyrics": [],
        "credits": [],
    }
    _copy_optional(track, item)
    _copy_optional(track, site)
    pauses = _pauses_for_item(item)
    if pauses:
        track["pauses"] = pauses
    elif track.get("pauses"):
        track["pauses"] = normalize_pauses(track.get("pauses"), item.get("bpm") or 120.0)
    if track.get("previousAsset") and not str(track["previousAsset"]).startswith("."):
        track["previousAsset"] = "./rave-rnd-v4/" + os.path.basename(track["previousAsset"])
    _validate_revision(track)
    return track


def verify_hooks(html: str) -> List[str]:
    missing = [hook for hook in FEEDBACK_HOOKS if hook not in html]
    for track_id in PROTECTED_IDS:
        if f'"id":"{track_id}"' not in html and f'"id": "{track_id}"' not in html:
            missing.append(f"track:{track_id}")
    return missing


def _merge_existing(existing_track: dict, published_track: dict) -> dict:
    merged = dict(published_track)
    for key in OPTIONAL_TRACK_KEYS:
        if key not in merged and key in existing_track:
            merged[key] = existing_track[key]
    if existing_track.get("archived") and "archived" not in published_track:
        merged["archived"] = True
    return merged


def publish(manifest_path: str, dry_run: bool = False, index_path: str = INDEX_PATH) -> dict:
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    if isinstance(manifest, dict) and "tracks" in manifest:
        items = manifest["tracks"]
        audio_dir = manifest.get("audioDir") or os.path.join(REPO_ROOT, "daw-tracks", "renders")
    else:
        items = manifest
        audio_dir = os.path.join(os.path.dirname(os.path.abspath(manifest_path)), "..", "renders")
        if not os.path.isdir(audio_dir):
            audio_dir = os.path.join(REPO_ROOT, "daw-tracks", "renders")

    html = open(index_path, encoding="utf-8").read()
    existing = _extract_tracks(html)
    existing_ids = {t["id"] for t in existing}
    published = []
    dest_dir = os.path.join(REPO_ROOT, "rave-rnd-v4")
    if not dry_run:
        os.makedirs(dest_dir, exist_ok=True)

    new_tracks = []
    for item in items:
        site = item.get("site") or {}
        filename = site.get("filename") or os.path.basename(item.get("mp3") or f"{item['id']}.mp3")
        src = item.get("mp3") or os.path.join(audio_dir, filename)
        if not os.path.isabs(src):
            cand = os.path.join(REPO_ROOT, src)
            src = cand if os.path.isfile(cand) else src
        if not os.path.isfile(src):
            alt = os.path.join(REPO_ROOT, "rave-rnd-v4", filename)
            src = alt if os.path.isfile(alt) else src
        if not os.path.isfile(src):
            raise FileNotFoundError(f"Verified MP3 missing for {item.get('id')}: {src}")
        dest = os.path.join(dest_dir, filename)
        if not dry_run:
            shutil.copy2(src, dest)
        lufs = item.get("lufs", -10.0)
        duration = item.get("duration_sec") or item.get("durationSec") or 0
        track = track_from_manifest_item(item, lufs=lufs, duration=duration)
        new_tracks.append(track)
        published.append({"id": track["id"], "src": src, "dest": dest})

    # Keep original catalog order, then append/replace published tracks by id.
    by_id = {t["id"]: t for t in existing}
    published_ids = {t["id"] for t in new_tracks}
    merged = [t for t in existing if t.get("id") not in published_ids]
    for track in new_tracks:
        prev = by_id.get(track["id"])
        if prev:
            track = _merge_existing(prev, track)
        by_id[track["id"]] = track
        merged.append(track)

    overlay = load_overlay()
    ordered_src = apply_overlay(merged, overlay)

    # Featured new / v4 tracks first so the latest batch is immediately visible.
    featured = [t for t in ordered_src if t.get("isNew") or str(t.get("collection", "")).startswith("v4")]
    rest = [t for t in ordered_src if t not in featured]
    ordered = featured + rest

    html2 = _replace_tracks(html, ordered)
    html2 = _replace_collections(html2, ordered)
    missing = verify_hooks(html2)
    if missing:
        raise RuntimeError(f"Publish would break required hooks/IDs: {missing}")
    ids_after = {t["id"] for t in ordered}
    for pid in PROTECTED_IDS:
        if pid not in ids_after:
            raise RuntimeError(f"Protected track id lost: {pid}")
    if not dry_run:
        with open(index_path, "w", encoding="utf-8") as fh:
            fh.write(html2)
    return {
        "dryRun": dry_run,
        "published": published,
        "trackCount": len(ordered),
        "visibleCount": len(_visible_tracks(ordered)),
        "protectedIds": sorted(PROTECTED_IDS),
        "hooksOk": True,
        "existingBefore": len(existing_ids),
        "archivedIds": sorted(t["id"] for t in ordered if t.get("archived")),
    }


def refresh_catalog_metadata(index_path: str = INDEX_PATH, manifest_path: Optional[str] = None) -> dict:
    """Rewrite TRACKS metadata in place: pauses, overlay flags, archive, collections."""
    html = open(index_path, encoding="utf-8").read()
    tracks = _extract_tracks(html)
    manifest_items = {}
    man_path = manifest_path or os.path.join(REPO_ROOT, "daw-tracks", "publish_manifest.json")
    if os.path.isfile(man_path):
        with open(man_path, encoding="utf-8") as fh:
            manifest = json.load(fh)
        items = manifest["tracks"] if isinstance(manifest, dict) and "tracks" in manifest else manifest
        for item in items:
            site = item.get("site") or {}
            sid = site.get("id") or item.get("id")
            if sid:
                manifest_items[sid] = item
    updated = []
    for track in tracks:
        item = dict(track)
        src = manifest_items.get(item["id"])
        if src:
            site = src.get("site") or {}
            _copy_optional(item, src)
            _copy_optional(item, site)
            pauses = _pauses_for_item(src)
            if pauses:
                item["pauses"] = pauses
            elif item.get("pauses"):
                item["pauses"] = normalize_pauses(item.get("pauses"), item.get("bpm") or src.get("bpm") or 120)
        elif not item.get("pauses"):
            bp = _blueprint_for({"id": item["id"]})
            if bp.get("pauses"):
                item["pauses"] = normalize_pauses(bp.get("pauses"), item.get("bpm") or bp.get("bpm") or 120)
        updated.append(item)
    updated = apply_overlay(updated)
    featured = [t for t in updated if t.get("isNew") or str(t.get("collection", "")).startswith("v4")]
    rest = [t for t in updated if t not in featured]
    ordered = featured + rest
    html2 = _replace_tracks(html, ordered)
    html2 = _replace_collections(html2, ordered)
    missing = verify_hooks(html2)
    if missing:
        raise RuntimeError(f"Catalog refresh would break required hooks/IDs: {missing}")
    with open(index_path, "w", encoding="utf-8") as fh:
        fh.write(html2)
    return {"trackCount": len(ordered), "visibleCount": len(_visible_tracks(ordered)), "hooksOk": True}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Publish verified Keystone v4 tracks")
    parser.add_argument("manifest", nargs="?")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--index", default=INDEX_PATH)
    parser.add_argument("--refresh-metadata", action="store_true")
    args = parser.parse_args(argv)
    if args.refresh_metadata:
        result = refresh_catalog_metadata(index_path=args.index, manifest_path=args.manifest)
        print(json.dumps(result, indent=2))
        return 0
    if not args.manifest:
        parser.error("manifest is required unless --refresh-metadata is set")
    result = publish(args.manifest, dry_run=args.dry_run, index_path=args.index)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

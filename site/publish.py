"""Idempotent publisher for verified Rave R&D v4 MP3s.

Updates TRACKS, COLLECTIONS, COLLECTION_NAME, and the header track count
without rewriting the feedback pipe, visualizers, or existing track IDs.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
from typing import List

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(REPO_ROOT, "index.html")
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
}
FEEDBACK_HOOKS = [
    "keystone_feedback_v1",
    "ks-record-btn",
    "ks-stars",
    "Feedback Queue PR #1",
    "KS_FB_KEY",
    "ksLiveModal",
    "drawTunnel",
    "drawMatrix",
    "drawEclipse",
    "drawNebula",
    "drawScope",
]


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


def _collection_block(tracks: list) -> str:
    n_all = len(tracks)
    n_v4 = sum(1 for t in tracks if str(t.get("collection", "")).startswith("v4"))
    n_v3 = sum(1 for t in tracks if str(t.get("collection", "")).startswith("v3_"))
    n_rave = sum(1 for t in tracks if t.get("collection") == "rave")
    n_bass = sum(1 for t in tracks if t.get("collection") == "v3_bass")
    n_house = sum(1 for t in tracks if t.get("collection") == "v3_house")
    n_dnb = sum(1 for t in tracks if t.get("collection") == "v3_dnb")
    collections = [
        {"id": "all", "label": f"All ({n_all})"},
        {"id": "v4", "label": f"Featured: Rave R&D v4 ({n_v4})"},
        {"id": "v3", "label": f"New: Bespoke v3 ({n_v3})"},
        {"id": "rave", "label": f"Rave Swarm v1 ({n_rave})"},
        {"id": "v3_bass", "label": f"FM, Comb & Brass Bass ({n_bass})"},
        {"id": "v3_house", "label": f"UKG, Wavefolder & Prog ({n_house})"},
        {"id": "v3_dnb", "label": f"Piano DnB & Raw Amen ({n_dnb})"},
    ]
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
        r'const inFilter = \(t, f\) => f === "all" \? true : f === "v3" \? t\.collection\.startsWith\("v3_"\) : t\.collection === f;',
        'const inFilter = (t, f) => f === "all" ? true : f === "v3" ? t.collection.startsWith("v3_") : f === "v4" ? t.collection.startsWith("v4") : t.collection === f;',
        html,
        count=1,
    )
    n = len(tracks)
    collections = len({t["collection"] for t in tracks})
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


def track_from_manifest_item(item: dict, lufs: float, duration: float) -> dict:
    site = item.get("site") or {}
    filename = site.get("filename") or f"{item['id']}.mp3"
    return {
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


def verify_hooks(html: str) -> List[str]:
    missing = [hook for hook in FEEDBACK_HOOKS if hook not in html]
    for track_id in PROTECTED_IDS:
        if f'"id":"{track_id}"' not in html and f'"id": "{track_id}"' not in html:
            missing.append(f"track:{track_id}")
    return missing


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

    # Keep original catalog order, then append/replace v4 tracks by id.
    by_id = {t["id"]: t for t in existing}
    merged = [t for t in existing if not str(t.get("id", "")).startswith("v4-")]
    for track in new_tracks:
        by_id[track["id"]] = track
        merged.append(track)

    # Featured v4 tracks first in the catalog list so the new collection is immediately visible.
    v4 = [t for t in merged if str(t.get("collection", "")).startswith("v4")]
    rest = [t for t in merged if not str(t.get("collection", "")).startswith("v4")]
    ordered = v4 + rest

    html2 = _replace_tracks(html, ordered)
    html2 = _replace_collections(html2, ordered)
    missing = verify_hooks(html2)
    if missing:
        raise RuntimeError(f"Publish would break required hooks/IDs: {missing}")
    for pid in PROTECTED_IDS:
        if pid not in {t["id"] for t in ordered}:
            raise RuntimeError(f"Protected track id lost: {pid}")
    if not dry_run:
        with open(index_path, "w", encoding="utf-8") as fh:
            fh.write(html2)
    return {
        "dryRun": dry_run,
        "published": published,
        "trackCount": len(ordered),
        "protectedIds": sorted(PROTECTED_IDS),
        "hooksOk": True,
        "existingBefore": len(existing_ids),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Publish verified Keystone v4 tracks")
    parser.add_argument("manifest")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--index", default=INDEX_PATH)
    args = parser.parse_args(argv)
    result = publish(args.manifest, dry_run=args.dry_run, index_path=args.index)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""python3 -m engine.v5_render --track v5_02_static_groove"""

from __future__ import annotations

import argparse
import json
import os

from engine.plugin_render import render_showcase_track
from engine.v5_maps import V5, V5_BLUEPRINT_DIR
from qa.audit import analyze_track

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "masters", "v5")


def _qa_payload(report: dict) -> dict:
    return {
        "lufs": report["lufs"],
        "truePeakDb": report["truePeakDb"],
        "subCorr": report["subCorr"],
        "stereoWidthHi": report["stereoWidthHi"],
        "pauses": report["pauses"],
        "evolutionHz": report["evolutionHz"],
        "centroidStepHz": report["centroidStepHz"],
        "centroidStdHz": report["centroidStdHz"],
        "pass": report["pass"],
        "issues": report["issues"],
    }


def render_v5_track(track_id: str, out_dir: str = MASTER_DIR, preview_sec: float | None = None) -> dict:
    info = render_showcase_track(
        track_id,
        out_dir=out_dir,
        preview_sec=preview_sec,
        maps=V5,
        blueprint_dir=os.path.join(REPO_ROOT, V5_BLUEPRINT_DIR),
    )
    report = analyze_track(info["mp3"])
    info["qa"] = _qa_payload(report)
    manifest_path = os.path.join(out_dir, V5[track_id]["filename"].replace(".mp3", "_manifest.json"))
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2)
    return info


def update_render_manifest(results: list[dict], out_dir: str = MASTER_DIR) -> None:
    path = os.path.join(out_dir, "render_manifest.json")
    if os.path.isfile(path):
        summary = json.load(open(path, encoding="utf-8"))
    else:
        summary = {"tracks": []}
    by_id = {item["id"]: item for item in summary.get("tracks", [])}
    for result in results:
        stored = dict(result)
        stored["wav"] = os.path.relpath(result["wav"], REPO_ROOT)
        stored["mp3"] = os.path.relpath(result["mp3"], REPO_ROOT)
        by_id[result["id"]] = stored
    order = list(V5)
    summary["tracks"] = [by_id[track_id] for track_id in order if track_id in by_id]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
        fh.write("\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Keystone v5 masters with real engines")
    parser.add_argument("--track", choices=sorted(V5), action="append", help="Render one v5 track")
    parser.add_argument("--preview-sec", type=float, default=None)
    parser.add_argument("--out", default=MASTER_DIR)
    args = parser.parse_args()
    ids = args.track or list(V5)
    results = []
    for track_id in ids:
        print(f"Rendering {track_id} with real engines...", flush=True)
        info = render_v5_track(track_id, out_dir=args.out, preview_sec=args.preview_sec)
        results.append(info)
        print(f"  -> {info['mp3']}", flush=True)
    update_render_manifest(results, out_dir=args.out)
    print(json.dumps({"rendered": [r["id"] for r in results]}, indent=2))


if __name__ == "__main__":
    main()

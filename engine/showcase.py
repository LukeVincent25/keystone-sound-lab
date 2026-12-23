"""python3 -m engine.showcase — render the real-engine v4 showcase."""

from __future__ import annotations

import argparse
import json
import os

from engine.plugin_render import MASTER_DIR, render_showcase_track
from engine.showcase_maps import EXCLUDED, SHOWCASE


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Keystone v4 showcase with real engines")
    parser.add_argument("--track", choices=sorted(SHOWCASE), help="Render one showcase track")
    parser.add_argument("--preview-sec", type=float, default=None)
    parser.add_argument("--out", default=MASTER_DIR)
    args = parser.parse_args()
    ids = [args.track] if args.track else list(SHOWCASE)
    results = []
    for track_id in ids:
        print(f"Rendering {track_id} with real engines...", flush=True)
        info = render_showcase_track(track_id, out_dir=args.out, preview_sec=args.preview_sec)
        results.append(info)
        print(f"  -> {info['mp3']}", flush=True)
    summary = {"tracks": results, "excluded": EXCLUDED}
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "render_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(json.dumps({"rendered": [r["id"] for r in results], "excluded": list(EXCLUDED)}, indent=2))


if __name__ == "__main__":
    main()

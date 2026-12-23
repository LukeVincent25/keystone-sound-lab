"""python3 -m engine.render --blueprint path --out out.wav"""

from __future__ import annotations

import argparse
import json
import os

from engine.detect import detect_backends
from engine.render import render_blueprint
from theory.catalog import SITE_META, all_specs
from theory.compile import DEFAULT_OUT, compile_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Keystone Rave Engine v4 renderer")
    parser.add_argument("--blueprint", help="Path to *_blueprint.json")
    parser.add_argument("--out", help="Output WAV path")
    parser.add_argument("--mp3", help="Optional MP3 path")
    parser.add_argument("--rig", help="Override sound-world rig")
    parser.add_argument("--preview-sec", type=float, default=None)
    parser.add_argument("--all", action="store_true", help="Compile and render the full v4 catalog")
    parser.add_argument("--detect", action="store_true")
    args = parser.parse_args()
    if args.detect:
        print(json.dumps(detect_backends(), indent=2))
        return
    if args.all:
        compile_all(DEFAULT_OUT)
        out_dir = os.path.join(os.path.dirname(DEFAULT_OUT), "renders")
        os.makedirs(out_dir, exist_ok=True)
        results = []
        for spec in all_specs():
            bp = os.path.join(DEFAULT_OUT, f"{spec['id']}_blueprint.json")
            meta = SITE_META[spec["id"]]
            wav = os.path.join(out_dir, meta["filename"].replace(".mp3", ".wav"))
            mp3 = os.path.join(out_dir, meta["filename"])
            print(f"Rendering {spec['title']} with rig {meta.get('rig', '')}...")
            info = render_blueprint(bp, wav, mp3, preview_sec=args.preview_sec)
            results.append(info)
            print(f"  -> {mp3}")
        print(json.dumps(results, indent=2))
        return
    if not args.blueprint or not args.out:
        parser.error("--blueprint and --out are required unless --all or --detect is set")
    info = render_blueprint(args.blueprint, args.out, args.mp3, rig=args.rig, preview_sec=args.preview_sec)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()

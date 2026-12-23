"""Compile song specs into the 6-track Type-1 MIDI + blueprint JSON contract."""

from __future__ import annotations

import json
import os
from typing import Iterable, List, Optional

from theory.catalog import RIG_BY_BLUEPRINT, SITE_META, all_specs, spec_by_id
from theory.rave_theory_engine import build_track_blueprint

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT = os.path.join(REPO_ROOT, "daw-tracks", "rave-blueprints")

REQUIRED_TRACKS = (
    "drums",
    "sub_bass",
    "melodic_bass",
    "chords_pad",
    "lead_melody",
    "counter_melody",
)

# MIDI channel numbers as stored in the specialist engine (0-indexed).
CHANNEL_CONTRACT = {
    "drums": 9,            # MIDI channel 10
    "sub_bass": 1,         # MIDI channel 2
    "melodic_bass": 2,     # MIDI channel 3
    "chords_pad": 3,       # MIDI channel 4
    "lead_melody": 4,      # MIDI channel 5
    "counter_melody": 5,   # MIDI channel 6
}


def compile_spec(spec: dict, out_dir: str = DEFAULT_OUT) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    summary = build_track_blueprint(spec, out_dir)
    summary["rig"] = RIG_BY_BLUEPRINT.get(spec["id"], "acid_techno")
    summary["site"] = SITE_META.get(spec["id"], {})
    summary["channel_contract"] = CHANNEL_CONTRACT
    summary["vocal_rule"] = spec.get("vocal_rule", "100% pure instrumental")
    json_path = os.path.join(out_dir, f"{spec['id']}_blueprint.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    return summary


def compile_all(out_dir: str = DEFAULT_OUT, spec_ids: Optional[Iterable[str]] = None) -> List[dict]:
    specs = all_specs()
    if spec_ids:
        wanted = set(spec_ids)
        specs = [s for s in specs if s["id"] in wanted]
    manifest = [compile_spec(spec, out_dir) for spec in specs]
    man_path = os.path.join(out_dir, "manifest.json")
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    return manifest


def load_manifest(path: str) -> list:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def compile_one(spec_id: str, out_dir: str = DEFAULT_OUT) -> dict:
    return compile_spec(spec_by_id(spec_id), out_dir)

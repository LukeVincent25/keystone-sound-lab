"""Feedback-pass catalog writer."""

from __future__ import annotations

import json
import os
from typing import List

from theory.feedback.specs import all_feedback_specs

FEEDBACK_LINEUP = [spec["id"] for spec in all_feedback_specs()]

DROPPED = [
    {
        "id": "rave-4",
        "title": "Neon Leviathan",
        "reason": "Rated 1 star; alien color-bass / riddim lane is cut. No replacement in that lane.",
    },
    {
        "id": "v4_03_prism_collapse_original",
        "title": "Prism Collapse (original color-bass)",
        "reason": "Original color-bass / festival dubstep blueprint is replaced by the hyper-trance rework.",
    },
]


def catalog_summary() -> dict:
    specs = all_feedback_specs()
    return {
        "collection": "Keystone feedback pass",
        "vocal_rule": "100% pure instrumental",
        "dropped": DROPPED,
        "tracks": [
            {
                "id": spec["id"],
                "title": spec["title"],
                "genre": spec["genre"],
                "bpm": spec["bpm"],
                "key": spec.get("key_label"),
                "role": spec.get("role"),
                "rig": spec["rig"],
                "structure_archetype": spec["structure_archetype"],
                "preset_palette": spec["preset_palette"],
                "motifs": sorted({section["motif"] for section in spec["sections"]}),
                "sections": [section["name"] for section in spec["sections"]],
            }
            for spec in specs
        ],
    }


def write_catalog(manifest: List[dict], path: str) -> None:
    payload = catalog_summary()
    by_id = {item["id"]: item for item in manifest}
    for track in payload["tracks"]:
        compiled = by_id.get(track["id"], {})
        track["duration_sec"] = compiled.get("duration_sec")
        track["total_bars"] = compiled.get("total_bars")
        track["pauses"] = compiled.get("pauses")
        track["midi_file"] = compiled.get("midi_file")
        track["motifs_count"] = compiled.get("motifs_count")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)


def all_feedback_specs():
    from theory.feedback.specs import all_feedback_specs as _specs

    return _specs()

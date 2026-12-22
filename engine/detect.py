"""Auto-detect open-source Linux synth engines and sample libraries."""

from __future__ import annotations

import os
import shutil
from typing import Dict, List

SF2_CANDIDATES = [
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/default-GM.sf2",
    "/usr/share/soundfonts/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/sf_GMbank.sf2",
]

VST_CANDIDATES = [
    "/usr/lib/vst3",
    "/usr/local/lib/vst3",
    os.path.expanduser("~/.vst3"),
    "/usr/lib/lv2",
    "/usr/local/lib/lv2",
]


def _which(name: str) -> str | None:
    return shutil.which(name)


def find_soundfont() -> str | None:
    env = os.environ.get("KEYSTONE_SF2")
    if env and os.path.isfile(env):
        return env
    for path in SF2_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


def find_plugins() -> List[str]:
    found: List[str] = []
    names = ("Surge", "Dexed", "Odin", "Vital")
    for root in VST_CANDIDATES:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            for entry in list(dirnames) + list(filenames):
                if any(n.lower() in entry.lower() for n in names):
                    found.append(os.path.join(dirpath, entry))
    return found


def detect_backends() -> Dict[str, object]:
    pedalboard_ok = False
    try:
        import pedalboard  # noqa: F401

        pedalboard_ok = True
    except Exception:
        pedalboard_ok = False
    return {
        "fluidsynth": _which("fluidsynth"),
        "csound": _which("csound"),
        "sclang": _which("sclang") or _which("supercollider"),
        "ffmpeg": _which("ffmpeg"),
        "soundfont": find_soundfont(),
        "pedalboard": pedalboard_ok,
        "plugins": find_plugins(),
        "internal_dsp": True,
    }

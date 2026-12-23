"""Auto-detect open-source Linux synth engines and sample libraries."""

from __future__ import annotations

import os
import shutil
from typing import Dict, List

from engine.paths import find_vst3, soundfont_path, surge_patch_root, vst3_roots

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
    found = soundfont_path()
    if found:
        return found
    for path in SF2_CANDIDATES:
        if os.path.isfile(path):
            return path
    return None


def find_plugins() -> List[str]:
    found: List[str] = []
    names = ("Surge", "Dexed", "Odin", "Vital")
    for root in list(dict.fromkeys(vst3_roots() + VST_CANDIDATES)):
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
        "surge_xt_vst3": find_vst3("Surge XT.vst3"),
        "odin2_vst3": find_vst3("Odin2.vst3"),
        "dragonfly_hall_vst3": find_vst3("DragonflyHallReverb.vst3"),
        "lsp_vst3": find_vst3("lsp-plugins.vst3"),
        "surge_patch_root": surge_patch_root(),
        "surgepy": _surgepy_ok(),
        "sox": _which("sox"),
        "rubberband": _which("rubberband"),
        "internal_dsp": True,
    }


def _surgepy_ok() -> bool:
    try:
        import surgepy  # noqa: F401

        return True
    except Exception:
        return False

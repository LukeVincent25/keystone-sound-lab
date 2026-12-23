"""Configurable engine paths. Environment variables override install defaults."""

from __future__ import annotations

import os
from typing import Iterable, List


def _first_file(candidates: Iterable[str]) -> str | None:
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def _first_dir(candidates: Iterable[str]) -> str | None:
    for path in candidates:
        if path and os.path.isdir(path):
            return path
    return None


def vst3_roots() -> List[str]:
    env = os.environ.get("KEYSTONE_VST3_PATH", "")
    roots = [p for p in env.split(os.pathsep) if p]
    roots.extend(
        [
            "/usr/lib/vst3",
            "/usr/local/lib/vst3",
            os.path.expanduser("~/.vst3"),
        ]
    )
    # Preserve order, drop duplicates.
    seen = set()
    out = []
    for root in roots:
        if root not in seen:
            seen.add(root)
            out.append(root)
    return out


def find_vst3(name: str) -> str | None:
    env_key = {
        "Surge XT.vst3": "KEYSTONE_SURGE_VST3",
        "Surge XT Effects.vst3": "KEYSTONE_SURGE_FX_VST3",
        "Odin2.vst3": "KEYSTONE_ODIN2_VST3",
        "DragonflyHallReverb.vst3": "KEYSTONE_DRAGONFLY_HALL_VST3",
        "DragonflyPlateReverb.vst3": "KEYSTONE_DRAGONFLY_PLATE_VST3",
        "DragonflyRoomReverb.vst3": "KEYSTONE_DRAGONFLY_ROOM_VST3",
        "lsp-plugins.vst3": "KEYSTONE_LSP_VST3",
    }.get(name)
    if env_key and os.environ.get(env_key) and os.path.exists(os.environ[env_key]):
        return os.environ[env_key]
    for root in vst3_roots():
        candidate = os.path.join(root, name)
        if os.path.exists(candidate):
            return candidate
    return None


def surge_patch_root() -> str | None:
    return _first_dir(
        [
            os.environ.get("KEYSTONE_SURGE_PATCH_ROOT", ""),
            "/usr/share/surge-xt",
            "/usr/local/share/surge-xt",
            os.path.expanduser("~/Documents/Surge XT"),
        ]
    )


def soundfont_path() -> str | None:
    return _first_file(
        [
            os.environ.get("KEYSTONE_SF2", ""),
            "/usr/share/sounds/sf2/FluidR3_GM.sf2",
            "/usr/share/sounds/sf2/default-GM.sf2",
            "/usr/share/soundfonts/FluidR3_GM.sf2",
        ]
    )


def odin2_patch_roots() -> List[str]:
    roots = [
        os.environ.get("KEYSTONE_ODIN2_PATCH_ROOT", ""),
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "samples", "odin2"),
        os.path.expanduser("~/.local/share/odin2/Soundbanks/Factory Presets"),
        os.path.expanduser("~/.local/share/odin2/Soundbanks"),
        "/usr/share/odin2/Soundbanks/Factory Presets",
    ]
    seen = set()
    out = []
    for root in roots:
        if root and root not in seen:
            seen.add(root)
            out.append(root)
    return out


def resolve_odin2_patch(patch: str) -> str:
    if os.path.isabs(patch) and os.path.isfile(patch):
        return patch
    for root in odin2_patch_roots():
        candidate = os.path.join(root, patch)
        if os.path.isfile(candidate):
            return candidate
        nested = os.path.join(root, "Factory Presets", patch)
        if os.path.isfile(nested):
            return nested
    raise FileNotFoundError(f"Odin2 patch not found: {patch}")


def resolve_surge_preset(preset: str) -> str:
    if os.path.isabs(preset) and os.path.isfile(preset):
        return preset
    root = surge_patch_root()
    if not root:
        raise FileNotFoundError("Surge XT patch root not found")
    path = os.path.join(root, preset)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    return path

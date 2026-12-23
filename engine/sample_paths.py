"""Sample library locations for piano, acoustic drums, and electronic kits."""

from __future__ import annotations

import os

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _first_dir(candidates: list[str]) -> str | None:
    for path in candidates:
        if path and os.path.isdir(path):
            return path
    return None


def electronic_kit_root() -> str:
    found = _first_dir(
        [
            os.environ.get("KEYSTONE_ELECTRONIC_KITS", ""),
            os.path.join(REPO_ROOT, "engine", "samples", "electronic"),
        ]
    )
    if not found:
        raise FileNotFoundError("Electronic drum kits not found")
    return found


def salamander_root() -> str:
    found = _first_dir(
        [
            os.environ.get("KEYSTONE_SALAMANDER", ""),
            "/home/ubuntu/.local/share/keystone-samples/salamander/SalamanderGrandPiano-SFZ+FLAC-V3+20200602/samples",
            os.path.join(REPO_ROOT, "engine", "samples", "salamander", "samples"),
        ]
    )
    if not found:
        raise FileNotFoundError("Salamander Grand Piano samples not found")
    return found


def virtuosity_root() -> str:
    found = _first_dir(
        [
            os.environ.get("KEYSTONE_VIRTUOSITY", ""),
            "/home/ubuntu/.local/share/keystone-samples/virtuosity",
            os.path.join(REPO_ROOT, "engine", "samples", "virtuosity"),
        ]
    )
    if not found:
        raise FileNotFoundError("Virtuosity Drums samples not found")
    return found


def dexed_cart_root() -> str:
    found = _first_dir(
        [
            os.environ.get("KEYSTONE_DEXED_CARTS", ""),
            os.path.join(REPO_ROOT, "engine", "samples", "dexed"),
        ]
    )
    if not found:
        raise FileNotFoundError("Dexed cartridges not found")
    return found

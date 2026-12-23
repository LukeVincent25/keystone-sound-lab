"""
Keystone Audio & Synth Engine — real Linux multi-engine headless rig.

Folded from the Audio & Synth Engine specialist renderer. Hosts Surge XT,
Odin2, Dragonfly, LSP, and FluidSynth. Paths are configurable through
engine.paths rather than hard-coded only to /usr/lib/vst3.

Surge XT 1.4 factory .fxp files are streaming revision 9. Pedalboard VST3
raw_state on this toolchain accepts revision 31 component state, so presets
are upgraded with surgepy (the Surge engine) before VST3 injection. If VST3
injection is rejected, the same Surge engine renders the stem through surgepy
and the render manifest records that host. Internal Python oscillators are
never used for showcase masters.
"""

from __future__ import annotations

import os
import re
import struct
import subprocess
import tempfile

import numpy as np
import soundfile as sf

from engine.paths import find_vst3, resolve_surge_preset, soundfont_path

_JUCE_B64 = ".ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+"
_JUCE_MAP = {c: i for i, c in enumerate(_JUCE_B64)}


def _juce_b64_decode(s: str) -> bytes:
    size_str, data = s.split(".", 1)
    size = int(size_str)
    out = bytearray()
    pos = 0
    while pos < len(data):
        v = 0
        for i in range(4):
            if pos < len(data):
                v |= _JUCE_MAP[data[pos]] << (i * 6)
                pos += 1
        out.append(v & 0xFF)
        out.append((v >> 8) & 0xFF)
        out.append((v >> 16) & 0xFF)
    return bytes(out[:size])


def _juce_b64_encode(b: bytes) -> str:
    out = [f"{len(b)}."]
    n = len(b)
    i = 0
    while i < n:
        rem = n - i
        v = b[i]
        if rem > 1:
            v |= b[i + 1] << 8
        if rem > 2:
            v |= b[i + 2] << 16
        nchars = 4 if rem >= 3 else (3 if rem == 2 else 2)
        for k in range(nchars):
            out.append(_JUCE_B64[(v >> (6 * k)) & 63])
        i += 3
    return "".join(out)


def upgrade_surge_fxp(fxp_path: str, dest_path: str) -> str:
    """Load a factory/3rd-party FXP in surgepy and save a current-revision patch."""
    script = r"""
import sys, surgepy
src, dest = sys.argv[1], sys.argv[2]
synth = surgepy.createSurge(48000)
if not synth.loadPatch(src):
    raise SystemExit('surgepy failed to load ' + src)
synth.savePatch(dest)
"""
    proc = subprocess.run(
        ["python3", "-c", script, fxp_path, dest_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0 or not os.path.isfile(dest_path):
        raise RuntimeError(f"Surge patch upgrade failed for {fxp_path}: {proc.stderr[-400:]}")
    return dest_path


def load_surge_fxp(plugin, base_raw_state: bytes, fxp_path: str) -> bool:
    """Inject a Surge .fxp into a live pedalboard VST3 instance. Returns True if state changed."""
    fxp_path = resolve_surge_preset(fxp_path) if not os.path.isabs(fxp_path) else fxp_path
    with tempfile.TemporaryDirectory(prefix="ks-fxp-") as tmp:
        upgraded = os.path.join(tmp, "upgraded.fxp")
        upgrade_surge_fxp(fxp_path, upgraded)
        mm = re.search(rb"<IComponent>([^<]+)</IComponent>", base_raw_state)
        if not mm:
            return False
        base_comp = _juce_b64_decode(mm.group(1).decode("ascii"))
        if base_comp[:4] != b"sub3":
            return False
        size = struct.unpack_from("<I", base_comp, 4)[0]
        header = bytearray(base_comp[:32])
        trailer = base_comp[32 + size :]
        raw = open(upgraded, "rb").read()
        sub3 = raw.find(b"sub3")
        if sub3 < 0:
            return False
        fsize = struct.unpack_from("<I", raw, sub3 + 4)[0]
        payload = raw[sub3 + 32 : sub3 + 32 + fsize]
        struct.pack_into("<I", header, 4, len(payload))
        new_comp = bytes(header) + payload + trailer
        new_b64 = _juce_b64_encode(new_comp).encode("ascii")
        new_xml = base_raw_state[8 : mm.start(1)] + new_b64 + base_raw_state[mm.end(1) :]
        xml_len = len(new_xml) - (1 if new_xml.endswith(b"\x00") else 0)
        plugin.raw_state = b"VC2!" + struct.pack("<I", xml_len) + new_xml
        after = bytes(plugin.raw_state)
        return after != base_raw_state


def surge_vst3_path() -> str:
    path = find_vst3("Surge XT.vst3")
    if not path:
        raise FileNotFoundError("Surge XT.vst3 not found")
    return path


def odin2_vst3_path() -> str:
    path = find_vst3("Odin2.vst3")
    if not path:
        raise FileNotFoundError("Odin2.vst3 not found")
    return path


def load_odin2_patch(plugin, base_raw_state: bytes, odin_path: str) -> bool:
    from engine.odin_patch import load_odin2_patch as _load

    return _load(plugin, base_raw_state, odin_path)

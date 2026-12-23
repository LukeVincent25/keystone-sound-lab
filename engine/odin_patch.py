"""Load Odin2 .odin patches into a pedalboard VST3 instance."""

from __future__ import annotations

import math
import re
import struct
from xml.sax.saxutils import escape

from engine.paths import resolve_odin2_patch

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


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.i = 0

    def read(self, n: int) -> bytes:
        chunk = self.data[self.i : self.i + n]
        if len(chunk) != n:
            raise EOFError("truncated Odin2 patch")
        self.i += n
        return chunk

    def read_string(self) -> str:
        end = self.data.find(b"\x00", self.i)
        if end < 0:
            raise EOFError("unterminated Odin2 string")
        text = self.data[self.i : end].decode("utf-8", "replace")
        self.i = end + 1
        return text

    def compressed_int(self) -> int:
        size_byte = self.read(1)[0]
        if size_byte == 0:
            return 0
        n = size_byte & 0x7F
        raw = self.read(n) + b"\x00" * (4 - n)
        value = struct.unpack("<I", raw)[0]
        return -value if size_byte & 0x80 else value

    def var(self):
        n = self.compressed_int()
        if n == 0:
            return None
        payload = self.read(n)
        marker = payload[0]
        body = payload[1:]
        if marker == 1:
            return struct.unpack("<i", body[:4])[0]
        if marker == 2:
            return True
        if marker == 3:
            return False
        if marker == 4:
            return struct.unpack("<d", body[:8])[0]
        if marker == 5:
            return body.split(b"\x00", 1)[0].decode("utf-8", "replace")
        if marker == 6:
            return struct.unpack("<q", body[:8])[0]
        if marker == 8:
            return body
        if marker == 9:
            return None
        raise ValueError(f"unsupported Odin2 var marker {marker}")


def _read_tree(reader: _Reader) -> dict | None:
    typ = reader.read_string()
    if not typ:
        return None
    props = [(reader.read_string(), reader.var()) for _ in range(reader.compressed_int())]
    children = [_read_tree(reader) for _ in range(reader.compressed_int())]
    return {"type": typ, "props": props, "children": children}


def _fmt_value(value) -> str:
    if value is True:
        return "1"
    if value is False:
        return "0"
    if isinstance(value, float):
        if not math.isfinite(value):
            return "0.0"
        text = f"{value:.10g}"
        if "." not in text and "e" not in text and "E" not in text:
            text += ".0"
        return text
    if value is None:
        return ""
    return str(value)


def _tree_to_xml(node: dict) -> str:
    attrs = "".join(
        f' {key}="{escape(_fmt_value(value), {chr(34): "&quot;"})}"' for key, value in node["props"]
    )
    kids = "".join(_tree_to_xml(child) for child in node["children"] if child)
    if kids:
        return f"<{node['type']}{attrs}>{kids}</{node['type']}>"
    return f"<{node['type']}{attrs}/>"


def odin_patch_xml(path: str) -> bytes:
    raw = open(path, "rb").read()
    if raw.lstrip().startswith(b"<?xml") or raw.lstrip().startswith(b"<Odin"):
        xml = raw if raw.endswith(b"\x00") else raw + b"\x00"
        return xml
    tree = _read_tree(_Reader(raw))
    if not tree or tree["type"] != "Odin":
        raise ValueError(f"not an Odin2 patch: {path}")
    xml = ('<?xml version="1.0" encoding="UTF-8"?> ' + _tree_to_xml(tree)).encode("utf-8") + b"\x00"
    return xml


def load_odin2_patch(plugin, base_raw_state: bytes, odin_path: str) -> bool:
    """Inject a .odin patch into a live Odin2 VST3 instance. Returns True if state changed."""
    path = resolve_odin2_patch(odin_path)
    xml = odin_patch_xml(path)
    match = re.search(rb"<IComponent>([^<]+)</IComponent>", base_raw_state)
    if not match:
        return False
    component = _juce_b64_decode(match.group(1).decode("ascii"))
    if component[:4] != b"VC2!":
        return False
    inner_len = struct.unpack_from("<I", component, 4)[0]
    trailer = component[8 + inner_len :]
    new_component = b"VC2!" + struct.pack("<I", len(xml)) + xml + trailer
    new_b64 = _juce_b64_encode(new_component).encode("ascii")
    new_xml = base_raw_state[8 : match.start(1)] + new_b64 + base_raw_state[match.end(1) :]
    xml_len = len(new_xml) - (1 if new_xml.endswith(b"\x00") else 0)
    plugin.raw_state = b"VC2!" + struct.pack("<I", xml_len) + new_xml
    return bytes(plugin.raw_state) != base_raw_state

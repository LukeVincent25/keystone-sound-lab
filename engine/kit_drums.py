"""Genre drum renderer. Electronic kits plus Virtuosity acoustic layers.

Each section changes the drum pattern already written in the blueprint MIDI,
and this renderer also swaps at least one kit voice at every section boundary.
"""

from __future__ import annotations

import os

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from engine.midi_io import NoteEvent
from engine.sample_paths import electronic_kit_root, virtuosity_root

SR = 48000

# GM-ish drum map used by the v5 blueprints.
VOICE_FOR_PITCH = {
    35: "kick",
    36: "kick",
    37: "rim",
    38: "snare",
    39: "clap",
    40: "snare",
    42: "hat_closed",
    44: "hat_closed",
    45: "snare",
    46: "hat_open",
    49: "hat_open",
    51: "hat_open",
}


def _load(path: str, sr: int) -> np.ndarray:
    audio, file_sr = sf.read(path, always_2d=True)
    if file_sr != sr:
        audio = resample_poly(audio, sr, file_sr, axis=0)
    if audio.shape[1] == 1:
        audio = np.repeat(audio, 2, axis=1)
    peak = float(np.max(np.abs(audio))) + 1e-9
    return (audio / peak * 0.9).astype(np.float32)


def _kit_files(kit: str) -> dict[str, str]:
    root = os.path.join(electronic_kit_root(), kit)
    files = {}
    for name in ("kick", "kick_909", "snare", "clap", "hat_closed", "hat_open", "rim"):
        path = os.path.join(root, name + ".wav")
        if os.path.isfile(path):
            files[name] = path
    if "kick" not in files or "snare" not in files:
        raise FileNotFoundError(f"Incomplete electronic kit: {root}")
    files.setdefault("rim", files["snare"])
    files.setdefault("clap", files["snare"])
    files.setdefault("hat_closed", files["snare"])
    files.setdefault("hat_open", files["hat_closed"])
    files.setdefault("kick_909", files["kick"])
    return files


def _virtuosity_layer() -> dict[str, str]:
    root = virtuosity_root()
    snare_dir = os.path.join(root, "Samples", "mid", "snare")
    hat_dir = os.path.join(root, "Samples", "mid", "hh")
    snares = sorted(fn for fn in os.listdir(snare_dir) if "center" in fn and fn.endswith(".flac"))
    hats = sorted(fn for fn in os.listdir(hat_dir) if fn.endswith(".flac"))
    if not snares or not hats:
        raise FileNotFoundError("Virtuosity snare or hat samples missing")
    return {
        "snare": os.path.join(snare_dir, snares[len(snares) // 2]),
        "hat_closed": os.path.join(hat_dir, hats[len(hats) // 3]),
        "hat_open": os.path.join(hat_dir, hats[(2 * len(hats)) // 3]),
    }


def _section_index(beat: float, sections: list[dict]) -> int:
    bar = beat / 4.0
    for i, section in enumerate(sections):
        start = float(section.get("start_bar", 0))
        end = start + float(section.get("bars", 0))
        if start <= bar < end:
            return i
    return max(0, len(sections) - 1)


def _voice_for_section(pitch: int, section_i: int, kit_files: dict[str, str]) -> str:
    base = VOICE_FOR_PITCH.get(int(pitch), "snare")
    # Swap one voice family every section so the kit does not stay static.
    if section_i % 3 == 1 and base == "snare" and "clap" in kit_files:
        return "clap"
    if section_i % 3 == 2 and base == "kick":
        return "kick_909"
    if section_i % 2 == 1 and base == "hat_closed":
        return "hat_open" if section_i % 4 == 1 else "hat_closed"
    if section_i % 2 == 1 and base == "rim":
        return "snare"
    return base if base in kit_files else "snare"


def render_kit_drums(
    notes: list[NoteEvent],
    duration: float,
    bpm: float,
    kit: str,
    sections: list[dict] | None = None,
    virtuosity: bool = False,
    sr: int = SR,
) -> np.ndarray:
    files = _kit_files(kit)
    cache = {name: _load(path, sr) for name, path in files.items()}
    acoustic = {}
    if virtuosity:
        acoustic = {name: _load(path, sr) for name, path in _virtuosity_layer().items()}
    sections = sections or [{"start_bar": 0, "bars": 10_000}]
    buf = np.zeros((int(round(duration * sr)) + sr, 2), dtype=np.float32)
    spb = 60.0 / bpm
    for note in notes:
        start = note.beat * spb
        if start >= duration:
            continue
        section_i = _section_index(note.beat, sections)
        voice = _voice_for_section(note.pitch, section_i, files)
        sample = cache[voice]
        gain = 0.35 + 0.65 * (max(1, min(127, int(note.vel))) / 127.0)
        s = int(start * sr)
        e = min(len(buf), s + len(sample))
        if e > s:
            buf[s:e] += sample[: e - s] * gain
        if virtuosity and voice in acoustic and section_i % 2 == 0:
            layer = acoustic[voice if voice in acoustic else "snare"]
            e2 = min(len(buf), s + len(layer))
            if e2 > s:
                buf[s:e2] += layer[: e2 - s] * gain * 0.28
    n = int(round(duration * sr))
    out = buf[:n]
    peak = float(np.max(np.abs(out))) + 1e-9
    if peak > 0.98:
        out *= 0.98 / peak
    return out.astype(np.float32)

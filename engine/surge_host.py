"""Headless Surge XT stem renderer with mid-phrase CC automation."""

from __future__ import annotations

import numpy as np

from engine.midi_io import CCEvent, NoteEvent
from engine.paths import resolve_surge_preset


def _cc_at(events: list[CCEvent], beat: float) -> dict[int, float]:
    values: dict[int, float] = {}
    for event in events:
        if event.beat <= beat + 1e-9:
            values[event.cc] = event.val / 127.0
        else:
            break
    return values


def render_surge_stem(
    preset: str,
    notes: list[NoteEvent],
    ccs: list[CCEvent],
    duration: float,
    bpm: float,
    sr: int = 48000,
    full_cutoff: bool = False,
) -> np.ndarray:
    """Render one MIDI stem through the real Surge XT engine. Returns (n, 2) float32."""
    import surgepy

    synth = surgepy.createSurge(sr)
    if not synth.loadPatch(resolve_surge_preset(preset)):
        raise RuntimeError(f"Surge failed to load patch {preset}")
    patch = synth.getPatch()
    scene = patch["scene"][0]
    cutoff = scene["filterunit"][0]["cutoff"]
    resonance = scene["filterunit"][0]["resonance"]
    drive = scene["wsunit"]["drive"]
    portamento = scene["portamento"]
    osc_shape = scene["osc"][0]["p"][0] if scene["osc"] and scene["osc"][0].get("p") else None

    block = int(synth.getBlockSize())
    n_blocks = int(np.ceil(duration * sr / block))
    spb = 60.0 / bpm

    # Schedule note on/off at block indices.
    ons: dict[int, list[tuple[int, int]]] = {}
    offs: dict[int, list[int]] = {}
    for note in notes:
        start = int(round(note.beat * spb * sr / block))
        end = int(round((note.beat + max(note.dur, 0.03)) * spb * sr / block))
        ons.setdefault(start, []).append((int(note.pitch), int(note.vel)))
        offs.setdefault(max(end, start + 1), []).append(int(note.pitch))

    ccs_sorted = sorted(ccs, key=lambda c: c.beat)
    chunks = []
    last_cc_block = -1
    for i in range(n_blocks):
        beat = (i * block / sr) / spb
        if ccs_sorted and i != last_cc_block:
            values = _cc_at(ccs_sorted, beat)
            if 74 in values:
                lo, hi = synth.getParamMin(cutoff), synth.getParamMax(cutoff)
                amount = values[74] if full_cutoff else (0.18 + 0.78 * values[74])
                synth.setParamVal(cutoff, lo + (hi - lo) * amount)
            if 71 in values:
                lo, hi = synth.getParamMin(resonance), synth.getParamMax(resonance)
                synth.setParamVal(resonance, lo + (hi - lo) * (0.08 + 0.84 * values[71]))
            if 11 in values:
                lo, hi = synth.getParamMin(drive), synth.getParamMax(drive)
                synth.setParamVal(drive, lo + (hi - lo) * values[11])
            if 65 in values:
                lo, hi = synth.getParamMin(portamento), synth.getParamMax(portamento)
                synth.setParamVal(portamento, hi if values[65] >= 0.5 else lo)
            if 1 in values and osc_shape is not None:
                try:
                    lo, hi = synth.getParamMin(osc_shape), synth.getParamMax(osc_shape)
                    synth.setParamVal(osc_shape, lo + (hi - lo) * values[1])
                except Exception:
                    pass
            last_cc_block = i
        for pitch, vel in ons.get(i, []):
            synth.playNote(0, pitch, vel, 0)
        for pitch in offs.get(i, []):
            synth.releaseNote(0, pitch, 0)
        synth.process()
        chunks.append(np.array(synth.getOutput(), dtype=np.float32, copy=True))

    audio = np.concatenate(chunks, axis=1)
    n = int(round(duration * sr))
    if audio.shape[1] < n:
        audio = np.pad(audio, ((0, 0), (0, n - audio.shape[1])))
    return audio[:, :n].T.astype(np.float32)

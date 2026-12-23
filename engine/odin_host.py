"""Odin2 VST3 stem renderer."""

from __future__ import annotations

import numpy as np

from engine.midi_io import CCEvent, NoteEvent
from engine.synth_rig import load_odin2_patch, odin2_vst3_path


def _cc_at(events: list[CCEvent], time_sec: float, bpm: float) -> dict[int, float]:
    beat = time_sec * (bpm / 60.0)
    values: dict[int, float] = {}
    for event in events:
        if event.beat <= beat + 1e-9:
            values[event.cc] = event.val / 127.0
        else:
            break
    return values


def _set_param(plugin, name: str, raw: float) -> None:
    if name in plugin.parameters:
        plugin.parameters[name].raw_value = float(np.clip(raw, 0.0, 1.0))


def render_odin_stem(
    notes: list[NoteEvent],
    duration: float,
    bpm: float,
    sr: int = 48000,
    ccs: list[CCEvent] | None = None,
    patch: str | None = None,
) -> np.ndarray:
    from pedalboard import load_plugin

    plugin = load_plugin(odin2_vst3_path())
    if patch:
        load_odin2_patch(plugin, bytes(plugin.raw_state), patch)
    # Keep Odin2 instrumental: formant filters stay closed so leads cannot turn vocal.
    for key in ("filter1_formant_transition", "filter2_formant_transition"):
        if key in plugin.parameters:
            plugin.parameters[key].raw_value = 0.0
    spb = 60.0 / bpm
    events = []
    for note in notes:
        t_on = max(0.0, note.beat * spb)
        t_off = max(t_on + 0.03, (note.beat + note.dur) * spb)
        events.append((t_on, bytes([0x90, int(note.pitch) & 0x7F, max(1, min(127, int(note.vel)))])))
        events.append((t_off, bytes([0x80, int(note.pitch) & 0x7F, 0])))
    events.sort(key=lambda e: e[0])
    ccs_sorted = sorted(ccs or [], key=lambda c: c.beat)

    chunk = 0.05
    chunks = []
    t = 0.0
    idx = 0
    # Warm-up so the first audible block is not dropped.
    plugin([], duration=chunk, sample_rate=sr, num_channels=2, reset=True)
    while t < duration - 1e-6:
        step = min(chunk, duration - t)
        if ccs_sorted:
            values = _cc_at(ccs_sorted, t, bpm)
            if 74 in values:
                _set_param(plugin, "filter1_frequency", values[74])
                _set_param(plugin, "filter2_frequency", 0.15 + 0.85 * values[74])
            if 71 in values:
                _set_param(plugin, "filter1_resonance", values[71])
            if 11 in values:
                _set_param(plugin, "distortion_boost", values[11])
                _set_param(plugin, "filter1_saturation", 0.15 + 0.7 * values[11])
            if 1 in values:
                _set_param(plugin, "osc1_wavetble_position", values[1])
                _set_param(plugin, "osc2_wavetable_position", values[1])
                _set_param(plugin, "osc1_fm_pm_amount", values[1])
        msgs = []
        while idx < len(events) and events[idx][0] < t + step:
            et, raw = events[idx]
            msgs.append((raw, max(0.0, et - t)))
            idx += 1
        out = plugin(msgs, duration=step, sample_rate=sr, num_channels=2, reset=False)
        chunks.append(np.asarray(out, dtype=np.float32))
        t += step
    audio = np.concatenate(chunks, axis=1)
    n = int(round(duration * sr))
    if audio.shape[1] < n:
        audio = np.pad(audio, ((0, 0), (0, n - audio.shape[1])))
    return audio[:, :n].T.astype(np.float32)

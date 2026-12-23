"""Odin2 VST3 stem renderer."""

from __future__ import annotations

import numpy as np

from engine.midi_io import CCEvent, NoteEvent
from engine.paths import resolve_odin2_patch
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


def _apply_cc_params(plugin, values: dict[int, float]) -> int:
    applied = 0
    if 74 in values:
        _set_param(plugin, "filter1_frequency", values[74])
        _set_param(plugin, "filter2_frequency", 0.15 + 0.85 * values[74])
        applied += 1
    if 71 in values:
        _set_param(plugin, "filter1_resonance", values[71])
        applied += 1
    if 11 in values:
        _set_param(plugin, "distortion_boost", values[11])
        _set_param(plugin, "filter1_saturation", 0.15 + 0.7 * values[11])
        applied += 1
    if 1 in values:
        _set_param(plugin, "osc1_wavetble_position", values[1])
        _set_param(plugin, "osc2_wavetable_position", values[1])
        _set_param(plugin, "osc1_fm_pm_amount", values[1])
        applied += 1
    return applied


def render_odin_stem(
    notes: list[NoteEvent],
    duration: float,
    bpm: float,
    sr: int = 48000,
    ccs: list[CCEvent] | None = None,
    patch: str | None = None,
    proof: dict | None = None,
) -> np.ndarray:
    from pedalboard import load_plugin

    plugin = load_plugin(odin2_vst3_path())
    init_state = bytes(plugin.raw_state)
    patch_loaded = False
    patch_path = None
    if patch:
        patch_path = resolve_odin2_patch(patch)
        patch_loaded = bool(load_odin2_patch(plugin, init_state, patch_path))
        if not patch_loaded or bytes(plugin.raw_state) == init_state:
            raise RuntimeError(f"Odin2 failed to load patch {patch}")
    loaded_state = bytes(plugin.raw_state)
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
    ccs_sorted = sorted(ccs or [], key=lambda c: c.beat)
    cc_applied = 0
    for event in ccs_sorted:
        t_cc = max(0.0, event.beat * spb)
        channel = int(event.channel) & 0x0F
        events.append((t_cc, bytes([0xB0 | channel, int(event.cc) & 0x7F, int(event.val) & 0x7F])))
        cc_applied += 1
    events.sort(key=lambda e: e[0])

    chunk = 0.05
    chunks = []
    t = 0.0
    idx = 0
    param_updates = 0
    # Warm-up so the first audible block is not dropped.
    plugin([], duration=chunk, sample_rate=sr, num_channels=2, reset=True)
    while t < duration - 1e-6:
        step = min(chunk, duration - t)
        if ccs_sorted:
            values = _cc_at(ccs_sorted, t, bpm)
            param_updates += _apply_cc_params(plugin, values)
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
    if proof is not None:
        proof.update(
            {
                "patch": patch,
                "patch_path": patch_path,
                "patch_loaded": patch_loaded,
                "init_state_changed": bool(patch) and loaded_state != init_state,
                "cc_events": len(ccs_sorted),
                "cc_applied": cc_applied,
                "cc_param_updates": param_updates,
            }
        )
    return audio[:, :n].T.astype(np.float32)

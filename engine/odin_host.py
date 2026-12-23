"""Odin2 VST3 stem renderer."""

from __future__ import annotations

import numpy as np

from engine.midi_io import NoteEvent
from engine.synth_rig import odin2_vst3_path


def render_odin_stem(notes: list[NoteEvent], duration: float, bpm: float, sr: int = 48000) -> np.ndarray:
    from pedalboard import load_plugin

    plugin = load_plugin(odin2_vst3_path())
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

    chunk = 0.05
    chunks = []
    t = 0.0
    idx = 0
    # Warm-up so the first audible block is not dropped.
    plugin([], duration=chunk, sample_rate=sr, num_channels=2, reset=True)
    while t < duration - 1e-6:
        step = min(chunk, duration - t)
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

"""Dexed VST3 stem renderer. Loads one DX7 voice from a SynprezFM cartridge."""

from __future__ import annotations

import os

import numpy as np

from engine.midi_io import CCEvent, NoteEvent
from engine.paths import find_vst3
from engine.sample_paths import dexed_cart_root


def dexed_vst3_path() -> str:
    path = find_vst3("Dexed.vst3")
    if not path:
        raise FileNotFoundError("Dexed.vst3 not found")
    return path


def _resolve_cart(cart: str) -> str:
    if os.path.isabs(cart) and os.path.isfile(cart):
        return cart
    path = os.path.join(dexed_cart_root(), cart)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    return path


def dexed_voice_names(syx_path: str) -> list[str]:
    syx = open(_resolve_cart(syx_path), "rb").read()
    start = syx.find(b"\xf0")
    data = syx[start + 6 : start + 6 + 4096]
    return [data[v * 128 + 118 : v * 128 + 128].decode("ascii", "replace") for v in range(32)]


def _unpack_dx7(voice: bytes) -> dict[str, float]:
    params: dict[str, float] = {}
    for k in range(6):
        op = 6 - k
        raw = voice[k * 17 : (k + 1) * 17]
        pre = f"op{op}"
        for j in range(4):
            params[f"{pre}_eg_rate{j + 1}"] = raw[j]
            params[f"{pre}_eg_level{j + 1}"] = raw[4 + j]
        params[f"{pre}_breakpoint"] = raw[8]
        params[f"{pre}_l_scale_depth"] = raw[9]
        params[f"{pre}_r_scale_depth"] = raw[10]
        params[f"{pre}_l_key_scale"] = raw[11] & 3
        params[f"{pre}_r_key_scale"] = (raw[11] >> 2) & 3
        params[f"{pre}_rate_scaling"] = raw[12] & 7
        params[f"{pre}_detune"] = (raw[12] >> 3) & 15
        params[f"{pre}_amp_mode_sens"] = raw[13] & 3
        params[f"{pre}_key_velocity"] = (raw[13] >> 2) & 7
        params[f"{pre}_output_level"] = raw[14]
        params[f"{pre}_mode"] = raw[15] & 1
        params[f"{pre}_frequency_coarse"] = (raw[15] >> 1) & 31
        params[f"{pre}_frequency_fine"] = raw[16]
        params[f"{pre}_switch"] = 1
    for j in range(4):
        params[f"pitch_eg_rate{j + 1}"] = voice[102 + j]
        params[f"pitch_eg_level{j + 1}"] = voice[106 + j]
    params["algorithm"] = (voice[110] & 31) + 1
    params["feedback"] = voice[111] & 7
    params["osc_key_sync"] = (voice[111] >> 3) & 1
    params["lfo_rate"] = voice[112]
    params["lfo_delay"] = voice[113]
    params["lfo_pm_depth"] = voice[114]
    params["lfo_amp_depth"] = voice[115]
    params["lfo_key_sync"] = voice[116] & 1
    params["lfo_waveform"] = (voice[116] >> 1) & 7
    params["pitch_mod_sens"] = (voice[116] >> 4) & 7
    params["transpose"] = voice[117]
    return params


def load_dexed_voice(plugin, syx_path: str, voice: str | int) -> str:
    path = _resolve_cart(syx_path)
    names = dexed_voice_names(path)
    if isinstance(voice, str):
        hits = [i for i, name in enumerate(names) if voice.strip().lower() in name.lower()]
        if not hits:
            raise ValueError(f"voice {voice!r} not in {path}: {names}")
        idx = hits[0]
    else:
        idx = int(voice)
    syx = open(path, "rb").read()
    start = syx.find(b"\xf0")
    packed = syx[start + 6 : start + 6 + 4096][idx * 128 : (idx + 1) * 128]
    params = _unpack_dx7(packed)
    for key, value in params.items():
        if key not in plugin.parameters:
            continue
        plugin.parameters[key].raw_value = float(value)
    return names[idx].strip()


def render_dexed_stem(
    cart: str,
    voice: str | int,
    notes: list[NoteEvent],
    ccs: list[CCEvent],
    duration: float,
    bpm: float,
    sr: int = 48000,
) -> tuple[np.ndarray, str]:
    from pedalboard import load_plugin

    plugin = load_plugin(dexed_vst3_path())
    loaded = load_dexed_voice(plugin, cart, voice)
    spb = 60.0 / bpm
    events = []
    for note in notes:
        t_on = max(0.0, note.beat * spb)
        t_off = max(t_on + 0.03, (note.beat + note.dur) * spb)
        events.append((t_on, bytes([0x90, int(note.pitch) & 0x7F, max(1, min(127, int(note.vel)))])))
        events.append((t_off, bytes([0x80, int(note.pitch) & 0x7F, 0])))
    events.sort(key=lambda item: item[0])
    cc_events = sorted(((cc.beat * spb, cc.cc, cc.val) for cc in ccs), key=lambda item: item[0])

    chunk = 0.05
    chunks = []
    t = 0.0
    idx = 0
    cc_idx = 0
    cutoff = 1.0
    plugin([], duration=chunk, sample_rate=sr, num_channels=2, reset=True)
    while t < duration - 1e-6:
        step = min(chunk, duration - t)
        while cc_idx < len(cc_events) and cc_events[cc_idx][0] < t + step:
            _when, cc, val = cc_events[cc_idx]
            if cc == 74:
                cutoff = 0.15 + 0.85 * (val / 127.0)
            elif cc == 1:
                # Mod wheel opens FM brightness through the Dexed cutoff.
                cutoff = max(cutoff, 0.2 + 0.8 * (val / 127.0))
            cc_idx += 1
        if "cutoff" in plugin.parameters:
            plugin.parameters["cutoff"].raw_value = float(cutoff)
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
    return audio[:, :n].T.astype(np.float32), loaded

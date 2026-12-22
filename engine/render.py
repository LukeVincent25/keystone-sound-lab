"""Unified stem/track rendering interface for every Keystone rig."""

from __future__ import annotations

import json
import os
from typing import Dict, Optional

import numpy as np

from engine.automation import pause_mask
from engine.detect import detect_backends
from engine.master import encode_mp3, master_stereo, mix_stems, write_wav
from engine.tone import apply_rig_tone
from engine.midi_io import parse_smf, song_by_name
from engine.rigs import render_rig, spatialize
from theory.catalog import RIG_BY_BLUEPRINT

SR = 44100
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_blueprint(blueprint_json: str) -> dict:
    with open(blueprint_json, encoding="utf-8") as fh:
        return json.load(fh)


def _midi_path(blueprint: dict, blueprint_json: str) -> str:
    midi = blueprint.get("midi_file")
    if midi and os.path.isfile(midi):
        return midi
    guess = blueprint_json.replace("_blueprint.json", ".mid")
    if os.path.isfile(guess):
        return guess
    raise FileNotFoundError(f"MIDI for blueprint not found: {blueprint_json}")


def apply_pauses(stereo: np.ndarray, pauses: list, sr: int, bpm: float) -> np.ndarray:
    n = len(stereo)
    mask = pause_mask(pauses, n, sr, bpm, fade_ms=10.0)
    out = stereo * mask[:, None]
    spb = 60.0 / bpm
    for pause in pauses:
        if pause.get("style") != "tape_stop":
            continue
        start = int(round(float(pause["start_beat"]) * spb * sr))
        dur = int(round(float(pause["dur_beats"]) * spb * sr))
        pre = int(0.18 * sr)
        a = max(0, start - pre)
        if start <= a:
            continue
        # Cheap tape-stop: progressive downsample/hold into the vacuum.
        seg = out[a:start].copy()
        hold = 1
        for i in range(len(seg)):
            if i % max(1, hold) == 0:
                sample = seg[i]
            else:
                seg[i] = sample
            if i % 64 == 0:
                hold = min(24, hold + 1)
        fade = np.linspace(1.0, 0.0, len(seg), dtype=np.float32)
        out[a:start] = seg * fade[:, None]
    return out.astype(np.float32)


def render_blueprint(
    blueprint_json: str,
    out_wav: str,
    out_mp3: Optional[str] = None,
    rig: Optional[str] = None,
    preview_sec: Optional[float] = None,
    sr: int = SR,
) -> dict:
    blueprint = load_blueprint(blueprint_json)
    midi_path = _midi_path(blueprint, blueprint_json)
    song = parse_smf(midi_path)
    tracks = song_by_name(song)
    missing = [name for name in ("drums", "sub_bass", "melodic_bass", "chords_pad", "lead_melody", "counter_melody") if name not in tracks]
    if missing:
        raise ValueError(f"MIDI is missing contract tracks: {missing}")
    bpm = float(blueprint.get("bpm") or song.bpm)
    duration = float(blueprint.get("duration_sec") or 32.0)
    if preview_sec:
        duration = min(duration, float(preview_sec))
    n = int(round(duration * sr))
    rig_name = rig or blueprint.get("rig") or RIG_BY_BLUEPRINT.get(blueprint["id"], "acid_techno")
    raw = render_rig(rig_name, tracks, n, sr, bpm)
    stereo_stems = spatialize(raw, raw["lead_cc"])
    # Truncate stems if preview shortened the buffer.
    for key, stem in list(stereo_stems.items()):
        if len(stem) > n:
            stereo_stems[key] = stem[:n]
        elif len(stem) < n:
            pad = np.zeros((n - len(stem), 2), dtype=np.float32)
            stereo_stems[key] = np.concatenate([stem, pad], axis=0)
    pauses = [p for p in blueprint.get("pauses", []) if float(p["start_beat"]) * 60.0 / bpm < duration]
    mix = mix_stems(stereo_stems, sr)
    mix = apply_rig_tone(mix, sr, rig_name)
    mix = apply_pauses(mix, pauses, sr, bpm)
    mix = master_stereo(mix, sr)
    from engine.master import finalize_club_master

    mix = finalize_club_master(mix, sr)
    write_wav(out_wav, mix, sr)
    from engine.master import measure_lufs_tp, true_peak_limit, force_mono_sub

    lufs, tp = measure_lufs_tp(out_wav)
    if lufs is not None and lufs < -10.3:
        mix = mix * (10 ** ((-9.9 - lufs) / 20.0))
        mix = true_peak_limit(mix, -1.05)
        mix = force_mono_sub(mix, sr, 140.0)
        write_wav(out_wav, mix, sr)
    if out_mp3:
        encode_mp3(out_wav, out_mp3)
    backends = detect_backends()
    return {
        "id": blueprint["id"],
        "title": blueprint.get("title"),
        "rig": rig_name,
        "bpm": bpm,
        "duration_sec": duration,
        "wav": out_wav,
        "mp3": out_mp3,
        "backends": {k: bool(v) if not isinstance(v, list) else v for k, v in backends.items()},
        "pauses_applied": len(pauses),
    }


def render_track(spec_id: str, out_dir: str, preview_sec: Optional[float] = None) -> dict:
    blueprint_json = os.path.join(REPO_ROOT, "daw-tracks", "rave-blueprints", f"{spec_id}_blueprint.json")
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, f"{spec_id}.wav")
    mp3 = os.path.join(out_dir, f"{spec_id}.mp3")
    return render_blueprint(blueprint_json, wav, mp3, preview_sec=preview_sec)

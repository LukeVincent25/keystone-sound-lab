"""Showcase renderer that requires real engines and writes a stem manifest."""

from __future__ import annotations

import json
import os

import numpy as np

from engine.dexed_host import render_dexed_stem
from engine.fluid_host import render_fluid_stem
from engine.kit_drums import render_kit_drums
from engine.piano_sampler import render_salamander_stem
from engine.master import encode_mp3, finalize_club_master, force_mono_sub, measure_lufs_tp, true_peak_limit, write_wav
from engine.midi_io import CCEvent, parse_smf, song_by_name
from engine.odin_host import render_odin_stem
from engine.render import apply_pauses, load_blueprint
from engine.tone import apply_rig_tone
from engine.showcase_maps import SHOWCASE
from engine.surge_host import render_surge_stem
from engine.v5_arrange import (
    BREAKDOWN_DROP_WINDOWS,
    SOLAR_FLARE_ID,
    apply_arrangement,
    apply_solar_drop_motion,
    apply_solar_mix_drop_motion,
    deepen_breakdown_if_needed,
    lift_strips_toward_gap,
    remap_solar_flare_ccs,
)

SR = 48000
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BLUEPRINT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blueprints")
MASTER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "masters")

GAINS = {
    "drums": 0.95,
    "sub_bass": 0.90,
    "melodic_bass": 0.78,
    "chords_pad": 0.55,
    "lead_melody": 0.62,
    "counter_melody": 0.42,
}


def _tame_ultrasonics(stereo: np.ndarray, sr: int) -> np.ndarray:
    """Drop unstable energy above 16 kHz so MP3 masters keep their club loudness."""
    from scipy import signal

    sos = signal.butter(4, 16000, btype="low", fs=sr, output="sos")
    left = signal.sosfiltfilt(sos, stereo[:, 0])
    right = signal.sosfiltfilt(sos, stereo[:, 1])
    return np.stack([left, right], axis=1).astype(np.float32)


def _fit(stereo: np.ndarray, n: int) -> np.ndarray:
    if len(stereo) == n:
        return stereo
    if len(stereo) > n:
        return stereo[:n]
    pad = np.zeros((n - len(stereo), 2), dtype=np.float32)
    return np.concatenate([stereo, pad], axis=0)


def _odin_ccs_for_stem(stem_name: str, track, tracks: dict) -> tuple[list, bool]:
    """Use the stem's own CC lane, or borrow existing song CC when that lane is empty."""
    ccs = list(track.ccs)
    if ccs:
        return ccs, False
    donor = None
    for name in ("lead_melody", "melodic_bass", "chords_pad"):
        candidate = tracks.get(name)
        if candidate is not None and candidate.ccs:
            donor = candidate
            break
    if donor is None:
        return ccs, False
    channel = track.notes[0].channel if track.notes else donor.ccs[0].channel
    borrowed = []
    for event in donor.ccs:
        # Keep sub fundamentals stable: skip cutoff sweeps on the Odin2 sub.
        if stem_name == "sub_bass" and event.cc == 74:
            continue
        borrowed.append(CCEvent(beat=event.beat, cc=event.cc, val=event.val, channel=channel))
    return borrowed, True


def render_showcase_track(
    track_id: str,
    out_dir: str = MASTER_DIR,
    preview_sec: float | None = None,
    maps: dict | None = None,
    blueprint_dir: str | None = None,
) -> dict:
    catalog = maps or SHOWCASE
    spec = catalog[track_id]
    bp_dir = blueprint_dir or BLUEPRINT_DIR
    blueprint_json = os.path.join(bp_dir, f"{track_id}_blueprint.json")
    blueprint = load_blueprint(blueprint_json)
    midi_path = os.path.join(bp_dir, f"{track_id}.mid")
    if not os.path.isfile(midi_path):
        midi_path = blueprint.get("midi_file") or midi_path
    song = parse_smf(midi_path)
    tracks = song_by_name(song)
    bpm = float(blueprint["bpm"])
    duration = float(blueprint["duration_sec"])
    if preview_sec:
        duration = min(duration, float(preview_sec))
    n = int(round(duration * SR))

    stems = {}
    manifest_stems = {}
    for stem_name, mapping in spec["stems"].items():
        track = tracks[stem_name]
        engine = mapping["engine"]
        loaded_voice = None
        odin_proof: dict = {}
        ccs = list(track.ccs)
        borrowed_cc = False
        if engine == "odin2":
            ccs, borrowed_cc = _odin_ccs_for_stem(stem_name, track, tracks)
        if track_id == SOLAR_FLARE_ID:
            channel = track.notes[0].channel if track.notes else 0
            ccs = remap_solar_flare_ccs(stem_name, ccs, channel)
        if engine == "kit":
            audio = render_kit_drums(
                track.notes,
                duration,
                bpm,
                kit=spec.get("kit", "cyberfunk"),
                sections=blueprint.get("sections") or [],
                virtuosity=bool(spec.get("virtuosity")),
                sr=SR,
            )
            host = "kit/" + str(spec.get("kit"))
            if spec.get("virtuosity"):
                host += "+virtuosity"
        elif engine == "salamander":
            audio = render_salamander_stem(track.notes, duration, bpm, sr=SR)
            host = "salamander/Salamander Grand Piano"
        elif engine == "dexed":
            audio, loaded_voice = render_dexed_stem(
                mapping["cart"],
                mapping["voice"],
                track.notes,
                ccs,
                duration,
                bpm,
                sr=SR,
            )
            host = "pedalboard/Dexed.vst3"
        elif engine == "fluidsynth":
            if mapping.get("drums"):
                raise RuntimeError(f"{track_id} drums must use a genre kit, not FluidR3 GM")
            audio = render_fluid_stem(
                track.notes,
                bpm,
                duration,
                sr=SR,
                program=mapping.get("gm_program"),
                drums=False,
            )
            host = "fluidsynth"
        elif engine == "surge_xt":
            audio = render_surge_stem(
                mapping["preset"],
                track.notes,
                ccs,
                duration,
                bpm,
                sr=SR,
                full_cutoff=track_id == SOLAR_FLARE_ID and stem_name in {"lead_melody", "chords_pad"},
            )
            host = "surgepy/Surge XT"
        elif engine == "odin2":
            audio = render_odin_stem(
                track.notes,
                duration,
                bpm,
                sr=SR,
                ccs=ccs,
                patch=mapping.get("patch"),
                proof=odin_proof,
            )
            host = "pedalboard/Odin2.vst3"
        else:
            raise RuntimeError(f"Unsupported showcase engine {engine}")
        audible_notes = [
            note for note in track.notes if note.beat * 60.0 / bpm < duration and (note.beat + note.dur) > 0
        ]
        if float(np.max(np.abs(audio))) < 1e-5 and audible_notes:
            raise RuntimeError(f"{track_id} stem {stem_name} rendered silent on {host}")
        audio = _fit(audio, n)
        if track_id == SOLAR_FLARE_ID:
            audio = apply_solar_drop_motion(stem_name, audio, ccs, bpm, SR)
        stems[stem_name] = audio * GAINS[stem_name]
        manifest_stems[stem_name] = {
            "engine": engine,
            "host": host,
            "preset": loaded_voice or mapping.get("preset"),
            "gm_program": mapping.get("gm_program"),
            "cart": mapping.get("cart"),
            "cc_events": len(ccs),
            "notes": len(track.notes),
            "fallback_dsp": False,
        }
        if engine == "odin2":
            manifest_stems[stem_name].update(
                {
                    "patch": mapping.get("patch"),
                    "patch_loaded": bool(odin_proof.get("patch_loaded")),
                    "patch_path": odin_proof.get("patch_path"),
                    "cc_applied": int(odin_proof.get("cc_applied") or 0),
                    "cc_param_updates": int(odin_proof.get("cc_param_updates") or 0),
                    "cc_borrowed_from_song": borrowed_cc,
                }
            )
            if mapping.get("patch") and not odin_proof.get("patch_loaded"):
                raise RuntimeError(f"{track_id} stem {stem_name} did not load Odin2 patch {mapping.get('patch')}")

    stems = apply_arrangement(track_id, stems, bpm, SR)
    mix = sum(stems.values())
    mix = apply_rig_tone(mix.astype(np.float32), SR, spec["rig"])
    mix = _tame_ultrasonics(mix, SR)
    if track_id == SOLAR_FLARE_ID:
        mix = apply_solar_mix_drop_motion(mix, bpm, SR)
    pauses = [p for p in blueprint.get("pauses", []) if float(p["start_beat"]) * 60.0 / bpm < duration]
    mix = apply_pauses(mix.astype(np.float32), pauses, SR, bpm)
    if track_id in BREAKDOWN_DROP_WINDOWS:
        mix = lift_strips_toward_gap(mix, bpm, SR, BREAKDOWN_DROP_WINDOWS[track_id])
        mix = deepen_breakdown_if_needed(mix, track_id, bpm, SR, BREAKDOWN_DROP_WINDOWS[track_id])
    mix = finalize_club_master(mix, SR)
    if track_id in BREAKDOWN_DROP_WINDOWS:
        mix = lift_strips_toward_gap(mix, bpm, SR, BREAKDOWN_DROP_WINDOWS[track_id])
        mix = deepen_breakdown_if_needed(mix, track_id, bpm, SR, BREAKDOWN_DROP_WINDOWS[track_id])
        mix = finalize_club_master(mix, SR)
        mix = lift_strips_toward_gap(mix, bpm, SR, BREAKDOWN_DROP_WINDOWS[track_id])
        mix = deepen_breakdown_if_needed(mix, track_id, bpm, SR, BREAKDOWN_DROP_WINDOWS[track_id])
        mix = true_peak_limit(mix, -1.05)
        mix = force_mono_sub(mix, SR, 140.0)
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, spec["filename"].replace(".mp3", ".wav"))
    mp3 = os.path.join(out_dir, spec["filename"])
    write_wav(wav, mix, SR)
    lufs, tp = measure_lufs_tp(wav)
    if lufs is not None and lufs < -10.4:
        mix = mix * (10 ** ((-10.1 - lufs) / 20.0))
        mix = true_peak_limit(mix, -1.05)
        mix = force_mono_sub(mix, SR, 140.0)
        write_wav(wav, mix, SR)
    encode_mp3(wav, mp3)
    result = {
        "id": track_id,
        "title": spec["title"],
        "rig": spec["rig"],
        "note": spec.get("note", ""),
        "bpm": bpm,
        "duration_sec": duration,
        "wav": wav,
        "mp3": mp3,
        "pauses_applied": len(pauses),
        "stems": manifest_stems,
        "fallback_dsp": False,
        "vocal_rule": "100% instrumental; no synthetic, formant, talk-box, or robotic vocal-like sounds",
        "credits": spec.get("credits") or [],
        "kit": spec.get("kit"),
    }
    with open(os.path.join(out_dir, spec["filename"].replace(".mp3", "_manifest.json")), "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
    return result

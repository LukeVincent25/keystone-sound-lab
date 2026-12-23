"""Six radically distinct sound-world rigs driven by the MIDI/CC contract."""

from __future__ import annotations

from typing import Dict, List, Sequence

import numpy as np

from engine.automation import cc_curve
from engine.dsp import (
    butter_filter,
    comb_resonator,
    env_adsr,
    fm_2op,
    fm_4op,
    midi_hz,
    mix_at,
    osc_saw,
    osc_sine,
    osc_square,
    pan_stereo,
    resonant_lp_fast,
    stereo_spread,
    tanh_drive,
    wavetable_morph,
    wavefold,
)
from engine.drums import render_drums
from engine.fluidsynth_host import render_sf2
from engine.midi_io import CCEvent, MidiTrack, NoteEvent


def _empty(n: int) -> np.ndarray:
    return np.zeros(n, dtype=np.float32)


def _note_span(note: NoteEvent, sr: int, bpm: float, release: float) -> tuple[int, int, int]:
    spb = 60.0 / bpm
    start = int(round(note.beat * spb * sr))
    hold = max(1, int(round(note.dur * spb * sr)))
    length = hold + int(release * sr)
    return start, hold, length


def _freq_curve(notes: Sequence[NoteEvent], note: NoteEvent, length: int, sr: int, bpm: float, glide: bool) -> np.ndarray | float:
    freq = midi_hz(note.pitch)
    if not glide:
        return freq
    prev = None
    for cand in notes:
        if cand.beat < note.beat - 1e-6:
            prev = cand
        else:
            break
    if prev is None:
        return freq
    f0 = midi_hz(prev.pitch)
    curve = np.full(length, freq, dtype=np.float32)
    glide_n = min(length, int(0.06 * sr))
    if glide_n > 1:
        curve[:glide_n] = np.linspace(f0, freq, glide_n, dtype=np.float32)
    return curve


def _glide_on(ccs: Sequence[CCEvent], beat: float) -> bool:
    last = 0
    for cc in ccs:
        if cc.cc == 65 and cc.beat <= beat + 1e-6:
            last = cc.val
        elif cc.beat > beat:
            break
    return last >= 64


def render_sub(notes: Sequence[NoteEvent], n: int, sr: int, bpm: float) -> np.ndarray:
    buf = _empty(n)
    for note in notes:
        start, hold, length = _note_span(note, sr, bpm, 0.04)
        freq = midi_hz(note.pitch)
        env = env_adsr(length, sr, 0.004, 0.05, 0.85, 0.04, hold / sr)
        sig = osc_sine(freq, length, sr) * env * (note.vel / 127.0) * 0.9
        # Keep the sub strictly below ~115 Hz by folding high roots down an octave if needed.
        if freq > 110:
            sig = osc_sine(freq * 0.5, length, sr) * env * (note.vel / 127.0) * 0.9
        mix_at(buf, sig.astype(np.float32), start)
    return butter_filter(buf, sr, 115, "low", order=4)


def _mod_curves(track: MidiTrack, n: int, sr: int, bpm: float) -> Dict[str, np.ndarray]:
    return {
        "cutoff": cc_curve(track.ccs, 74, n, sr, bpm, 0.55),
        "res": cc_curve(track.ccs, 71, n, sr, bpm, 0.35),
        "morph": cc_curve(track.ccs, 1, n, sr, bpm, 0.4),
        "drive": cc_curve(track.ccs, 11, n, sr, bpm, 0.55),
        "width": cc_curve(track.ccs, 1, n, sr, bpm, 0.45),
    }


def _cutoff_hz(curve: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (lo + (hi - lo) * np.clip(curve, 0, 1) ** 1.15).astype(np.float32)


def render_rig(rig: str, tracks: Dict[str, MidiTrack], n: int, sr: int, bpm: float) -> Dict[str, np.ndarray]:
    drums = render_drums(tracks["drums"].notes, n, sr, bpm, rig)
    sub = render_sub(tracks["sub_bass"].notes, n, sr, bpm)
    bass_cc = _mod_curves(tracks["melodic_bass"], n, sr, bpm)
    lead_cc = _mod_curves(tracks["lead_melody"], n, sr, bpm)
    renderer = {
        "acid_techno": _rig_acid,
        "jumpup_dnb": _rig_dnb,
        "color_bass": _rig_color,
        "tech_house": _rig_house,
        "hyper_trance": _rig_trance,
        "jungle_reese": _rig_jungle,
    }[rig]
    bass, chords, lead, counter = renderer(tracks, n, sr, bpm, bass_cc, lead_cc)
    return {
        "drums": drums,
        "sub": sub,
        "bass": bass,
        "chords": chords,
        "lead": lead,
        "counter": counter,
        "bass_cc": bass_cc,
        "lead_cc": lead_cc,
    }


def _render_notes(notes, n, sr, bpm, builder, ccs=None, release=0.08):
    buf = _empty(n)
    ordered = list(notes)
    for note in ordered:
        start, hold, length = _note_span(note, sr, bpm, release)
        glide = _glide_on(ccs or [], note.beat)
        freq = _freq_curve(ordered, note, length, sr, bpm, glide)
        sig = builder(note, freq, length, hold, sr)
        mix_at(buf, sig, start)
    return buf


def _rig_acid(tracks, n, sr, bpm, bass_cc, lead_cc):
    def bass_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.003, 0.08, 0.55, 0.06, hold / sr)
        raw = osc_saw(freq, length, sr) * 0.7 + osc_square(freq, length, sr, 0.42) * 0.3
        return (raw * env * (note.vel / 127.0)).astype(np.float32)

    def lead_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.01, 0.12, 0.5, 0.1, hold / sr)
        raw = wavetable_morph(freq * 2, length, sr, 0.7)
        return (raw * env * (note.vel / 127.0) * 0.55).astype(np.float32)

    def chord_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.02, 0.2, 0.6, 0.18, hold / sr)
        raw = osc_saw(freq, length, sr) * 0.4 + osc_saw(freq * 1.007, length, sr) * 0.3
        return (raw * env * (note.vel / 127.0) * 0.28).astype(np.float32)

    bass = _render_notes(tracks["melodic_bass"].notes, n, sr, bpm, bass_voice, tracks["melodic_bass"].ccs, 0.05)
    # Live 303 twisting: cutoff + resonance + env-mod from CC74/71/1.
    cutoff = _cutoff_hz(bass_cc["cutoff"] * 0.65 + bass_cc["morph"] * 0.35, 180, 4200)
    bass = resonant_lp_fast(bass, cutoff, 0.45 + 0.5 * bass_cc["res"], sr)
    bass = tanh_drive(bass, 0.35 + 0.5 * bass_cc["drive"])
    lead = _render_notes(tracks["lead_melody"].notes, n, sr, bpm, lead_voice, tracks["lead_melody"].ccs, 0.1)
    lead = resonant_lp_fast(lead, _cutoff_hz(lead_cc["cutoff"], 400, 7000), lead_cc["res"], sr)
    lead = wavefold(lead, lead_cc["morph"])
    chords = _render_notes(tracks["chords_pad"].notes, n, sr, bpm, chord_voice, None, 0.2)
    chords = butter_filter(chords, sr, 1800, "low")
    counter = _render_notes(tracks["counter_melody"].notes, n, sr, bpm, lead_voice, None, 0.08)
    counter = butter_filter(counter, sr, 2500, "high")
    return bass, chords, lead, counter


def _rig_dnb(tracks, n, sr, bpm, bass_cc, lead_cc):
    def bass_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.004, 0.06, 0.7, 0.05, hold / sr)
        fog = fm_2op(freq, length, sr, 1.5, 2.4)
        neuro = wavetable_morph(freq, length, sr, 0.8)
        return ((0.55 * fog + 0.45 * neuro) * env * (note.vel / 127.0)).astype(np.float32)

    def lead_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.008, 0.1, 0.45, 0.12, hold / sr)
        raw = fm_2op(freq, length, sr, 2.0, 1.8) * 0.6 + osc_saw(freq, length, sr) * 0.4
        return (raw * env * (note.vel / 127.0) * 0.5).astype(np.float32)

    def chord_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.05, 0.2, 0.7, 0.25, hold / sr)
        return (osc_sine(freq, length, sr) * env * (note.vel / 127.0) * 0.22).astype(np.float32)

    bass = _render_notes(tracks["melodic_bass"].notes, n, sr, bpm, bass_voice, tracks["melodic_bass"].ccs, 0.05)
    bass = resonant_lp_fast(bass, _cutoff_hz(bass_cc["cutoff"], 220, 5200), bass_cc["res"], sr)
    bass = tanh_drive(bass, 0.4 + 0.45 * bass_cc["drive"])
    bass = wavefold(bass, 0.25 + 0.5 * bass_cc["morph"])
    lead = _render_notes(tracks["lead_melody"].notes, n, sr, bpm, lead_voice, None, 0.1)
    lead = resonant_lp_fast(lead, _cutoff_hz(lead_cc["cutoff"], 500, 8000), lead_cc["res"], sr)
    chords = _render_notes(tracks["chords_pad"].notes, n, sr, bpm, chord_voice, None, 0.25)
    piano = render_sf2(tracks["chords_pad"].notes + tracks["lead_melody"].notes[:80], bpm, n / sr, sr, program=0)
    if piano is not None:
        chords = chords + 0.55 * (piano[:, 0] + piano[:, 1]) * 0.5
    counter = _render_notes(tracks["counter_melody"].notes, n, sr, bpm, lead_voice, None, 0.08)
    return bass, chords, lead, counter


def _rig_color(tracks, n, sr, bpm, bass_cc, lead_cc):
    def bass_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.006, 0.1, 0.65, 0.08, hold / sr)
        raw = wavetable_morph(freq, length, sr, 0.9) * 0.6 + osc_saw(freq * 0.5, length, sr) * 0.4
        return (raw * env * (note.vel / 127.0)).astype(np.float32)

    def lead_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.01, 0.15, 0.5, 0.16, hold / sr)
        return (fm_2op(freq, length, sr, 3.0, 1.2) * env * (note.vel / 127.0) * 0.45).astype(np.float32)

    def chord_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.04, 0.25, 0.75, 0.3, hold / sr)
        saws = sum(osc_saw(freq * det, length, sr) for det in (0.993, 1.0, 1.007, 1.014))
        return ((saws / 4.0) * env * (note.vel / 127.0) * 0.34).astype(np.float32)

    bass = _render_notes(tracks["melodic_bass"].notes, n, sr, bpm, bass_voice, tracks["melodic_bass"].ccs, 0.07)
    # Comb morph follows CC1.
    bass = comb_resonator(bass, 90.0, 0.35 + 0.55 * float(np.mean(bass_cc["morph"])), sr)
    bass = resonant_lp_fast(bass, _cutoff_hz(bass_cc["cutoff"], 160, 4800), bass_cc["res"], sr)
    bass = tanh_drive(bass, 0.45 + 0.4 * bass_cc["drive"])
    lead = _render_notes(tracks["lead_melody"].notes, n, sr, bpm, lead_voice, None, 0.12)
    chords = _render_notes(tracks["chords_pad"].notes, n, sr, bpm, chord_voice, None, 0.3)
    harp = render_sf2(tracks["chords_pad"].notes, bpm, n / sr, sr, program=46)
    piano = render_sf2(tracks["lead_melody"].notes, bpm, n / sr, sr, program=0)
    if harp is not None:
        chords = chords + 0.7 * (harp[:, 0] + harp[:, 1]) * 0.5
    if piano is not None:
        lead = lead + 0.45 * (piano[:, 0] + piano[:, 1]) * 0.5
    counter = _render_notes(tracks["counter_melody"].notes, n, sr, bpm, lead_voice, None, 0.1)
    return bass, chords, lead, counter


def _rig_house(tracks, n, sr, bpm, bass_cc, lead_cc):
    def bass_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.004, 0.07, 0.6, 0.05, hold / sr)
        # 4-op FM; index is applied later as a stem-level morph from CC1.
        raw = fm_4op(float(freq if np.isscalar(freq) else freq[0]), length, sr, 1.6)
        return (raw * env * (note.vel / 127.0)).astype(np.float32)

    def lead_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.01, 0.08, 0.4, 0.1, hold / sr)
        raw = fm_4op(float(freq if np.isscalar(freq) else freq[0]), length, sr, 2.2, ratios=(1, 3, 4.01, 1))
        return (raw * env * (note.vel / 127.0) * 0.42).astype(np.float32)

    def chord_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.01, 0.12, 0.35, 0.12, hold / sr)
        raw = osc_square(freq, length, sr, 0.5) * 0.5 + osc_saw(freq, length, sr) * 0.3
        return (raw * env * (note.vel / 127.0) * 0.3).astype(np.float32)

    bass = _render_notes(tracks["melodic_bass"].notes, n, sr, bpm, bass_voice, tracks["melodic_bass"].ccs, 0.05)
    # Dynamic mod-index: blend a brighter FM layer using CC1.
    bright = _render_notes(
        tracks["melodic_bass"].notes,
        n,
        sr,
        bpm,
        lambda note, freq, length, hold, sr: (
            fm_4op(float(freq if np.isscalar(freq) else freq[0]), length, sr, 3.4)
            * env_adsr(length, sr, 0.004, 0.07, 0.6, 0.05, hold / sr)
            * (note.vel / 127.0)
        ).astype(np.float32),
        tracks["melodic_bass"].ccs,
        0.05,
    )
    bass = bass * (1.0 - 0.65 * bass_cc["morph"]) + bright * (0.65 * bass_cc["morph"])
    bass = resonant_lp_fast(bass, _cutoff_hz(bass_cc["cutoff"], 200, 3800), bass_cc["res"], sr)
    bass = tanh_drive(bass, 0.25 + 0.4 * bass_cc["drive"])
    lead = _render_notes(tracks["lead_melody"].notes, n, sr, bpm, lead_voice, None, 0.1)
    chords = _render_notes(tracks["chords_pad"].notes, n, sr, bpm, chord_voice, None, 0.12)
    organ = render_sf2(tracks["chords_pad"].notes, bpm, n / sr, sr, program=16)
    brass = render_sf2(tracks["lead_melody"].notes, bpm, n / sr, sr, program=61)
    if organ is not None:
        chords = chords + 0.65 * (organ[:, 0] + organ[:, 1]) * 0.5
    if brass is not None:
        lead = lead + 0.4 * (brass[:, 0] + brass[:, 1]) * 0.5
    counter = _render_notes(tracks["counter_melody"].notes, n, sr, bpm, lead_voice, None, 0.08)
    return bass, chords, lead, counter


def _rig_trance(tracks, n, sr, bpm, bass_cc, lead_cc):
    def bass_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.002, 0.04, 0.5, 0.03, hold / sr)
        raw = osc_saw(freq, length, sr)
        return (raw * env * (note.vel / 127.0) * 0.85).astype(np.float32)

    def lead_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.02, 0.18, 0.7, 0.2, hold / sr)
        saws = sum(osc_saw(freq * det, length, sr) for det in (0.992, 0.997, 1.0, 1.004, 1.009))
        return ((saws / 5.0) * env * (note.vel / 127.0) * 0.4).astype(np.float32)

    def chord_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.06, 0.2, 0.8, 0.28, hold / sr)
        saws = sum(osc_saw(freq * det, length, sr) for det in (0.995, 1.0, 1.006))
        return ((saws / 3.0) * env * (note.vel / 127.0) * 0.28).astype(np.float32)

    bass = _render_notes(tracks["melodic_bass"].notes, n, sr, bpm, bass_voice, tracks["melodic_bass"].ccs, 0.03)
    bass = resonant_lp_fast(bass, _cutoff_hz(bass_cc["cutoff"], 250, 3600), bass_cc["res"], sr)
    bass = tanh_drive(bass, 0.2 + 0.35 * bass_cc["drive"])
    lead = _render_notes(tracks["lead_melody"].notes, n, sr, bpm, lead_voice, None, 0.18)
    lead = resonant_lp_fast(lead, _cutoff_hz(lead_cc["cutoff"], 600, 9000), lead_cc["res"], sr)
    chords = _render_notes(tracks["chords_pad"].notes, n, sr, bpm, chord_voice, None, 0.28)
    bells = render_sf2(tracks["counter_melody"].notes or tracks["lead_melody"].notes, bpm, n / sr, sr, program=9)
    counter = _render_notes(tracks["counter_melody"].notes, n, sr, bpm, lead_voice, None, 0.12)
    if bells is not None:
        counter = counter + 0.5 * (bells[:, 0] + bells[:, 1]) * 0.5
    return bass, chords, lead, counter


def _rig_jungle(tracks, n, sr, bpm, bass_cc, lead_cc):
    def bass_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.01, 0.12, 0.75, 0.1, hold / sr)
        # Sliding Reese: two detuned saws.
        raw = 0.5 * osc_saw(freq * 0.992, length, sr) + 0.5 * osc_saw(freq * 1.009, length, sr)
        return (raw * env * (note.vel / 127.0)).astype(np.float32)

    def lead_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.03, 0.2, 0.55, 0.22, hold / sr)
        return (osc_triangle_safe(freq, length, sr) * env * (note.vel / 127.0) * 0.4).astype(np.float32)

    def chord_voice(note, freq, length, hold, sr):
        env = env_adsr(length, sr, 0.12, 0.3, 0.8, 0.4, hold / sr)
        raw = osc_sine(freq, length, sr) * 0.6 + osc_sine(freq * 1.003, length, sr) * 0.4
        return (raw * env * (note.vel / 127.0) * 0.26).astype(np.float32)

    bass = _render_notes(tracks["melodic_bass"].notes, n, sr, bpm, bass_voice, tracks["melodic_bass"].ccs, 0.1)
    # Continuous notch/drive: resonant LP plus a moving high-shelf-ish fold.
    bass = resonant_lp_fast(bass, _cutoff_hz(bass_cc["cutoff"], 140, 2800), 0.3 + 0.6 * bass_cc["res"], sr)
    bass = tanh_drive(bass, 0.3 + 0.55 * bass_cc["drive"])
    bass = bass - 0.35 * butter_filter(bass, sr, _cutoff_hz(bass_cc["morph"], 400, 1400).mean(), "band") if False else bass
    notch = butter_filter(bass, sr, (700, 1400), "band")
    bass = bass - notch * (0.25 + 0.45 * bass_cc["morph"])
    lead = _render_notes(tracks["lead_melody"].notes, n, sr, bpm, lead_voice, None, 0.2)
    chords = _render_notes(tracks["chords_pad"].notes, n, sr, bpm, chord_voice, None, 0.4)
    pads = render_sf2(tracks["chords_pad"].notes, bpm, n / sr, sr, program=89)
    strings = render_sf2(tracks["chords_pad"].notes, bpm, n / sr, sr, program=48)
    if pads is not None:
        chords = chords + 0.55 * (pads[:, 0] + pads[:, 1]) * 0.5
    if strings is not None:
        chords = chords + 0.35 * (strings[:, 0] + strings[:, 1]) * 0.5
    counter = _render_notes(tracks["counter_melody"].notes, n, sr, bpm, lead_voice, None, 0.16)
    return bass, chords, lead, counter


def osc_triangle_safe(freq, n, sr):
    from engine.dsp import osc_triangle

    return osc_triangle(freq, n, sr)


def spatialize(stems: Dict[str, np.ndarray], lead_cc: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    width = 0.35 + 0.4 * lead_cc["width"]
    return {
        "drums": pan_stereo(stems["drums"], 0.0),
        "sub": pan_stereo(stems["sub"], 0.0),
        "bass": stereo_spread(butter_filter(stems["bass"], 44100, 130, "high"), 0.16),
        "chords": stereo_spread(stems["chords"], width),
        "lead": stereo_spread(stems["lead"], 0.28 + 0.3 * lead_cc["morph"]),
        "counter": stereo_spread(stems["counter"], 0.4),
    }

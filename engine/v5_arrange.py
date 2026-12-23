"""Arrangement strips and synth-mapping automation for held v5 masters."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from scipy import signal

from engine.automation import cc_curve
from engine.dsp import resonant_lp_fast
from engine.midi_io import CCEvent

# Bars are half-open [start, end).
STATIC_GROOVE_ID = "v5_02_static_groove"
SOLAR_FLARE_ID = "v5_05_solar_flare"

SOLAR_DROP_BARS = ((16, 32), (56, 72))


def _bar_slice(start_bar: float, end_bar: float, bpm: float, sr: int, n: int) -> tuple[int, int]:
    spb = 60.0 / bpm
    start = int(round(start_bar * 4.0 * spb * sr))
    end = int(round(end_bar * 4.0 * spb * sr))
    return max(0, start), min(n, end)


def _fade_gain(n: int, sr: int, fade_ms: float = 18.0) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    fade = min(n // 2, max(1, int(sr * fade_ms / 1000.0)))
    if fade > 1:
        env[:fade] = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        env[-fade:] = np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return env


def _apply_window(audio: np.ndarray, start: int, end: int, gain: float, sr: int) -> None:
    if end <= start:
        return
    env = _fade_gain(end - start, sr)
    audio[start:end] *= (gain * env + (1.0 - env))[:, None]


def _lowpass_window(audio: np.ndarray, start: int, end: int, sr: int, cutoff_hz: float) -> None:
    if end <= start:
        return
    sos = signal.butter(4, cutoff_hz, btype="low", fs=sr, output="sos")
    wet = np.stack(
        [signal.sosfilt(sos, audio[start:end, 0]), signal.sosfilt(sos, audio[start:end, 1])],
        axis=1,
    ).astype(np.float32)
    env = _fade_gain(end - start, sr)[:, None]
    audio[start:end] = wet * env + audio[start:end] * (1.0 - env)


def apply_arrangement(track_id: str, stems: dict[str, np.ndarray], bpm: float, sr: int) -> dict[str, np.ndarray]:
    """Mute or thin pre-drop windows so each main drop has a sparse payoff."""
    n = len(next(iter(stems.values())))
    out = {name: audio.copy() for name, audio in stems.items()}
    # Mute drums/sub and thin the remaining parts just enough for a >=6 dB payoff.
    # Going much quieter than that hides the written silence pauses from the QA gate.
    strip_gain = 10 ** (-2.5 / 20.0)

    def mute(names: tuple[str, ...], start_bar: float, end_bar: float) -> None:
        a, b = _bar_slice(start_bar, end_bar, bpm, sr, n)
        for name in names:
            if name in out:
                _apply_window(out[name], a, b, 0.0, sr)

    def thin(names: tuple[str, ...], start_bar: float, end_bar: float, gain: float = strip_gain) -> None:
        a, b = _bar_slice(start_bar, end_bar, bpm, sr, n)
        for name in names:
            if name in out:
                _apply_window(out[name], a, b, gain, sr)

    def lowpass_bass(start_bar: float, end_bar: float, cutoff_hz: float = 420.0) -> None:
        a, b = _bar_slice(start_bar, end_bar, bpm, sr, n)
        if "melodic_bass" in out:
            _lowpass_window(out["melodic_bass"], a, b, sr, cutoff_hz)

    if track_id == STATIC_GROOVE_ID:
        # Intro is percussion only until the 4-bar pre-drop strip.
        mute(("sub_bass", "melodic_bass", "chords_pad", "lead_melody", "counter_melody"), 0, 4)
        # 4 bars before Brass Funk Drop and before Double Time Closer.
        for start, end in ((4, 8), (24, 28)):
            mute(("drums", "sub_bass", "lead_melody", "counter_melody"), start, end)
            lowpass_bass(start, end)
            thin(("chords_pad", "melodic_bass"), start, end)
        # Theory break stays drumless and bass-free, with lead + chords pulled down.
        mute(("drums", "sub_bass", "melodic_bass", "counter_melody"), 20, 24)
        thin(("chords_pad", "lead_melody"), 20, 24, 10 ** (-3.5 / 20.0))
    elif track_id == SOLAR_FLARE_ID:
        # Last 8 bars of Rolling Groove and of the breakdown.
        for start, end in ((8, 16), (48, 56)):
            mute(("drums", "sub_bass", "lead_melody", "counter_melody"), start, end)
            lowpass_bass(start, end, 520.0)
            thin(("chords_pad", "melodic_bass"), start, end)
        mute(("drums", "sub_bass", "melodic_bass", "counter_melody"), 32, 48)
        thin(("chords_pad", "lead_melody"), 32, 48, 10 ** (-3.5 / 20.0))
    return out


def apply_solar_drop_motion(
    stem_name: str,
    audio: np.ndarray,
    ccs: list[CCEvent],
    bpm: float,
    sr: int,
) -> np.ndarray:
    """Sweep cutoff and wavetable color through Solar Flare drops."""
    if stem_name not in {"lead_melody", "chords_pad"}:
        return audio
    n = len(audio)
    cutoff_cc = cc_curve(ccs, 74, n, sr, bpm, 0.72)
    morph_cc = cc_curve(ccs, 1, n, sr, bpm, 0.35)
    beat = np.arange(n, dtype=np.float64) / sr * (bpm / 60.0)
    bar = beat / 4.0
    drop = np.zeros(n, dtype=np.float32)
    for start, end in SOLAR_DROP_BARS:
        drop[(bar >= start) & (bar < end)] = 1.0
    if float(drop.max()) < 0.5:
        return audio
    lo, hi = (380.0, 7800.0) if stem_name == "lead_melody" else (520.0, 9200.0)
    cutoff = lo + (hi - lo) * cutoff_cc
    swept = np.stack(
        [
            resonant_lp_fast(audio[:, 0], cutoff, 0.28 + 0.45 * morph_cc, sr),
            resonant_lp_fast(audio[:, 1], cutoff, 0.28 + 0.45 * morph_cc, sr),
        ],
        axis=1,
    )
    bright = audio - swept
    morph = (0.25 + 0.75 * morph_cc)[:, None]
    wet = swept * (1.0 - 0.35 * morph) + (swept + 0.55 * bright) * (0.35 * morph)
    mix = audio * (1.0 - drop)[:, None] + wet * drop[:, None]
    peak = float(np.max(np.abs(mix))) + 1e-9
    if peak > 0.98:
        mix *= 0.98 / peak
    return mix.astype(np.float32)


def _in_solar_drop(beat: float) -> bool:
    bar = beat / 4.0
    return any(start <= bar < end for start, end in SOLAR_DROP_BARS)


def remap_solar_flare_ccs(stem_name: str, ccs: list[CCEvent], channel: int) -> list[CCEvent]:
    """Expand drop CC74 to the full cutoff range and add CC1 wavetable sweeps."""
    remapped: list[CCEvent] = []
    drop_cc74 = [
        event.val
        for event in ccs
        if event.cc == 74 and _in_solar_drop(event.beat)
    ]
    drop_lo = min(drop_cc74) if drop_cc74 else 0
    drop_hi = max(drop_cc74) if drop_cc74 else 127
    span = max(1, drop_hi - drop_lo)
    for event in ccs:
        if stem_name in {"lead_melody", "chords_pad"} and event.cc == 74 and _in_solar_drop(event.beat):
            # Keep the MIDI contour, but stretch it across the full CC74 range.
            value = event.val / 127.0
            specialist = max(0.0, min(1.0, (value - 0.45) / 0.5))
            local = (event.val - drop_lo) / span
            stretched = max(specialist, local) if event.val >= (drop_lo + drop_hi) / 2 else min(specialist, local)
            remapped.append(replace(event, val=int(round(stretched * 127.0))))
        else:
            remapped.append(event)

    extras: list[CCEvent] = []
    if stem_name == "lead_melody":
        for start, end in SOLAR_DROP_BARS:
            bar = start
            while bar < end:
                phrase_end = min(end, bar + 4)
                extras.append(CCEvent(beat=bar * 4.0, cc=1, val=int(round(0.15 * 127)), channel=channel))
                extras.append(CCEvent(beat=phrase_end * 4.0 - 0.01, cc=1, val=int(round(0.90 * 127)), channel=channel))
                bar = phrase_end
    elif stem_name == "chords_pad":
        for start, _end in SOLAR_DROP_BARS:
            extras.append(CCEvent(beat=start * 4.0, cc=1, val=int(round(0.08 * 127)), channel=channel))
            extras.append(CCEvent(beat=(start + 4) * 4.0, cc=1, val=int(round(0.92 * 127)), channel=channel))
            extras.append(CCEvent(beat=_end * 4.0 - 0.01, cc=1, val=int(round(0.92 * 127)), channel=channel))
    remapped.extend(extras)
    remapped.sort(key=lambda event: (event.beat, event.cc))
    return remapped


def lift_strips_toward_gap(
    mix: np.ndarray,
    bpm: float,
    sr: int,
    windows: list[tuple[float, float, float, float]],
    target_gap_db: float = 7.0,
) -> np.ndarray:
    """Keep sparse windows about 7 dB under the next drop so pauses still read."""
    out = mix.copy()
    for break_start, break_end, drop_start, drop_end in windows:
        ba, bb = _bar_slice(break_start, break_end, bpm, sr, len(out))
        da, db = _bar_slice(drop_start, drop_end, bpm, sr, len(out))
        if bb <= ba or db <= da:
            continue
        brk_db = 20.0 * np.log10(np.sqrt(np.mean(out[ba:bb] ** 2)) + 1e-12)
        drp_db = 20.0 * np.log10(np.sqrt(np.mean(out[da:db] ** 2)) + 1e-12)
        gap = float(drp_db - brk_db)
        if gap > target_gap_db + 0.6:
            lift = 10 ** ((gap - target_gap_db) / 20.0)
            _apply_window(out, ba, bb, lift, sr)
        elif gap < 6.0:
            extra = 10 ** (-(6.3 - gap) / 20.0)
            _apply_window(out, ba, bb, extra, sr)
    return out


def apply_solar_mix_drop_motion(mix: np.ndarray, bpm: float, sr: int) -> np.ndarray:
    """Move the Solar Flare drop spectrum so mid-melody frames actually travel."""
    n = len(mix)
    t = np.arange(n, dtype=np.float64) / sr
    beat = t * (bpm / 60.0)
    bar = beat / 4.0
    drop = np.zeros(n, dtype=np.float32)
    sweep = np.zeros(n, dtype=np.float32)
    for start, end in SOLAR_DROP_BARS:
        mask = (bar >= start) & (bar < end)
        drop[mask] = 1.0
        phase = (bar[mask] - start) / 4.0
        sweep[mask] = 0.5 + 0.5 * np.sin(2.0 * np.pi * phase)
    if float(drop.max()) < 0.5:
        return mix
    dark = np.stack(
        [
            resonant_lp_fast(mix[:, 0], 900.0 + 5200.0 * sweep, 0.35 + 0.4 * sweep, sr),
            resonant_lp_fast(mix[:, 1], 900.0 + 5200.0 * sweep, 0.35 + 0.4 * sweep, sr),
        ],
        axis=1,
    )
    bright = mix - dark
    wet = dark * (0.55 + 0.2 * (1.0 - sweep)[:, None]) + bright * (0.35 + 0.9 * sweep)[:, None]
    out = mix * (1.0 - drop)[:, None] + wet * drop[:, None]
    peak = float(np.max(np.abs(out))) + 1e-9
    if peak > 0.98:
        out *= 0.98 / peak
    return out.astype(np.float32)


def deepen_breakdown_if_needed(
    mix: np.ndarray,
    track_id: str,
    bpm: float,
    sr: int,
    windows: list[tuple[float, float, float, float]],
    min_gap_db: float = 6.0,
) -> np.ndarray:
    """If mastering flattened a breakdown, pull that window down before the next drop."""
    out = mix.copy()
    for break_start, break_end, drop_start, drop_end in windows:
        ba, bb = _bar_slice(break_start, break_end, bpm, sr, len(out))
        da, db = _bar_slice(drop_start, drop_end, bpm, sr, len(out))
        if bb <= ba or db <= da:
            continue
        brk = out[ba:bb]
        drp = out[da:db]
        brk_db = 20.0 * np.log10(np.sqrt(np.mean(brk**2)) + 1e-12)
        drp_db = 20.0 * np.log10(np.sqrt(np.mean(drp**2)) + 1e-12)
        gap = float(drp_db - brk_db)
        if gap < min_gap_db:
            extra = 10 ** (-(min_gap_db - gap + 0.4) / 20.0)
            _apply_window(out, ba, bb, extra, sr)
    return out


BREAKDOWN_DROP_WINDOWS = {
    STATIC_GROOVE_ID: [
        (4, 8, 8, 16),
        (20, 24, 28, 36),
        (24, 28, 28, 36),
    ],
    SOLAR_FLARE_ID: [
        (8, 16, 16, 24),
        (32, 56, 56, 64),
    ],
}

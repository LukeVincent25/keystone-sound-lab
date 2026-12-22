"""Optional Csound, SuperCollider, and pedalboard hosts with DSP fallbacks."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

import numpy as np

from engine.detect import detect_backends, find_plugins


def render_csound_metal(duration: float, sr: int) -> np.ndarray | None:
    if not shutil.which("csound"):
        return None
    csd = f"""
<CsoundSynthesizer>
<CsOptions>
-n -d -m0
</CsOptions>
<CsInstruments>
sr = {sr}
ksmps = 32
nchnls = 2
0dbfs = 1
instr 1
  a1 oscili 0.12, 347
  a2 oscili 0.08, 778
  a3 oscili 0.05, 1244
  kenv expseg 0.001, 0.01, 1, p3-0.01, 0.001
  aout = (a1+a2+a3) * kenv
  outs aout, aout * 0.86
endin
</CsInstruments>
<CsScore>
i1 0 {max(0.4, duration)}
e
</CsScore>
</CsoundSynthesizer>
"""
    try:
        import soundfile as sf
    except Exception:
        return None
    with tempfile.TemporaryDirectory(prefix="ks-cs-") as tmp:
        csd_path = os.path.join(tmp, "metal.csd")
        wav = os.path.join(tmp, "metal.wav")
        with open(csd_path, "w", encoding="utf-8") as fh:
            fh.write(csd)
        proc = subprocess.run(
            ["csound", "-W", "-o", wav, csd_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if proc.returncode != 0 or not os.path.isfile(wav):
            return None
        audio, file_sr = sf.read(wav, always_2d=True)
        if file_sr != sr:
            return None
        return audio.astype(np.float32)


def render_supercollider_pad(duration: float, sr: int) -> np.ndarray | None:
    if not (shutil.which("sclang") or shutil.which("supercollider")):
        return None
    try:
        import soundfile as sf
    except Exception:
        return None
    with tempfile.TemporaryDirectory(prefix="ks-sc-") as tmp:
        wav = os.path.join(tmp, "pad.wav")
        scd = os.path.join(tmp, "pad.scd")
        script = f"""
s = Server.default;
s.options.sampleRate = {sr};
s.options.numOutputBusChannels = 2;
Score([
  [0.0, ['/d_recv', SynthDef(\\ksPad, {{
    var sig = Mix.fill(6, {{ |i| SinOsc.ar(110 * (i+1) * LFNoise2.kr(0.2).range(0.995, 1.005), 0, 0.04) }});
    sig = sig * EnvGen.kr(Env.linen(0.4, {max(0.2, duration - 0.8)}, 0.4), doneAction: 2);
    Out.ar(0, [sig, DelayC.ar(sig, 0.03, 0.017)]);
  }}).asBytes]],
  [0.1, ['/s_new', \\ksPad, 1000, 0, 0]],
  [{max(0.6, duration)}, ['/c_set', 0, 0]]
]).recordNRT(
  outputFilePath: "{wav}",
  sampleRate: {sr},
  headerFormat: "WAV",
  sampleFormat: "float",
  options: s.options,
  duration: {max(0.8, duration)},
  action: {{ 0.exit }}
);
"""
        with open(scd, "w", encoding="utf-8") as fh:
            fh.write(script)
        try:
            proc = subprocess.run(
                ["sclang", scd],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=25,
            )
        except Exception:
            return None
        if proc.returncode != 0 or not os.path.isfile(wav):
            return None
        audio, file_sr = sf.read(wav, always_2d=True)
        if file_sr != sr:
            return None
        return audio.astype(np.float32)


def pedalboard_master(stereo: np.ndarray, sr: int) -> np.ndarray:
    try:
        from pedalboard import Compressor, Gain, HighpassFilter, Limiter, Pedalboard, PeakFilter
    except Exception:
        return stereo
    board = Pedalboard(
        [
            HighpassFilter(cutoff_frequency_hz=28),
            PeakFilter(cutoff_frequency_hz=60, gain_db=1.5, q=0.7),
            Compressor(threshold_db=-16, ratio=2.4, attack_ms=8, release_ms=90),
            Gain(gain_db=1.0),
            Limiter(threshold_db=-1.2, release_ms=80),
        ]
    )
    processed = board(stereo.T, sr).T
    return processed.astype(np.float32)


def host_vst_if_present(stereo: np.ndarray, sr: int) -> np.ndarray:
    plugins = find_plugins()
    if not plugins:
        return stereo
    try:
        from pedalboard import load_plugin
    except Exception:
        return stereo
    for path in plugins:
        try:
            plugin = load_plugin(path)
            wet = plugin(stereo.T, sr).T
            if wet.shape == stereo.shape:
                return (0.65 * stereo + 0.35 * wet).astype(np.float32)
        except Exception:
            continue
    return stereo


def backend_report() -> dict:
    return detect_backends()

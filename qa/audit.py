"""
Keystone Sound Lab — AI Producer Rave Audit Gate
(`python3 -m qa.audit`)

Unifies the specialist rave_audit.py measurements with the v4 club gate:
  - Integrated LUFS in [-10.5, -7.5]
  - True peak <= -0.8 dBTP
  - Zero clipped samples
  - Mono sub correlation >= 0.94 below 115 Hz
  - High-band stereo width >= 0.30 above 200 Hz
  - >= 3 real silence pauses
  - Mid-melody spectral evolution >= 180 Hz / 2s
  - Cross-track timbral distinctness
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from typing import Iterable, List

import numpy as np
from scipy import signal

LUFS_MIN = -10.5
LUFS_MAX = -7.5
TRUE_PEAK_MAX = -0.8
SUB_CORR_MIN = 0.94
WIDTH_MIN = 0.30
PAUSE_MIN = 3
EVOLUTION_MIN = 180.0
DISTINCT_MIN = 0.045


def get_ebur128(path: str):
    cmd = ["ffmpeg", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    proc = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    lufs = None
    tp = None
    for line in proc.stderr.splitlines():
        m_i = re.search(r"I:\s+(-?\d+\.\d+)\s+LUFS", line)
        if m_i:
            lufs = float(m_i.group(1))
        m_p = re.search(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", line)
        if m_p:
            tp = float(m_p.group(1))
    return lufs, tp


def analyze_track(path: str) -> dict:
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", "24000", "-"]
    raw = subprocess.check_output(cmd)
    audio = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    sr = 24000
    dur = len(audio) / sr
    left, right = audio[:, 0], audio[:, 1]
    mid = 0.5 * (left + right)
    side = 0.5 * (left - right)

    lufs, tp = get_ebur128(path)
    clipped = int(np.sum(np.abs(audio) >= 0.9995))

    sos_sub = signal.butter(2, [25 / (sr / 2), 115 / (sr / 2)], btype="band", output="sos")
    sub_l = signal.sosfilt(sos_sub, left)
    sub_r = signal.sosfilt(sos_sub, right)
    sub_mid = 0.5 * (sub_l + sub_r)
    sub_corr = float(np.corrcoef(sub_l, sub_r)[0, 1]) if np.std(sub_l) > 1e-8 else 1.0
    sub_db = float(20 * np.log10(np.sqrt(np.mean(sub_mid**2)) + 1e-12))
    full_db = float(20 * np.log10(np.sqrt(np.mean(mid**2)) + 1e-12))
    sub_ratio_db = sub_db - full_db

    sos_hi = signal.butter(2, 200 / (sr / 2), btype="high", output="sos")
    hi_mid = signal.sosfilt(sos_hi, mid)
    hi_side = signal.sosfilt(sos_hi, side)
    stereo_width = float(np.sqrt(np.mean(hi_side**2)) / (np.sqrt(np.mean(hi_mid**2)) + 1e-12))

    crest_db = float(20 * np.log10((np.max(np.abs(mid)) + 1e-12) / (np.sqrt(np.mean(mid**2)) + 1e-12)))

    hop = int(0.1 * sr)
    n_hops = len(mid) // hop
    env_db = np.array(
        [20 * np.log10(np.sqrt(np.mean(mid[i * hop : (i + 1) * hop] ** 2)) + 1e-12) for i in range(n_hops)]
    )
    active_p75 = float(np.percentile(env_db[40 : max(41, n_hops - 60)], 75)) if n_hops > 100 else float(np.percentile(env_db, 75))
    pauses = []
    i = 40 if n_hops > 100 else 0
    end_guard = n_hops - 60 if n_hops > 100 else n_hops
    while i < end_guard:
        if env_db[i] < active_p75 - 12.0:
            j = i
            while j < end_guard and env_db[j] < active_p75 - 12.0:
                j += 1
            dur_hops = j - i
            if dur_hops >= 4:  # >= 0.4s
                before = np.max(env_db[max(0, i - 20) : i]) if i else active_p75
                after = np.max(env_db[j : min(n_hops, j + 20)]) if j < n_hops else active_p75
                dip = float(active_p75 - np.min(env_db[i:j]))
                if before > active_p75 - 8.0 and after > active_p75 - 8.0 and dip >= 12.0:
                    pauses.append(
                        {
                            "startSec": round(i * 0.1, 2),
                            "durSec": round(dur_hops * 0.1, 2),
                            "dipDb": round(dip, 1),
                        }
                    )
            i = max(j, i + 1)
        else:
            i += 1

    frame_n = 2 * sr
    centroids = []
    band_profiles = []
    freqs = np.fft.rfftfreq(4096, 1.0 / sr)
    n_frames = max(1, len(mid) // frame_n)
    for k in range(n_frames):
        seg = mid[k * frame_n : (k + 1) * frame_n]
        if len(seg) < 4096:
            continue
        rms = 20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-12)
        if rms < active_p75 - 10.0:
            continue
        usable = len(seg) // 4096 * 4096
        mags = np.abs(np.fft.rfft(seg[:usable].reshape(-1, 4096), axis=1)).mean(axis=0)
        centroid = float(np.sum(freqs * mags) / (np.sum(mags) + 1e-12))
        centroids.append(centroid)
        edges = [25, 115, 300, 900, 2500, 6000, 11500]
        profile = [float(np.mean(mags[(freqs >= edges[b]) & (freqs < edges[b + 1])])) for b in range(6)]
        profile = np.array(profile) / (np.sum(profile) + 1e-12)
        band_profiles.append(profile)

    centroid_std_hz = float(np.std(centroids)) if len(centroids) > 2 else 0.0
    centroid_step_hz = float(np.mean(np.abs(np.diff(centroids)))) if len(centroids) > 2 else 0.0
    mean_profile = np.mean(band_profiles, axis=0).tolist() if band_profiles else [0] * 6
    evolution = max(centroid_step_hz, centroid_std_hz)

    issues = []
    if lufs is None or not (LUFS_MIN <= lufs <= LUFS_MAX):
        issues.append(f"LUFS {lufs} outside [{LUFS_MIN}, {LUFS_MAX}]")
    if tp is None or tp > TRUE_PEAK_MAX:
        issues.append(f"TruePeak {tp} dBTP > {TRUE_PEAK_MAX}")
    if clipped > 0:
        issues.append(f"{clipped} clipped samples")
    if sub_corr < SUB_CORR_MIN:
        issues.append(f"Sub mono corr {sub_corr:.3f} < {SUB_CORR_MIN}")
    if stereo_width < WIDTH_MIN:
        issues.append(f"Hi-band stereo width {stereo_width:.2f} < {WIDTH_MIN}")
    if len(pauses) < PAUSE_MIN:
        issues.append(f"Only {len(pauses)} real silence pauses (need >={PAUSE_MIN})")
    if evolution < EVOLUTION_MIN:
        issues.append(f"Low mid-melody spectral evolution ({evolution:.0f} Hz/2s)")

    return {
        "file": os.path.basename(path),
        "path": path,
        "durSec": round(dur, 1),
        "lufs": lufs,
        "truePeakDb": tp,
        "clipped": clipped,
        "subCorr": round(sub_corr, 3),
        "subRatioDb": round(sub_ratio_db, 1),
        "stereoWidthHi": round(stereo_width, 2),
        "crestDb": round(crest_db, 1),
        "pauses": len(pauses),
        "pauseSamples": pauses[:8],
        "centroidMeanHz": round(float(np.mean(centroids)) if centroids else 0.0, 0),
        "centroidStepHz": round(centroid_step_hz, 0),
        "centroidStdHz": round(centroid_std_hz, 0),
        "evolutionHz": round(evolution, 0),
        "profile": [round(x, 3) for x in mean_profile],
        "pass": len(issues) == 0,
        "issues": issues,
    }


def collect_files(targets: Iterable[str]) -> List[str]:
    files: List[str] = []
    for target in targets:
        if os.path.isdir(target):
            files.extend(
                sorted(
                    os.path.join(target, name)
                    for name in os.listdir(target)
                    if name.endswith((".mp3", ".wav"))
                )
            )
        else:
            files.append(target)
    return files


def cross_track_report(results: List[dict]) -> dict:
    if len(results) < 2:
        return {"minL2": None, "pairs": [], "pass": True}
    profs = np.array([r["profile"] for r in results])
    pairs = []
    for i in range(len(results)):
        for j in range(i + 1, len(results)):
            dist = float(np.linalg.norm(profs[i] - profs[j]))
            pairs.append({"l2": round(dist, 3), "a": results[i]["file"], "b": results[j]["file"]})
    pairs.sort(key=lambda p: p["l2"])
    min_l2 = pairs[0]["l2"]
    return {"minL2": min_l2, "pairs": pairs, "pass": min_l2 >= DISTINCT_MIN}


def audit_paths(targets: Iterable[str]) -> dict:
    files = collect_files(targets)
    results = [analyze_track(path) for path in files]
    distinct = cross_track_report(results)
    overall = all(r["pass"] for r in results) and distinct["pass"]
    return {"pass": overall, "tracks": results, "distinctness": distinct}


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Keystone rave QA audit gate")
    parser.add_argument("targets", nargs="+", help="Audio files or directories")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = audit_paths(args.targets)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for result in report["tracks"]:
            status = "PASS" if result["pass"] else "FAIL"
            print(
                f"[{status}] {result['file']} ({result['durSec']}s) | {result['lufs']} LUFS | "
                f"{result['truePeakDb']} dBTP | SubCorr {result['subCorr']} | Width {result['stereoWidthHi']} | "
                f"Pauses {result['pauses']} | Evol {result['evolutionHz']:.0f}Hz/2s"
            )
            if result["issues"]:
                print("       Issues:", "; ".join(result["issues"]))
        distinct = report["distinctness"]
        if distinct["minL2"] is not None:
            pair = distinct["pairs"][0]
            flag = "PASS" if distinct["pass"] else "FAIL"
            print(
                f"\n[{flag}] Cross-track spectral distinctness "
                f"(min L2={distinct['minL2']:.3f} between {pair['a']} & {pair['b']})"
            )
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

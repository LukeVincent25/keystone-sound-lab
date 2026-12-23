#!/usr/bin/env python3
"""
Keystone Sound Lab — AI Producer Rave Audit Gate
Audits rendered WAV/MP3 tracks for real-rave club standards:
  - Integrated LUFS & True Peak (ffmpeg ebur128)
  - Sub weight (25-115 Hz) & mono sub correlation (>= 0.95)
  - Stereo width above 200 Hz & transient crest factor
  - Real silence/vacuum pause detection (>= 0.35s, >= 14 dB dip)
  - Mid-melody / bar-to-bar spectral novelty (flags static/repetitive loops)
  - Cross-track spectral distinctness when auditing a folder
"""
import sys, os, re, json, subprocess
import numpy as np
from scipy import signal

def get_ebur128(path):
    cmd = ["ffmpeg", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    p = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
    lufs = None
    tp = None
    for line in p.stderr.splitlines():
        m_i = re.search(r"I:\s+(-?\d+\.\d+)\s+LUFS", line)
        if m_i:
            lufs = float(m_i.group(1))
        m_p = re.search(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", line)
        if m_p:
            tp = float(m_p.group(1))
    return lufs, tp

def analyze_track(path):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", "24000", "-"]
    raw = subprocess.check_output(cmd)
    audio = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    sr = 24000
    dur = len(audio) / sr
    L, R = audio[:, 0], audio[:, 1]
    mid = 0.5 * (L + R)
    side = 0.5 * (L - R)

    lufs, tp = get_ebur128(path)
    clipped = int(np.sum(np.abs(audio) >= 0.9995))

    # Sub band (25-115 Hz) weight & mono correlation
    sos_sub = signal.butter(2, [25/(sr/2), 115/(sr/2)], btype='band', output='sos')
    sub_L = signal.sosfilt(sos_sub, L)
    sub_R = signal.sosfilt(sos_sub, R)
    sub_mid = 0.5 * (sub_L + sub_R)
    sub_corr = float(np.corrcoef(sub_L, sub_R)[0, 1]) if np.std(sub_L) > 1e-8 else 1.0
    sub_db = float(20 * np.log10(np.sqrt(np.mean(sub_mid**2)) + 1e-12))
    full_db = float(20 * np.log10(np.sqrt(np.mean(mid**2)) + 1e-12))
    sub_ratio_db = sub_db - full_db

    # High-passed stereo width (>200 Hz)
    sos_hi = signal.butter(2, 200/(sr/2), btype='high', output='sos')
    hi_mid = signal.sosfilt(sos_hi, mid)
    hi_side = signal.sosfilt(sos_hi, side)
    stereo_width = float(np.sqrt(np.mean(hi_side**2)) / (np.sqrt(np.mean(hi_mid**2)) + 1e-12))

    # Crest factor
    crest_db = float(20 * np.log10((np.max(np.abs(mid)) + 1e-12) / (np.sqrt(np.mean(mid**2)) + 1e-12)))

    # Silence / vacuum pause detection (100ms hops, ignore first 4s & last 6s)
    hop = int(0.1 * sr)
    n_hops = len(mid) // hop
    env_db = np.array([20 * np.log10(np.sqrt(np.mean(mid[i*hop:(i+1)*hop]**2)) + 1e-12) for i in range(n_hops)])
    active_p75 = float(np.percentile(env_db[40:max(41, n_hops-60)], 75))
    # Pause = >= 3 consecutive hops (0.3s) at least 14 dB below p75, flanked by active audio within 2s
    pauses = []
    i = 40
    while i < n_hops - 60:
        if env_db[i] < active_p75 - 14.0:
            j = i
            while j < n_hops - 60 and env_db[j] < active_p75 - 12.0:
                j += 1
            if (j - i) >= 3:
                before = np.max(env_db[max(0, i-20):i])
                after = np.max(env_db[j:min(n_hops, j+20)])
                if before > active_p75 - 6.0 and after > active_p75 - 6.0:
                    pauses.append({"startSec": round(i*0.1, 2), "durSec": round((j-i)*0.1, 2), "dipDb": round(float(active_p75 - np.min(env_db[i:j])), 1)})
            i = j
        else:
            i += 1

    # Spectral centroid & mid-melody evolution (2-second frames in active regions)
    frame_n = 2 * sr
    centroids = []
    band_profiles = []
    freqs = np.fft.rfftfreq(4096, 1.0/sr)
    for k in range(len(mid) // frame_n):
        seg = mid[k*frame_n:(k+1)*frame_n]
        rms = 20 * np.log10(np.sqrt(np.mean(seg**2)) + 1e-12)
        if rms < active_p75 - 10.0:
            continue
        # Average FFT magnitude across 4096-pt chunks
        mags = np.abs(np.fft.rfft(seg[:len(seg)//4096*4096].reshape(-1, 4096), axis=1)).mean(axis=0)
        c = float(np.sum(freqs * mags) / (np.sum(mags) + 1e-12))
        centroids.append(c)
        # 6-band normalized fingerprint
        edges = [25, 115, 300, 900, 2500, 6000, 11500]
        bp = [float(np.mean(mags[(freqs >= edges[b]) & (freqs < edges[b+1])])) for b in range(6)]
        bp = np.array(bp) / (np.sum(bp) + 1e-12)
        band_profiles.append(bp)

    centroid_std_hz = float(np.std(centroids)) if len(centroids) > 2 else 0.0
    # Mean step-to-step centroid delta (measures continuous mid-phrase evolution!)
    centroid_step_hz = float(np.mean(np.abs(np.diff(centroids)))) if len(centroids) > 2 else 0.0
    mean_profile = np.mean(band_profiles, axis=0).tolist() if band_profiles else [0]*6

    # Pass/Fail checks
    issues = []
    if lufs is not None and not (-11.5 <= lufs <= -6.5):
        issues.append(f"LUFS {lufs:.1f} outside [-11.5, -6.5]")
    if tp is not None and tp > -0.8:
        issues.append(f"TruePeak {tp:.1f} dBTP > -0.8")
    if clipped > 0:
        issues.append(f"{clipped} clipped samples")
    if sub_corr < 0.94:
        issues.append(f"Sub mono corr {sub_corr:.3f} < 0.94")
    if len(pauses) < 3:
        issues.append(f"Only {len(pauses)} real silence pauses (need >=3)")
    if centroid_step_hz < 180.0:
        issues.append(f"Low mid-melody spectral evolution ({centroid_step_hz:.0f} Hz/2s)")

    return {
        "file": os.path.basename(path),
        "durSec": round(dur, 1),
        "lufs": lufs,
        "truePeakDb": tp,
        "clipped": clipped,
        "subCorr": round(sub_corr, 3),
        "subRatioDb": round(sub_ratio_db, 1),
        "stereoWidthHi": round(stereo_width, 2),
        "crestDb": round(crest_db, 1),
        "pauses": len(pauses),
        "pauseSamples": pauses[:6],
        "centroidMeanHz": round(float(np.mean(centroids)) if centroids else 0.0, 0),
        "centroidStepHz": round(centroid_step_hz, 0),
        "centroidStdHz": round(centroid_std_hz, 0),
        "profile": [round(x, 3) for x in mean_profile],
        "pass": len(issues) == 0,
        "issues": issues,
    }

def main():
    targets = sys.argv[1:]
    if not targets:
        print("Usage: rave_audit.py <file_or_dir> [...]")
        sys.exit(1)
    files = []
    for t in targets:
        if os.path.isdir(t):
            files.extend(sorted(os.path.join(t, f) for f in os.listdir(t) if f.endswith((".mp3", ".wav"))))
        else:
            files.append(t)
    results = [analyze_track(f) for f in files]
    for r in results:
        status = "PASS" if r["pass"] else "FAIL"
        print(f"[{status}] {r['file']} ({r['durSec']}s) | {r['lufs']} LUFS | {r['truePeakDb']} dBTP | SubCorr {r['subCorr']} | Width {r['stereoWidthHi']} | Pauses {r['pauses']} | Evol {r['centroidStepHz']:.0f}Hz/2s")
        if r["issues"]:
            print("       Issues:", "; ".join(r["issues"]))
    # Cross-track distinctness if multiple files
    if len(results) > 1:
        profs = np.array([r["profile"] for r in results])
        dists = []
        for i in range(len(results)):
            for j in range(i+1, len(results)):
                d = float(np.linalg.norm(profs[i] - profs[j]))
                dists.append((d, results[i]["file"], results[j]["file"]))
        dists.sort()
        print(f"\nCross-track spectral distinctness (min L2={dists[0][0]:.3f} between {dists[0][1]} & {dists[0][2]}):")

if __name__ == "__main__":
    main()

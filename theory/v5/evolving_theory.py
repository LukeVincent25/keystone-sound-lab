#!/usr/bin/env python3
"""Keystone v5 composition catalog: 9 banger-inspired songs.
Same 6-channel MIDI contract as theory/rave_theory_engine.py.
Anti-repetition: 2-bar motifs, a new evolution operator every 4-bar phrase,
section-specific drum grids, and per-note CC movement.
"""
import json, os, sys
from dataclasses import asdict
sys.path.insert(0, "/workspace/daw-tracks")
from rave_theory_engine import (
    SCALES, NOTE_TO_PC, degree_to_midi, voice_lead, MidiNote, MidiCC,
    PauseWindow, write_smf, in_pause, add_cc_curve,
)

GROOVES = {
    "funk_16": [(0.0, 1.0), (0.028, 0.70), (0.0, 0.86), (0.030, 0.74),
                (0.0, 0.98), (0.028, 0.68), (0.0, 0.90), (0.030, 0.76),
                (0.0, 1.0), (0.028, 0.70), (0.0, 0.88), (0.030, 0.74),
                (0.0, 0.98), (0.028, 0.70), (0.0, 0.92), (0.030, 0.80)],
    "trance_tight": [(0.0, 1.0 if i % 4 == 0 else (0.9 if i % 2 == 0 else 0.8)) for i in range(16)],
    "liquid_shuffle": [(0.0, 1.0), (0.0, 0.62), (0.010, 0.80), (0.006, 0.55),
                       (0.0, 0.98), (0.0, 0.60), (0.012, 0.76), (0.016, 0.50),
                       (0.0, 0.90), (0.016, 0.52), (0.006, 0.94), (0.008, 0.62),
                       (0.0, 0.98), (0.0, 0.64), (0.010, 0.78), (0.014, 0.55)],
}

# Drum grids: step -> list of (gm_note, vel). 0-indexed 16ths.
DRUMS = {
    "funk_a": {0: [(36, 118)], 3: [(36, 84)], 4: [(38, 112)], 6: [(36, 96)], 7: [(37, 58)],
               10: [(36, 100)], 12: [(38, 112)], 15: [(37, 60)],
               2: [(42, 78)], 8: [(42, 74)], 14: [(46, 80)]},
    "funk_disco": {0: [(36, 120)], 4: [(36, 112), (39, 104)], 8: [(36, 118)], 12: [(36, 112), (39, 104)],
                   2: [(46, 92)], 6: [(46, 90)], 10: [(46, 92)], 14: [(46, 90)],
                   1: [(42, 60)], 5: [(42, 58)], 9: [(42, 60)], 13: [(42, 58)]},
    "funk_halftime": {0: [(36, 122)], 3: [(36, 80)], 8: [(38, 120)], 11: [(36, 92)], 14: [(37, 64)],
                      2: [(42, 70)], 4: [(42, 66)], 6: [(42, 70)], 10: [(42, 66)], 12: [(42, 70)], 15: [(46, 72)]},
    "funk_double": {0: [(36, 120)], 2: [(42, 80)], 4: [(38, 112)], 5: [(36, 88)], 6: [(42, 76)],
                    7: [(37, 62)], 8: [(36, 116)], 10: [(36, 96), (42, 78)], 12: [(38, 114)],
                    13: [(37, 64)], 14: [(46, 84)], 15: [(37, 66)]},
    "trance_drive": {0: [(36, 124)], 4: [(36, 122), (39, 108)], 8: [(36, 124)], 12: [(36, 122), (39, 108)],
                     2: [(46, 96)], 6: [(46, 94)], 10: [(46, 96)], 14: [(46, 94)],
                     1: [(42, 64)], 3: [(42, 70)], 5: [(42, 64)], 7: [(42, 70)],
                     9: [(42, 64)], 11: [(42, 70)], 13: [(42, 64)], 15: [(42, 72)]},
    "trance_hardstyle": {0: [(36, 127)], 4: [(36, 124), (39, 112)], 8: [(36, 127)], 12: [(36, 124), (39, 112)],
                         2: [(51, 88)], 6: [(51, 86)], 10: [(51, 88)], 14: [(51, 86)], 15: [(37, 70)]},
    "trance_break": {4: [(39, 80)], 12: [(39, 80)], 2: [(42, 60)], 6: [(42, 60)], 10: [(42, 60)], 14: [(42, 60)]},
    "liquid_roll": {0: [(36, 120)], 10: [(36, 108)], 4: [(38, 116)], 12: [(38, 116)],
                    7: [(37, 56)], 9: [(37, 52)], 15: [(37, 58)],
                    2: [(42, 78)], 6: [(42, 74)], 8: [(42, 76)], 14: [(46, 80)]},
    "liquid_amen": {0: [(36, 120)], 2: [(36, 96)], 4: [(38, 118)], 7: [(37, 60)], 10: [(36, 108)],
                    11: [(37, 58)], 12: [(38, 116)], 15: [(37, 64)],
                    1: [(42, 62)], 3: [(42, 66)], 5: [(42, 62)], 6: [(42, 70)], 8: [(42, 72)], 9: [(42, 64)], 13: [(42, 66)], 14: [(46, 78)]},
    "liquid_half": {0: [(36, 122)], 7: [(36, 90)], 8: [(38, 120)], 11: [(37, 58)], 14: [(36, 86)],
                    2: [(42, 70)], 4: [(42, 64)], 6: [(42, 70)], 10: [(42, 64)], 12: [(42, 70)], 15: [(46, 74)]},
    "perc_only": {2: [(42, 64)], 6: [(42, 60)], 10: [(42, 64)], 14: [(42, 60)], 7: [(37, 50)], 15: [(37, 52)]},
}

# Fill on the last bar of every 8-bar phrase, per lane.
FILLS = {
    "funk": {12: [(38, 90)], 13: [(38, 70)], 14: [(45, 96)], 15: [(45, 104)]},
    "trance": {12: [(38, 96)], 14: [(38, 104)], 15: [(49, 70)]},
    "liquid": {12: [(38, 100)], 13: [(37, 70)], 14: [(38, 108)], 15: [(36, 100)]},
}

CHORD_IV = {
    "min7": [0, 2, 4, 6], "min9": [0, 2, 4, 6, 8], "maj7": [0, 2, 4, 6],
    "maj9": [0, 2, 4, 6, 8], "sus4": [0, 3, 4, 7], "dom7": [0, 2, 4, 6],
    "bII": [0, 2, 4, 6], "add9": [0, 2, 4, 8],
}

def evolve(events, op):
    """Apply a phrase-evolution operator to a 2-bar (32-step) motif.
    event: (step, degree_offset, dur_steps, vel, glide)
    """
    ev = [list(e) for e in events]
    if op == "state":
        return [tuple(e) for e in ev]
    if op == "answer":
        # second bar: displace by one 16th and lift the tail
        for e in ev:
            if e[0] >= 16:
                e[0] = min(31, e[0] + 1)
                if e[0] >= 24:
                    e[1] += 2
        return [tuple(e) for e in ev]
    if op == "octave_pop":
        for i, e in enumerate(ev):
            if i % 3 == 2:
                e[1] += 7
                e[2] = max(1, e[2] * 0.7)
        return [tuple(e) for e in ev]
    if op == "invert_tail":
        tail = [e for e in ev if e[0] >= 16]
        if tail:
            pivot = tail[0][1]
            for e in tail:
                e[1] = pivot - (e[1] - pivot)
        return [tuple(e) for e in ev]
    if op == "gap_fill":
        # drop notes in the last beat of bar 2 so the counter-line can answer
        return [tuple(e) for e in ev if e[0] < 28]
    if op == "retro_bar2":
        head = [e for e in ev if e[0] < 16]
        tail = [e for e in ev if e[0] >= 16]
        pitches = [e[1] for e in reversed(tail)]
        for e, p in zip(tail, pitches):
            e[1] = p
        return [tuple(e) for e in head + tail]
    if op == "lift":
        for e in ev:
            e[1] += 7 if e[0] >= 16 else 0
        return [tuple(e) for e in ev]
    return [tuple(e) for e in ev]

OPS = ["state", "answer", "octave_pop", "gap_fill"]

def compile_song(spec, out_dir):
    bpm = spec["bpm"]
    spb = 60.0 / bpm
    groove = GROOVES[spec["groove"]]
    pauses = []
    for p in spec["pauses"]:
        sb = p["bar"] * 4.0 + p.get("beat_offset", 0.0)
        pauses.append(PauseWindow(p["name"], p["bar"], sb, p["dur_beats"], round(p["dur_beats"] * spb, 3), p["style"]))

    tracks = {k: ([], []) for k in ("drums", "sub_bass", "melodic_bass", "chords_pad", "lead_melody", "counter_melody")}
    cur = 0
    prev_chord = None
    bass_sigs = []
    section_log = []
    motifs_used = set()

    def place(track, beat, dur, pitch, vel, ch):
        if in_pause(beat, pauses):
            return
        for p in pauses:
            if beat < p.start_beat < beat + dur:
                dur = max(0.06, p.start_beat - beat - 0.02)
        tracks[track][0].append(MidiNote(beat, dur, pitch, max(1, min(127, int(vel))), ch))

    for sec in sections_iter(spec):
        root = NOTE_TO_PC[sec.get("mod_root", spec["root"])]
        scale = sec.get("mod_scale", spec["scale"])
        prog = spec["progressions"][sec.get("prog", "main")]
        motif = sec["motif"]
        motifs_used.add(motif)
        energy = sec["energy"]
        bass = spec["bass_motifs"][motif]
        lead = spec["lead_motifs"][motif]
        counter = spec["counter_motifs"].get(motif, [])
        ops = sec.get("ops", OPS)
        sec_start = cur
        ops_seen = []

        for pair in range(0, sec["bars"], 2):
            phrase = pair // 4
            cycle = phrase // len(ops)
            op = ops[phrase % len(ops)]
            if cycle % 2 == 1:
                alt = {"state": "retro_bar2", "answer": "invert_tail", "octave_pop": "lift", "gap_fill": "answer",
                       "lift": "octave_pop", "invert_tail": "answer", "retro_bar2": "lift"}
                op = alt.get(op, op)
            ops_seen.append(op)
            b0 = (cur + pair) * 4.0
            # chord per bar of the pair
            chords_here = [prog[(pair + k) % len(prog)] for k in range(2)]

            if sec.get("chords_on", True):
                for k, (deg, qual) in enumerate(chords_here):
                    cb = b0 + k * 4.0
                    raw = [degree_to_midi(root, scale, deg + iv, octave=3) for iv in CHORD_IV[qual]]
                    voiced = voice_lead(prev_chord, raw, center=spec.get("chord_center", 60))
                    prev_chord = voiced
                    rhythm = sec.get("chord_rhythm", "hold")
                    if rhythm == "hold":
                        hits = [(0, 3.8)]
                    elif rhythm == "stab":
                        hits = [(0.5, 0.35), (1.75, 0.35), (2.5, 0.35)]
                    elif rhythm == "arp":
                        hits = [(i * 0.5, 0.4) for i in range(8)]
                    else:
                        hits = [(0, 1.8), (2, 1.8)]
                    for hi, (off, d) in enumerate(hits):
                        notes = [voiced[hi % len(voiced)]] if rhythm == "arp" else voiced
                        for n in notes:
                            place("chords_pad", cb + off, d, n, 62 + energy * 36, 3)

            sig = []
            if sec.get("bass_on", True):
                for step, deg_off, dur_s, vs, glide in evolve(bass, op):
                    bar_i = int(step // 16)
                    cdeg = chords_here[bar_i][0]
                    g_off, g_vel = groove[int(step) % 16]
                    nb = b0 + step * 0.25 + g_off
                    dur = dur_s * 0.25 * 0.9
                    sub_p = degree_to_midi(root, scale, cdeg, octave=1)
                    while sub_p > 45: sub_p -= 12
                    while sub_p < 33: sub_p += 12
                    mel_p = degree_to_midi(root, scale, cdeg + deg_off, octave=2)
                    vel = vs * g_vel * (86 + energy * 36)
                    place("sub_bass", nb, dur, sub_p, vel, 1)
                    place("melodic_bass", nb, dur, mel_p, vel, 2)
                    sig.append((step, mel_p))
                    # per-note movement
                    idx = len(sig)
                    tracks["melodic_bass"][1].append(MidiCC(nb, 74, int(40 + energy * 40 + (idx * 11 + phrase * 7) % 38), 2))
                    tracks["melodic_bass"][1].append(MidiCC(nb, 1, int(30 + (idx * 13 + phrase * 9) % 70), 2))
                    if glide:
                        tracks["melodic_bass"][1].append(MidiCC(nb, 65, 127, 2))
                        tracks["melodic_bass"][1].append(MidiCC(nb + dur, 65, 0, 2))
            bass_sigs.append(tuple(sig))

            if sec.get("lead_on", True):
                lead_op = sec.get("lead_op", op if op in ("state", "answer", "invert_tail", "retro_bar2", "lift") else "state")
                for i, (step, deg_off, dur_s, vs, glide) in enumerate(evolve(lead, lead_op)):
                    cdeg = chords_here[int(step // 16)][0]
                    g_off, g_vel = groove[int(step) % 16]
                    nb = b0 + step * 0.25 + g_off
                    p = degree_to_midi(root, scale, cdeg + deg_off, octave=4)
                    place("lead_melody", nb, dur_s * 0.25 * 0.9, p, vs * g_vel * (82 + energy * 40), 4)
                    tracks["lead_melody"][1].append(MidiCC(nb, 74, int(50 + energy * 35 + (i * 9 + phrase * 5) % 35), 4))
                    tracks["lead_melody"][1].append(MidiCC(nb, 71, int(25 + (i * 7 + phrase * 6) % 45), 4))

            if sec.get("counter_on", False) and counter:
                for step, deg_off, dur_s, vs, glide in counter:
                    cdeg = chords_here[int(step // 16)][0]
                    nb = b0 + step * 0.25
                    p = degree_to_midi(root, scale, cdeg + deg_off, octave=5)
                    place("counter_melody", nb, dur_s * 0.25 * 0.88, p, vs * (72 + energy * 36), 5)
                if op == "gap_fill":
                    cdeg = chords_here[1][0]
                    for j, off in enumerate((28, 29, 30, 31)):
                        p = degree_to_midi(root, scale, cdeg + 4 + j, octave=5)
                        place("counter_melody", b0 + off * 0.25, 0.2, p, 80 + j * 6, 5)

            mode = sec.get("drum_mode", "none")
            if mode != "none":
                grid = DRUMS[mode]
                for k in range(2):
                    bar_no = cur + pair + k
                    bb = bar_no * 4.0
                    g = dict(grid)
                    if (bar_no - sec_start) % 8 == 7:
                        for s in range(12, 16):
                            g.pop(s, None)
                        g.update(FILLS[spec["lane_key"]])
                    if bar_no == sec_start and energy >= 0.8:
                        g[0] = list(g.get(0, [])) + [(49, 100)]
                    for s, hits in g.items():
                        g_off, g_vel = groove[s]
                        for note, v in hits:
                            place("drums", bb + s * 0.25 + g_off, 0.15, note, v * g_vel * (0.75 + energy * 0.25), 9)

            add_cc_curve(tracks["melodic_bass"][1], b0, 8.0, 11, 60 + phrase * 4, min(124, 90 + int(energy * 30)), steps=8, shape="sine", channel=2)
            add_cc_curve(tracks["lead_melody"][1], b0, 8.0, 1, 25 + (phrase % 3) * 15, min(124, 85 + int(energy * 30)), steps=8, shape="exp", channel=4)
            add_cc_curve(tracks["chords_pad"][1], b0, 8.0, 74, 35 + int(energy * 30), 70 + int(energy * 40), steps=8, shape="sine", channel=3)

        section_log.append({
            "name": sec["name"], "start_bar": sec_start, "bars": sec["bars"],
            "start_sec": round(sec_start * 4 * spb, 2), "end_sec": round((sec_start + sec["bars"]) * 4 * spb, 2),
            "motif": motif, "drum_mode": sec.get("drum_mode", "none"),
            "key": f"{sec.get('mod_root', spec['root'])} {scale}",
            "evolution": sorted(set(ops_seen), key=ops_seen.index),
        })
        cur += sec["bars"]

    os.makedirs(out_dir, exist_ok=True)
    mid = os.path.join(out_dir, f"{spec['id']}.mid")
    write_smf(mid, bpm, tracks)

    active = [s for s in bass_sigs if s]
    longest = run = 1 if active else 0
    for a, b in zip(active, active[1:]):
        run = run + 1 if a == b else 1
        longest = max(longest, run)
    unique_ratio = len(set(active)) / max(1, len(active))

    summary = {
        "id": spec["id"], "site_id": spec["site_id"], "title": spec["title"],
        "lane": spec["lane"], "inspiredBy": spec["inspiredBy"],
        "genre": spec["genre"], "bpm": bpm, "key": spec["key_label"],
        "structure_archetype": spec["structure"],
        "total_bars": cur, "duration_sec": round(cur * 4 * spb, 2),
        "recommended_engines": spec["engines"],
        "vocal_rule": "100% pure instrumental. No talk-formant or vowel-like bass.",
        "motifs_count": len(motifs_used),
        "repetition": {"active_2bar_bass_phrases": len(active), "unique_2bar_bass_phrases": len(set(active)),
                       "unique_ratio": round(unique_ratio, 2), "longest_identical_run": longest},
        "pauses": [dict(asdict(p), startSec=round(p.start_beat * spb, 2), endSec=round((p.start_beat + p.dur_beats) * spb, 2)) for p in pauses],
        "midi_file": mid,
        "track_stats": {k: {"notes": len(v[0]), "cc_events": len(v[1])} for k, v in tracks.items()},
        "sections": section_log,
        "channel_contract": {"drums": 9, "sub_bass": 1, "melodic_bass": 2, "chords_pad": 3, "lead_melody": 4, "counter_melody": 5},
    }
    with open(os.path.join(out_dir, f"{spec['id']}_blueprint.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary

def sections_iter(spec):
    return spec["sections"]

def M(*rows):
    out = []
    for r in rows:
        if len(r) == 4:
            out.append((*r, False))
        else:
            out.append(tuple(r))
    return out

def S(name, bars, energy, motif, drum, prog="main", **kw):
    d = {"name": name, "bars": bars, "energy": energy, "motif": motif, "drum_mode": drum, "prog": prog,
         "chords_on": True, "bass_on": True, "lead_on": True, "counter_on": False}
    d.update(kw)
    return d

def P(name, bar, off, dur, style):
    return {"name": name, "bar": bar, "beat_offset": off, "dur_beats": dur, "style": style}

# Motif banks. (step 0-31, degree offset from chord root, dur in 16ths, vel, glide)
FUNK_BASS = {
    "A": M((0, 0, 2, 1.0), (3, 0, 1, 0.85), (6, 1, 2, 0.95), (8, 2, 2, 0.92), (11, 4, 1, 1.0), (13, 3, 2, 0.9),
           (16, 0, 2, 1.0), (19, 7, 1, 0.98), (22, 5, 2, 0.92), (24, 4, 2, 0.95), (27, 2, 1, 0.88), (30, 1, 2, 0.95)),
    "B": M((0, 0, 1, 1.0), (2, 7, 1, 0.92), (4, 1, 2, 0.95), (7, 2, 1, 0.9), (10, 5, 2, 1.0), (13, 4, 2, 0.92),
           (16, 0, 1, 1.0), (18, 4, 1, 0.88), (20, 7, 2, 1.0), (23, 8, 1, 0.95), (26, 5, 2, 0.92), (29, 3, 3, 0.96)),
    "C": M((0, 0, 6, 0.9, True), (8, 4, 4, 0.88, True), (16, 0, 6, 0.9, True), (24, 2, 6, 0.92, True)),
    "D": M((0, 0, 2, 1.0), (3, 7, 1, 0.98), (5, 8, 1, 0.95), (8, 4, 2, 1.0), (11, 9, 1, 0.96), (14, 7, 2, 0.92),
           (16, 1, 2, 1.0), (19, 5, 1, 0.95), (22, 4, 2, 0.96), (24, 2, 1, 0.92), (26, 3, 1, 0.94), (29, 0, 3, 1.0)),
}
FUNK_LEAD = {
    "A": M((2, 0, 2, 0.85), (5, 2, 1, 0.9), (8, 4, 2, 0.95), (12, 1, 2, 0.88), (14, 0, 1, 0.85),
           (18, 0, 2, 0.9), (21, 3, 2, 0.92), (24, 5, 3, 0.98), (28, 4, 3, 0.9)),
    "B": M((0, 4, 1, 0.92), (2, 5, 1, 0.9), (4, 7, 2, 0.96), (8, 4, 2, 0.9), (11, 2, 2, 0.88),
           (16, 7, 2, 0.96), (19, 8, 2, 0.98), (22, 7, 2, 0.94), (26, 5, 4, 0.92)),
    "C": M((0, 2, 5, 0.8), (6, 3, 3, 0.82), (10, 5, 5, 0.9), (16, 4, 5, 0.88), (22, 2, 3, 0.84), (26, 1, 5, 0.86)),
    "D": M((0, 7, 1, 0.95), (2, 8, 1, 0.92), (4, 7, 2, 0.9), (7, 5, 2, 0.94), (10, 4, 2, 0.98), (13, 2, 2, 0.88),
           (16, 7, 2, 0.96), (19, 9, 2, 1.0), (22, 8, 2, 0.95), (25, 7, 2, 0.92), (28, 4, 3, 0.96)),
}
FUNK_CTR = {
    "A": M((12, 4, 1, 0.8), (28, 5, 1, 0.82), (30, 7, 2, 0.85)),
    "B": M((6, 7, 1, 0.8), (14, 9, 2, 0.84), (24, 4, 2, 0.8)),
    "D": M((6, 9, 1, 0.84), (12, 11, 2, 0.88), (20, 7, 2, 0.84), (30, 4, 2, 0.86)),
}

TRANCE_BASS = {
    "A": M(*[(s, 0 if s % 4 != 3 else 7, 1, 0.95 if s % 4 == 2 else 0.85) for s in range(32) if s % 4 != 0]),
    "B": M((2, 0, 2, 1.0), (6, 0, 2, 0.95), (10, 4, 2, 1.0), (14, 0, 2, 0.95),
           (18, 0, 2, 1.0), (22, 7, 2, 0.96), (26, 4, 2, 1.0), (30, 5, 2, 0.96)),
    "C": M((0, 0, 8, 0.85, True), (8, 5, 8, 0.88, True), (16, 0, 8, 0.85, True), (24, 4, 8, 0.9, True)),
    "D": M((1, 0, 1, 0.92), (2, 0, 1, 0.96), (3, 7, 1, 1.0), (5, 0, 1, 0.92), (6, 4, 1, 0.98), (7, 0, 1, 1.0),
           (9, 0, 1, 0.92), (10, 2, 1, 0.96), (11, 0, 1, 1.0), (13, 0, 1, 0.92), (14, 6, 1, 0.98), (15, 7, 1, 1.0),
           (17, 0, 1, 0.92), (18, 7, 1, 0.98), (19, 4, 1, 1.0), (21, 0, 1, 0.92), (22, 4, 1, 0.98), (23, 5, 1, 1.0),
           (25, 0, 1, 0.92), (26, 7, 1, 1.0), (27, 4, 1, 0.96), (29, 2, 1, 0.95), (30, 6, 1, 1.0), (31, 7, 1, 1.0)),
}
TRANCE_LEAD = {
    "A": M((0, 7, 3, 0.95), (3, 6, 3, 0.92), (6, 4, 2, 0.96), (8, 7, 4, 1.0), (12, 9, 4, 0.98),
           (16, 11, 3, 1.0), (19, 9, 3, 0.96), (22, 7, 2, 0.96), (24, 6, 4, 0.94), (28, 4, 4, 0.92)),
    "B": M((0, 9, 2, 0.98), (2, 11, 2, 1.0), (4, 9, 2, 0.96), (6, 7, 2, 0.96), (8, 6, 3, 0.98), (11, 7, 3, 1.0), (14, 4, 2, 0.95),
           (16, 7, 2, 0.98), (18, 9, 2, 1.0), (20, 11, 4, 1.0), (24, 12, 3, 1.0), (27, 11, 3, 0.98), (30, 9, 2, 0.96)),
    "C": M((0, 7, 4, 0.9), (4, 9, 4, 0.94), (8, 11, 4, 0.98), (12, 9, 4, 0.95),
           (16, 12, 6, 1.0), (22, 11, 2, 0.96), (24, 9, 8, 0.94)),
    "D": M((0, 11, 2, 1.0), (2, 12, 2, 1.0), (4, 14, 4, 1.0), (8, 11, 2, 0.98), (10, 9, 2, 0.98), (12, 7, 4, 1.0),
           (16, 9, 2, 1.0), (18, 11, 2, 1.0), (20, 12, 4, 1.0), (24, 11, 4, 0.98), (28, 9, 4, 0.96)),
}
TRANCE_CTR = {
    "A": M((0, 4, 2, 0.84), (4, 7, 2, 0.86), (8, 9, 2, 0.88), (12, 7, 2, 0.86), (16, 4, 2, 0.84), (20, 7, 2, 0.86), (24, 11, 4, 0.9)),
    "B": M((2, 7, 2, 0.84), (10, 9, 2, 0.88), (18, 11, 2, 0.9), (26, 7, 4, 0.86)),
    "D": M((0, 7, 2, 0.9), (4, 9, 2, 0.92), (8, 11, 2, 0.94), (12, 14, 4, 0.96), (16, 7, 2, 0.9), (20, 11, 2, 0.92), (24, 12, 6, 0.96)),
}

LIQ_BASS = {
    "A": M((0, 0, 5, 1.0, True), (6, 4, 2, 0.92, True), (10, 2, 4, 0.98, False), (14, 6, 2, 0.94, True),
           (16, 0, 4, 1.0, True), (22, 7, 2, 0.94, True), (26, 4, 4, 0.96, True), (30, 3, 2, 0.92)),
    "B": M((0, 0, 3, 1.0), (4, 7, 2, 0.96, True), (7, 4, 3, 0.94, True), (10, 2, 3, 1.0), (14, 1, 2, 0.96, True),
           (16, 0, 3, 1.0), (19, 2, 3, 0.95, True), (23, 4, 3, 0.98), (26, 5, 3, 0.96, True), (30, 7, 2, 0.94, True)),
    "C": M((0, 0, 8, 0.86, True), (8, 5, 8, 0.9, True), (16, 0, 8, 0.86, True), (24, 3, 8, 0.9, True)),
    "D": M((0, 0, 3, 1.0, True), (3, 2, 3, 0.98, True), (6, 4, 2, 1.0), (10, 7, 3, 1.0, True), (13, 5, 3, 0.96, True),
           (16, 0, 4, 1.0, True), (20, 4, 2, 0.96), (23, 7, 3, 1.0, True), (26, 8, 3, 0.98, True), (30, 6, 2, 0.94)),
}
LIQ_LEAD = {
    "A": M((0, 4, 3, 0.88), (4, 6, 3, 0.92), (8, 7, 4, 0.95), (12, 4, 4, 0.88),
           (16, 7, 3, 0.92), (20, 9, 3, 0.96), (24, 7, 4, 0.92), (28, 6, 4, 0.9)),
    "B": M((0, 7, 2, 0.96), (3, 6, 2, 0.92), (6, 4, 3, 0.98), (10, 2, 3, 0.95), (14, 4, 2, 0.92),
           (16, 9, 3, 0.98), (20, 7, 3, 0.94), (24, 6, 4, 0.92), (28, 4, 4, 0.9)),
    "C": M((0, 9, 4, 0.9), (6, 7, 4, 0.92), (10, 4, 6, 0.88), (16, 11, 4, 0.94), (22, 9, 4, 0.92), (26, 7, 6, 0.9)),
    "D": M((0, 7, 2, 1.0), (2, 9, 2, 1.0), (5, 11, 3, 1.0), (8, 9, 2, 0.95), (10, 7, 3, 0.98), (14, 6, 2, 0.95),
           (16, 11, 3, 1.0), (20, 12, 3, 1.0), (24, 11, 4, 0.98), (28, 9, 4, 0.96)),
}
LIQ_CTR = {
    "A": M((2, 9, 2, 0.78), (11, 7, 3, 0.84), (18, 11, 2, 0.8), (27, 9, 3, 0.84)),
    "B": M((8, 11, 2, 0.8), (24, 9, 4, 0.84)),
    "D": M((0, 4, 2, 0.82), (6, 7, 2, 0.88), (12, 11, 4, 0.9), (16, 7, 2, 0.84), (22, 9, 2, 0.88), (28, 12, 4, 0.92)),
}

def song(**kw):
    return kw

SPECS = [
    song(id="v5_01_chrome_slap", site_id="v5-01", title="Chrome Slap", lane="Cyber-Funk", lane_key="funk", inspiredBy="v3-01",
         genre="FM Cyber-Funk × Disco Slap-Bass", bpm=112, root="E", scale="natural_minor", key_label="E minor", groove="funk_16",
         structure="Bass-only opener → Disco-break groove → Fakeout → Octave-jump finale",
         engines=["Dexed 6-op FM slap bass", "FluidSynth clavinet (GM 7)", "Surge XT FM lead"],
         progressions={"main": [(0, "min9"), (0, "min9"), (3, "min7"), (6, "maj7")], "lift": [(5, "maj7"), (6, "maj7"), (0, "min9"), (3, "dom7")]},
         bass_motifs=FUNK_BASS, lead_motifs=FUNK_LEAD, counter_motifs=FUNK_CTR,
         sections=[
            S("bass_only_opener", 4, 0.7, "A", "none", chords_on=False, lead_on=False),
            S("funk_groove", 8, 0.85, "A", "funk_a", chord_rhythm="stab"),
            S("disco_break", 8, 0.92, "B", "funk_disco", chord_rhythm="stab", counter_on=True),
            S("clav_breakdown", 8, 0.45, "C", "perc_only", prog="lift", bass_on=False),
            S("fakeout_tease", 4, 0.75, "A", "funk_halftime", chords_on=False, lead_on=False),
            S("octave_jump_finale", 16, 1.0, "D", "funk_double", prog="lift", chord_rhythm="stab", counter_on=True, ops=["octave_pop", "answer", "lift", "gap_fill"]),
            S("outro", 8, 0.5, "B", "funk_a", lead_on=False),
         ],
         pauses=[P("opener_cut", 3, 3.0, 1.0, "vacuum_pre_drop"), P("disco_pocket", 15, 2.0, 2.0, "mid_drop_pocket"),
                 P("pre_fakeout_silence", 27, 2.0, 2.0, "vacuum_pre_drop"), P("fakeout_slam", 31, 1.5, 2.5, "fakeout_stop"),
                 P("finale_pocket", 39, 2.5, 1.5, "mid_drop_pocket")]),
    song(id="v5_02_static_groove", site_id="v5-02", title="Static Groove", lane="Cyber-Funk", lane_key="funk", inspiredBy="v3-01",
         genre="Phase-Distortion Cyber-Funk × Brass Stabs", bpm=104, root="C", scale="phrygian", key_label="C Phrygian", groove="funk_16",
         structure="Stop-start funk → Half-time pocket → Double-time closer",
         engines=["Odin2 phase-distortion bass", "Surge XT brass stabs", "FluidSynth muted guitar (GM 28)"],
         progressions={"main": [(0, "min7"), (1, "bII"), (0, "min7"), (6, "maj7")], "half": [(5, "maj7"), (1, "bII"), (3, "min7"), (4, "sus4")]},
         bass_motifs=FUNK_BASS, lead_motifs=FUNK_LEAD, counter_motifs=FUNK_CTR,
         sections=[
            S("stop_start_intro", 8, 0.7, "B", "funk_a", chord_rhythm="stab", ops=["state", "gap_fill"]),
            S("brass_funk_drop", 12, 0.95, "A", "funk_a", chord_rhythm="stab", counter_on=True),
            S("halftime_pocket", 8, 0.6, "C", "funk_halftime", prog="half", counter_on=True),
            S("double_time_closer", 16, 1.0, "D", "funk_double", prog="main", chord_rhythm="stab", counter_on=True, ops=["answer", "octave_pop", "retro_bar2", "gap_fill"]),
            S("phrygian_outro", 8, 0.5, "B", "perc_only", bass_on=True),
         ],
         pauses=[P("stop_start_1", 3, 2.0, 2.0, "mid_drop_pocket"), P("stop_start_2", 7, 1.0, 3.0, "vacuum_pre_drop"),
                 P("halftime_breath", 19, 2.0, 2.0, "vacuum_pre_drop"), P("closer_slam", 27, 2.0, 2.0, "fakeout_stop"),
                 P("closer_pocket", 35, 2.0, 2.0, "mid_drop_pocket")]),
    song(id="v5_03_circuit_breaker", site_id="v5-03", title="Circuit Breaker", lane="Cyber-Funk", lane_key="funk", inspiredBy="v3-01",
         genre="Modal Pluck × Wavefolded Slap-Bass", bpm=118, root="G", scale="dorian", key_label="G Dorian", groove="funk_16",
         structure="Three-act build → Drumless bridge → Wavefold climax",
         engines=["Csound modal plucks", "Surge XT wavefolded slap bass", "FluidSynth electric piano (GM 4)"],
         progressions={"main": [(0, "min9"), (3, "dom7"), (0, "min9"), (6, "maj7")], "bridge": [(5, "min7"), (2, "maj7"), (3, "dom7"), (4, "min7")]},
         bass_motifs=FUNK_BASS, lead_motifs=FUNK_LEAD, counter_motifs=FUNK_CTR,
         sections=[
            S("act1_pluck_seed", 8, 0.5, "C", "perc_only", bass_on=False, chord_rhythm="arp"),
            S("act2_slap_lock", 12, 0.85, "A", "funk_disco", chord_rhythm="stab"),
            S("drumless_bridge", 8, 0.4, "C", "none", prog="bridge", counter_on=True),
            S("act3_wavefold_climax", 16, 1.0, "D", "funk_double", chord_rhythm="stab", counter_on=True, ops=["lift", "answer", "octave_pop", "gap_fill"]),
            S("dorian_release", 8, 0.75, "B", "funk_a", prog="bridge", chord_rhythm="arp"),
            S("outro", 4, 0.4, "C", "none", bass_on=False),
         ],
         pauses=[P("act1_to_2", 7, 2.0, 2.0, "vacuum_pre_drop"), P("act2_pocket", 15, 2.5, 1.5, "mid_drop_pocket"),
                 P("bridge_silence", 27, 1.0, 3.0, "vacuum_pre_drop"), P("climax_fakeout", 39, 2.0, 2.0, "fakeout_stop")]),
    song(id="v5_04_aurelia", site_id="v5-04", title="Aurelia", lane="Hyper-Trance", lane_key="trance", inspiredBy="rave-3",
         genre="Hyper-Trance × Hardstyle Festival Anthem", bpm=150, root="F#", scale="natural_minor", key_label="F# minor → G# minor", groove="trance_tight",
         structure="Gated arp intro → Dead-silence pause → Festival drop → +2 st key lift",
         engines=["Odin2 supersaws", "FluidSynth strings (GM 48)", "Hardstyle-style kick"],
         progressions={"main": [(0, "min7"), (5, "maj7"), (2, "maj7"), (6, "sus4")], "anthem": [(5, "maj7"), (6, "sus4"), (0, "min9"), (2, "maj7")]},
         bass_motifs=TRANCE_BASS, lead_motifs=TRANCE_LEAD, counter_motifs=TRANCE_CTR,
         sections=[
            S("gated_arp_intro", 16, 0.5, "A", "trance_break", bass_on=False, chord_rhythm="arp"),
            S("festival_drop_1", 16, 1.0, "B", "trance_hardstyle", counter_on=True),
            S("strings_breakdown", 16, 0.45, "C", "none", prog="anthem", bass_on=False),
            S("key_lift_drop_2", 16, 1.0, "D", "trance_hardstyle", prog="anthem", mod_root="G#", counter_on=True, ops=["lift", "answer", "invert_tail", "gap_fill"]),
            S("afterglow", 8, 0.5, "A", "trance_drive", mod_root="G#", lead_on=False),
         ],
         pauses=[P("dead_silence_drop1", 15, 0.0, 4.0, "vacuum_pre_drop"), P("drop1_pocket", 23, 2.0, 2.0, "mid_drop_pocket"),
                 P("key_lift_silence", 47, 1.0, 3.0, "vacuum_pre_drop"), P("drop2_fakeout", 55, 2.0, 2.0, "fakeout_stop")]),
    song(id="v5_05_solar_flare", site_id="v5-05", title="Solar Flare", lane="Hyper-Trance", lane_key="trance", inspiredBy="rave-3",
         genre="Gated Trance Lead × Rolling Offbeat Bass", bpm=148, root="A", scale="natural_minor", key_label="A minor", groove="trance_tight",
         structure="Rolling groove → Long euphoric breakdown → Reverse-swell into silence → Final drop",
         engines=["Surge XT gated trance lead", "Surge XT offbeat bass", "FluidSynth choir pad (GM 52)"],
         progressions={"main": [(0, "min9"), (6, "maj7"), (5, "maj7"), (4, "sus4")], "euphoria": [(5, "maj9"), (2, "maj7"), (6, "add9"), (0, "min9")]},
         bass_motifs=TRANCE_BASS, lead_motifs=TRANCE_LEAD, counter_motifs=TRANCE_CTR,
         sections=[
            S("rolling_groove", 16, 0.85, "B", "trance_drive", chord_rhythm="stab"),
            S("lead_entry_drop", 16, 0.95, "A", "trance_drive", counter_on=True),
            S("long_euphoric_breakdown", 24, 0.45, "C", "none", prog="euphoria", ops=["state", "lift", "invert_tail", "answer"]),
            S("reverse_swell_final_drop", 16, 1.0, "D", "trance_hardstyle", prog="euphoria", counter_on=True, ops=["state", "lift", "retro_bar2", "gap_fill"]),
            S("outro", 8, 0.55, "B", "trance_drive", lead_on=False),
         ],
         pauses=[P("groove_pocket", 7, 2.0, 2.0, "mid_drop_pocket"), P("lead_drop_cut", 15, 1.5, 2.5, "vacuum_pre_drop"),
                 P("breakdown_breath", 43, 2.0, 2.0, "mid_drop_pocket"), P("post_swell_silence", 55, 1.0, 3.0, "vacuum_pre_drop")]),
    song(id="v5_06_midnight_ascent", site_id="v5-06", title="Midnight Ascent", lane="Hyper-Trance", lane_key="trance", inspiredBy="rave-3",
         genre="FM Bell Trance × Progressive Ascent", bpm=152, root="B", scale="natural_minor", key_label="B minor → D major", groove="trance_tight",
         structure="Three-act progressive climb → D major finale",
         engines=["Dexed FM bells", "Surge XT trance bass", "FluidSynth synth strings (GM 50)"],
         progressions={"main": [(0, "min7"), (5, "maj7"), (3, "min7"), (6, "maj7")], "major": [(0, "maj9"), (4, "add9"), (5, "min7"), (3, "maj7")]},
         bass_motifs=TRANCE_BASS, lead_motifs=TRANCE_LEAD, counter_motifs=TRANCE_CTR,
         sections=[
            S("act1_bells", 16, 0.45, "C", "trance_break", bass_on=False, chord_rhythm="arp"),
            S("act2_climb", 16, 0.8, "A", "trance_drive", counter_on=True),
            S("act2_peak", 16, 0.92, "B", "trance_drive", counter_on=True, ops=["answer", "octave_pop", "lift", "gap_fill"]),
            S("suspended_bridge", 8, 0.5, "C", "none", bass_on=False),
            S("act3_d_major_finale", 16, 1.0, "D", "trance_hardstyle", prog="major", mod_root="D", mod_scale="major", counter_on=True, ops=["lift", "state", "invert_tail", "gap_fill"]),
            S("descent_outro", 8, 0.5, "A", "trance_break", mod_root="D", mod_scale="major", prog="major"),
         ],
         pauses=[P("act1_cut", 15, 2.0, 2.0, "vacuum_pre_drop"), P("climb_pocket", 31, 2.0, 2.0, "fakeout_stop"),
                 P("finale_silence", 55, 0.5, 3.5, "vacuum_pre_drop"), P("finale_pocket", 63, 2.0, 2.0, "mid_drop_pocket")]),
    song(id="v5_07_ivory_current", site_id="v5-07", title="Ivory Current", lane="Piano Liquid DnB", lane_key="liquid", inspiredBy="v3-02",
         genre="Grand Piano × Liquid Melodic DnB", bpm=172, root="B", scale="natural_minor", key_label="B minor → D major", groove="liquid_shuffle",
         structure="Solo piano → Rolling breaks → Inverted piano breakdown → D major last drop",
         engines=["FluidSynth grand piano (GM 0)", "Surge XT liquid Reese", "Liquid break kit"],
         progressions={"main": [(0, "min9"), (5, "maj7"), (2, "maj7"), (6, "add9")], "major": [(0, "maj9"), (3, "maj7"), (4, "add9"), (5, "min7")]},
         bass_motifs=LIQ_BASS, lead_motifs=LIQ_LEAD, counter_motifs=LIQ_CTR,
         sections=[
            S("solo_piano", 16, 0.35, "A", "none", bass_on=False),
            S("rolling_breaks_drop_1", 32, 0.95, "B", "liquid_roll", counter_on=True),
            S("inverted_piano_breakdown", 16, 0.4, "C", "perc_only", bass_on=False, ops=["invert_tail", "retro_bar2", "invert_tail", "state"]),
            S("d_major_drop_2", 32, 1.0, "D", "liquid_amen", prog="major", mod_root="D", mod_scale="major", counter_on=True, ops=["state", "lift", "answer", "gap_fill"]),
            S("piano_resolve", 8, 0.35, "A", "none", prog="major", mod_root="D", mod_scale="major", bass_on=False),
         ],
         pauses=[P("piano_to_drop", 15, 1.0, 3.0, "vacuum_pre_drop"), P("drop1_pocket", 31, 2.0, 2.0, "mid_drop_pocket"),
                 P("d_major_silence", 63, 1.0, 3.0, "vacuum_pre_drop"), P("drop2_fakeout", 79, 2.0, 2.0, "fakeout_stop")]),
    song(id="v5_08_glass_harbor", site_id="v5-08", title="Glass Harbor", lane="Piano Liquid DnB", lane_key="liquid", inspiredBy="v3-02",
         genre="Rhodes & Piano × Warm Sub Liquid DnB", bpm=170, root="D", scale="dorian", key_label="D Dorian", groove="liquid_shuffle",
         structure="Rhodes groove → Piano-led drop → Inverted breakdown → Second drop with counter-melody",
         engines=["FluidSynth Rhodes (GM 4) + piano (GM 0)", "Odin2 warm sub", "Surge XT soft pad"],
         progressions={"main": [(0, "min9"), (3, "dom7"), (6, "maj7"), (2, "maj7")], "deep": [(5, "min7"), (1, "min7"), (4, "min7"), (0, "min9")]},
         bass_motifs=LIQ_BASS, lead_motifs=LIQ_LEAD, counter_motifs=LIQ_CTR,
         sections=[
            S("rhodes_groove_intro", 16, 0.5, "A", "liquid_half", lead_on=False),
            S("piano_drop_1", 32, 0.92, "B", "liquid_roll", counter_on=True),
            S("inverted_breakdown", 16, 0.4, "A", "none", prog="deep", bass_on=False, ops=["invert_tail", "invert_tail", "retro_bar2", "state"]),
            S("counter_drop_2", 24, 1.0, "D", "liquid_amen", counter_on=True, ops=["answer", "lift", "octave_pop", "gap_fill"]),
            S("harbor_outro", 8, 0.4, "C", "perc_only", bass_on=False),
         ],
         pauses=[P("intro_cut", 15, 2.0, 2.0, "vacuum_pre_drop"), P("drop1_pocket", 31, 2.0, 2.0, "mid_drop_pocket"),
                 P("breakdown_silence", 63, 1.0, 3.0, "vacuum_pre_drop"), P("drop2_tape", 75, 2.0, 2.0, "tape_stop")]),
    song(id="v5_09_lantern_breaks", site_id="v5-09", title="Lantern Breaks", lane="Piano Liquid DnB", lane_key="liquid", inspiredBy="v3-02",
         genre="Granular Piano × Reese Liquid DnB", bpm=174, root="C#", scale="natural_minor", key_label="C# minor", groove="liquid_shuffle",
         structure="Granular piano intro → Full-speed breaks → Half-time middle → Full-speed return",
         engines=["FluidSynth piano (GM 0)", "Csound granular piano textures", "Surge XT Reese"],
         progressions={"main": [(0, "min9"), (5, "maj7"), (3, "min7"), (4, "sus4")], "half": [(5, "maj9"), (6, "add9"), (0, "min9"), (2, "maj7")]},
         bass_motifs=LIQ_BASS, lead_motifs=LIQ_LEAD, counter_motifs=LIQ_CTR,
         sections=[
            S("granular_piano_intro", 16, 0.35, "C", "none", bass_on=False),
            S("full_speed_drop_1", 32, 0.95, "A", "liquid_amen", counter_on=True),
            S("halftime_middle", 16, 0.7, "C", "liquid_half", prog="half", counter_on=True),
            S("full_speed_return", 32, 1.0, "D", "liquid_roll", prog="half", counter_on=True, ops=["lift", "answer", "invert_tail", "gap_fill"]),
            S("lantern_outro", 8, 0.35, "C", "none", bass_on=False),
         ],
         pauses=[P("intro_silence", 15, 1.0, 3.0, "vacuum_pre_drop"), P("drop1_pocket", 31, 2.0, 2.0, "mid_drop_pocket"),
                 P("halftime_entry", 47, 2.0, 2.0, "fakeout_stop"), P("return_vacuum", 63, 1.0, 3.0, "vacuum_pre_drop"),
                 P("return_pocket", 79, 2.0, 2.0, "mid_drop_pocket")]),
]

# Volt Funk revision: keep signature D Phrygian slap at 108 BPM.
VOLT = song(id="v5_00_volt_funk_protocol_r2", site_id="v3-01", title="Volt Funk Protocol", lane="Cyber-Funk", lane_key="funk", inspiredBy="v3-01",
         genre="FM Cyber-Funk × Midtempo Slap-Bass (revision 2)", bpm=108, root="D", scale="phrygian", key_label="D Phrygian → D Dorian", groove="funk_16",
         structure="Signature slap tease → Evolving funk drop → Clav stop-start → Glassy breakdown → Half-time slap → Dorian octave finale",
         engines=["Surge XT FM Slap (patches_factory/Basses/FM Slap.fxp), no talk-formant", "FluidSynth clavinet (GM 7)", "FluidSynth brass section (GM 61)"],
         progressions={"main": [(0, "min7"), (1, "bII"), (0, "min7"), (6, "maj7")], "glass": [(5, "maj7"), (2, "maj7"), (3, "min7"), (4, "sus4")],
                       "dorian": [(0, "min9"), (3, "dom7"), (6, "maj7"), (0, "min9")]},
         bass_motifs=FUNK_BASS, lead_motifs=FUNK_LEAD, counter_motifs=FUNK_CTR,
         sections=[
            S("signature_slap_tease", 2, 0.7, "A", "none", chords_on=False, lead_on=False),
            S("funk_drop_1a", 8, 0.9, "A", "funk_a", chord_rhythm="stab", counter_on=True, ops=["answer", "octave_pop"]),
            S("funk_drop_1b_brass", 8, 0.95, "B", "funk_disco", chord_rhythm="stab", counter_on=True, ops=["answer", "octave_pop"]),
            S("clav_stop_start", 8, 0.7, "C", "funk_a", prog="glass", chord_rhythm="stab", ops=["gap_fill", "retro_bar2"]),
            S("glassy_breakdown", 8, 0.4, "C", "none", prog="glass", bass_on=False, counter_on=True, ops=["invert_tail", "lift"]),
            S("halftime_slap", 8, 0.8, "B", "funk_halftime", chord_rhythm="stab", counter_on=True),
            S("dorian_octave_finale", 16, 1.0, "D", "funk_double", prog="dorian", mod_scale="dorian", chord_rhythm="stab", counter_on=True, ops=["octave_pop", "lift", "answer", "gap_fill"]),
            S("signature_outro", 6, 0.5, "A", "funk_a", lead_on=False),
         ],
         pauses=[P("tease_vacuum", 1, 3.0, 1.0, "vacuum_pre_drop"), P("drop1_pocket", 9, 2.0, 2.0, "mid_drop_pocket"),
                 P("stop_start_cut", 17, 2.0, 2.0, "fakeout_stop"), P("breakdown_silence", 33, 1.0, 3.0, "vacuum_pre_drop"),
                 P("finale_slam", 41, 2.0, 2.0, "vacuum_pre_drop")])

if __name__ == "__main__":
    out = os.path.dirname(os.path.abspath(__file__))
    manifest = [compile_song(s, out) for s in SPECS + [VOLT]]
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    for m in manifest:
        r = m["repetition"]
        print(f"{m['site_id']} {m['title']:<22} {m['lane']:<17} {m['bpm']} {m['key']:<24} {m['duration_sec']:6.1f}s motifs={m['motifs_count']} pauses={len(m['pauses'])} unique2bar={r['unique_2bar_bass_phrases']}/{r['active_2bar_bass_phrases']} longestRun={r['longest_identical_run']}")

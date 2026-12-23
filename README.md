# Keystone Sound Lab — Rave Engine v4

Production pipeline for the multi-bot DAW team: compose, render, QA, and publish club-grade instrumentals without one-off scripts.

Live catalog: [lukevincent25.github.io/keystone-sound-lab](https://lukevincent25.github.io/keystone-sound-lab/)

## Layout

| Path | Role |
| --- | --- |
| `theory/` | Authoritative MIDI/CC blueprint generator (`rave_theory_engine.py`) and compiler |
| `engine/` | Multi-engine synth/sampler renderer + club mastering |
| `qa/` | Automated producer audit gate (`python3 -m qa.audit`) |
| `site/` | Idempotent publisher for `index.html` + `rave-rnd-v4/` |
| `tests/` | pytest suite for compile, smoke render, QA, and publish integrity |
| `rave-swarm-v1/`, `keystone-v3/` | Existing catalog audio (unchanged) |

## Creative rules

Luke's taste profile is encoded as hard constraints:

- Distinct synth architecture per track (never one shared template)
- Continuous mid-melody CC modulation (`CC74` cutoff, `CC71` resonance, `CC1` morph, `CC11` drive, `CC65` portamento)
- 3–5 real silence / fakeout / tape-stop pauses
- 100% pure instrumental by default
- Laser-mono sub, wide highs, club loudness, zero clipping

## MIDI / CC contract

The theory engine writes Type-1 Standard MIDI plus `*_blueprint.json`:

| Track | MIDI channel | Role |
| --- | --- | --- |
| `drums` | 10 | Genre drum maps |
| `sub_bass` | 2 | Root-locked mono sub |
| `melodic_bass` | 3 | Syncopated melodic bass + portamento |
| `chords_pad` | 4 | Voice-led chords / pads |
| `lead_melody` | 5 | Evolving lead |
| `counter_melody` | 6 | Call-and-response |

## Sound-world rigs

1. `acid_techno` — screaming 303, 909 rumble-kick, industrial metal
2. `jumpup_dnb` — FM/wavetable foghorn + neuro bass + DnB kit
3. `color_bass` — harp/piano SF2 + comb growls + supersaw chords
4. `tech_house` — 4-op FM bass, organ/brass stabs, 909/Latin perc
5. `jungle_reese` — sliced breaks, sub-kick, pads, sliding Reese
6. `hyper_trance` — rolling psy-bass, supersaw anthem, bells

External hosts are auto-detected and used when present: `fluidsynth` + SF2, `csound`, `sclang`, `pedalboard` (VST3/LV2), `ffmpeg`. Every rig also has a high-resolution internal DSP fallback.

## Commands

```bash
pip install -r requirements.txt

# Compile MIDI + CC blueprints
python3 -m theory

# Detect engines
python3 -m engine --detect

# Render one blueprint
python3 -m engine --blueprint daw-tracks/rave-blueprints/rave_bp_01_hard_techno_blueprint.json --out /tmp/cathode.wav --mp3 /tmp/cathode.mp3

# Render the full v4 catalog
python3 -m engine --all

# QA gate
python3 -m qa.audit rave-rnd-v4/

# Publish verified MP3s into the site (dry-run first)
python3 site/publish.py daw-tracks/publish_manifest.json --dry-run
python3 site/publish.py daw-tracks/publish_manifest.json

# Tests
pytest -q
```

## QA gate

`python3 -m qa.audit` enforces:

- Integrated loudness `-10.5` to `-7.5` LUFS
- True peak `<= -0.8 dBTP`
- Zero clipped samples
- Sub correlation `>= 0.94` below 115 Hz
- High-band stereo width `>= 0.30` above 200 Hz
- At least 3 silence pauses (`>= 0.4s`, `>= 12 dB` dips)
- Mid-melody spectral evolution `>= 180 Hz / 2s`
- Cross-track timbral distinctness

## Site publisher

`python3 site/publish.py <manifest.json>` copies verified MP3s into `rave-rnd-v4/` and updates `TRACKS`, `COLLECTIONS`, `COLLECTION_NAME`, and the header count. The publisher lives in `site/` as requested; it is invoked as a script because Python's standard library already owns the `site` module name. It refuses to write if legacy IDs (`rave-1..4`, `v3-01..08`), star ratings, the voice-prompt recorder, the five visualizers, or the GitHub PR #1 live feedback pipe would be lost.

## Bot collaboration

- **Music Theory & Groove** — edit `theory/rave_theory_engine.py` / `theory/catalog.py`
- **Audio & Synth Engine** — add or revise rigs in `engine/rigs.py`
- **AI Producer** — tighten `qa/audit.py`
- **DAW UI & UX** — `index.html` visualizers, collections, mobile transport

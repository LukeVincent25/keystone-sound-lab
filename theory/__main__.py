"""python3 -m theory.compile  |  python3 -m theory"""

from theory.compile import DEFAULT_OUT, compile_all


def main() -> None:
    manifest = compile_all(DEFAULT_OUT)
    for item in manifest:
        notes = sum(v["notes"] for v in item["track_stats"].values())
        ccs = sum(v["cc_events"] for v in item["track_stats"].values())
        print(
            f"[OK] {item['id']} | {item['title']} | {item['bpm']} BPM | "
            f"rig={item['rig']} | pauses={len(item['pauses'])} | notes={notes} | cc={ccs}"
        )
    print(f"Wrote {len(manifest)} blueprints to {DEFAULT_OUT}")


if __name__ == "__main__":
    main()

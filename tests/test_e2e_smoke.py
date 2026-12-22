import json
import os
import shutil

from engine.render import render_blueprint
from qa.audit import analyze_track
from conftest import load_publish_module

publish = load_publish_module().publish
from theory.compile import compile_all

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_end_to_end_smoke_render_audit_and_dry_publish(tmp_path):
    bp_dir = tmp_path / "bp"
    manifest = compile_all(str(bp_dir), spec_ids=["rave_bp_01_hard_techno"])
    item = manifest[0]
    wav = tmp_path / "smoke.wav"
    mp3 = tmp_path / "smoke.mp3"
    info = render_blueprint(
        os.path.join(bp_dir, "rave_bp_01_hard_techno_blueprint.json"),
        str(wav),
        str(mp3),
        preview_sec=8.0,
    )
    assert os.path.isfile(mp3)
    audit = analyze_track(str(mp3))
    assert audit["durSec"] >= 7.0
    assert audit["clipped"] == 0
    # Dry-run publish using the smoke mp3 and a copied index.
    item = dict(item)
    item["mp3"] = str(mp3)
    item["lufs"] = audit["lufs"] if audit["lufs"] is not None else -10.0
    item["duration_sec"] = audit["durSec"]
    man = tmp_path / "publish.json"
    man.write_text(json.dumps({"tracks": [item], "audioDir": str(tmp_path)}), encoding="utf-8")
    index_copy = tmp_path / "index.html"
    shutil.copy(os.path.join(ROOT, "index.html"), index_copy)
    result = publish(str(man), dry_run=True, index_path=str(index_copy))
    assert result["dryRun"] is True
    assert result["hooksOk"] is True
    assert info["rig"] == "acid_techno"

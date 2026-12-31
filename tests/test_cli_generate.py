"""CLI generate tests."""

from __future__ import annotations

import json
from pathlib import Path

from support import run_askt


def test_generate_auto_extract(clean_askt: Path) -> None:
    assert not (clean_askt / ".askt" / "extract.json").exists()
    result = run_askt("generate", str(clean_askt))
    assert result.returncode == 0, result.stderr
    assert (clean_askt / ".askt" / "extract.json").is_file()
    gen = json.loads((clean_askt / ".askt" / "generate.json").read_text())
    assert gen["candidates"]
    assert all(c.get("intent_ids") for c in gen["candidates"])
    assert "script_checkable" in gen["counts"]
    assert "live_agent" in gen["counts"]


def test_generate_reuse_vs_refresh(clean_askt: Path) -> None:
    first = run_askt("extract", str(clean_askt))
    assert first.returncode == 0
    extract_path = clean_askt / ".askt" / "extract.json"
    before = extract_path.read_text()

    reuse = run_askt("generate", str(clean_askt))
    assert reuse.returncode == 0, reuse.stderr
    assert extract_path.read_text() == before

    # touch content change then refresh should rewrite
    skill_doc = clean_askt / "SKILL.md"
    skill_doc.write_text(skill_doc.read_text() + "\n- Extra CLI flag for output path\n", encoding="utf-8")
    refresh = run_askt("generate", str(clean_askt), "--refresh")
    assert refresh.returncode == 0, refresh.stderr
    after = extract_path.read_text()
    assert after != before


def test_generate_dual_class_on_mixed_fixture(clean_askt: Path) -> None:
    result = run_askt("generate", str(clean_askt))
    assert result.returncode == 0, result.stderr
    gen = json.loads((clean_askt / ".askt" / "generate.json").read_text())
    classes = {c["class"] for c in gen["candidates"]}
    # youtube fixture is script-heavy; expect script-checkable at minimum
    assert "script-checkable" in classes
    assert gen["counts"]["script_checkable"] >= 1


def test_generate_summarizer_live(clean_summarizer: Path) -> None:
    result = run_askt("generate", str(clean_summarizer))
    assert result.returncode == 0, result.stderr
    gen = json.loads((clean_summarizer / ".askt" / "generate.json").read_text())
    classes = {c["class"] for c in gen["candidates"]}
    assert "live-agent" in classes


def test_generate_stable_ids(clean_askt: Path) -> None:
    r1 = run_askt("generate", str(clean_askt))
    assert r1.returncode == 0
    c1 = json.loads((clean_askt / ".askt" / "generate.json").read_text())["candidates"]
    # delete generate only; reuse extract
    (clean_askt / ".askt" / "generate.json").unlink()
    r2 = run_askt("generate", str(clean_askt))
    assert r2.returncode == 0
    c2 = json.loads((clean_askt / ".askt" / "generate.json").read_text())["candidates"]
    assert [c["id"] for c in c1] == [c["id"] for c in c2]


def test_generate_exclude_triggers_reextract(clean_summarizer: Path) -> None:
    (clean_summarizer / "skill-card.md").write_text(
        "Always export catalog metadata to YAML.\n", encoding="utf-8"
    )
    first = run_askt("extract", str(clean_summarizer))
    assert first.returncode == 0, first.stderr
    before = json.loads((clean_summarizer / ".askt" / "extract.json").read_text())
    assert "skill-card.md" in {span["file"] for span in before["intent_pipeline"]["text"]}

    gen_res = run_askt("generate", str(clean_summarizer), "--exclude", "skill-card.md")
    assert gen_res.returncode == 0, gen_res.stderr
    after = json.loads((clean_summarizer / ".askt" / "extract.json").read_text())
    assert "skill-card.md" not in {span["file"] for span in after["intent_pipeline"]["text"]}
    gen = json.loads((clean_summarizer / ".askt" / "generate.json").read_text())
    assert gen["candidates"]


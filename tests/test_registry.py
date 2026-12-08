"""Engine registry tests."""

from __future__ import annotations

import pytest

from askt.cli import main
from askt.extract import registry as extract_registry
from askt.generate import registry as generate_registry
from support import run_askt


def test_extract_defaults() -> None:
    extract_registry._REGISTRY.clear()
    extract_registry._DEFAULT = None
    engines = extract_registry.list_engines()
    names = {e.name for e in engines}
    assert "deterministic" in names
    assert "llm" in names
    assert extract_registry.get(None).name == "deterministic"
    assert extract_registry.get("llm").requires_llm is True


def test_generate_defaults() -> None:
    generate_registry._REGISTRY.clear()
    generate_registry._DEFAULT = None
    assert generate_registry.get(None).name == "deterministic"
    with pytest.raises(KeyError):
        generate_registry.get("nope")


def test_list_engines_cli() -> None:
    result = run_askt("extract", "--list-engines")
    assert result.returncode == 0
    assert "deterministic" in result.stdout
    result = run_askt("generate", "--list-engines")
    assert result.returncode == 0
    assert "deterministic" in result.stdout


def test_unknown_engine(clean_askt, capsys) -> None:
    code = main(["extract", str(clean_askt), "--extractor", "no-such-engine"])
    err = capsys.readouterr().err
    assert code != 0
    assert "Unknown" in err or "known" in err.lower() or "no-such" in err.lower()


def test_select_deterministic_by_name(clean_askt) -> None:
    result = run_askt("extract", str(clean_askt), "--extractor", "deterministic")
    assert result.returncode == 0, result.stderr

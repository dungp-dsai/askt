"""Shared pytest fixtures."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from support import FIXTURES

_LLM_ENV_KEYS = (
    "ASKT_LLM_BASE_URL",
    "ASKT_LLM_API_KEY",
    "ASKT_LLM_MODEL",
    "ASKT_LLM_PRIVACY_ACK",
    "OPENAI_API_KEY",
    "OPENAI_BASE_URL",
    "OPENAI_MODEL",
    "OPENAI_API_BASE",
)


@pytest.fixture
def isolated_config_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Isolate user LLM config and clear LLM env vars."""
    home = tmp_path / "askt-config"
    home.mkdir()
    monkeypatch.setenv("ASKT_CONFIG_HOME", str(home))
    for key in _LLM_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)
    return home


@pytest.fixture
def youtube_skill() -> Path:
    return FIXTURES / "youtube-watcher"


@pytest.fixture
def summarizer_skill() -> Path:
    return FIXTURES / "text-summarizer"


def _copy_skill(src: Path, dest: Path) -> Path:
    """Copy a fixture skill without any existing ``.askt/`` artifacts."""
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".askt", "__pycache__"))
    askt_dir = dest / ".askt"
    if askt_dir.exists():
        shutil.rmtree(askt_dir)
    return dest


@pytest.fixture
def clean_askt(tmp_path: Path, youtube_skill: Path) -> Path:
    """Copy skill into tmp so .askt writes do not dirty fixtures."""
    return _copy_skill(youtube_skill, tmp_path / youtube_skill.name)


@pytest.fixture
def clean_summarizer(tmp_path: Path, summarizer_skill: Path) -> Path:
    return _copy_skill(summarizer_skill, tmp_path / summarizer_skill.name)


@pytest.fixture(scope="session")
def nli_fixture(tmp_path_factory):
    """Tiny offline graph for CLI plumbing. Score the hypothesis token, not real accuracy."""
    import json

    import onnx
    from onnx import TensorProto as T
    from onnx import helper
    from tokenizers import Tokenizer, models, pre_tokenizers

    path = tmp_path_factory.mktemp("nli")
    model = Tokenizer(
        models.WordLevel({"[UNK]": 0, "instruction": 1, "label": 2}, unk_token="[UNK]")
    )
    model.pre_tokenizer = pre_tokenizers.Whitespace()
    model.save(str(path / "tokenizer.json"))
    (path / "config.json").write_text(
        json.dumps({"id2label": {"0": "contradiction", "1": "entailment"}})
    )
    graph = helper.make_graph(
        [
            helper.make_node("Gather", ["input_ids", "index"], ["word"], axis=1),
            helper.make_node("Gather", ["scores", "word"], ["logits"], axis=0),
        ],
        "test-pair",
        [helper.make_tensor_value_info("input_ids", T.INT64, [1, None])],
        [helper.make_tensor_value_info("logits", T.FLOAT, [1, 2])],
        [
            helper.make_tensor("index", T.INT64, [], [-2]),
            helper.make_tensor("scores", T.FLOAT, [3, 2], [0, 0, 0, 1, 1, 0]),
        ],
    )
    onnx.save(
        helper.make_model(
            graph, ir_version=9, opset_imports=[helper.make_opsetid("", 17)]
        ),
        path / "model.onnx",
    )
    return path


@pytest.fixture(autouse=True)
def offline_model(nli_fixture, monkeypatch):
    monkeypatch.setenv("ASKT_NLI_MODEL", str(nli_fixture))

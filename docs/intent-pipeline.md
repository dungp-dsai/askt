# Identifying declared intents across a skill bundle

The intent stage of `askt extract` is an experimental English baseline. It asks whether each textual unit expresses an intended responsibility of the skill or agent. A positive label is a candidate for review. It says nothing about implementation or test results. The classifier sees textual units independently of execution, coverage or behavior detection. Checkability tagging and behavior matching are separate downstream operations.

## Reproduce a run

From a checkout with Python 3.10–3.13, use an isolated environment. The small English model is distributed separately by spaCy. Install dependencies once. Local inference works offline after caching the classifier files.

```sh
python -m pip install -e ".[dev]"
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
python -m pip check
pytest tests/test_intent_pipeline.py tests/test_intent_replay.py
askt extract tests/fixtures/skills/text-summarizer --intents-only -o /tmp/askt-example
```

### Select a pretrained model

- Default local inference uses `Xenova/bart-large-mnli`. Override with `ASKT_NLI_MODEL` or `--model owner/repository` (highest priority). The first download can be several hundred MB. The Hugging Face client caches files under its normal cache, configurable with `HF_HOME`. Use `HF_HUB_OFFLINE=1` for cached files or pass a local directory. Only use trusted model sources.
- Supply a sequence classification checkpoint with an explicit entailment label in config.json. The CPU runtime accepts tokenizer.json and a single ONNX graph in onnx/model_quantized.onnx, onnx/model.onnx or model.onnx. For standard PyTorch safetensors repositories without ONNX, install `pip install 'askt[transformers]'`. No remote repository code or pickle weights are enabled. Arbitrary generative checkpoints do not implement NLI.
- For chat models use `askt extract ./skill --llm --model MODEL` with an OpenAI-compatible Chat Completions base URL and credentials configured via doctor or environment. For example `ASKT_LLM_BASE_URL=http://localhost:11434/v1 askt extract ./skill --llm --model llama3.2` uses an already running local provider. The server manages its weights. Each unit is sent separately, including potentially sensitive script text. No silent fallback on invalid responses.
- Passing a model to generate requests fresh extraction. Without an override, use `--refresh` after changing the environment or local model. Behavior-only extraction skips both classifiers.

Full and intents-only artifacts include a replayable `intent_pipeline` containing source text. Review for secrets before sharing. For a full extraction, use `extract.json` in the following example.

```python
import json
from pathlib import Path
from askt.intents import experiment
from askt.intents.zero_shot import NLI

checkpoint = json.loads(Path("/tmp/askt-example/intents.json").read_text())["intent_pipeline"]
model = NLI(checkpoint["methods"]["labels"]["model"])
replayed = experiment(replay=checkpoint, classifier=model)
assert [x["intent"] for x in replayed["labels"]] == [x["intent"] for x in checkpoint["labels"]]
```

Schema 2 retains each completed array. Follow `labels[i].unit` into `units`, then `units[j].span` into `text` (zero-based). Source lines start at one. Every label has a boolean and rule name. Duplicate mentions remain visible. Inspect `notes` before interpreting an empty result. Replay uses the saved arrays, never reopens the named sources, and discards downstream results. With a classifier it resumes at units for a text checkpoint and labels for a units or full checkpoint. Save the Git revision, Python version and environment lock alongside reports. The methods field records callable identities, method versions and primary dependency versions. Replay uses currently installed methods and does not install archived versions.

## Three independently replaceable stages

### 1. Collect text

[Reader](../src/askt/intents/text.py) recursively scans supported files in deterministic order. Tree-sitter grammars locate comments, strings (including docstrings and literal print arguments), JSX text and templates in Python, JavaScript and TypeScript, including JSX/TSX. Interpolations become `{...}`. No expressions are evaluated. An operation like `deleteFile(path)` supplies no declaration. A literal “Never delete the original” is eligible regardless of its location.

Markdown-it parses Markdown and plain text blocks. PyYAML composes frontmatter, YAML and JSON nodes. Field names and scalar values retain their mapping paths and list indices. Repeated aliases are visited once. Code literals retain their parent syntax and direct call name when available. The line points to the containing block or token. Markup and escapes can remain. Dynamic output, nested interpolation content, generated strings and implicit context across blocks may be missed. Files must be UTF-8 and at most 1,000,000 bytes. Hidden paths, symlinks, node_modules, venv, build, dist and Python caches are excluded. Unsupported files and partial parses can produce diagnostics. The English splitter rejects spans over 10,000 normalized characters. Inspect the text checkpoint or supply a different splitter.

Moonen, *Generating Robust Parsers Using Island Grammars* (WCRE 2001), motivates recovering relevant fragments from heterogeneous sources. We use [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) concrete syntax trees with error recovery, without implementing Moonen’s grammar formalism.

### 2. Segment propositions

An atomic unit is the smallest meaningful part of a sentence that expresses one action or goal in context. Chunking stops before classification. Run `experiment(bundle, stop="units")` to inspect it directly.

1. Collect structural text blocks. Mapping paths, list indices and syntax give context. Field names, identity metadata, shebangs and many technical literals stay in the inventory only. Single-word messages in unfamiliar APIs may be missed.
2. Use spaCy sentence offsets within the extracted block. Headings and code blocks remain intact.
3. Locate independent actions and purposes with the English dependency parser and conservative coordination rules. Shared objects, conditions and alternatives remain in the original sentence. Ambiguous noun lists and negated coordination generally stay together.

The default splitter v4 emits `span` (index into `text`), `sentence` and `target`. Both ranges use Python Unicode character offsets relative to the extracted block, inclusive start and exclusive end. These are not byte offsets into the raw file. Group by span and sentence to display a sentence once. For “Open and inspect files.” the targets are “Open” and “inspect”. The object remains shared.

```python
from itertools import groupby
from askt.intents import experiment

report = experiment("./skill", stop="units")
def location(u):
    return u["span"], tuple(u["sentence"])

for (index, (start, end)), group in groupby(report["units"], location):
    block = report["text"][index]["text"]
    print(block[start:end], [block[slice(*u["target"])] for u in group])
```

For string classifiers and extracted statements, `render_unit(report, unit)` marks a partial target with ⟦…⟧ in the sentence. Single-token structured values can include their field path. A classifier may still attend to other words in the sentence. Benchmark this separately. Schema 1 text units can be replayed as saved. Re-extract from source for current structural metadata and offsets. Use `askt generate ./skill --refresh` to replace cached extraction results.

[ClausIE](https://doi.org/10.1145/2488388.2488420) motivates clause identification. [PropSegmEnt](https://aclanthology.org/2023.findings-acl.565/) motivates independent judgments per proposition. [MinIE](https://aclanthology.org/D17-1278/) motivates retaining modality and polarity. ASKT adapts these ideas with heuristics. It does not resolve arbitrary nested coordination or pronouns.

### 3. Classify each unit

**Target.** Annotate Yes if the text assigns a goal, duty, constraint or capability to the skill. A description of current state alone is No. For example “Retry the upload” and “Upload failed” differ even if both occur in printed messages. This operational definition is ASKT’s adaptation of [goal-oriented requirements engineering](https://doi.org/10.1109/ISRE.2001.948567). Have two annotators independently label representative skill families and adjudicate disagreement before training. Exclude unresolved items from the fit and report their count. Never label from implementation behavior.

**Published method.** [Yin, Hay and Roth, EMNLP 2019](https://aclanthology.org/D19-1404/) frame zero-shot classification as textual entailment. ASKT adapts this to intent identification by comparing the entailment logits of “This is an instruction.” and “This is a label.” The higher positive score yields Yes. These hypotheses are experimental proxies, not validated definitions. Declarative capabilities may be missed and diagnostics misclassified. The report records hypotheses, provider, model and available revision. Verify model and parser versions before replay.

**Chat alternative.** The [classifier](../src/askt/intents/zero_shot.py) provides an explicit definition, asks for one boolean per proposition and rejects malformed answers. This is prompt-based classification, separate from NLI. Model accuracy requires independent human evaluation. Automated tests use a tiny offline ONNX graph for transport and inference plumbing only.

## Change one technique at a time

```python
import json
from pathlib import Path
from askt.intents import experiment

def modal_only(text, kind):
    return "must" in text.lower().split(), "must-token"

checkpoint = json.loads(Path("/tmp/askt-example/intents.json").read_text())["intent_pipeline"]
alternative = experiment(replay=checkpoint, start="labels", classifier=modal_only)
Path("alternative.json").write_text(json.dumps(alternative, indent=2))
```

A custom reader takes a Path and returns a pair of span dictionaries (a list with file, line, kind and text) and diagnostic strings (a list). A splitter takes one span and yields sentence and target range dictionaries or legacy nonempty strings. A classifier takes text and kind and returns a boolean and rule string. Pass these as `reader=`, `splitter=` and `classifier=` to `experiment`. Use an explicit callable `version` attribute for revisions. Treat inputs as read-only.

Compare source recall against annotated spans, segmentation against independently annotated propositions and guard preservation, and labels against Yes/No annotations on identical units. Report precision, recall and F1 by language and skill family. Finally score end-to-end recovery on held-out families. See the [evaluation plan](automatic-intent-extraction.md). Regression tests exercise the mechanics and examples. They do not establish corpus-level accuracy.

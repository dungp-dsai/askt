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

Schema 1 retains each completed array. Follow `labels[i].unit` into `units`, then `units[j].span` into `text` (zero-based). Source lines start at one. Every label has a boolean and rule name. Duplicate mentions remain visible. Inspect `notes` before interpreting an empty result. Replay uses the saved arrays, never reopens the named sources, and discards downstream results. With a classifier it resumes at units for a text checkpoint and labels for a units or full checkpoint. Save the Git revision, Python version and environment lock alongside reports. The methods field records callable identities, method versions and primary dependency versions. Replay uses currently installed methods and does not install archived versions.

## Three independently replaceable stages

### 1. Collect text

[Reader](../src/askt/intents/text.py) recursively scans supported files in deterministic order. Tree-sitter grammars locate comments, strings (including docstrings and literal print arguments), JSX text and templates in Python, JavaScript and TypeScript, including JSX/TSX. Interpolations become `{...}`. No expressions are evaluated. An operation like `deleteFile(path)` supplies no declaration. A literal “Never delete the original” is eligible regardless of its location.

Markdown-it parses Markdown and plain text blocks. PyYAML composes frontmatter, YAML and JSON nodes. Field names and scalar values retain their mapping paths and list indices. Repeated aliases are visited once. Code literals retain their parent syntax and direct call name when available. The line points to the containing block or token. Markup and escapes can remain. Dynamic output, nested interpolation content, generated strings and implicit context across blocks may be missed. Files must be UTF-8 and at most 1,000,000 bytes. Hidden paths, symlinks, node_modules, venv, build, dist and Python caches are excluded. Unsupported files and partial parses can produce diagnostics. The English splitter rejects spans over 10,000 normalized characters. Inspect the text checkpoint or supply a different splitter.

Moonen, *Generating Robust Parsers Using Island Grammars* (WCRE 2001), motivates recovering relevant fragments from heterogeneous sources. We use [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) concrete syntax trees with error recovery, without implementing Moonen’s grammar formalism.

### 2. Segment propositions

Rebuild the text checkpoint from the bundle when upgrading to reader v2. Older checkpoints lack structural context. Splitter v3 keeps field names, identity metadata, shebangs and many technical literals in the text inventory only. It renders executable requirements from `requires.bins` and prefers installation labels over redundant installer fields. Unknown short values retain their field path. Single-word messages in unfamiliar APIs may be missed. Audit the text checkpoint for these cases.

The English splitter can distribute a shared purpose over coordinated nouns, for example “Collect logs to enable analysis and reporting.” Each resulting unit retains the enabling relationship. This heuristic can separate related concepts. Ordinary object lists remain together.

[Splitter](../src/askt/intents/units.py) uses spaCy sentence boundaries and English dependency parses. It separates coordinated verbal predicates, carrying a shared subject, modal or simple conditional guard. A short command lexicon handles common nominal misparses. For example, “If records exist, fetch records and return JSON.” gives “If records exist, fetch records” and “If records exist, return JSON.” The parent span preserves the original wording.

[ClausIE](https://doi.org/10.1145/2488388.2488420) motivates clause extraction. [MinIE](https://aclanthology.org/D17-1278/) motivates preserving polarity and modality. [EARS](https://doi.org/10.1109/RE.2009.9) motivates attaching triggers to responses. These are adaptations. The splitter tests coordinated verb phrases and propagates shared subjects, modals, infinitive context and direct objects. It retains noun alternatives and negated coordination together. An alternative action is a possible use case, not necessarily an independent obligation. Inspect the original context for disjunctions and unresolved pronouns. It does not implement full Open IE or coreference resolution. Guard attachment and noun/verb ambiguity can cause incorrect splits.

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

A custom reader takes a Path and returns a pair of span dictionaries (a list with file, line, kind and text) and diagnostic strings (a list). A splitter takes one span and yields nonempty strings. A classifier takes text and kind and returns a boolean and rule string. Pass these as `reader=`, `splitter=` and `classifier=` to `experiment`. Use an explicit callable `version` attribute for revisions. Treat inputs as read-only.

Compare source recall against annotated spans, segmentation against independently annotated propositions and guard preservation, and labels against Yes/No annotations on identical units. Report precision, recall and F1 by language and skill family. Finally score end-to-end recovery on held-out families. See the [evaluation plan](automatic-intent-extraction.md). Regression tests exercise the mechanics and examples. They do not establish corpus-level accuracy.

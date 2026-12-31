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

Schema 2 retains each completed array. Follow `labels[i].unit` into `units`, then `units[j].span` into `text` (zero-based). Source lines start at one. Every label has a boolean and rule name. Exact duplicate candidate units (after casefolding, whitespace collapse, quote/dash normalization and trailing punctuation stripping) are deduplicated in Stage 2 while keeping the first occurrence and retaining all raw mentions in `text`. Inspect `notes` before interpreting an empty result. Replay uses the saved arrays, never reopens the named sources, and discards downstream results. With a classifier it resumes at units for a text checkpoint and labels for a units or full checkpoint. Save the Git revision, Python version and environment lock alongside reports. The methods field records callable identities, method versions and primary dependency versions. Replay uses currently installed methods and does not install archived versions.

## Three independently replaceable stages

### 1. Collect text

[Reader](../src/askt/intents/text.py) recursively scans supported files in deterministic order. Tree-sitter grammars locate comments, strings (including docstrings and literal print arguments), JSX text and templates in Python, JavaScript and TypeScript, including JSX/TSX. Interpolations become `{...}`. No expressions are evaluated. An operation like `deleteFile(path)` supplies no declaration. A literal “Never delete the original” is eligible regardless of its location.

Markdown-it parses Markdown and plain text blocks, recording container roles (`paragraph`, `list_item`, `blockquote`, `table_cell`, `table_header`) alongside structural block kinds (`heading`, `fence`, `code_block`, `html_block`). PyYAML composes frontmatter, YAML and JSON nodes. Field names and scalar values retain their mapping paths and list indices. Repeated aliases are visited once. Code literals retain their parent syntax, docstring role, keyword argument name and direct call name when available. The line points to the containing block or token. Dynamic output, nested interpolation content, generated strings and implicit context across blocks may be missed. Files must be UTF-8 and at most 1,000,000 bytes. Hidden paths, symlinks, node_modules, venv, build, dist and Python caches are excluded by default; additional files, directories, or glob patterns can be skipped with repeatable `--exclude PATTERN` on `askt extract` / `askt generate` (or `exclude=` on `experiment`). Unsupported files and partial parses can produce diagnostics. The English splitter rejects spans over 10,000 characters. Inspect the text checkpoint or supply a different splitter.

Moonen, *Generating Robust Parsers Using Island Grammars* (WCRE 2001), motivates recovering relevant fragments from heterogeneous sources. We use [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) concrete syntax trees with error recovery, without implementing Moonen’s grammar formalism.

### 2. Segment sentences

A candidate unit is a self-contained, verbatim sentence (or a short coalesced sequence of up to 3 sentences when a follow-up depends on prior context) expressing an intended responsibility, goal, obligation or constraint. Chunking stops before classification. Run `experiment(bundle, stop="units")` to inspect it directly.

1. **Demarcate and filter non-prose noise.** Headings, fenced and indented code blocks, HTML blocks, table header cells, pure code/link/badge inline spans, field names, identity/packaging metadata scalars, shebangs, linter/license comments, regex patterns, CLI invocations, URLs/paths and bare non-clause fragments remain in the Stage 1 `text` inventory only and do not enter `units`.
2. **Normalize inline markup and segment sentences faithfully.** Markdown emphasis, inline code and links are normalized to plain text while preserving an exact character map back to the raw block. Sentence segmentation protects abbreviations, technical dotted identifiers, inline code and quoted prompts, and recovers breaks after path-ending periods. Sentences are never split or rewritten internally on `and`, `or`, or `;`, keeping every candidate faithful to the author’s wording and guard/polarity scope.
3. **Coalesce context-dependent follow-up sentences.** Adjacent sentences within the same block are coalesced (up to 3 sentences / 400 characters) when a follow-up sentence contains an unbound referential 3rd-person pronoun or demonstrative (`it`, `they`, `them`, `this`, `that`, etc., excluding dummy `it`, self-referential heads like `This skill`, and valid intra-sentence antecedents while enforcing Binding Principle B for object/oblique pronouns), begins with a discourse continuation cue (`Otherwise`, `Instead`, `Then`, etc.), or provides short remediation immediately after an `Error:`/`Warning:` diagnostic (e.g. “Error: yt-dlp not found. Please install it.” stays intact). A ClausIE-style predicate gate ensures every candidate carries a grammatical verbal predicate rather than a bare noun phrase or error label.
4. **Deduplicate exact candidates.** Normalize each candidate with NFKC, quote/dash folding, whitespace collapse, casefolding and trailing punctuation trimming (preserving `?`), keeping the first occurrence in deterministic order.

The default splitter v6 emits `span` (index into `text`), `sentence` and `target` (identical Python Unicode character offsets relative to the raw extracted block, inclusive start and exclusive end), and `text` (the clean, self-contained sentence candidate).

```python
from askt.intents import experiment

report = experiment("./skill", stop="units")
for unit in report["units"]:
    span = report["text"][unit["span"]]
    print(f"{span['file']}:{span['line']}", unit["text"])
```

For string classifiers and extracted statements, `render_unit(report, unit)` returns `unit["text"]` directly (falling back to offset rendering only when replaying legacy Schema 2 checkpoints without `text`). Schema 1 and earlier Schema 2 checkpoints can still be replayed as saved. Re-extract from source for current structural metadata, noise filtering and sentence-level coalescing. Use `askt generate ./skill --refresh` to replace cached extraction results.

[Abualhaija et al. (EMSE 2020)](https://doi.org/10.1007/s10664-020-09864-1) motivate sentence-level requirements demarcation, multi-sentence coalescing and filtering auxiliary document elements. [Choi et al. (TACL 2021)](https://aclanthology.org/2021.tacl-1.27/) motivate preserving stand-alone interpretability across anaphoric sentence boundaries, and [ClausIE](https://doi.org/10.1145/2488388.2488420) motivates gating candidates on verbal predicates. ASKT adapts these ideas with offline syntactic heuristics; it does not resolve cross-paragraph pronouns or rewrite author phrasing.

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

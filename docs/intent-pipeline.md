# Identifying declared intents across a skill bundle

`askt intents` is an experimental English baseline. It asks whether each textual unit expresses an intended responsibility of the skill or agent. A positive label is a candidate for review. It says nothing about implementation or test results. The command never uses behavior extraction, execution traces, test coverage or an LLM. Existing `extract` and `generate` use their original engines. This experiment does not overwrite their caches.

## Reproduce a run

From a checkout with Python 3.10–3.13, use an isolated environment. The small English model is distributed separately by spaCy. Install dependencies once. All stages then run offline.

```sh
python -m pip install -e ".[dev,intents]"
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl
python -m pip check
pytest tests/test_intent_pipeline.py tests/test_intent_replay.py
askt intents tests/fixtures/skills/text-summarizer --stop-after text > text.json
askt intents --replay text.json --stop-after units > units.json
askt intents --replay units.json --training experiments/demo.json > report.json
askt intents --replay report.json --from-stage units --training experiments/demo.json > rerun.json
cmp report.json rerun.json
```

Without a classifier, `askt intents path/to/skill` stops at units for annotation. For labels supply `--training reviewed.json` or explicitly opt into the old rules with `--baseline`. The example above uses synthetic data for demonstration only. Keep reports **outside** the bundle. They contain raw text, possibly confidential strings. Review them before sharing. Scan only a directory you intend to inspect. Use a stable local copy. This scanner is not a sandbox for hostile inputs.

Schema 1 retains each completed array. Follow `labels[i].unit` into `units`, then `units[j].span` into `text` (zero-based). Source lines start at one. Every label has a boolean and rule name. Duplicate mentions remain visible. Inspect `notes` before interpreting an empty result. Replay uses the saved arrays, never reopens the named sources, and discards downstream results. With a classifier it resumes at units for a text checkpoint and labels for a units or full checkpoint. Save the Git revision, Python version and environment lock alongside reports. The methods field records callable identities, method versions and primary dependency versions. Replay uses currently installed methods and does not install archived versions.

## Three independently replaceable stages

### 1. Collect text

[Reader](../src/askt/intents/text.py) recursively scans supported files in deterministic order. Tree-sitter grammars locate comments, strings (including docstrings and literal print arguments), JSX text and templates in Python, JavaScript and TypeScript, including JSX/TSX. Interpolations become `{...}`. No expressions are evaluated. An operation like `deleteFile(path)` supplies no declaration. A literal “Never delete the original” is eligible regardless of its location.

Markdown-it parses Markdown and plain text blocks. PyYAML scans frontmatter, YAML and JSON scalar tokens including keys. The line points to the containing block or token. Markup and escapes can remain. Dynamic output, nested interpolation content, generated strings and implicit context across blocks may be missed. Files must be UTF-8 and at most 1,000,000 bytes. Hidden paths, symlinks, node_modules, venv, build, dist and Python caches are excluded. Unsupported files and partial parses can produce diagnostics. The English splitter rejects spans over 10,000 normalized characters. Inspect the text checkpoint or supply a different splitter.

Moonen, *Generating Robust Parsers Using Island Grammars* (WCRE 2001), motivates recovering relevant fragments from heterogeneous sources. We use [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) concrete syntax trees with error recovery, without implementing Moonen’s grammar formalism.

### 2. Segment propositions

[Splitter](../src/askt/intents/units.py) uses spaCy sentence boundaries and English dependency parses. It separates coordinated verbal predicates, carrying a shared subject, modal or simple conditional guard. A short command lexicon handles common nominal misparses. For example, “If records exist, fetch records and return JSON.” gives “If records exist, fetch records” and “If records exist, return JSON.” The parent span preserves the original wording.

[ClausIE](https://doi.org/10.1145/2488388.2488420) motivates clause extraction. [MinIE](https://aclanthology.org/D17-1278/) motivates preserving polarity and modality. [EARS](https://doi.org/10.1109/RE.2009.9) motivates attaching triggers to responses. These are adaptations. ASKT conservatively retains alternatives, negated coordination and ambiguous shared objects together. It does not implement full Open IE or coreference resolution. Guard attachment and noun/verb ambiguity can cause incorrect splits.

### 3. Classify each unit

**Target.** Annotate Yes if the text assigns a goal, duty, constraint or capability to the skill. A description of current state alone is No. For example “Retry the upload” and “Upload failed” differ even if both occur in printed messages. This operational definition is ASKT’s adaptation of [goal-oriented requirements engineering](https://doi.org/10.1109/ISRE.2001.948567). Have two annotators independently label representative skill families and adjudicate disagreement before training. Exclude unresolved items from the fit and report their count. Never label from implementation behavior.

**Published method.** Joachims, [Text Categorization with Support Vector Machines](https://doi.org/10.1007/BFb0026683) (1998), motivates learning a linear decision boundary over sparse text features. Kurtanović and Maalej, [Automatically Classifying Functional and Non-functional Requirements Using Supervised Machine Learning](https://doi.org/10.1109/RE.2017.82) (RE 2017), applied supervised classification to requirements categories. That task assumes requirements have already been identified. Neither paper establishes skill-intent detection accuracy. See also the [scikit-learn reference example](https://github.com/scikit-learn/scikit-learn/blob/d7914e80432c3d0ae44911ab67b4aeb0e3c2d391/examples/text/plot_document_classification_20newsgroups.py).

**ASKT adaptation.** [Supervised](../src/askt/intents/supervised.py) fits a TF-IDF vocabulary of lowercased words, spaCy part-of-speech tags and adjacent pairs of each. A class-balanced linear SVM learns the weights. A positive decision margin gives Yes. This is a binary decision, not a confidence estimate. Neither the command vocabulary nor handcrafted labels enter this classifier. The splitter still uses its own fallback lexicon. Only the proposition is modeled, so identical wording in different contexts cannot be distinguished.

Supply a JSON array with unique English units and both classes. For example, `[{"text":"Retry the upload.","intent":true},{"text":"Upload failed.","intent":false}]` demonstrates the format. Keep annotations separate from evaluation skills. Each run refits on sorted examples and records the normalized training digest and library versions. Save the exact annotations for replay. No pretrained skill model ships.

**Controlled demonstration.** Run `python experiments/compare.py` from the checkout. It holds out each of six synthetic domains in turn, fits on the other five and pools predictions over 48 units. With scikit-learn 1.10.0 and en_core_web_sm 3.8.0 the SVM had 23 true positives, eight false positives and one miss (F1 0.836). The [handcrafted baseline](../src/askt/intents/labels.py) had 22 true positives, zero false positives and two misses (F1 0.957). These author-created examples share wording patterns and favor explicit commands. They test the comparison procedure only. No result justifies adopting either classifier as ground truth.

## Change one technique at a time

```python
import json
from pathlib import Path
from askt.intents import experiment

def modal_only(text, kind):
    return "must" in text.lower().split(), "must-token"

checkpoint = json.loads(Path("units.json").read_text())
alternative = experiment(replay=checkpoint, start="labels", classifier=modal_only)
Path("alternative.json").write_text(json.dumps(alternative, indent=2))
```

A custom reader takes a Path and returns a pair of span dictionaries (a list with file, line, kind and text) and diagnostic strings (a list). A splitter takes one span and yields nonempty strings. A classifier takes text and kind and returns a boolean and rule string. Pass these as `reader=`, `splitter=` and `classifier=` to `experiment`. Use an explicit callable `version` attribute for revisions. Treat inputs as read-only.

Compare source recall against annotated spans, segmentation against independently annotated propositions and guard preservation, and labels against Yes/No annotations on identical units. Report precision, recall and F1 by language and skill family. Finally score end-to-end recovery on held-out families. See the [evaluation plan](automatic-intent-extraction.md). Regression tests exercise the mechanics and examples. They do not establish corpus-level accuracy.

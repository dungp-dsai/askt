"""Train a linear text classifier from explicit annotations, never behavior data."""

from __future__ import annotations

import hashlib
import json
from importlib.metadata import version

from .units import parser


def features(text):
    """Joint vocabulary of lexical and grammatical unigrams and bigrams."""
    doc = parser()(text)
    for prefix, stream in (
        ("word", [t.lower_ for t in doc]),
        ("tag", [t.tag_ for t in doc]),
    ):
        for i, token in enumerate(stream):
            yield f"{prefix}:{token}"
            if i:
                yield f"{prefix}2:{stream[i - 1]} {token}"


class Supervised:
    """Fit once per experiment. The margin is not a calibrated probability."""

    def __init__(self, examples):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.pipeline import make_pipeline
        from sklearn.svm import LinearSVC

        if not isinstance(examples, list):
            raise ValueError("Expected a JSON list of annotations")
        annotations = {}
        for row in examples:
            if (
                not isinstance(row, dict)
                or not isinstance(row.get("text"), str)
                or type(row.get("intent")) is not bool
            ):
                raise ValueError("Each annotation needs text and a boolean intent")
            text = " ".join(row["text"].split())
            if not text or len(text) > 10000 or text in annotations:
                raise ValueError(
                    "Expected unique, nonempty units up to 10000 characters"
                )
            annotations[text] = row["intent"]
        if len(set(annotations.values())) != 2:
            raise ValueError("Training needs both true and false annotations")
        items = sorted(annotations.items())
        self.metadata = {
            "training_sha256": hashlib.sha256(json.dumps(items).encode()).hexdigest(),
            "examples": len(items),
            "packages": {
                p: version(p)
                for p in ("scikit-learn", "spacy", "en-core-web-sm", "numpy", "scipy")
            },
        }
        self.model = make_pipeline(
            TfidfVectorizer(analyzer=features),
            LinearSVC(dual=False, class_weight="balanced"),
        )
        texts, labels = zip(*items)
        self.model.fit(texts, labels)

    def __call__(self, text, kind):
        margin = float(self.model.decision_function([text])[0])
        return margin > 0, "linear-svm"

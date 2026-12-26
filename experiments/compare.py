"""Smoke comparison on synthetic examples, holding out each domain in turn."""

import json
from pathlib import Path

from sklearn.metrics import precision_recall_fscore_support

from askt.intents.labels import classify
from askt.intents.supervised import Supervised


def compare(rows):
    gold, learned, baseline = [], [], []
    for group in sorted({r["group"] for r in rows}):
        model = Supervised([r for r in rows if r["group"] != group])
        for row in rows:
            if row["group"] == group:
                gold.append(row["intent"])
                learned.append(model(row["text"], "inline")[0])
                baseline.append(classify(row["text"], "inline")[0])
    for name, pred in [("baseline", baseline), ("linear-svm", learned)]:
        print(
            name,
            "precision, recall, F1",
            precision_recall_fscore_support(
                gold, pred, average="binary", zero_division=0
            )[:3],
        )


if __name__ == "__main__":
    compare(json.loads(Path(__file__).with_name("demo.json").read_text()))

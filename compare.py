"""Compare complete runs on identical cases, retaining invalid answers as misses."""

import argparse
import csv
import sys

from bench import metrics, read, score


def compare(sample, paths):
    gold = {r["id"]: r["positive"] for r in read(sample)}
    runs = []
    common = set(gold)
    for path in paths:
        result = score(sample, path)
        if result["missing"]:
            raise ValueError("Incomplete run")
        predictions = {x["id"]: x["answer"]["p"] for x in read(path) if x["answer"]}
        common.intersection_update(predictions)
        runs.append((result["model"], predictions))
    if not common:
        raise ValueError("No common valid cases")
    for model, pred in runs:
        paired = metrics([(pred[i], gold[i]) for i in sorted(common)])
        correct = sum((p > 0.5) == gold[i] for i, p in pred.items())
        yield [
            model,
            len(gold),
            len(pred),
            correct / len(gold),
            len(common),
            paired["accuracy"],
            paired["balanced_accuracy"],
            paired["brier"],
            paired["ece10"],
        ]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sample")
    p.add_argument("runs", nargs="+")
    a = p.parse_args()
    w = csv.writer(sys.stdout)
    w.writerow(
        [
            "model",
            "cases",
            "valid",
            "accuracy_all",
            "common",
            "paired_accuracy",
            "paired_balanced_accuracy",
            "paired_brier",
            "paired_ece10",
        ]
    )
    w.writerows(compare(a.sample, a.runs))

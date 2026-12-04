"""Measure how accurate the classifier is on the labelled sample emails.

Run:  python evaluate.py                (rules mode, no API key needed)
      python evaluate.py --holdout      (harder emails the rules were NOT tuned on)
      python evaluate.py --llm          (needs ANTHROPIC_API_KEY; combine with --holdout)
"""
import json
import sys
from collections import Counter
from pathlib import Path

from classifier import CATEGORIES, CONFIDENCE_THRESHOLD, classify


def main(mode: str, dataset: str) -> None:
    emails = json.loads((Path(__file__).parent / "data" / dataset).read_text(encoding="utf-8"))
    correct, wrong, low_conf = 0, [], 0
    confusion = Counter()
    for e in emails:
        r = classify(e["subject"], e["body"], mode)
        confusion[(e["expected"], r["category"])] += 1
        if r["confidence"] < CONFIDENCE_THRESHOLD:
            low_conf += 1
        if r["category"] == e["expected"]:
            correct += 1
        else:
            wrong.append((e["id"], e["expected"], r["category"], r["confidence"], r["reason"]))

    n = len(emails)
    print(f"Dataset: {dataset}   Mode: {mode}")
    print(f"Accuracy: {correct}/{n} = {correct / n:.0%}")
    print(f"Low-confidence (sent to a human): {low_conf}/{n}\n")

    print("Per-category precision / recall:")
    for c in CATEGORIES:
        tp = confusion[(c, c)]
        predicted = sum(v for (exp, pred), v in confusion.items() if pred == c)
        actual = sum(v for (exp, pred), v in confusion.items() if exp == c)
        p = tp / predicted if predicted else 0
        r = tp / actual if actual else 0
        print(f"  {c:<11} precision={p:.2f} recall={r:.2f} (n={actual})")

    if wrong:
        print("\nMisclassified:")
        for row in wrong:
            print("  id=%s expected=%s got=%s conf=%s | %s" % row)


if __name__ == "__main__":
    main("llm" if "--llm" in sys.argv else "rules",
         "holdout_emails.json" if "--holdout" in sys.argv else "sample_emails.json")

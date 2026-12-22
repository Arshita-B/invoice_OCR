"""Accuracy: python -m src.evaluate output/extracted.json test_pack_output/extracted.json"""
import json
import sys
from pathlib import Path

from .validator import REQUIRED

TRUTH = Path(__file__).resolve().parents[1] / "ground_truth.json"


def evaluate(result_files):
    truth = json.loads(TRUTH.read_text(encoding="utf-8"))
    scores = {f: [0, 0] for f in REQUIRED}
    errors = []
    for path in result_files:
        for item in json.loads(Path(path).read_text(encoding="utf-8")):
            name = item["source_filename"]
            if name not in truth:
                continue
            for field in REQUIRED:
                expected = truth[name][field]
                got = item.get("record", {}).get(field)
                ok = (got or "").casefold() == (expected or "").casefold()
                scores[field][0] += ok
                scores[field][1] += 1
                if not ok:
                    errors.append(f"{name} {field}: expected {expected}, got {got}")
    return scores, errors


if __name__ == "__main__":
    scores, errors = evaluate(sys.argv[1:])
    for field, (right, count) in scores.items():
        print(f"{field:15} {right}/{count}")
    print("\n".join(errors))

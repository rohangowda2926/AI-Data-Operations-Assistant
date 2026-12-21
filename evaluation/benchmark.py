"""Reproducible, dependency-free evaluation of the grounded answer router.

Run: python -m evaluation.benchmark
The cases are synthetic; this is a functional benchmark, not an LLM quality claim.
"""

import json
from pathlib import Path

from app.grounded_answers import answer_question
from app.main import analyze

CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))


def evaluate() -> dict:
    outcomes = []
    for case in CASES:
        prediction = answer_question(analyze(case["csv"].encode("utf-8")), case["question"])
        passed = (
            prediction["status"] == case["expected_status"]
            and prediction["intent"] == case["expected_intent"]
            and (prediction["status"] == "abstained" or bool(prediction["evidence"]))
        )
        outcomes.append({"id": case["id"], "passed": passed,
                         "predicted_status": prediction["status"],
                         "predicted_intent": prediction["intent"]})
    return {"passed": sum(item["passed"] for item in outcomes),
            "total": len(outcomes), "cases": outcomes}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))

from evaluation.benchmark import evaluate


def test_synthetic_benchmark():
    result = evaluate()
    assert result["total"] == 8
    assert result["passed"] == result["total"], result["cases"]

from evals.metrics import confidence_interval, faithfulness, recall_at_k, refusal_accuracy


def test_recall_and_metrics():
    assert recall_at_k([("a.txt", 2), ("b.txt", 1)], "a.txt", 2, k=1) == 1.0
    assert recall_at_k([("b.txt", 1)], "a.txt", 2, k=1) == 0.0
    assert refusal_accuracy(True, False) == 1.0
    assert faithfulness("revenue grew strongly", ["revenue grew strongly this year"]) > 0.5
    lo, hi = confidence_interval([1, 0, 1, 1, 0])
    assert lo <= hi
import pytest

from app.scoring import (
    ArchitectureSpec,
    CriterionSpec,
    ScoringError,
    effective_rating,
    evaluate,
    normalize_weights,
)

CRITERIA = [
    CriterionSpec("performance", "Performance"),
    CriterionSpec("scalability", "Scalability"),
    CriterionSpec("complexity", "Complexity", higher_is_better=False),
]
MONO = ArchitectureSpec("mono", "Monolithic", {"performance": 4, "scalability": 2, "complexity": 1})
MICRO = ArchitectureSpec("micro", "Microservices", {"performance": 3, "scalability": 5, "complexity": 5})


def test_effective_rating_inverts_lower_is_better():
    assert effective_rating(5, True) == 5
    assert effective_rating(5, False) == 1
    assert effective_rating(1, False) == 5
    assert effective_rating(3, False) == 3


def test_effective_rating_rejects_out_of_range():
    with pytest.raises(ScoringError):
        effective_rating(6, True)


def test_normalize_weights_sums_to_one_and_fills_missing():
    w = normalize_weights({"performance": 2, "scalability": 6}, CRITERIA)
    assert w == {"performance": 0.25, "scalability": 0.75, "complexity": 0.0}


@pytest.mark.parametrize("weights", [{}, {"performance": 0}, {"performance": -1, "scalability": 5}])
def test_normalize_weights_rejects_invalid(weights):
    with pytest.raises(ScoringError):
        normalize_weights(weights, CRITERIA)


def test_weighted_total_by_hand():
    # Equal weights: mono = (4 + 2 + 5) / 3, micro = (3 + 5 + 1) / 3
    r = evaluate([MONO, MICRO], CRITERIA, {"performance": 1, "scalability": 1, "complexity": 1})
    totals = {x.key: x.total for x in r.ranking}
    assert totals["mono"] == pytest.approx(11 / 3, abs=1e-4)
    assert totals["micro"] == pytest.approx(3.0, abs=1e-4)
    assert r.winner == "mono" and r.runner_up == "micro"
    assert [x.rank for x in r.ranking] == [1, 2]


def test_weights_change_the_winner():
    simple = evaluate([MONO, MICRO], CRITERIA, {"complexity": 10, "scalability": 1})
    scale = evaluate([MONO, MICRO], CRITERIA, {"complexity": 1, "scalability": 10})
    assert simple.winner == "mono"
    assert scale.winner == "micro"


def test_explanation_factors_and_tradeoffs():
    r = evaluate([MONO, MICRO], CRITERIA, {"performance": 3, "scalability": 2, "complexity": 5})
    assert r.winner == "mono"
    assert r.deciding_factors[0].criterion == "complexity"
    assert r.deciding_factors[0].phrase == "lower Complexity"
    assert [f.criterion for f in r.tradeoffs] == ["scalability"]
    assert "Monolithic is the most suitable" in r.summary
    assert "better Scalability" in r.summary


def test_zero_weight_criteria_are_not_factors():
    r = evaluate([MONO, MICRO], CRITERIA, {"performance": 5, "scalability": 0, "complexity": 0})
    assert {f.criterion for f in r.deciding_factors + r.tradeoffs} == {"performance"}


def test_sensitivity_detects_flip():
    # Close call: doubling scalability should flip it to microservices.
    r = evaluate([MONO, MICRO], CRITERIA, {"performance": 2, "scalability": 4, "complexity": 3})
    assert not r.robust
    assert any(f.criterion == "scalability" and f.new_winner == "micro" for f in r.sensitivity)
    assert "sensitive" in r.summary


def test_robust_when_clear_winner():
    r = evaluate([MONO, MICRO], CRITERIA, {"performance": 5, "complexity": 5})
    assert r.robust and r.sensitivity == []
    assert r.confidence == "clear"


def test_tie_is_reported():
    a = ArchitectureSpec("a", "Alpha", {"performance": 3, "scalability": 3, "complexity": 3})
    b = ArchitectureSpec("b", "Beta", {"performance": 3, "scalability": 3, "complexity": 3})
    r = evaluate([a, b], CRITERIA, {"performance": 1})
    assert r.confidence == "tie"
    assert not r.robust
    assert "tied" in r.summary


def test_requires_two_options():
    with pytest.raises(ScoringError):
        evaluate([MONO], CRITERIA, {"performance": 1})


def test_missing_rating_is_an_error():
    bad = ArchitectureSpec("bad", "Bad", {"performance": 3})
    with pytest.raises(ScoringError):
        evaluate([MONO, bad], CRITERIA, {"performance": 1})

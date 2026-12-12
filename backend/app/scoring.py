"""Weighted decision-matrix scoring.

Pure functions only: no database or web framework imports, so the decision
logic can be unit-tested in isolation.

Model
-----
* Every architecture has a raw rating of 1-5 for each criterion.
* Some criteria are "lower is better" (e.g. Complexity). Their raw rating is
  inverted (6 - raw) to an *effective* rating so that, for every criterion,
  a higher effective rating is better.
* The user gives each criterion a non-negative weight. Weights are normalised
  to sum to 1, so the weighted total is on the same 1-5 scale as the ratings.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MIN_RATING = 1
MAX_RATING = 5

# Margin (on the 1-5 scale) between first and second place.
CLEAR_MARGIN = 0.5
MODERATE_MARGIN = 0.2

# Weight multipliers tried by the sensitivity check.
SENSITIVITY_MULTIPLIERS: tuple[tuple[float, str], ...] = (
    (0.0, "removed"),
    (0.5, "halved"),
    (1.5, "increased by 50%"),
    (2.0, "doubled"),
)


@dataclass(frozen=True)
class CriterionSpec:
    key: str
    name: str
    higher_is_better: bool = True


@dataclass(frozen=True)
class ArchitectureSpec:
    key: str
    name: str
    ratings: dict[str, int]  # criterion key -> raw rating (1-5)


@dataclass
class CriterionBreakdown:
    criterion: str
    raw: int
    effective: int
    weight: float  # normalised, 0-1
    contribution: float  # weight * effective


@dataclass
class ArchitectureResult:
    key: str
    name: str
    total: float  # weighted score on the 1-5 scale
    percent: float  # total as a percentage of the maximum (5)
    rank: int
    breakdown: list[CriterionBreakdown]


@dataclass
class Factor:
    criterion: str
    criterion_name: str
    phrase: str  # e.g. "better Scalability" / "lower Complexity"
    weight: float
    difference: float  # weighted contribution difference (winner - runner-up)


@dataclass
class SensitivityFinding:
    criterion: str
    criterion_name: str
    change: str  # human-readable, e.g. "doubled"
    multiplier: float
    new_winner: str
    new_winner_name: str


@dataclass
class EvaluationResult:
    ranking: list[ArchitectureResult]
    weights: dict[str, float]  # normalised
    winner: str
    runner_up: str
    margin: float
    confidence: str  # "clear" | "moderate" | "close" | "tie"
    deciding_factors: list[Factor] = field(default_factory=list)
    tradeoffs: list[Factor] = field(default_factory=list)
    sensitivity: list[SensitivityFinding] = field(default_factory=list)
    robust: bool = True
    summary: str = ""


class ScoringError(ValueError):
    """Raised when the inputs cannot be evaluated."""


def effective_rating(raw: int, higher_is_better: bool) -> int:
    if not MIN_RATING <= raw <= MAX_RATING:
        raise ScoringError(f"Rating {raw} is outside {MIN_RATING}-{MAX_RATING}")
    return raw if higher_is_better else (MIN_RATING + MAX_RATING) - raw


def normalize_weights(
    weights: dict[str, float], criteria: list[CriterionSpec]
) -> dict[str, float]:
    """Return weights for the given criteria, scaled to sum to 1.

    Criteria missing from ``weights`` get weight 0. Negative weights are rejected.
    """
    raw = {c.key: float(weights.get(c.key, 0)) for c in criteria}
    if any(w < 0 for w in raw.values()):
        raise ScoringError("Weights must not be negative")
    total = sum(raw.values())
    if total <= 0:
        raise ScoringError("At least one criterion needs a weight above zero")
    return {k: w / total for k, w in raw.items()}


def _score_all(
    architectures: list[ArchitectureSpec],
    criteria: list[CriterionSpec],
    norm_weights: dict[str, float],
) -> list[ArchitectureResult]:
    results: list[ArchitectureResult] = []
    for arch in architectures:
        breakdown: list[CriterionBreakdown] = []
        for c in criteria:
            if c.key not in arch.ratings:
                raise ScoringError(f"{arch.name} has no rating for {c.name}")
            raw = arch.ratings[c.key]
            eff = effective_rating(raw, c.higher_is_better)
            w = norm_weights[c.key]
            breakdown.append(CriterionBreakdown(c.key, raw, eff, w, w * eff))
        total = sum(b.contribution for b in breakdown)
        results.append(
            ArchitectureResult(
                key=arch.key,
                name=arch.name,
                total=round(total, 4),
                percent=round(total / MAX_RATING * 100, 1),
                rank=0,
                breakdown=breakdown,
            )
        )
    # Highest score first; name as a deterministic tie-breaker.
    results.sort(key=lambda r: (-r.total, r.name))
    for i, r in enumerate(results, start=1):
        r.rank = i
    return results


def _winner_key(
    architectures: list[ArchitectureSpec],
    criteria: list[CriterionSpec],
    weights: dict[str, float],
) -> str:
    return _score_all(architectures, criteria, normalize_weights(weights, criteria))[0].key


def _phrase(c: CriterionSpec) -> str:
    return f"better {c.name}" if c.higher_is_better else f"lower {c.name}"


def _confidence(margin: float) -> str:
    if margin == 0:
        return "tie"
    if margin >= CLEAR_MARGIN:
        return "clear"
    if margin >= MODERATE_MARGIN:
        return "moderate"
    return "close"


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _sensitivity(
    architectures: list[ArchitectureSpec],
    criteria: list[CriterionSpec],
    weights: dict[str, float],
    winner: str,
) -> list[SensitivityFinding]:
    names = {a.key: a.name for a in architectures}
    findings: list[SensitivityFinding] = []
    for c in criteria:
        base = float(weights.get(c.key, 0))
        if base <= 0:
            continue
        for multiplier, label in SENSITIVITY_MULTIPLIERS:
            trial = {k: float(v) for k, v in weights.items()}
            trial[c.key] = base * multiplier
            if sum(trial.get(x.key, 0) for x in criteria) <= 0:
                continue
            new = _winner_key(architectures, criteria, trial)
            if new != winner:
                findings.append(
                    SensitivityFinding(c.key, c.name, label, multiplier, new, names[new])
                )
    return findings


def _build_summary(result: EvaluationResult, names: dict[str, str]) -> str:
    winner, runner = names[result.winner], names[result.runner_up]
    top, second = result.ranking[0], result.ranking[1]

    if result.confidence == "tie":
        parts = [
            f"{winner} and {runner} are tied at {top.total:.2f}/5 with these "
            "weights. Use the trade-offs below, or adjust the weights, to "
            "break the tie."
        ]
    else:
        parts = [
            f"{winner} is the most suitable option for this context, scoring "
            f"{top.total:.2f}/5 against {runner}'s {second.total:.2f}/5 "
            f"(a {result.confidence} margin of {result.margin:.2f})."
        ]

    if result.confidence == "tie":
        for name, factors in ((winner, result.deciding_factors), (runner, result.tradeoffs)):
            if factors:
                parts.append(f"{name} offers {_join([f.phrase for f in factors])}.")
    elif result.deciding_factors:
        bits = [f"{f.phrase} ({f.weight:.0%} weight)" for f in result.deciding_factors]
        parts.append(f"It wins mainly on {_join(bits)}.")

    if result.tradeoffs and result.confidence != "tie":
        bits = [f.phrase for f in result.tradeoffs]
        parts.append(
            f"The trade-off: {runner} offers {_join(bits)}, which choosing "
            f"{winner} gives up."
        )

    if result.robust:
        parts.append(
            "The recommendation holds even if any single criterion's weight "
            "is removed, halved, increased by 50% or doubled."
        )
    elif result.sensitivity:
        f = result.sensitivity[0]
        parts.append(
            f"Treat this with care: the result is sensitive to the weights. "
            f"For example, {f.new_winner_name} would win if the "
            f"{f.criterion_name} weight were {f.change}."
        )
    return " ".join(parts)


def evaluate(
    architectures: list[ArchitectureSpec],
    criteria: list[CriterionSpec],
    weights: dict[str, float],
    max_factors: int = 3,
) -> EvaluationResult:
    """Score and rank the architectures, and explain the outcome."""
    if len(architectures) < 2:
        raise ScoringError("Select at least two architectures to compare")
    if not criteria:
        raise ScoringError("At least one criterion is required")

    norm = normalize_weights(weights, criteria)
    ranking = _score_all(architectures, criteria, norm)
    top, second = ranking[0], ranking[1]
    margin = round(top.total - second.total, 4)

    by_key = {c.key: c for c in criteria}
    top_bd = {b.criterion: b for b in top.breakdown}
    diffs: list[Factor] = []
    for b in second.breakdown:
        c = by_key[b.criterion]
        d = top_bd[b.criterion].contribution - b.contribution
        if norm[c.key] > 0 and d != 0:
            diffs.append(Factor(c.key, c.name, _phrase(c), norm[c.key], round(d, 4)))

    deciding = sorted((f for f in diffs if f.difference > 0), key=lambda f: -f.difference)
    tradeoffs = sorted((f for f in diffs if f.difference < 0), key=lambda f: f.difference)

    result = EvaluationResult(
        ranking=ranking,
        weights=norm,
        winner=top.key,
        runner_up=second.key,
        margin=margin,
        confidence=_confidence(margin),
        deciding_factors=deciding[:max_factors],
        tradeoffs=tradeoffs[:max_factors],
    )
    result.sensitivity = _sensitivity(architectures, criteria, weights, top.key)
    result.robust = not result.sensitivity and result.confidence != "tie"
    result.summary = _build_summary(result, {a.key: a.name for a in architectures})
    return result

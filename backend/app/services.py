"""Glue between the database and the pure scoring engine."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import models, scoring
from .schemas import AnalysisOut, AnalysisSummaryOut, EvaluationInput, OverrideIn


class InputError(ValueError):
    """Invalid user input (unknown keys, bad weights, ...)."""


def list_criteria(db: Session) -> list[models.Criterion]:
    return list(db.scalars(select(models.Criterion).order_by(models.Criterion.sort_order)))


def list_architectures(db: Session) -> list[models.Architecture]:
    stmt = (
        select(models.Architecture)
        .options(selectinload(models.Architecture.ratings))
        .order_by(models.Architecture.sort_order)
    )
    return list(db.scalars(stmt))


def validate_input(db: Session, data: EvaluationInput) -> None:
    arch_keys = {a.key for a in list_architectures(db)}
    crit_keys = {c.key for c in list_criteria(db)}

    unknown = [k for k in data.options if k not in arch_keys]
    if unknown:
        raise InputError(f"Unknown architecture(s): {', '.join(unknown)}")
    if len(set(data.options)) != len(data.options):
        raise InputError("Each architecture can only be selected once")

    unknown = [k for k in data.weights if k not in crit_keys]
    if unknown:
        raise InputError(f"Unknown criterion/criteria: {', '.join(unknown)}")
    if any(not 0 <= w <= 10 for w in data.weights.values()):
        raise InputError("Weights must be between 0 and 10")
    if sum(data.weights.values()) <= 0:
        raise InputError("At least one criterion needs a weight above zero")

    seen = set()
    for o in data.overrides:
        if o.architecture not in data.options:
            raise InputError(f"Override for '{o.architecture}', which is not a selected option")
        if o.criterion not in crit_keys:
            raise InputError(f"Override for unknown criterion '{o.criterion}'")
        if (o.architecture, o.criterion) in seen:
            raise InputError("Duplicate override for the same architecture and criterion")
        seen.add((o.architecture, o.criterion))


def evaluate(db: Session, data: EvaluationInput) -> scoring.EvaluationResult:
    validate_input(db, data)
    criteria = [
        scoring.CriterionSpec(c.key, c.name, c.higher_is_better) for c in list_criteria(db)
    ]
    archs = {a.key: a for a in list_architectures(db)}
    overrides = {(o.architecture, o.criterion): o.score for o in data.overrides}

    specs = []
    for key in data.options:
        a = archs[key]
        ratings = {r.criterion_key: r.score for r in a.ratings}
        for c in criteria:
            if (key, c.key) in overrides:
                ratings[c.key] = overrides[(key, c.key)]
        specs.append(scoring.ArchitectureSpec(a.key, a.name, ratings))

    try:
        return scoring.evaluate(specs, criteria, {k: float(v) for k, v in data.weights.items()})
    except scoring.ScoringError as e:
        raise InputError(str(e)) from e


# ---------- Analysis persistence ----------
def _utc(dt: datetime) -> datetime:
    """SQLite drops tzinfo; stored values are always UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _status(a: models.Analysis) -> str:
    return "decided" if a.chosen_architecture else "draft"


def to_summary(a: models.Analysis) -> AnalysisSummaryOut:
    return AnalysisSummaryOut(
        id=a.id,
        title=a.title,
        options=[o.architecture_key for o in a.options],
        chosen_architecture=a.chosen_architecture,
        status=_status(a),
        created_at=_utc(a.created_at),
        updated_at=_utc(a.updated_at),
    )


def to_out(a: models.Analysis) -> AnalysisOut:
    return AnalysisOut(
        **to_summary(a).model_dump(),
        context=a.context,
        weights={w.criterion_key: w.weight for w in a.weights},
        overrides=[
            OverrideIn(
                architecture=o.architecture_key,
                criterion=o.criterion_key,
                score=o.score,
                rationale=o.rationale,
            )
            for o in a.overrides
        ],
        decision_notes=a.decision_notes,
    )


def to_input(a: models.Analysis) -> EvaluationInput:
    out = to_out(a)
    return EvaluationInput(options=out.options, weights=out.weights, overrides=out.overrides)


def apply_input(a: models.Analysis, data) -> None:
    """Replace an analysis' title, context, options, weights and overrides."""
    a.title = data.title.strip()
    a.updated_at = models.utcnow()
    a.context = data.context
    a.options = [
        models.AnalysisOption(architecture_key=k, position=i) for i, k in enumerate(data.options)
    ]
    a.weights = [
        models.AnalysisWeight(criterion_key=k, weight=w) for k, w in data.weights.items()
    ]
    a.overrides = [
        models.RatingOverride(
            architecture_key=o.architecture,
            criterion_key=o.criterion,
            score=o.score,
            rationale=o.rationale,
        )
        for o in data.overrides
    ]
    # A decision for an architecture that is no longer an option is stale.
    if a.chosen_architecture and a.chosen_architecture not in data.options:
        a.chosen_architecture = None


def get_analysis(db: Session, analysis_id: int) -> models.Analysis | None:
    stmt = (
        select(models.Analysis)
        .where(models.Analysis.id == analysis_id)
        .options(
            selectinload(models.Analysis.options),
            selectinload(models.Analysis.weights),
            selectinload(models.Analysis.overrides),
        )
    )
    return db.scalars(stmt).first()

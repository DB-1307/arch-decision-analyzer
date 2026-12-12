"""Load the built-in knowledge base into the database (idempotent upsert)."""

from sqlalchemy.orm import Session

from . import models
from .seed_data import ARCHITECTURES, CRITERIA


def seed(db: Session) -> None:
    for i, c in enumerate(CRITERIA):
        db.merge(models.Criterion(sort_order=i, **c))
    db.flush()
    for i, a in enumerate(ARCHITECTURES):
        data = {k: v for k, v in a.items() if k != "ratings"}
        db.merge(models.Architecture(sort_order=i, **data))
        db.flush()
        for crit_key, (score, rationale) in a["ratings"].items():
            db.merge(
                models.Rating(
                    architecture_key=a["key"],
                    criterion_key=crit_key,
                    score=score,
                    rationale=rationale,
                )
            )
    db.commit()

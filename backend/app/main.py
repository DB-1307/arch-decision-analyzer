import os
import re
from collections.abc import Iterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import models, schemas, services
from .adr import render_adr
from .db import Base, make_engine, make_sessionmaker
from .seed import seed
from .seed_data import PRESETS

DEFAULT_DATABASE_URL = "sqlite:///./analyzer.db"


def get_db(request: Request) -> Iterator[Session]:
    db = request.app.state.SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _load_or_404(db: Session, analysis_id: int) -> models.Analysis:
    a = services.get_analysis(db, analysis_id)
    if a is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return a


def _bad_request(e: Exception) -> HTTPException:
    return HTTPException(status_code=422, detail=str(e))


def create_app(database_url: str | None = None) -> FastAPI:
    url = database_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    engine = make_engine(url)
    SessionLocal = make_sessionmaker(engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        Base.metadata.create_all(engine)
        with SessionLocal() as db:
            seed(db)
        yield
        engine.dispose()

    app = FastAPI(
        title="Mini Architecture Decision Analyzer",
        description="Compare software architectures with a weighted decision matrix "
        "and document the outcome as an ADR.",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.SessionLocal = SessionLocal
    origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in origins.split(",") if o.strip()],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---------- Library ----------
    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/criteria", response_model=list[schemas.CriterionOut])
    def get_criteria(db: Session = Depends(get_db)):
        return services.list_criteria(db)

    @app.get("/api/architectures", response_model=list[schemas.ArchitectureOut])
    def get_architectures(db: Session = Depends(get_db)):
        order = {c.key: c.sort_order for c in services.list_criteria(db)}
        return [
            schemas.ArchitectureOut(
                key=a.key,
                name=a.name,
                summary=a.summary,
                pros=a.pros,
                cons=a.cons,
                best_for=a.best_for,
                ratings=[
                    schemas.RatingOut(criterion=r.criterion_key, score=r.score, rationale=r.rationale)
                    for r in sorted(a.ratings, key=lambda r: order.get(r.criterion_key, 0))
                ],
            )
            for a in services.list_architectures(db)
        ]

    @app.get("/api/presets", response_model=list[schemas.PresetOut])
    def get_presets():
        return PRESETS

    # ---------- Stateless evaluation (live preview) ----------
    @app.post("/api/evaluate", response_model=schemas.EvaluationOut)
    def evaluate(data: schemas.EvaluationInput, db: Session = Depends(get_db)):
        try:
            return services.evaluate(db, data)
        except services.InputError as e:
            raise _bad_request(e)

    # ---------- Saved analyses ----------
    @app.get("/api/analyses", response_model=list[schemas.AnalysisSummaryOut])
    def list_analyses(db: Session = Depends(get_db)):
        stmt = (
            select(models.Analysis)
            .options(selectinload(models.Analysis.options))
            .order_by(models.Analysis.updated_at.desc(), models.Analysis.id.desc())
        )
        return [services.to_summary(a) for a in db.scalars(stmt)]

    @app.post("/api/analyses", response_model=schemas.AnalysisOut, status_code=201)
    def create_analysis(data: schemas.AnalysisIn, db: Session = Depends(get_db)):
        try:
            services.validate_input(db, data)
        except services.InputError as e:
            raise _bad_request(e)
        a = models.Analysis()
        services.apply_input(a, data)
        db.add(a)
        db.commit()
        return services.to_out(_load_or_404(db, a.id))

    @app.get("/api/analyses/{analysis_id}", response_model=schemas.AnalysisOut)
    def get_analysis(analysis_id: int, db: Session = Depends(get_db)):
        return services.to_out(_load_or_404(db, analysis_id))

    @app.put("/api/analyses/{analysis_id}", response_model=schemas.AnalysisOut)
    def update_analysis(analysis_id: int, data: schemas.AnalysisIn, db: Session = Depends(get_db)):
        a = _load_or_404(db, analysis_id)
        try:
            services.validate_input(db, data)
        except services.InputError as e:
            raise _bad_request(e)
        # Replace child rows: delete the old ones first so primary keys can be reused.
        a.options, a.weights, a.overrides = [], [], []
        db.flush()
        services.apply_input(a, data)
        db.commit()
        return services.to_out(_load_or_404(db, analysis_id))

    @app.put("/api/analyses/{analysis_id}/decision", response_model=schemas.AnalysisOut)
    def record_decision(analysis_id: int, data: schemas.DecisionIn, db: Session = Depends(get_db)):
        a = _load_or_404(db, analysis_id)
        options = [o.architecture_key for o in a.options]
        if data.chosen_architecture is not None and data.chosen_architecture not in options:
            raise HTTPException(422, "The chosen architecture must be one of the analysis' options")
        a.chosen_architecture = data.chosen_architecture
        a.decision_notes = data.decision_notes
        a.updated_at = models.utcnow()
        db.commit()
        return services.to_out(_load_or_404(db, analysis_id))

    @app.delete("/api/analyses/{analysis_id}", status_code=204)
    def delete_analysis(analysis_id: int, db: Session = Depends(get_db)):
        db.delete(_load_or_404(db, analysis_id))
        db.commit()
        return Response(status_code=204)

    @app.get("/api/analyses/{analysis_id}/result", response_model=schemas.EvaluationOut)
    def analysis_result(analysis_id: int, db: Session = Depends(get_db)):
        a = _load_or_404(db, analysis_id)
        try:
            return services.evaluate(db, services.to_input(a))
        except services.InputError as e:
            raise _bad_request(e)

    @app.get("/api/analyses/{analysis_id}/adr")
    def analysis_adr(analysis_id: int, db: Session = Depends(get_db)):
        a = _load_or_404(db, analysis_id)
        try:
            result = services.evaluate(db, services.to_input(a))
        except services.InputError as e:
            raise _bad_request(e)
        md = render_adr(
            a,
            result,
            {x.key: x for x in services.list_architectures(db)},
            services.list_criteria(db),
            {(o.architecture_key, o.criterion_key): o.rationale for o in a.overrides},
        )
        slug = re.sub(r"[^a-z0-9]+", "-", a.title.lower()).strip("-")[:60] or "decision"
        return Response(
            content=md,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="adr-{a.id:03d}-{slug}.md"'},
        )

    return app


app = create_app()

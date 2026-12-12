from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---------- Library ----------
class RatingOut(BaseModel):
    criterion: str
    score: int
    rationale: str


class ArchitectureOut(BaseModel):
    key: str
    name: str
    summary: str
    pros: list[str]
    cons: list[str]
    best_for: list[str]
    ratings: list[RatingOut]


class CriterionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    description: str
    higher_is_better: bool
    default_weight: int


class PresetOut(BaseModel):
    key: str
    name: str
    description: str
    weights: dict[str, int]


# ---------- Analysis input ----------
class OverrideIn(BaseModel):
    architecture: str
    criterion: str
    score: int = Field(ge=1, le=5)
    rationale: str = Field(default="", max_length=2000)


class EvaluationInput(BaseModel):
    options: list[str] = Field(min_length=2, max_length=10)
    weights: dict[str, int]
    overrides: list[OverrideIn] = []


class AnalysisIn(EvaluationInput):
    title: str = Field(min_length=1, max_length=200)
    context: str = Field(default="", max_length=10_000)


class DecisionIn(BaseModel):
    chosen_architecture: str | None = None
    decision_notes: str = Field(default="", max_length=10_000)


# ---------- Analysis output ----------
class AnalysisSummaryOut(BaseModel):
    id: int
    title: str
    options: list[str]
    chosen_architecture: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class AnalysisOut(AnalysisSummaryOut):
    context: str
    weights: dict[str, int]
    overrides: list[OverrideIn]
    decision_notes: str


# ---------- Evaluation result ----------
class CriterionBreakdownOut(BaseModel):
    criterion: str
    raw: int
    effective: int
    weight: float
    contribution: float


class ArchitectureResultOut(BaseModel):
    key: str
    name: str
    total: float
    percent: float
    rank: int
    breakdown: list[CriterionBreakdownOut]


class FactorOut(BaseModel):
    criterion: str
    criterion_name: str
    phrase: str
    weight: float
    difference: float


class SensitivityOut(BaseModel):
    criterion: str
    criterion_name: str
    change: str
    multiplier: float
    new_winner: str
    new_winner_name: str


class EvaluationOut(BaseModel):
    ranking: list[ArchitectureResultOut]
    weights: dict[str, float]
    winner: str
    runner_up: str
    margin: float
    confidence: str
    deciding_factors: list[FactorOut]
    tradeoffs: list[FactorOut]
    sensitivity: list[SensitivityOut]
    robust: bool
    summary: str

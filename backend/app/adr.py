"""Render an analysis as an Architecture Decision Record (Markdown)."""

from . import models
from .scoring import EvaluationResult


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def render_adr(
    analysis: models.Analysis,
    result: EvaluationResult,
    architectures: dict[str, models.Architecture],
    criteria: list[models.Criterion],
    overrides: dict[tuple[str, str], str],
) -> str:
    """``overrides`` maps (architecture, criterion) to the override rationale."""
    options = [o.architecture_key for o in analysis.options]
    chosen = analysis.chosen_architecture
    recommended = result.winner
    status = "Accepted" if chosen else "Proposed"
    date = (analysis.updated_at or analysis.created_at).date().isoformat()
    by_key = {r.key: r for r in result.ranking}
    weighted = [c for c in criteria if result.weights.get(c.key, 0) > 0]

    out: list[str] = []
    out.append(f"# ADR-{analysis.id:03d}: {analysis.title}\n")
    out.append(f"- **Status:** {status}")
    out.append(f"- **Date:** {date}")
    out.append(f"- **Recommended by analysis:** {architectures[recommended].name}")
    if chosen:
        out.append(f"- **Chosen:** {architectures[chosen].name}")
    out.append("")

    out.append("## Context\n")
    out.append((analysis.context.strip() or "_No context provided._") + "\n")

    out.append("### Decision drivers\n")
    out.append("| Criterion | Weight | Direction |")
    out.append("|---|---:|---|")
    for c in weighted:
        direction = "higher is better" if c.higher_is_better else "lower is better"
        out.append(f"| {c.name} | {result.weights[c.key]:.0%} | {direction} |")
    out.append("")

    out.append("## Considered options\n")
    for key in options:
        a = architectures[key]
        out.append(f"- **{a.name}**: {a.summary}")
    out.append("")

    out.append("## Evaluation\n")
    out.append("Raw ratings on a 1-5 scale. For criteria where lower is better, the score is "
               "inverted before weighting. Ratings marked * were adjusted for this decision.\n")
    out.append("| Criterion (weight) | " + " | ".join(architectures[k].name for k in options) + " |")
    out.append("|---|" + "---:|" * len(options))
    for c in weighted:
        cells = []
        for k in options:
            bd = next(b for b in by_key[k].breakdown if b.criterion == c.key)
            mark = "*" if (k, c.key) in overrides else ""
            cells.append(f"{bd.raw}{mark}")
        out.append(f"| {c.name} ({result.weights[c.key]:.0%}) | " + " | ".join(cells) + " |")
    out.append("| **Weighted score (of 5)** | "
               + " | ".join(f"**{by_key[k].total:.2f}**" for k in options) + " |")
    out.append("")
    if overrides:
        out.append("Adjusted ratings:\n")
        for (k, ck), why in overrides.items():
            cname = next(c.name for c in criteria if c.key == ck)
            out.append(f"- {architectures[k].name} / {cname}: {why or '_no reason given_'}")
        out.append("")

    out.append("### Analysis summary\n")
    out.append(result.summary + "\n")

    out.append("## Decision\n")
    if chosen:
        out.append(f"Chosen option: **{architectures[chosen].name}**.\n")
        if chosen != recommended:
            out.append(f"Note: the weighted analysis recommended {architectures[recommended].name}; "
                       "the reasons for choosing differently are recorded below.\n")
    else:
        out.append("_No option has been chosen yet._\n")
    if analysis.decision_notes.strip():
        out.append(analysis.decision_notes.strip() + "\n")

    subject = architectures[chosen or recommended]
    out.append("## Consequences\n")
    out.append("### Positive\n")
    out.extend(f"- {_cell(p)}" for p in subject.pros)
    out.append("")
    out.append("### Negative\n")
    out.extend(f"- {_cell(c)}" for c in subject.cons)
    out.append("")
    if result.sensitivity:
        out.append("### Sensitivity\n")
        for f in result.sensitivity:
            out.append(f"- If the {f.criterion_name} weight were {f.change}, "
                       f"{f.new_winner_name} would score highest.")
        out.append("")
    return "\n".join(out)

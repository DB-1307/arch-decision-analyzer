import type { Evaluation } from '../api'
import { archColor, pct } from '../format'
import { useLibrary } from '../library'

const CONFIDENCE: Record<Evaluation['confidence'], string> = {
  clear: 'Clear winner',
  moderate: 'Moderate lead',
  close: 'Close call',
  tie: 'Tie',
}

export function SummaryPanel({ result }: { result: Evaluation }) {
  const { architectures, archByKey } = useLibrary()
  const winner = result.ranking[0]
  const runner = archByKey[result.runner_up]

  return (
    <section className="summary" aria-live="polite">
      <div className="hero">
        <span className="swatch swatch-lg" style={{ background: archColor(winner.key, architectures) }} />
        <div>
          <p className="eyebrow">{result.confidence === 'tie' ? 'Tied for first' : 'Recommended'}</p>
          <p className="hero-name">{winner.name}</p>
        </div>
        <div className="hero-score">
          <span className="hero-number">{winner.total.toFixed(2)}</span>
          <span className="muted"> / 5</span>
        </div>
        <span className={`badge badge-${result.confidence}`}>
          {CONFIDENCE[result.confidence]}
          {result.confidence !== 'tie' && ` · +${result.margin.toFixed(2)}`}
        </span>
      </div>

      <p className="summary-text">{result.summary}</p>

      <div className="factor-grid">
        <div>
          <h4>Why {winner.name}</h4>
          {result.deciding_factors.length ? (
            <ul className="factors">
              {result.deciding_factors.map((f) => (
                <li key={f.criterion}>
                  <span className="icon-good" aria-hidden>▲</span> {cap(f.phrase)} <span className="muted">({pct(f.weight)} weight)</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">No single criterion stands out.</p>
          )}
        </div>
        <div>
          <h4>What you give up vs {runner.name}</h4>
          {result.tradeoffs.length ? (
            <ul className="factors">
              {result.tradeoffs.map((f) => (
                <li key={f.criterion}>
                  <span className="icon-bad" aria-hidden>▼</span> {cap(f.phrase)} <span className="muted">({pct(f.weight)} weight)</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">Nothing: it is at least as good on every weighted criterion.</p>
          )}
        </div>
        <div>
          <h4>Sensitivity</h4>
          {result.robust ? (
            <p>
              <span className="icon-good" aria-hidden>✓</span> Robust: the winner stays the same if any one weight is removed, halved or doubled.
            </p>
          ) : result.sensitivity.length ? (
            <ul className="factors">
              {result.sensitivity.slice(0, 4).map((s, i) => (
                <li key={i}>
                  <span className="icon-warn" aria-hidden>!</span> {s.criterion_name} weight {s.change} → <strong>{s.new_winner_name}</strong> wins
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">Tied: adjust weights to separate the options.</p>
          )}
        </div>
      </div>
    </section>
  )
}

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

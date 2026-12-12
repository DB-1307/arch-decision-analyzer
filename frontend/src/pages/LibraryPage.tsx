import { archColor, ratingLabel } from '../format'
import { useLibrary } from '../library'

/** Reference view of the built-in knowledge base. */
export function LibraryPage() {
  const { architectures, criteria, critByKey } = useLibrary()
  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Architecture library</h1>
          <p className="muted">
            Default ratings (1–5) used by every analysis. Ratings are opinionated starting points; adjust them per decision
            in the comparison matrix.
          </p>
        </div>
      </header>
      <div className="library-grid">
        {architectures.map((a) => (
          <article key={a.key} className="card">
            <h3>
              <span className="swatch" style={{ background: archColor(a.key, architectures) }} />
              {a.name}
            </h3>
            <p className="muted small">{a.summary}</p>
            <dl className="rating-list">
              {a.ratings.map((r) => {
                const c = critByKey[r.criterion]
                return (
                  <div key={r.criterion} title={r.rationale}>
                    <dt>{c.name}</dt>
                    <dd>
                      <span className="meter" aria-hidden>
                        {[1, 2, 3, 4, 5].map((i) => (
                          <span key={i} className={i <= r.score ? 'on' : ''} />
                        ))}
                      </span>
                      <span className="small">{ratingLabel(r.score, c)}</span>
                    </dd>
                    <p className="rationale">{r.rationale}</p>
                  </div>
                )
              })}
            </dl>
          </article>
        ))}
      </div>
      <section className="panel">
        <h3>Criteria</h3>
        <dl className="criteria-list">
          {criteria.map((c) => (
            <div key={c.key}>
              <dt>
                {c.name} {!c.higher_is_better && <span className="tag">lower is better</span>}
              </dt>
              <dd className="muted">{c.description}</dd>
            </div>
          ))}
        </dl>
      </section>
    </div>
  )
}

import { archColor } from '../format'
import { useLibrary } from '../library'

export function ProsCons({ options }: { options: string[] }) {
  const { architectures, archByKey } = useLibrary()
  return (
    <div className="proscons">
      {options.map((k) => {
        const a = archByKey[k]
        return (
          <article key={k} className="card">
            <h4>
              <span className="swatch" style={{ background: archColor(k, architectures) }} />
              {a.name}
            </h4>
            <p className="muted small">{a.summary}</p>
            <h5>Advantages</h5>
            <ul className="plain">
              {a.pros.map((p) => (
                <li key={p}><span className="icon-good" aria-hidden>+</span> {p}</li>
              ))}
            </ul>
            <h5>Disadvantages</h5>
            <ul className="plain">
              {a.cons.map((c) => (
                <li key={c}><span className="icon-bad" aria-hidden>−</span> {c}</li>
              ))}
            </ul>
            <h5>Best for</h5>
            <div className="chips">
              {a.best_for.map((b) => (
                <span key={b} className="chip chip-static">{b}</span>
              ))}
            </div>
          </article>
        )
      })}
    </div>
  )
}

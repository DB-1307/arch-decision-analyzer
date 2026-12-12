import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AnalysisSummary } from '../api'
import { archColor, relativeTime } from '../format'
import { useLibrary } from '../library'

export function AnalysesPage() {
  const { architectures, archByKey } = useLibrary()
  const [items, setItems] = useState<AnalysisSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.listAnalyses().then(setItems).catch((e: Error) => setError(e.message))
  }, [])

  const remove = async (a: AnalysisSummary) => {
    if (!window.confirm(`Delete "${a.title}"? This cannot be undone.`)) return
    try {
      await api.deleteAnalysis(a.id)
      setItems((xs) => xs?.filter((x) => x.id !== a.id) ?? null)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>Architecture decisions</h1>
          <p className="muted">Compare architecture options against weighted quality attributes and record the outcome.</p>
        </div>
        <div className="actions">
          <Link className="btn" to="/analyses/new?example=1">Try the example</Link>
          <Link className="btn btn-primary" to="/analyses/new">New analysis</Link>
        </div>
      </header>

      {error && <div className="notice notice-error">{error}</div>}
      {items === null && !error && <p className="muted">Loading…</p>}
      {items?.length === 0 && (
        <div className="empty">
          <h2>No analyses yet</h2>
          <p className="muted">
            Start with the university course registration example to see how it works, or create your own.
          </p>
          <Link className="btn btn-primary" to="/analyses/new?example=1">Open the example</Link>
        </div>
      )}
      {items && items.length > 0 && (
        <div className="table-wrap">
          <table className="list">
            <thead>
              <tr>
                <th scope="col">Decision</th>
                <th scope="col">Options</th>
                <th scope="col">Status</th>
                <th scope="col">Updated</th>
                <th scope="col"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td>
                    <Link to={`/analyses/${a.id}`} className="strong">{a.title}</Link>
                  </td>
                  <td>
                    <div className="chips">
                      {a.options.map((k) => (
                        <span key={k} className={`chip chip-static${a.chosen_architecture === k ? ' is-active' : ''}`}>
                          <span className="swatch" style={{ background: archColor(k, architectures) }} />
                          {archByKey[k]?.name ?? k}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td>
                    {a.status === 'decided' ? (
                      <span className="badge badge-clear">✓ Decided: {archByKey[a.chosen_architecture!]?.name}</span>
                    ) : (
                      <span className="badge">Draft</span>
                    )}
                  </td>
                  <td className="muted">{relativeTime(a.updated_at)}</td>
                  <td className="row-actions">
                    <a className="btn btn-ghost" href={api.adrUrl(a.id)} download>ADR</a>
                    <button type="button" className="btn btn-ghost danger" onClick={() => remove(a)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

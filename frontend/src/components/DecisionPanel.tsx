import { useEffect, useState } from 'react'
import { api, type Analysis } from '../api'
import { archColor } from '../format'
import { useLibrary } from '../library'

interface Props {
  analysis: Analysis | null
  recommended: string | null
  dirty: boolean
  onSaved: (a: Analysis) => void
}

/** Record the final choice and export the result as an ADR. */
export function DecisionPanel({ analysis, recommended, dirty, onSaved }: Props) {
  const { architectures, archByKey } = useLibrary()
  const [chosen, setChosen] = useState<string | null>(analysis?.chosen_architecture ?? null)
  const [notes, setNotes] = useState(analysis?.decision_notes ?? '')
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState<string | null>(null)

  useEffect(() => {
    setChosen(analysis?.chosen_architecture ?? null)
    setNotes(analysis?.decision_notes ?? '')
  }, [analysis?.id, analysis?.chosen_architecture, analysis?.decision_notes])

  if (!analysis) return <p className="muted">Save the analysis to record a decision and export an ADR.</p>

  const save = async () => {
    setSaving(true)
    setMessage(null)
    try {
      onSaved(await api.recordDecision(analysis.id, chosen, notes))
      setMessage('Decision saved.')
    } catch (e) {
      setMessage((e as Error).message)
    } finally {
      setSaving(false)
    }
  }

  const changed = chosen !== analysis.chosen_architecture || notes !== analysis.decision_notes

  return (
    <div className="decision">
      <fieldset className="choice-list">
        <legend className="sr-only">Chosen architecture</legend>
        {analysis.options.map((k) => (
          <label key={k} className={`choice${chosen === k ? ' is-selected' : ''}`}>
            <input type="radio" name="chosen" checked={chosen === k} onChange={() => setChosen(k)} />
            <span className="swatch" style={{ background: archColor(k, architectures) }} />
            {archByKey[k].name}
            {k === recommended && <span className="tag tag-accent">recommended</span>}
          </label>
        ))}
        <label className={`choice${chosen === null ? ' is-selected' : ''}`}>
          <input type="radio" name="chosen" checked={chosen === null} onChange={() => setChosen(null)} />
          Undecided
        </label>
      </fieldset>
      {chosen && recommended && chosen !== recommended && (
        <p className="notice notice-warn">This differs from the analysis' recommendation. Record why below so the ADR explains it.</p>
      )}
      <label className="field">
        <span>Decision notes</span>
        <textarea rows={4} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Rationale, assumptions, constraints, who agreed…" />
      </label>
      <div className="actions">
        <button type="button" className="btn btn-primary" onClick={save} disabled={saving || !changed}>
          {saving ? 'Saving…' : 'Save decision'}
        </button>
        <a className={`btn${dirty ? ' is-disabled' : ''}`} href={dirty ? undefined : api.adrUrl(analysis.id)} download aria-disabled={dirty}>
          Export ADR (Markdown)
        </a>
        {message && <span className="muted small">{message}</span>}
      </div>
      {dirty && <p className="hint">Save your changes to export an up-to-date ADR.</p>}
    </div>
  )
}

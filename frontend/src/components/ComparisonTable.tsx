import { useEffect, useRef, useState } from 'react'
import type { Evaluation, Override } from '../api'
import { archColor, effective, pct, ratingLabel } from '../format'
import { useLibrary } from '../library'

interface Props {
  options: string[]
  weights: Record<string, number>
  overrides: Override[]
  result: Evaluation | null
  onOverridesChange: (o: Override[]) => void
}

/**
 * Criteria x options matrix. Each cell shows the rating and its rationale;
 * clicking a cell lets the user adjust the rating for this decision only.
 */
export function ComparisonTable({ options, weights, overrides, result, onOverridesChange }: Props) {
  const { architectures, archByKey, criteria } = useLibrary()
  const [editing, setEditing] = useState<{ arch: string; crit: string } | null>(null)
  const total = criteria.reduce((s, c) => s + (weights[c.key] ?? 0), 0)

  const findOverride = (arch: string, crit: string) =>
    overrides.find((o) => o.architecture === arch && o.criterion === crit)

  const setOverride = (arch: string, crit: string, next: Override | null) => {
    const rest = overrides.filter((o) => !(o.architecture === arch && o.criterion === crit))
    onOverridesChange(next ? [...rest, next] : rest)
  }

  return (
    <div className="table-wrap">
      <table className="matrix">
        <thead>
          <tr>
            <th scope="col">Criterion</th>
            <th scope="col" className="num">Weight</th>
            {options.map((k) => (
              <th key={k} scope="col">
                <span className="swatch" style={{ background: archColor(k, architectures) }} />
                {archByKey[k].name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {criteria.map((c) => {
            const w = weights[c.key] ?? 0
            return (
              <tr key={c.key} className={w === 0 ? 'is-off' : ''}>
                <th scope="row">
                  {c.name}
                  {!c.higher_is_better && <span className="tag">lower is better</span>}
                </th>
                <td className="num muted">{w > 0 && total > 0 ? pct(w / total) : 'off'}</td>
                {options.map((k) => {
                  const base = archByKey[k].ratings.find((r) => r.criterion === c.key)!
                  const ov = findOverride(k, c.key)
                  const score = ov?.score ?? base.score
                  const isEditing = editing?.arch === k && editing.crit === c.key
                  return (
                    <td key={k} className="cell">
                      <button
                        type="button"
                        className={`rating r${effective(score, c)}${ov ? ' is-overridden' : ''}`}
                        onClick={() => setEditing(isEditing ? null : { arch: k, crit: c.key })}
                        aria-expanded={isEditing}
                        title="Click to adjust this rating for this decision"
                      >
                        <span className="rating-score">{score}</span>
                        <span className="rating-label">{ratingLabel(score, c)}</span>
                        {ov && <span className="adjusted">adjusted</span>}
                      </button>
                      <p className="rationale">{ov ? ov.rationale || 'Adjusted for this decision.' : base.rationale}</p>
                      {isEditing && (
                        <RatingEditor
                          criterionName={c.name}
                          archName={archByKey[k].name}
                          labelFor={(s) => ratingLabel(s, c)}
                          baseScore={base.score}
                          current={ov}
                          onSave={(score, rationale) => {
                            setOverride(k, c.key, score === base.score && !rationale ? null : { architecture: k, criterion: c.key, score, rationale })
                            setEditing(null)
                          }}
                          onReset={() => {
                            setOverride(k, c.key, null)
                            setEditing(null)
                          }}
                          onClose={() => setEditing(null)}
                        />
                      )}
                    </td>
                  )
                })}
              </tr>
            )
          })}
        </tbody>
        {result && (
          <tfoot>
            <tr>
              <th scope="row">Weighted score</th>
              <td className="num muted">100%</td>
              {options.map((k) => {
                const r = result.ranking.find((x) => x.key === k)
                return (
                  <td key={k} className={`total${r?.rank === 1 ? ' is-winner' : ''}`}>
                    {r ? `${r.total.toFixed(2)} / 5` : '–'}
                    {r && <span className="rank">#{r.rank}</span>}
                  </td>
                )
              })}
            </tr>
          </tfoot>
        )}
      </table>
    </div>
  )
}

interface EditorProps {
  criterionName: string
  archName: string
  labelFor: (score: number) => string
  baseScore: number
  current?: Override
  onSave: (score: number, rationale: string) => void
  onReset: () => void
  onClose: () => void
}

function RatingEditor({ criterionName, archName, labelFor, baseScore, current, onSave, onReset, onClose }: EditorProps) {
  const [score, setScore] = useState(current?.score ?? baseScore)
  const [why, setWhy] = useState(current?.rationale ?? '')
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    const onClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node) && !(e.target as HTMLElement).closest('.rating')) onClose()
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('mousedown', onClick)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.removeEventListener('mousedown', onClick)
    }
  }, [onClose])

  return (
    <div className="popover" ref={ref} role="dialog" aria-label={`Adjust ${criterionName} for ${archName}`}>
      <p className="popover-title">
        {archName}: {criterionName}
      </p>
      <div className="score-picker" role="radiogroup">
        {[1, 2, 3, 4, 5].map((s) => (
          <button key={s} type="button" role="radio" aria-checked={score === s} className={score === s ? 'is-active' : ''} onClick={() => setScore(s)} title={labelFor(s)}>
            {s}
          </button>
        ))}
      </div>
      <p className="hint">
        {labelFor(score)}
        {score === baseScore ? ' (default)' : ` (default ${baseScore})`}
      </p>
      <input type="text" placeholder="Why? e.g. our load is read-heavy" value={why} onChange={(e) => setWhy(e.target.value)} autoFocus />
      <div className="popover-actions">
        {current && (
          <button type="button" className="btn btn-ghost" onClick={onReset}>
            Reset
          </button>
        )}
        <button type="button" className="btn btn-primary" onClick={() => onSave(score, why.trim())}>
          Apply
        </button>
      </div>
    </div>
  )
}

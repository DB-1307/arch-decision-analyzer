import { useLibrary } from '../library'

interface Props {
  weights: Record<string, number>
  onChange: (weights: Record<string, number>) => void
}

export function WeightPanel({ weights, onChange }: Props) {
  const { criteria, presets } = useLibrary()
  const total = criteria.reduce((s, c) => s + (weights[c.key] ?? 0), 0)
  const activePreset = presets.find((p) => criteria.every((c) => (p.weights[c.key] ?? 0) === (weights[c.key] ?? 0)))

  return (
    <div>
      <div className="preset-row" role="group" aria-label="Weight presets">
        {presets.map((p) => (
          <button
            key={p.key}
            type="button"
            className={`chip${activePreset?.key === p.key ? ' is-active' : ''}`}
            title={p.description}
            onClick={() => onChange({ ...p.weights })}
          >
            {p.name}
          </button>
        ))}
      </div>
      <div className="weights">
        {criteria.map((c) => {
          const w = weights[c.key] ?? 0
          return (
            <div key={c.key} className={`weight-row${w === 0 ? ' is-off' : ''}`}>
              <label htmlFor={`w-${c.key}`} className="weight-label">
                {c.name}
                {!c.higher_is_better && <span className="tag">lower is better</span>}
              </label>
              <span className="weight-share">{total > 0 && w > 0 ? `${Math.round((w / total) * 100)}%` : 'off'}</span>
              <input
                id={`w-${c.key}`}
                type="range"
                min={0}
                max={10}
                value={w}
                onChange={(e) => onChange({ ...weights, [c.key]: Number(e.target.value) })}
                aria-valuetext={`${w} of 10`}
              />
              <p className="hint">{c.description}</p>
            </div>
          )
        })}
      </div>
      {total === 0 && <p className="notice notice-warn">Give at least one criterion a weight above zero.</p>}
    </div>
  )
}

import { useLibrary } from '../library'
import { archColor } from '../format'

interface Props {
  selected: string[]
  onChange: (keys: string[]) => void
}

export function OptionPicker({ selected, onChange }: Props) {
  const { architectures } = useLibrary()
  const toggle = (key: string) =>
    onChange(selected.includes(key) ? selected.filter((k) => k !== key) : [...selected, key])

  return (
    <div className="option-grid" role="group" aria-label="Architecture options">
      {architectures.map((a) => {
        const on = selected.includes(a.key)
        return (
          <label key={a.key} className={`option-card${on ? ' is-selected' : ''}`} title={a.summary}>
            <input type="checkbox" checked={on} onChange={() => toggle(a.key)} />
            <span className="swatch" style={{ background: archColor(a.key, architectures) }} />
            <span className="option-name">{a.name}</span>
          </label>
        )
      })}
    </div>
  )
}

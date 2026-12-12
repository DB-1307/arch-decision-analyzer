import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Evaluation } from '../api'
import { archColor, ratingLabel } from '../format'
import { useLibrary } from '../library'
import { tooltipStyle } from './ScoreChart'

/** Grouped bars: effective rating (higher = better) per criterion, one bar per option. */
export function CriteriaChart({ result }: { result: Evaluation }) {
  const { architectures, criteria, critByKey } = useLibrary()
  const options = [...result.ranking].sort(
    (a, b) => architectures.findIndex((x) => x.key === a.key) - architectures.findIndex((x) => x.key === b.key),
  )
  const active = criteria.filter((c) => (result.weights[c.key] ?? 0) > 0)
  const data = active.map((c) => {
    const row: Record<string, string | number> = {
      criterion: c.higher_is_better ? c.name : `${c.name} (inverted)`,
      key: c.key,
    }
    for (const o of options) {
      const b = o.breakdown.find((x) => x.criterion === c.key)!
      row[o.key] = b.effective
      row[`${o.key}__raw`] = b.raw
    }
    return row
  })

  return (
    <figure className="chart" aria-label="Rating per criterion">
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }} barGap={2} barCategoryGap="22%">
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="criterion" tick={<WrappedTick />} height={54} axisLine={{ stroke: 'var(--grid)' }} tickLine={false} interval={0} />
          <YAxis domain={[0, 5]} ticks={[0, 1, 2, 3, 4, 5]} tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} />
          <Tooltip
            cursor={{ fill: 'var(--hover)' }}
            contentStyle={tooltipStyle}
            formatter={(value, name, item) => {
              const key = item.dataKey as string
              const crit = critByKey[(item.payload as { key: string }).key]
              const raw = (item.payload as Record<string, number>)[`${key}__raw`]
              return [`${value} / 5 (${crit.name}: ${ratingLabel(raw, crit)})`, name]
            }}
          />
          <Legend itemSorter={null} iconType="circle" iconSize={9} wrapperStyle={{ fontSize: 13, color: 'var(--text-primary)' }} />
          {options.map((o) => (
            <Bar key={o.key} dataKey={o.key} name={o.name} fill={archColor(o.key, architectures)} radius={[4, 4, 0, 0]} maxBarSize={28} stroke="var(--surface-1)" strokeWidth={1} isAnimationActive={false} />
          ))}
        </BarChart>
      </ResponsiveContainer>
      <figcaption className="hint">Higher is better on every axis. Lower-is-better criteria are inverted (5 = least complex).</figcaption>
    </figure>
  )
}

/** Axis tick that wraps multi-word labels onto separate lines so they don't collide. */
function WrappedTick(props: { x?: number; y?: number; payload?: { value: string } }) {
  const { x = 0, y = 0, payload } = props
  const words = (payload?.value ?? '').split(' ')
  return (
    <text x={x} y={y + 12} textAnchor="middle" fill="var(--text-secondary)" fontSize={12}>
      {words.map((w, i) => (
        <tspan key={i} x={x} dy={i === 0 ? 0 : 14}>
          {w}
        </tspan>
      ))}
    </text>
  )
}

import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Evaluation } from '../api'
import { archColor } from '../format'
import { useLibrary } from '../library'

/** Horizontal bars: weighted score (of 5) per option, best first. */
export function ScoreChart({ result }: { result: Evaluation }) {
  const { architectures } = useLibrary()
  const data = result.ranking.map((r) => ({ key: r.key, name: r.name, total: r.total }))

  return (
    <figure className="chart" aria-label="Weighted score per architecture">
      <ResponsiveContainer width="100%" height={data.length * 44 + 24}>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 48, bottom: 4, left: 8 }} barCategoryGap={10}>
          <XAxis type="number" domain={[0, 5]} ticks={[0, 1, 2, 3, 4, 5]} tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} />
          <YAxis type="category" dataKey="name" width={140} tick={{ fill: 'var(--text-primary)', fontSize: 13 }} axisLine={false} tickLine={false} />
          <Tooltip
            cursor={{ fill: 'var(--hover)' }}
            formatter={(v) => [`${Number(v).toFixed(2)} / 5`, 'Weighted score']}
            contentStyle={tooltipStyle}
          />
          <Bar dataKey="total" radius={[0, 4, 4, 0]} maxBarSize={22} isAnimationActive={false}>
            {data.map((d) => (
              <Cell key={d.key} fill={archColor(d.key, architectures)} />
            ))}
            <LabelList dataKey="total" position="right" formatter={(v) => Number(v).toFixed(2)} style={{ fill: 'var(--text-primary)', fontSize: 12, fontWeight: 600 }} />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </figure>
  )
}

export const tooltipStyle = {
  background: 'var(--surface-1)',
  border: '1px solid var(--border)',
  borderRadius: 8,
  color: 'var(--text-primary)',
  fontSize: 13,
}

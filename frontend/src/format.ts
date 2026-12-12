import type { Architecture, Criterion } from './api'

/**
 * Categorical colours in fixed order (validated default palette).
 * Colour follows the architecture's position in the library, never its rank
 * or its position in the current selection, so toggling options never
 * repaints the others.
 */
const SERIES = ['--series-1', '--series-2', '--series-3', '--series-4', '--series-5', '--series-6', '--series-7', '--series-8']

export function archColor(key: string, architectures: Architecture[]): string {
  const i = architectures.findIndex((a) => a.key === key)
  return `var(${SERIES[(i < 0 ? 0 : i) % SERIES.length]})`
}

const HIGHER = ['', 'Poor', 'Limited', 'Moderate', 'Good', 'Excellent']
const LOWER = ['', 'Very low', 'Low', 'Moderate', 'High', 'Very high']

/** Qualitative label for a raw 1-5 rating. */
export function ratingLabel(score: number, criterion: Criterion): string {
  return (criterion.higher_is_better ? HIGHER : LOWER)[score] ?? String(score)
}

/** Raw rating converted so that higher is always better. */
export function effective(score: number, criterion: Criterion): number {
  return criterion.higher_is_better ? score : 6 - score
}

export const pct = (x: number) => `${Math.round(x * 100)}%`

export function relativeTime(iso: string): string {
  const d = new Date(iso)
  const s = (Date.now() - d.getTime()) / 1000
  if (s < 60) return 'just now'
  if (s < 3600) return `${Math.floor(s / 60)} min ago`
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`
  return d.toLocaleDateString()
}

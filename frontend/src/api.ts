// Types mirror backend/app/schemas.py.

export interface Rating {
  criterion: string
  score: number
  rationale: string
}

export interface Architecture {
  key: string
  name: string
  summary: string
  pros: string[]
  cons: string[]
  best_for: string[]
  ratings: Rating[]
}

export interface Criterion {
  key: string
  name: string
  description: string
  higher_is_better: boolean
  default_weight: number
}

export interface Preset {
  key: string
  name: string
  description: string
  weights: Record<string, number>
}

export interface Override {
  architecture: string
  criterion: string
  score: number
  rationale: string
}

export interface EvaluationInput {
  options: string[]
  weights: Record<string, number>
  overrides: Override[]
}

export interface AnalysisInput extends EvaluationInput {
  title: string
  context: string
}

export interface AnalysisSummary {
  id: number
  title: string
  options: string[]
  chosen_architecture: string | null
  status: 'draft' | 'decided'
  created_at: string
  updated_at: string
}

export interface Analysis extends AnalysisSummary {
  context: string
  weights: Record<string, number>
  overrides: Override[]
  decision_notes: string
}

export interface CriterionBreakdown {
  criterion: string
  raw: number
  effective: number
  weight: number
  contribution: number
}

export interface ArchitectureResult {
  key: string
  name: string
  total: number
  percent: number
  rank: number
  breakdown: CriterionBreakdown[]
}

export interface Factor {
  criterion: string
  criterion_name: string
  phrase: string
  weight: number
  difference: number
}

export interface SensitivityFinding {
  criterion: string
  criterion_name: string
  change: string
  multiplier: number
  new_winner: string
  new_winner_name: string
}

export interface Evaluation {
  ranking: ArchitectureResult[]
  weights: Record<string, number>
  winner: string
  runner_up: string
  margin: number
  confidence: 'clear' | 'moderate' | 'close' | 'tie'
  deciding_factors: Factor[]
  tradeoffs: Factor[]
  sensitivity: SensitivityFinding[]
  robust: boolean
  summary: string
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    let message = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') message = body.detail
      else if (Array.isArray(body.detail)) message = body.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, message)
  }
  return res.status === 204 ? (undefined as T) : res.json()
}

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) })

export const api = {
  architectures: () => request<Architecture[]>('/architectures'),
  criteria: () => request<Criterion[]>('/criteria'),
  presets: () => request<Preset[]>('/presets'),
  evaluate: (input: EvaluationInput, signal?: AbortSignal) =>
    request<Evaluation>('/evaluate', { ...json('POST', input), signal }),
  listAnalyses: () => request<AnalysisSummary[]>('/analyses'),
  getAnalysis: (id: number) => request<Analysis>(`/analyses/${id}`),
  createAnalysis: (input: AnalysisInput) => request<Analysis>('/analyses', json('POST', input)),
  updateAnalysis: (id: number, input: AnalysisInput) =>
    request<Analysis>(`/analyses/${id}`, json('PUT', input)),
  recordDecision: (id: number, chosen_architecture: string | null, decision_notes: string) =>
    request<Analysis>(`/analyses/${id}/decision`, json('PUT', { chosen_architecture, decision_notes })),
  deleteAnalysis: (id: number) => request<void>(`/analyses/${id}`, { method: 'DELETE' }),
  adrUrl: (id: number) => `/api/analyses/${id}/adr`,
}

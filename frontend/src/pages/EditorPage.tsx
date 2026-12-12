import { useEffect, useMemo, useState } from 'react'
import { useBlocker, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, type Analysis, type AnalysisInput, type Evaluation } from '../api'
import { ComparisonTable } from '../components/ComparisonTable'
import { CriteriaChart } from '../components/CriteriaChart'
import { DecisionPanel } from '../components/DecisionPanel'
import { OptionPicker } from '../components/OptionPicker'
import { ProsCons } from '../components/ProsCons'
import { ScoreChart } from '../components/ScoreChart'
import { SummaryPanel } from '../components/SummaryPanel'
import { WeightPanel } from '../components/WeightPanel'
import { useLibrary, type Library } from '../library'

const EXAMPLE = {
  title: 'University course registration system',
  context:
    'A new course registration system for ~20,000 students. Traffic is low most of the year ' +
    'but spikes sharply in the first hours of each registration window. A team of four ' +
    'developers will build and maintain it.',
  options: ['monolithic', 'microservices'],
  preset: 'spiky_traffic',
}

function blankDraft(lib: Library, example: boolean): AnalysisInput {
  const weights = example
    ? { ...lib.presets.find((p) => p.key === EXAMPLE.preset)!.weights }
    : Object.fromEntries(lib.criteria.map((c) => [c.key, c.default_weight]))
  return example
    ? { title: EXAMPLE.title, context: EXAMPLE.context, options: EXAMPLE.options, weights, overrides: [] }
    : { title: '', context: '', options: ['monolithic', 'microservices'], weights, overrides: [] }
}

function fromAnalysis(a: Analysis, lib: Library): AnalysisInput {
  // Fill in criteria that were added to the library after the analysis was saved.
  const weights = Object.fromEntries(lib.criteria.map((c) => [c.key, a.weights[c.key] ?? 0]))
  return { title: a.title, context: a.context, options: a.options, weights, overrides: a.overrides }
}

const snapshot = (d: AnalysisInput) => JSON.stringify(d)

export function EditorPage() {
  const lib = useLibrary()
  const { id } = useParams()
  const [search] = useSearchParams()
  const navigate = useNavigate()
  const analysisId = id ? Number(id) : null

  const [analysis, setAnalysis] = useState<Analysis | null>(null)
  const [initial] = useState(() => (analysisId ? null : blankDraft(lib, search.has('example'))))
  const [draft, setDraft] = useState<AnalysisInput | null>(initial)
  // Snapshot of the last saved state; an untouched new analysis is not "dirty".
  const [saved, setSaved] = useState<string>(() => (initial ? snapshot(initial) : ''))
  const [loadError, setLoadError] = useState<string | null>(null)
  const [result, setResult] = useState<Evaluation | null>(null)
  const [evalError, setEvalError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState<string | null>(null)

  // Load an existing analysis.
  useEffect(() => {
    if (!analysisId) return
    let cancelled = false
    api
      .getAnalysis(analysisId)
      .then((a) => {
        if (cancelled) return
        const d = fromAnalysis(a, lib)
        setAnalysis(a)
        setDraft(d)
        setSaved(snapshot(d))
      })
      .catch((e: Error) => !cancelled && setLoadError(e.message))
    return () => {
      cancelled = true
    }
  }, [analysisId, lib])

  // Live evaluation, debounced, cancelling stale requests.
  const evalKey = draft ? JSON.stringify([draft.options, draft.weights, draft.overrides]) : ''
  useEffect(() => {
    if (!draft) return
    if (draft.options.length < 2) {
      setResult(null)
      setEvalError('Select at least two architectures to compare.')
      return
    }
    const ctrl = new AbortController()
    const t = setTimeout(() => {
      api
        .evaluate({ options: draft.options, weights: draft.weights, overrides: draft.overrides }, ctrl.signal)
        .then((r) => {
          setResult(r)
          setEvalError(null)
        })
        .catch((e: Error) => {
          if (e.name !== 'AbortError') setEvalError(e.message)
        })
    }, 200)
    return () => {
      clearTimeout(t)
      ctrl.abort()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [evalKey])

  const dirty = draft !== null && snapshot(draft) !== saved

  // Warn before leaving with unsaved changes.
  const blocker = useBlocker(({ currentLocation, nextLocation }) => dirty && !saving && currentLocation.pathname !== nextLocation.pathname)
  useEffect(() => {
    if (blocker.state === 'blocked') {
      if (window.confirm('You have unsaved changes. Leave anyway?')) blocker.proceed()
      else blocker.reset()
    }
  }, [blocker])
  useEffect(() => {
    const onUnload = (e: BeforeUnloadEvent) => {
      if (dirty) e.preventDefault()
    }
    window.addEventListener('beforeunload', onUnload)
    return () => window.removeEventListener('beforeunload', onUnload)
  }, [dirty])

  const update = (patch: Partial<AnalysisInput>) => setDraft((d) => (d ? { ...d, ...patch } : d))

  const setOptions = (options: string[]) =>
    // Drop overrides for options that are no longer selected.
    update({ options, overrides: draft!.overrides.filter((o) => options.includes(o.architecture)) })

  const canSave = !!draft && draft.title.trim().length > 0 && draft.options.length >= 2 && !evalError

  const save = async () => {
    if (!draft) return
    setSaving(true)
    setSaveError(null)
    try {
      const a = analysisId ? await api.updateAnalysis(analysisId, draft) : await api.createAnalysis(draft)
      const d = fromAnalysis(a, lib)
      setAnalysis(a)
      setDraft(d)
      setSaved(snapshot(d))
      if (!analysisId) navigate(`/analyses/${a.id}`, { replace: true })
    } catch (e) {
      setSaveError((e as Error).message)
    } finally {
      setSaving(false)
    }
  }

  const winnerName = useMemo(() => (result ? lib.archByKey[result.winner]?.name : null), [result, lib])

  if (loadError) return <div className="page"><div className="notice notice-error">{loadError}</div></div>
  if (!draft) return <div className="page muted">Loading…</div>

  return (
    <div className="page editor">
      <header className="editor-header">
        <input
          className="title-input"
          value={draft.title}
          onChange={(e) => update({ title: e.target.value })}
          placeholder="Name this decision, e.g. Course registration system"
          aria-label="Analysis title"
        />
        <div className="actions">
          {dirty && <span className="muted small">Unsaved changes</span>}
          {saveError && <span className="error small">{saveError}</span>}
          <button type="button" className="btn btn-primary" onClick={save} disabled={!canSave || saving || (!dirty && !!analysisId)}>
            {saving ? 'Saving…' : analysisId ? 'Save changes' : 'Save analysis'}
          </button>
        </div>
      </header>

      <div className="editor-grid">
        <aside className="setup">
          <section className="panel">
            <h3><span className="step">1</span> Context</h3>
            <textarea
              rows={6}
              value={draft.context}
              onChange={(e) => update({ context: e.target.value })}
              placeholder="What are you building? Team size, expected load, constraints…"
              aria-label="Context"
            />
          </section>
          <section className="panel">
            <h3><span className="step">2</span> Architecture options</h3>
            <OptionPicker selected={draft.options} onChange={setOptions} />
          </section>
          <section className="panel">
            <h3><span className="step">3</span> Criteria weights</h3>
            <WeightPanel weights={draft.weights} onChange={(weights) => update({ weights })} />
          </section>
        </aside>

        <main className="results">
          {evalError && <div className="notice notice-warn">{evalError}</div>}
          {result && (
            <>
              <section className="panel">
                <SummaryPanel result={result} />
              </section>
              <div className="chart-row">
                <section className="panel">
                  <h3>Weighted score</h3>
                  <ScoreChart result={result} />
                </section>
                <section className="panel">
                  <h3>Rating by criterion</h3>
                  <CriteriaChart result={result} />
                </section>
              </div>
            </>
          )}
          {draft.options.length >= 1 && (
            <section className="panel">
              <h3>Comparison matrix</h3>
              <p className="hint">Click a rating to adjust it for this decision. Adjusted ratings are recorded in the ADR.</p>
              <ComparisonTable
                options={draft.options}
                weights={draft.weights}
                overrides={draft.overrides}
                result={result}
                onOverridesChange={(overrides) => update({ overrides })}
              />
            </section>
          )}
          {draft.options.length >= 1 && (
            <section className="panel">
              <h3>Advantages &amp; disadvantages</h3>
              <ProsCons options={draft.options} />
            </section>
          )}
          <section className="panel">
            <h3>Decision {winnerName && <span className="muted small">· analysis recommends {winnerName}</span>}</h3>
            <DecisionPanel analysis={analysis} recommended={result?.winner ?? null} dirty={dirty} onSaved={setAnalysis} />
          </section>
        </main>
      </div>
    </div>
  )
}

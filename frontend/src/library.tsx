import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, type Architecture, type Criterion, type Preset } from './api'

export interface Library {
  architectures: Architecture[]
  criteria: Criterion[]
  presets: Preset[]
  archByKey: Record<string, Architecture>
  critByKey: Record<string, Criterion>
}

const LibraryContext = createContext<Library | null>(null)

/** Loads the architecture/criteria knowledge base once for the whole app. */
export function LibraryProvider({ children }: { children: ReactNode }) {
  const [lib, setLib] = useState<Library | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.architectures(), api.criteria(), api.presets()])
      .then(([architectures, criteria, presets]) =>
        setLib({
          architectures,
          criteria,
          presets,
          archByKey: Object.fromEntries(architectures.map((a) => [a.key, a])),
          critByKey: Object.fromEntries(criteria.map((c) => [c.key, c])),
        }),
      )
      .catch((e: Error) => setError(e.message))
  }, [])

  if (error)
    return (
      <div className="page">
        <div className="notice notice-error">
          <strong>Could not reach the API.</strong> Is the backend running on port 8000? ({error})
        </div>
      </div>
    )
  if (!lib) return <div className="page muted">Loading…</div>
  return <LibraryContext.Provider value={lib}>{children}</LibraryContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useLibrary(): Library {
  const lib = useContext(LibraryContext)
  if (!lib) throw new Error('useLibrary must be used inside LibraryProvider')
  return lib
}

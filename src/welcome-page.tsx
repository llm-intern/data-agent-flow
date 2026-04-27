import { useCallback, useEffect, useState } from 'react'
import useFlowStore from './store'
import { CUSTOM_NODE, CUSTOM_EDGE } from './constants'

const API_BASE = 'http://localhost:8000/api'

type Example = {
  id: string
  title: string
  description: string
  dataFile: string
  tags: string[]
  coverColor: string
}

type WelcomePageProps = {
  onStart: () => void
}

function WelcomePage({ onStart }: WelcomePageProps) {
  const [examples, setExamples] = useState<Example[]>([])
  const [loading, setLoading] = useState<string | null>(null)
  const [backendOnline, setBackendOnline] = useState(false)

  useEffect(() => {
    // Check backend health
    fetch(`${API_BASE}/health`)
      .then(r => r.ok ? setBackendOnline(true) : setBackendOnline(false))
      .catch(() => setBackendOnline(false))

    // Load examples
    fetch(`${API_BASE}/examples`)
      .then(r => r.json())
      .then(data => setExamples(data.examples || []))
      .catch(() => setExamples([]))
  }, [])

  const handleBlankProject = useCallback(() => {
    onStart()
  }, [onStart])

  const handleLoadExample = useCallback(async (exampleId: string) => {
    setLoading(exampleId)
    try {
      const resp = await fetch(`${API_BASE}/examples/${exampleId}`)
      const data = await resp.json()
      if (data.workflow) {
        useFlowStore.setState({
          nodes: data.workflow.nodes,
          edges: data.workflow.edges,
          currentProjectName: data.example?.title || exampleId,
          isModified: false,
        })
      }
      onStart()
    }
    catch (err) {
      console.error('Failed to load example:', err)
      setLoading(null)
    }
  }, [onStart])

  return (
    <div className="flex h-screen w-screen items-center justify-center bg-background-body">
      <div className="w-full max-w-5xl px-8">
        {/* Header */}
        <div className="mb-10 text-center">
          <h1 className="text-3xl font-bold text-text-primary mb-2">
            Data Agent Flow
          </h1>
          <p className="text-text-tertiary text-sm">
            Visual data pipeline orchestration platform
          </p>
          {!backendOnline && (
            <div className="mt-3 inline-flex items-center gap-2 rounded-lg bg-[#FEF3F2] px-3 py-1.5 text-xs text-[#B42318]">
              <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth="1.5">
                <circle cx="7" cy="7" r="6" />
                <path d="M7 4v3M7 9v0.5" />
              </svg>
              Backend not running — start with: cd backend && python -m uvicorn main:app --port 8000
            </div>
          )}
        </div>

        {/* Two options */}
        <div className="grid grid-cols-2 gap-6 mb-10">
          {/* Blank project */}
          <button
            onClick={handleBlankProject}
            className="group flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-gray-300 bg-white p-8 transition-all hover:border-[#296dff] hover:shadow-lg"
          >
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#F2F4F7] transition-colors group-hover:bg-[#EFF8FF]">
              <svg width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="#296dff" strokeWidth="2">
                <rect x="4" y="4" width="24" height="24" rx="4" />
                <path d="M16 10v12M10 16h12" />
              </svg>
            </div>
            <div className="text-lg font-semibold text-text-primary mb-1">
              Blank Project
            </div>
            <div className="text-sm text-text-tertiary">
              Start from scratch with an empty canvas
            </div>
          </button>

          {/* Example library */}
          <div className="flex flex-col items-center justify-center rounded-2xl border-2 border-gray-200 bg-white p-8">
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-[#F2F4F7]">
              <svg width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="#12B76A" strokeWidth="2">
                <rect x="4" y="4" width="10" height="10" rx="2" />
                <rect x="18" y="4" width="10" height="10" rx="2" />
                <rect x="4" y="18" width="10" height="10" rx="2" />
                <rect x="18" y="18" width="10" height="10" rx="2" />
              </svg>
            </div>
            <div className="text-lg font-semibold text-text-primary mb-1">
              Example Library
            </div>
            <div className="text-sm text-text-tertiary">
              Choose a pre-built example below to explore
            </div>
          </div>
        </div>

        {/* Example grid */}
        {examples.length > 0 && (
          <div>
            <h2 className="mb-4 text-sm font-semibold uppercase text-text-secondary">
              Examples
            </h2>
            <div className="grid grid-cols-4 gap-3">
              {examples.map(example => (
                <button
                  key={example.id}
                  onClick={() => handleLoadExample(example.id)}
                  disabled={loading !== null}
                  className="group flex flex-col rounded-xl border border-gray-200 bg-white p-4 text-left transition-all hover:border-[#296dff] hover:shadow-md disabled:opacity-50"
                >
                  {/* Color bar */}
                  <div
                    className="mb-3 h-1.5 w-10 rounded-full transition-all group-hover:w-14"
                    style={{ backgroundColor: example.coverColor }}
                  />
                  <div className="text-sm font-semibold text-text-primary mb-1 truncate">
                    {example.title}
                  </div>
                  <div className="text-xs text-text-tertiary line-clamp-2 mb-2">
                    {example.description}
                  </div>
                  <div className="flex flex-wrap gap-1">
                    {example.tags.map(tag => (
                      <span
                        key={tag}
                        className="rounded bg-[#F2F4F7] px-1.5 py-0.5 text-[0.6rem] text-text-tertiary"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                  {loading === example.id && (
                    <div className="mt-2 text-[0.6rem] text-[#296dff]">Loading...</div>
                  )}
                </button>
              ))}
            </div>
          </div>
        )}

        {examples.length === 0 && backendOnline && (
          <div className="text-center text-sm text-text-tertiary">
            Loading examples...
          </div>
        )}
      </div>
    </div>
  )
}

export default WelcomePage

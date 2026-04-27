import { useCallback, useEffect, useState } from 'react'
import useFlowStore from './store'

const API_BASE = 'http://localhost:8000/api'

type SavedProject = {
  name: string
  nodeCount: number
  edgeCount: number
  createdAt: number | null
  updatedAt: number | null
}

// ── Save As Dialog ────────────────────────────────────────────────────

function SaveAsDialog({ onSave, onCancel }: { onSave: (name: string) => void, onCancel: () => void }) {
  const [name, setName] = useState('')

  const handleSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault()
    if (name.trim())
      onSave(name.trim())
  }, [name, onSave])

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={onCancel}>
      <div className="w-96 rounded-xl bg-white p-6 shadow-xl" onClick={e => e.stopPropagation()}>
        <h3 className="mb-4 text-base font-semibold text-text-primary">Save Project As</h3>
        <form onSubmit={handleSubmit}>
          <input
            autoFocus
            value={name}
            onChange={e => setName(e.target.value)}
            placeholder="Project name"
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-3 py-2 text-sm text-text-primary outline-none focus:border-components-input-border-active"
          />
          <div className="mt-4 flex justify-end gap-2">
            <button type="button" onClick={onCancel} className="rounded-lg px-3 py-1.5 text-xs font-medium text-text-secondary hover:bg-state-base-hover">
              Cancel
            </button>
            <button type="submit" disabled={!name.trim()} className="rounded-lg bg-state-accent-solid px-3 py-1.5 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50">
              Save
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

// ── Open Project Dialog ───────────────────────────────────────────────

function OpenProjectDialog({ onOpen, onCancel }: { onOpen: (name: string) => void, onCancel: () => void }) {
  const [projects, setProjects] = useState<SavedProject[]>([])
  const [deleting, setDeleting] = useState<string | null>(null)

  useEffect(() => {
    fetch(`${API_BASE}/projects/list`)
      .then(r => r.json())
      .then(data => setProjects(data.projects || []))
      .catch(() => setProjects([]))
  }, [])

  const handleDelete = useCallback(async (name: string) => {
    setDeleting(name)
    try {
      await fetch(`${API_BASE}/projects/${encodeURIComponent(name)}`, { method: 'DELETE' })
      setProjects(prev => prev.filter(p => p.name !== name))
    }
    catch { /* ignore */ }
    finally { setDeleting(null) }
  }, [])

  const formatDate = (ts: number | null) => {
    if (!ts) return ''
    return new Date(ts * 1000).toLocaleString()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={onCancel}>
      <div className="w-[480px] max-h-[500px] rounded-xl bg-white p-6 shadow-xl" onClick={e => e.stopPropagation()}>
        <h3 className="mb-4 text-base font-semibold text-text-primary">Open Project</h3>
        {projects.length === 0 ? (
          <div className="py-8 text-center text-sm text-text-tertiary">
            No saved projects yet
          </div>
        ) : (
          <div className="max-h-[360px] overflow-y-auto">
            {projects.map(project => (
              <div
                key={project.name}
                className="group flex items-center gap-3 rounded-lg px-3 py-2.5 hover:bg-state-base-hover cursor-pointer"
                onClick={() => onOpen(project.name)}
              >
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#F2F4F7]">
                  <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#676f83" strokeWidth="1.5">
                    <path d="M2 2h8l4 4v8H2z" />
                    <path d="M10 2v4h4" />
                  </svg>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-text-primary truncate">{project.name}</div>
                  <div className="text-[0.625rem] text-text-tertiary">
                    {project.nodeCount} nodes, {project.edgeCount} edges
                    {project.updatedAt && ` · ${formatDate(project.updatedAt)}`}
                  </div>
                </div>
                <button
                  onClick={(e) => { e.stopPropagation(); handleDelete(project.name) }}
                  disabled={deleting === project.name}
                  className="rounded px-2 py-1 text-[0.625rem] text-text-tertiary hover:text-[#F04438] hover:bg-[#FEF3F2] opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  Delete
                </button>
              </div>
            ))}
          </div>
        )}
        <div className="mt-4 flex justify-end">
          <button onClick={onCancel} className="rounded-lg px-3 py-1.5 text-xs font-medium text-text-secondary hover:bg-state-base-hover">
            Cancel
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Unsaved Changes Dialog ────────────────────────────────────────────

function UnsavedDialog({ onDiscard, onSave, onCancel }: { onDiscard: () => void, onSave: () => void, onCancel: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={onCancel}>
      <div className="w-96 rounded-xl bg-white p-6 shadow-xl" onClick={e => e.stopPropagation()}>
        <h3 className="mb-2 text-base font-semibold text-text-primary">Unsaved Changes</h3>
        <p className="mb-4 text-sm text-text-tertiary">You have unsaved changes. What would you like to do?</p>
        <div className="flex justify-end gap-2">
          <button onClick={onCancel} className="rounded-lg px-3 py-1.5 text-xs font-medium text-text-secondary hover:bg-state-base-hover">
            Cancel
          </button>
          <button onClick={onDiscard} className="rounded-lg px-3 py-1.5 text-xs font-medium text-[#B42318] hover:bg-[#FEF3F2]">
            Discard
          </button>
          <button onClick={onSave} className="rounded-lg bg-state-accent-solid px-3 py-1.5 text-xs font-medium text-white hover:opacity-90">
            Save
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Top Toolbar ───────────────────────────────────────────────────────

type TopToolbarProps = {
  onGoHome: () => void
}

function TopToolbar({ onGoHome }: TopToolbarProps) {
  const currentProjectName = useFlowStore(s => s.currentProjectName)
  const isModified = useFlowStore(s => s.isModified)
  const newProject = useFlowStore(s => s.newProject)
  const saveProject = useFlowStore(s => s.saveProject)
  const saveProjectAs = useFlowStore(s => s.saveProjectAs)
  const loadProject = useFlowStore(s => s.loadProject)

  const [showSaveAs, setShowSaveAs] = useState(false)
  const [showOpen, setShowOpen] = useState(false)
  const [showUnsaved, setShowUnsaved] = useState<'new' | 'open' | 'home' | null>(null)

  const handleNew = useCallback(() => {
    if (isModified) {
      setShowUnsaved('new')
      return
    }
    newProject()
    onGoHome()
  }, [isModified, newProject, onGoHome])

  const handleOpen = useCallback(() => {
    if (isModified) {
      setShowUnsaved('open')
      return
    }
    setShowOpen(true)
  }, [isModified])

  const handleSave = useCallback(() => {
    if (currentProjectName) {
      saveProject()
    }
    else {
      setShowSaveAs(true)
    }
  }, [currentProjectName, saveProject])

  const handleSaveAs = useCallback(() => {
    setShowSaveAs(true)
  }, [])

  const handleOpenProject = useCallback(async (name: string) => {
    await loadProject(name)
    setShowOpen(false)
  }, [loadProject])

  const handleUnsavedSave = useCallback(async () => {
    if (currentProjectName) {
      await saveProject()
    }
    else {
      // Need to save as first
      setShowSaveAs(true)
      setShowUnsaved(null)
      return
    }
    // Now proceed with the pending action
    const action = showUnsaved
    setShowUnsaved(null)
    if (action === 'new') {
      newProject()
      onGoHome()
    }
    else if (action === 'open') {
      setShowOpen(true)
    }
    else if (action === 'home') {
      onGoHome()
    }
  }, [currentProjectName, saveProject, showUnsaved, newProject, onGoHome])

  const handleUnsavedDiscard = useCallback(() => {
    const action = showUnsaved
    setShowUnsaved(null)
    if (action === 'new') {
      newProject()
      onGoHome()
    }
    else if (action === 'open') {
      setShowOpen(true)
    }
    else if (action === 'home') {
      onGoHome()
    }
  }, [showUnsaved, newProject, onGoHome])

  const handleSaveAsConfirm = useCallback(async (name: string) => {
    await saveProjectAs(name)
    setShowSaveAs(false)
  }, [saveProjectAs])

  return (
    <>
      <div className="flex h-10 items-center border-b border-divider-regular bg-background-default-body px-3">
        {/* Home button */}
        <button
          onClick={() => { if (isModified) setShowUnsaved('home'); else onGoHome() }}
          className="mr-2 flex h-7 w-7 items-center justify-center rounded-md text-text-tertiary hover:bg-state-base-hover hover:text-text-primary"
          title="Home"
        >
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M2 8l6-5.5L14 8" />
            <path d="M4 7v5.5a1 1 0 001 1h2V10h2v3.5h2a1 1 0 001-1V7" />
          </svg>
        </button>

        {/* File menu */}
        <button onClick={handleNew} className="mr-1 flex h-7 items-center rounded-md px-2 text-xs font-medium text-text-secondary hover:bg-state-base-hover hover:text-text-primary" title="New Project (Ctrl+N)">
          New
        </button>
        <button onClick={handleOpen} className="mr-1 flex h-7 items-center rounded-md px-2 text-xs font-medium text-text-secondary hover:bg-state-base-hover hover:text-text-primary" title="Open Project (Ctrl+O)">
          Open
        </button>
        <button onClick={handleSave} className="mr-1 flex h-7 items-center rounded-md px-2 text-xs font-medium text-text-secondary hover:bg-state-base-hover hover:text-text-primary" title="Save (Ctrl+S)">
          Save
        </button>
        <button onClick={handleSaveAs} className="mr-3 flex h-7 items-center rounded-md px-2 text-xs font-medium text-text-secondary hover:bg-state-base-hover hover:text-text-primary" title="Save As">
          Save As
        </button>

        {/* Separator */}
        <div className="mr-3 h-5 w-px bg-divider-regular" />

        {/* Project name */}
        <div className="flex items-center gap-1.5 text-sm">
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="#676f83" strokeWidth="1.5">
            <path d="M1.5 2h5.5l3.5 3.5v7H1.5z" />
            <path d="M7 2v3.5h3.5" />
          </svg>
          <span className="font-medium text-text-primary">
            {currentProjectName || 'Untitled'}
          </span>
          {isModified && (
            <span className="text-[0.625rem] text-text-tertiary">· modified</span>
          )}
        </div>
      </div>

      {/* Dialogs */}
      {showSaveAs && (
        <SaveAsDialog onSave={handleSaveAsConfirm} onCancel={() => setShowSaveAs(false)} />
      )}
      {showOpen && (
        <OpenProjectDialog onOpen={handleOpenProject} onCancel={() => setShowOpen(false)} />
      )}
      {showUnsaved && (
        <UnsavedDialog
          onSave={handleUnsavedSave}
          onDiscard={handleUnsavedDiscard}
          onCancel={() => setShowUnsaved(null)}
        />
      )}
    </>
  )
}

export default TopToolbar

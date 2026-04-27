import { create } from 'zustand'
import {
  applyNodeChanges,
  applyEdgeChanges,
  type Connection,
  type EdgeChange,
  type NodeChange,
  type Viewport,
} from 'reactflow'
import { produce } from 'immer'
import type { Edge, Node, WorkflowDataUpdater } from '../types'
import { NodeStatus } from '../types'
import { CUSTOM_EDGE } from '../constants'

const API_BASE = 'http://localhost:8000/api'

type ValidConnectionFunc = (connection: Connection) => boolean

type FlowState = {
  nodes: Node[]
  edges: Edge[]
  viewport: Viewport
  selectedNodeId: string | null
  controlMode: 'pointer' | 'hand'
  isRunning: boolean

  // Project state
  currentProjectName: string | null
  isModified: boolean

  // Node operations
  getNodes: () => Node[]
  getNodeById: (id: string) => Node | undefined
  addNode: (node: Node) => void
  removeNode: (id: string) => void
  updateNode: (id: string, updater: (node: Node) => void) => void
  onNodesChange: (changes: NodeChange[]) => void
  setNodes: (nodes: Node[]) => void

  // Edge operations
  getEdges: () => Edge[]
  getEdgeById: (id: string) => Edge | undefined
  addEdge: (edge: Edge) => void
  removeEdge: (id: string) => void
  onEdgesChange: (changes: EdgeChange[]) => void
  onConnect: (connection: Connection) => void
  setEdges: (edges: Edge[]) => void
  isValidConnection: ValidConnectionFunc

  // Selection
  setSelectedNodeId: (id: string | null) => void

  // Viewport
  setViewport: (viewport: Viewport) => void

  // Control mode
  setControlMode: (mode: 'pointer' | 'hand') => void

  // Bulk update
  updateWorkflowData: (updater: WorkflowDataUpdater) => void

  // Execution
  runWorkflow: () => Promise<void>
  runSingleNode: (nodeId: string) => Promise<void>
  setNodeStatus: (nodeId: string, status: NodeStatus) => void
  setNodeResult: (nodeId: string, result: any) => void

  // Project operations
  newProject: () => void
  saveProject: () => Promise<void>
  saveProjectAs: (name: string) => Promise<void>
  loadProject: (name: string) => Promise<void>
  markModified: () => void
  setCurrentProjectName: (name: string | null) => void
}

const useFlowStore = create<FlowState>((set, get) => ({
  nodes: [],
  edges: [],
  viewport: { x: 0, y: 0, zoom: 1 },
  selectedNodeId: null,
  controlMode: 'pointer',
  isRunning: false,
  currentProjectName: null,
  isModified: false,

  // Node operations
  getNodes: () => get().nodes,
  getNodeById: (id) => get().nodes.find(n => n.id === id),
  addNode: (node) => {
    set({ nodes: [...get().nodes, node], isModified: true })
  },
  removeNode: (id) => {
    set(produce((draft) => {
      draft.nodes = draft.nodes.filter(n => n.id !== id)
      draft.edges = draft.edges.filter(e => e.source !== id && e.target !== id)
      if (draft.selectedNodeId === id)
        draft.selectedNodeId = null
      draft.isModified = true
    }))
  },
  updateNode: (id, updater) => {
    set(produce((draft) => {
      const node = draft.nodes.find(n => n.id === id)
      if (node) {
        updater(node)
        draft.isModified = true
      }
    }))
  },
  onNodesChange: (changes) => {
    set({ nodes: applyNodeChanges(changes, get().nodes) })
    // Mark modified on significant changes (not just selection)
    const hasPositionChange = changes.some(c => c.type === 'position' && (c as any).position)
    if (hasPositionChange)
      set({ isModified: true })
  },
  setNodes: (nodes) => {
    set({ nodes, isModified: true })
  },

  // Edge operations
  getEdges: () => get().edges,
  getEdgeById: (id) => get().edges.find(e => e.id === id),
  addEdge: (edge) => {
    set({ edges: [...get().edges, edge], isModified: true })
  },
  removeEdge: (id) => {
    set({ edges: get().edges.filter(e => e.id !== id), isModified: true })
  },
  onEdgesChange: (changes) => {
    set({ edges: applyEdgeChanges(changes, get().edges) })
    const hasRemoveChange = changes.some(c => c.type === 'remove')
    if (hasRemoveChange)
      set({ isModified: true })
  },
  onConnect: (connection) => {
    const { nodes, edges } = get()
    const sourceNode = nodes.find(n => n.id === connection.source)
    const targetNode = nodes.find(n => n.id === connection.target)
    if (!sourceNode || !targetNode)
      return

    const newEdge: Edge = {
      id: `${connection.source}-${connection.sourceHandle}-${connection.target}-${connection.targetHandle}`,
      source: connection.source!,
      target: connection.target!,
      sourceHandle: connection.sourceHandle,
      targetHandle: connection.targetHandle,
      type: CUSTOM_EDGE,
      data: {
        sourceType: sourceNode.data.type,
        targetType: targetNode.data.type,
        _hovering: false,
        _connectedNodeIsHovering: false,
        _connectedNodeIsSelected: false,
      },
    }

    set({ edges: [...edges, newEdge], isModified: true })
  },
  setEdges: (edges) => {
    set({ edges, isModified: true })
  },
  isValidConnection: (connection) => {
    const { edges } = get()
    if (connection.source === connection.target)
      return false
    const hasExisting = edges.some(
      e =>
        e.source === connection.source
        && e.target === connection.target
        && e.sourceHandle === connection.sourceHandle
        && e.targetHandle === connection.targetHandle,
    )
    return !hasExisting
  },

  // Selection
  setSelectedNodeId: (id) => {
    set({ selectedNodeId: id })
  },

  // Viewport
  setViewport: (viewport) => {
    set({ viewport })
  },

  // Control mode
  setControlMode: (mode) => {
    set({ controlMode: mode })
  },

  // Bulk update
  updateWorkflowData: (updater) => {
    set({
      nodes: updater.nodes,
      edges: updater.edges,
      viewport: updater.viewport,
      isModified: true,
    })
  },

  // Execution
  runWorkflow: async () => {
    const { nodes, edges } = get()
    set({ isRunning: true })
    set(produce((draft) => {
      for (const n of draft.nodes)
        n.data._status = NodeStatus.Idle
    }))

    try {
      const resp = await fetch(`${API_BASE}/execute/workflow`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ nodes, edges }),
      })
      const data = await resp.json()
      if (data.error) {
        console.error('Workflow error:', data.error)
        return
      }
      set(produce((draft) => {
        for (const [nodeId, result] of Object.entries(data.results || {})) {
          const node = draft.nodes.find(n => n.id === nodeId)
          if (node) {
            node.data._status = (result as any)?.error ? NodeStatus.Failed : NodeStatus.Succeeded
            node.data._result = result
          }
        }
      }))
    }
    catch (err) {
      console.error('Execution failed:', err)
      set(produce((draft) => {
        for (const n of draft.nodes)
          n.data._status = NodeStatus.Failed
      }))
    }
    finally {
      set({ isRunning: false })
    }
  },

  runSingleNode: async (nodeId) => {
    const { nodes, edges } = get()
    const node = nodes.find(n => n.id === nodeId)
    if (!node)
      return

    const upstreamEdges = edges.filter(e => e.target === nodeId)
    const inputs: any[] = []
    for (const edge of upstreamEdges) {
      const srcNode = nodes.find(n => n.id === edge.source)
      if (srcNode?.data._result)
        inputs.push(srcNode.data._result)
    }

    set(produce((draft) => {
      const n = draft.nodes.find(n => n.id === nodeId)
      if (n)
        n.data._status = NodeStatus.Running
    }))

    try {
      const resp = await fetch(`${API_BASE}/execute/node`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          nodeType: node.data.type,
          params: node.data,
          inputs,
        }),
      })
      const result = await resp.json()
      set(produce((draft) => {
        const n = draft.nodes.find(n => n.id === nodeId)
        if (n) {
          n.data._status = result.error ? NodeStatus.Failed : NodeStatus.Succeeded
          n.data._result = result
        }
      }))
    }
    catch {
      set(produce((draft) => {
        const n = draft.nodes.find(n => n.id === nodeId)
        if (n)
          n.data._status = NodeStatus.Failed
      }))
    }
  },

  setNodeStatus: (nodeId, status) => {
    set(produce((draft) => {
      const n = draft.nodes.find(n => n.id === nodeId)
      if (n)
        n.data._status = status
    }))
  },

  setNodeResult: (nodeId, result) => {
    set(produce((draft) => {
      const n = draft.nodes.find(n => n.id === nodeId)
      if (n)
        n.data._result = result
    }))
  },

  // ── Project operations ─────────────────────────────────────────────

  newProject: () => {
    set({
      nodes: [],
      edges: [],
      viewport: { x: 0, y: 0, zoom: 1 },
      selectedNodeId: null,
      currentProjectName: null,
      isModified: false,
    })
  },

  saveProject: async () => {
    const { nodes, edges, viewport, currentProjectName } = get()
    if (!currentProjectName)
      return // caller should use saveProjectAs instead
    try {
      const resp = await fetch(`${API_BASE}/projects/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: currentProjectName, nodes, edges, viewport }),
      })
      const data = await resp.json()
      if (data.status === 'ok')
        set({ isModified: false })
    }
    catch (err) {
      console.error('Save failed:', err)
    }
  },

  saveProjectAs: async (name: string) => {
    const { nodes, edges, viewport } = get()
    try {
      const resp = await fetch(`${API_BASE}/projects/save`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, nodes, edges, viewport }),
      })
      const data = await resp.json()
      if (data.status === 'ok')
        set({ currentProjectName: name, isModified: false })
    }
    catch (err) {
      console.error('Save As failed:', err)
    }
  },

  loadProject: async (name: string) => {
    try {
      const resp = await fetch(`${API_BASE}/projects/${encodeURIComponent(name)}`)
      const data = await resp.json()
      set({
        nodes: data.nodes || [],
        edges: data.edges || [],
        viewport: data.viewport || { x: 0, y: 0, zoom: 1 },
        currentProjectName: data.name || name,
        isModified: false,
        selectedNodeId: null,
      })
    }
    catch (err) {
      console.error('Load failed:', err)
    }
  },

  markModified: () => {
    set({ isModified: true })
  },

  setCurrentProjectName: (name: string | null) => {
    set({ currentProjectName: name })
  },
}))

export default useFlowStore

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
import type { Edge, Node, WorkflowDataUpdater, NodeIOSchema, PortSchema, SubFlowBreadcrumb } from '../types'
import { BlockEnum, NodeStatus } from '../types'
import { CUSTOM_EDGE } from '../constants'

const API_BASE = 'http://localhost:8000/api'

type ValidConnectionFunc = (connection: Connection) => boolean

type FlowState = {
  nodes: Node[]
  edges: Edge[]
  viewport: Viewport
  selectedNodeId: string | null
  errorMessage: string | null
  controlMode: 'pointer' | 'hand'
  isRunning: boolean

  // Project state
  currentProjectName: string | null
  isModified: boolean

  // Schema state
  nodeSchemas: Record<string, NodeIOSchema>
  schemasLoaded: boolean

  // Sub-flow state
  subFlowStack: SubFlowBreadcrumb[]
  /** Saved parent graph state when inside a sub-flow */
  parentGraph: { nodes: Node[]; edges: Edge[]; viewport: Viewport } | null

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
  setSelectedNodeIds: (ids: string[]) => void
  clearError: () => void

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

  // Sub-flow operations
  enterSubFlow: (nodeId: string) => void
  exitSubFlow: () => void
  exitSubFlowToLevel: (level: number) => void
  addSubFlowNode: (parentId: string, nodeType: string) => void
  removeSubFlowNode: (parentId: string, subNodeId: string) => void
  addSubFlowEdge: (parentId: string, source: string, target: string) => void
  removeSubFlowEdge: (parentId: string, edgeId: string) => void
  /** Group selected nodes into a new sub-flow node */
  groupToSubFlow: (nodeIds: string[], title?: string) => void
  /** Dissolve a sub-flow node — expand its inner nodes back into the parent graph */
  dissolveSubFlow: (subFlowNodeId: string) => void

  // Schema operations
  fetchNodeSchemas: () => Promise<void>
  isConnectionValid: (sourceType: string, sourcePort: string, targetType: string, targetPort: string) => boolean

  // Project operations
  newProject: () => void
  saveProject: () => Promise<void>
  saveProjectAs: (name: string) => Promise<void>
  loadProject: (name: string) => Promise<void>
  markModified: () => void
  setCurrentProjectName: (name: string | null) => void
}

const COMPATIBLE_TYPES: Record<string, string[]> = {
  dataframe: ['dataframe', 'polars_df', 'any'],
  ndarray: ['ndarray', 'any'],
  scalar: ['scalar', 'any'],
  dict: ['dict', 'any'],
  html: ['html', 'any'],
  text: ['text', 'any'],
  polars_df: ['polars_df', 'dataframe', 'any'],
  dataset: ['dataset', 'any'],
  image: ['image', 'any'],
  audio: ['audio', 'any'],
  embedding: ['embedding', 'any'],
  any: ['dataframe', 'ndarray', 'scalar', 'dict', 'html', 'text', 'polars_df', 'dataset', 'image', 'audio', 'embedding', 'any'],
}

const useFlowStore = create<FlowState>((set, get) => ({
  nodes: [],
  edges: [],
  viewport: { x: 0, y: 0, zoom: 1 },
  selectedNodeId: null,
  errorMessage: null,
  controlMode: 'pointer',
  isRunning: false,
  currentProjectName: null,
  isModified: false,
  nodeSchemas: {},
  schemasLoaded: false,
  // Sub-flow state
  subFlowStack: [],
  parentGraph: null,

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
    const nextNodes = applyNodeChanges(changes, get().nodes)
    const selectChanges = changes.filter((c: any) => c.type === 'select')

    if (selectChanges.length > 0) {
      const selectedById = new Map(selectChanges.map((c: any) => [c.id, c.selected]))
      for (const node of nextNodes) {
        if (selectedById.has(node.id)) {
          ;(node as any).selected = Boolean(selectedById.get(node.id))
          node.data.selected = Boolean(selectedById.get(node.id))
        }
      }
    }

    set({ nodes: nextNodes })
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

    // Check schema compatibility
    const sourceType = sourceNode.data.type
    const targetType = targetNode.data.type
    const sourcePort = connection.sourceHandle || 'source'
    const targetPort = connection.targetHandle || 'target'

    // Map handle IDs to schema port names
    const schemaSourcePort = sourcePort === 'source' ? 'data' : sourcePort
    const schemaTargetPort = targetPort === 'target' ? 'data' : targetPort

    const isValid = get().isConnectionValid(sourceType, schemaSourcePort, targetType, schemaTargetPort)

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
        _isInvalid: !isValid,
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
    if (hasExisting)
      return false

    // Schema compatibility check
    const sourceNode = get().nodes.find(n => n.id === connection.source)
    const targetNode = get().nodes.find(n => n.id === connection.target)
    if (!sourceNode || !targetNode)
      return true

    const sourceType = sourceNode.data.type
    const targetType = targetNode.data.type
    const sourcePort = (connection.sourceHandle || 'source') === 'source' ? 'data' : connection.sourceHandle || 'data'
    const targetPort = (connection.targetHandle || 'target') === 'target' ? 'data' : connection.targetHandle || 'data'

    return get().isConnectionValid(sourceType, sourcePort, targetType, targetPort)
  },

  // Selection
  setSelectedNodeId: (id) => {
    set(produce((draft) => {
      draft.selectedNodeId = id
      for (const node of draft.nodes) {
        const selected = node.id === id
        ;(node as any).selected = selected
        node.data.selected = selected
      }
    }))
  },

  setSelectedNodeIds: (ids) => {
    const selectedIds = new Set(ids)
    set(produce((draft) => {
      for (const node of draft.nodes) {
        const selected = selectedIds.has(node.id)
        ;(node as any).selected = selected
        node.data.selected = selected
      }
      draft.selectedNodeId = ids.length === 1 ? ids[0] : null
    }))
  },

  clearError: () => {
    set({ errorMessage: null })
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
    set({ isRunning: true, errorMessage: null })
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
        set({ errorMessage: data.error })
        set(produce((draft) => {
          for (const n of draft.nodes) {
            n.data._status = NodeStatus.Failed
            n.data._result = { error: data.error }
          }
        }))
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
      const message = err instanceof Error ? err.message : String(err)
      set({ errorMessage: `执行失败：${message}` })
      set(produce((draft) => {
        for (const n of draft.nodes) {
          n.data._status = NodeStatus.Failed
          n.data._result = { error: message }
        }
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
      if (result.error)
        set({ errorMessage: result.error })
      set(produce((draft) => {
        const n = draft.nodes.find(n => n.id === nodeId)
        if (n) {
          n.data._status = result.error ? NodeStatus.Failed : NodeStatus.Succeeded
          n.data._result = result
        }
      }))
    }
    catch {
      set({ errorMessage: '节点执行失败：无法连接后端或请求异常' })
      set(produce((draft) => {
        const n = draft.nodes.find(n => n.id === nodeId)
        if (n) {
          n.data._status = NodeStatus.Failed
          n.data._result = { error: '无法连接后端或请求异常' }
        }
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

  // ── Sub-flow operations ─────────────────────────────────────────────

  enterSubFlow: (nodeId) => {
    const { nodes, edges, viewport, subFlowStack } = get()
    const node = nodes.find(n => n.id === nodeId)
    if (!node) return
    const d = node.data as any

    // Save current graph state as parent
    const currentParent = get().parentGraph
    set({
      parentGraph: {
        nodes: currentParent ? currentParent.nodes : nodes,
        edges: currentParent ? currentParent.edges : edges,
        viewport: currentParent ? currentParent.viewport : viewport,
      },
    })

    // Load sub-flow's internal graph
    const subNodes: any[] = d.subNodes || []
    const subEdges: any[] = d.subEdges || []
    set({
      nodes: subNodes,
      edges: subEdges,
      viewport: { x: 0, y: 0, zoom: 1 },
      selectedNodeId: null,
      subFlowStack: [...subFlowStack, { nodeId, title: node.data.title }],
      isModified: true,
    })
  },

  exitSubFlow: () => {
    const { parentGraph, subFlowStack } = get()
    if (!parentGraph || subFlowStack.length === 0) return

    const currentStack = [...subFlowStack]
    const leavingCrumb = currentStack.pop()!
    const parentNode = parentGraph.nodes.find(n => n.id === leavingCrumb.nodeId)

    // Save current (sub-flow) graph back into the parent node's data
    const currentNodes = get().nodes
    const currentEdges = get().edges

    if (parentNode) {
      set(produce((draft) => {
        // We're about to restore parentGraph, so update the parent node within it
        const parent = draft.parentGraph!.nodes.find(n => n.id === leavingCrumb.nodeId)
        if (parent) {
          (parent.data as any).subNodes = currentNodes
          ;(parent.data as any).subEdges = currentEdges
        }
      }))
    }

    // Restore parent graph
    const restoredParent = get().parentGraph!
    set({
      nodes: restoredParent.nodes,
      edges: restoredParent.edges,
      viewport: restoredParent.viewport,
      selectedNodeId: leavingCrumb.nodeId,
      subFlowStack: currentStack,
      parentGraph: currentStack.length > 0 ? null : null,
      isModified: true,
    })
  },

  exitSubFlowToLevel: (level) => {
    const { subFlowStack } = get()
    // Pop back to the given level (0 = root)
    while (subFlowStack.length > level) {
      get().exitSubFlow()
    }
  },

  addSubFlowNode: (parentId, nodeType) => {
    set(produce((draft) => {
      const node = draft.nodes.find(n => n.id === parentId)
      if (!node) return
      const d = node.data as any
      if (!d.subNodes) d.subNodes = []
      if (!d.subEdges) d.subEdges = []
      const subId = `sub-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
      d.subNodes.push({
        id: subId,
        type: 'custom',
        position: { x: 60 + d.subNodes.length * 200, y: 120 },
        data: {
          type: nodeType,
          title: `${nodeType.split('-').pop()} step`,
          desc: '',
          _connectedSourceHandleIds: [],
          _connectedTargetHandleIds: [],
        },
      })
      draft.isModified = true
    }))
  },

  removeSubFlowNode: (parentId, subNodeId) => {
    set(produce((draft) => {
      const node = draft.nodes.find(n => n.id === parentId)
      if (!node) return
      const d = node.data as any
      if (d.subNodes) {
        d.subNodes = d.subNodes.filter((n: any) => n.id !== subNodeId)
      }
      if (d.subEdges) {
        d.subEdges = d.subEdges.filter((e: any) => e.source !== subNodeId && e.target !== subNodeId)
      }
      draft.isModified = true
    }))
  },

  addSubFlowEdge: (parentId, source, target) => {
    set(produce((draft) => {
      const node = draft.nodes.find(n => n.id === parentId)
      if (!node) return
      const d = node.data as any
      if (!d.subEdges) d.subEdges = []
      const edgeId = `${source}-source-${target}-target`
      // Avoid duplicate
      if (d.subEdges.some((e: any) => e.id === edgeId)) return
      const srcNode = d.subNodes?.find((n: any) => n.id === source)
      const tgtNode = d.subNodes?.find((n: any) => n.id === target)
      d.subEdges.push({
        id: edgeId,
        source,
        target,
        sourceHandle: 'source',
        targetHandle: 'target',
        type: 'custom',
        data: {
          sourceType: srcNode?.data?.type || '',
          targetType: tgtNode?.data?.type || '',
          _hovering: false,
          _connectedNodeIsHovering: false,
          _connectedNodeIsSelected: false,
        },
      })
      draft.isModified = true
    }))
  },

  removeSubFlowEdge: (parentId, edgeId) => {
    set(produce((draft) => {
      const node = draft.nodes.find(n => n.id === parentId)
      if (!node) return
      const d = node.data as any
      if (d.subEdges) {
        d.subEdges = d.subEdges.filter((e: any) => e.id !== edgeId)
      }
      draft.isModified = true
    }))
  },

  groupToSubFlow: (nodeIds, title) => {
    const { nodes, edges } = get()
    if (nodeIds.length < 2) return

    const selectedNodes = nodes.filter(n => nodeIds.includes(n.id))
    if (selectedNodes.length === 0) return

    // Collect edges between selected nodes (become sub-flow internal edges)
    const internalEdges = edges.filter(
      e => nodeIds.includes(e.source) && nodeIds.includes(e.target),
    )

    // Collect edges crossing the boundary (become sub-flow's external connections)
    const incomingEdges = edges.filter(
      e => !nodeIds.includes(e.source) && nodeIds.includes(e.target),
    )
    const outgoingEdges = edges.filter(
      e => nodeIds.includes(e.source) && !nodeIds.includes(e.target),
    )

    // Compute bounding box for positioning
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity
    for (const n of selectedNodes) {
      minX = Math.min(minX, n.position.x)
      minY = Math.min(minY, n.position.y)
      maxX = Math.max(maxX, n.position.x + 200)
      maxY = Math.max(maxY, n.position.y + 100)
    }

    // Normalize inner node positions relative to sub-flow origin
    const subNodes = selectedNodes.map(n => ({
      ...n,
      position: { x: n.position.x - minX + 60, y: n.position.y - minY + 60 },
      data: { ...n.data, selected: false },
    }))
    const subEdges = internalEdges.map(e => ({ ...e }))

    // Create the sub-flow node
    const subFlowId = `subflow-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    const subFlowNode: Node = {
      id: subFlowId,
      type: 'custom',
      position: { x: minX, y: minY },
      data: {
        type: BlockEnum.SubFlow,
        title: title || '子图',
        desc: '',
        paramValues: {},
        subNodes,
        subEdges,
        selected: true,
        _connectedSourceHandleIds: [],
        _connectedTargetHandleIds: [],
      },
    }

    // Build new edges: incoming → sub-flow, sub-flow → outgoing
    const newEdges: Edge[] = []
    for (const e of incomingEdges) {
      newEdges.push({
        id: `${e.source}-${e.sourceHandle}-${subFlowId}-target`,
        source: e.source,
        target: subFlowId,
        sourceHandle: e.sourceHandle,
        targetHandle: 'target',
        type: CUSTOM_EDGE,
        data: { ...e.data, targetType: 'sub-flow' },
      })
    }
    for (const e of outgoingEdges) {
      newEdges.push({
        id: `${subFlowId}-source-${e.target}-${e.targetHandle}`,
        source: subFlowId,
        target: e.target,
        sourceHandle: 'source',
        targetHandle: e.targetHandle,
        type: CUSTOM_EDGE,
        data: { ...e.data, sourceType: 'sub-flow' },
      })
    }

    // Remove grouped nodes and their edges, add sub-flow node + new edges
    const remainingNodes = nodes.filter(n => !nodeIds.includes(n.id))
    const remainingEdges = edges.filter(
      e => !nodeIds.includes(e.source) && !nodeIds.includes(e.target),
    )

    set({
      nodes: [...remainingNodes, subFlowNode],
      edges: [...remainingEdges, ...newEdges],
      selectedNodeId: subFlowId,
      isModified: true,
    })
  },

  dissolveSubFlow: (subFlowNodeId) => {
    const { nodes, edges } = get()
    const subFlowNode = nodes.find(n => n.id === subFlowNodeId)
    if (!subFlowNode || (subFlowNode.data as any).type !== BlockEnum.SubFlow) return

    const d = subFlowNode.data as any
    const innerNodes: Node[] = (d.subNodes || []).map((n: any) => ({
      ...n,
      position: {
        x: n.position.x + subFlowNode.position.x - 60,
        y: n.position.y + subFlowNode.position.y - 60,
      },
    }))
    const innerEdges: Edge[] = (d.subEdges || []).map((e: any) => ({ ...e }))

    // Reconnect: edges pointing to sub-flow → point to inner entry nodes
    // Edges from sub-flow → point from inner exit nodes
    const entryNodeIds = new Set(innerNodes.map((n: any) => n.id))
    // Find entry nodes (inner nodes that have no incoming inner edges)
    const innerTargetIds = new Set(innerEdges.map((e: any) => e.target))
    const entryNodes = innerNodes.filter((n: any) => !innerTargetIds.has(n.id))
    // Find exit nodes (inner nodes that have no outgoing inner edges)
    const innerSourceIds = new Set(innerEdges.map((e: any) => e.source))
    const exitNodes = innerNodes.filter((n: any) => !innerSourceIds.has(n.id))

    const newEdges: Edge[] = []

    // Incoming external edges → connect to first entry node
    const incomingEdges = edges.filter(e => e.target === subFlowNodeId)
    for (const e of incomingEdges) {
      const target = entryNodes[0]
      if (target) {
        newEdges.push({
          id: `${e.source}-${e.sourceHandle}-${target.id}-target`,
          source: e.source,
          target: target.id,
          sourceHandle: e.sourceHandle,
          targetHandle: 'target',
          type: CUSTOM_EDGE,
          data: { ...e.data, targetType: (target.data as any).type },
        })
      }
    }

    // Outgoing external edges → connect from first exit node
    const outgoingEdges = edges.filter(e => e.source === subFlowNodeId)
    for (const e of outgoingEdges) {
      const source = exitNodes[0]
      if (source) {
        newEdges.push({
          id: `${source.id}-source-${e.target}-${e.targetHandle}`,
          source: source.id,
          target: e.target,
          sourceHandle: 'source',
          targetHandle: e.targetHandle,
          type: CUSTOM_EDGE,
          data: { ...e.data, sourceType: (source.data as any).type },
        })
      }
    }

    // Remove sub-flow node, add inner nodes + edges + reconnected edges
    const remainingNodes = nodes.filter(n => n.id !== subFlowNodeId)
    const remainingEdges = edges.filter(
      e => e.source !== subFlowNodeId && e.target !== subFlowNodeId,
    )

    set({
      nodes: [...remainingNodes, ...innerNodes],
      edges: [...remainingEdges, ...innerEdges, ...newEdges],
      selectedNodeId: null,
      isModified: true,
    })
  },

  // ── Schema operations ───────────────────────────────────────────────

  fetchNodeSchemas: async () => {
    if (get().schemasLoaded)
      return
    try {
      const resp = await fetch(`${API_BASE}/nodes/schema`)
      const data = await resp.json()
      const schemas: Record<string, NodeIOSchema> = {}
      for (const s of data.schemas || []) {
        schemas[s.node_type] = s
      }
      set({ nodeSchemas: schemas, schemasLoaded: true })
    }
    catch (err) {
      console.error('Failed to fetch node schemas:', err)
    }
  },

  isConnectionValid: (sourceType: string, sourcePort: string, targetType: string, targetPort: string) => {
    const { nodeSchemas } = get()
    const sourceSchema = nodeSchemas[sourceType]
    const targetSchema = nodeSchemas[targetType]

    if (!sourceSchema || !targetSchema)
      return true // unknown types are allowed by default

    const sourcePortDef = sourceSchema.outputs.find(p => p.name === sourcePort)
    const targetPortDef = targetSchema.inputs.find(p => p.name === targetPort)

    if (!sourcePortDef || !targetPortDef)
      return true // unknown ports are allowed

    const srcDt = sourcePortDef.data_type
    const tgtDt = targetPortDef.data_type
    const compatible = COMPATIBLE_TYPES[srcDt]?.includes(tgtDt) ?? true

    return compatible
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
      subFlowStack: [],
      parentGraph: null,
    })
  },

  saveProject: async () => {
    const { nodes, edges, viewport, currentProjectName } = get()
    if (!currentProjectName)
      return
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

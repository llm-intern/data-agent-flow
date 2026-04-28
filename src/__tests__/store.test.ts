import { describe, it, expect, beforeEach } from 'vitest'
import useFlowStore from '../store'
import { BlockEnum } from '../types'

describe('FlowStore', () => {
  beforeEach(() => {
    // Reset store to empty state
    const store = useFlowStore.getState()
    store.setNodes([])
    store.setEdges([])
    useFlowStore.setState({ selectedNodeId: null, isModified: false })
  })

  it('initial state is empty', () => {
    const state = useFlowStore.getState()
    expect(state.nodes).toEqual([])
    expect(state.edges).toEqual([])
    expect(state.selectedNodeId).toBeNull()
    expect(state.errorMessage).toBeNull()
    expect(state.isRunning).toBe(false)
  })

  it('addNode adds a node', () => {
    const store = useFlowStore.getState()
    const node = {
      id: 'test-node-1',
      type: 'custom',
      position: { x: 100, y: 100 },
      data: {
        type: BlockEnum.DataReader,
        title: 'Test Reader',
        desc: '',
      } as any,
    }
    store.addNode(node)
    const updated = useFlowStore.getState()
    expect(updated.nodes.length).toBe(1)
    expect(updated.nodes[0].id).toBe('test-node-1')
  })

  it('removeNode removes a node and its edges', () => {
    const store = useFlowStore.getState()
    // Add two nodes and an edge
    store.addNode({
      id: 'n1',
      type: 'custom',
      position: { x: 0, y: 0 },
      data: { type: BlockEnum.DataReader, title: 'A', desc: '' } as any,
    })
    store.addNode({
      id: 'n2',
      type: 'custom',
      position: { x: 200, y: 0 },
      data: { type: BlockEnum.JsonViewer, title: 'B', desc: '' } as any,
    })
    store.addEdge({
      id: 'e1',
      source: 'n1',
      target: 'n2',
      sourceHandle: 'source',
      targetHandle: 'target',
      type: 'custom',
    })

    // Remove n1
    store.removeNode('n1')
    const updated = useFlowStore.getState()
    expect(updated.nodes.length).toBe(1)
    expect(updated.edges.length).toBe(0)
  })
})

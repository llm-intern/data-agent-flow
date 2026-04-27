import { useCallback, useEffect, useState } from 'react'
import ReactFlow, {
  Background,
  BackgroundVariant,
  Controls,
  MiniMap,
  ReactFlowProvider,
  useOnViewportChange,
  type Viewport,
} from 'reactflow'
import 'reactflow/dist/style.css'

import { CUSTOM_NODE, CUSTOM_EDGE } from './constants'
import { BlockEnum, type Node, type Edge } from './types'
import { genId } from './utils'
import CustomEdge from './custom-edge'
import CustomConnectionLine from './custom-connection-line'
import { nodeTypes } from './nodes'
import Panel from './panels'
import useFlowStore from './store'
import WelcomePage from './welcome-page'
import TopToolbar from './top-toolbar'
import './style.css'

const edgeTypes = {
  [CUSTOM_EDGE]: CustomEdge,
}

const TOOLBAR_ITEMS: { type: BlockEnum, label: string, icon: string }[] = [
  {
    type: BlockEnum.DataReader,
    label: 'Data Reader',
    icon: '<ellipse cx="8" cy="4" rx="6" ry="2"/><path d="M2 4v8c0 1.1 2.7 2 6 2s6-.9 6-2V4"/>',
  },
  {
    type: BlockEnum.JsonViewer,
    label: 'JSON View',
    icon: '<path d="M3 3h10v10H3z"/><path d="M6 6h4M6 8h4M6 10h2"/>',
  },
  {
    type: BlockEnum.DataViz,
    label: 'Chart',
    icon: '<rect x="2" y="8" width="3" height="6" rx="0.5"/><rect x="6.5" y="5" width="3" height="9" rx="0.5"/><rect x="11" y="2" width="3" height="12" rx="0.5"/>',
  },
  {
    type: BlockEnum.SchemaExtractor,
    label: 'Schema',
    icon: '<path d="M3 3h10v10H3z"/><path d="M3 6h10M3 9h10"/>',
  },
  {
    type: BlockEnum.DataTransform,
    label: 'Transform',
    icon: '<path d="M2 8h12M10 4l4 4-4 4"/>',
  },
  {
    type: BlockEnum.SubFlow,
    label: 'Sub-flow',
    icon: '<rect x="2" y="2" width="5" height="5" rx="1"/><rect x="9" y="2" width="5" height="5" rx="1"/><rect x="5" y="9" width="6" height="5" rx="1"/>',
  },
  {
    type: BlockEnum.CompileExport,
    label: 'Compile',
    icon: '<path d="M5 3l6 5-6 5"/>',
  },
]

function FlowCanvas() {
  const {
    nodes,
    edges,
    onNodesChange,
    onEdgesChange,
    onConnect,
    isValidConnection,
    setViewport,
    selectedNodeId,
    setSelectedNodeId,
    setNodes,
    runWorkflow,
    isRunning,
  } = useFlowStore()

  const handleNodeClick = useCallback((_: React.MouseEvent, node: { id: string }) => {
    setSelectedNodeId(node.id)
  }, [setSelectedNodeId])

  const handlePaneClick = useCallback(() => {
    setSelectedNodeId(null)
  }, [setSelectedNodeId])

  const handleViewportChange = useCallback((viewport: Viewport) => {
    setViewport(viewport)
  }, [setViewport])

  useOnViewportChange({
    onEnd: handleViewportChange,
  })

  const handleAddNode = useCallback((type: BlockEnum) => {
    const id = genId('n')
    const defaults: Record<string, any> = {
      [BlockEnum.DataReader]: { sourceType: 'inline', inlineJson: '[]' },
      [BlockEnum.JsonViewer]: {},
      [BlockEnum.DataViz]: { chartType: 'Bar' },
      [BlockEnum.SchemaExtractor]: {},
      [BlockEnum.DataTransform]: { operations: [] },
      [BlockEnum.SubFlow]: { subNodes: [], subEdges: [] },
      [BlockEnum.CompileExport]: {},
    }
    const newNode: Node = {
      id,
      type: CUSTOM_NODE,
      position: { x: Math.random() * 400 + 100, y: Math.random() * 300 + 100 },
      data: {
        type,
        title: `${TOOLBAR_ITEMS.find(t => t.type === type)?.label || type} ${nodes.length + 1}`,
        desc: '',
        ...defaults[type],
        _connectedSourceHandleIds: [],
        _connectedTargetHandleIds: [],
      },
    }
    setNodes([...nodes, newNode])
  }, [nodes, setNodes])

  return (
    <div className="flex flex-1 min-h-0">
      {/* Left toolbar */}
      <div className="flex flex-col gap-1 border-r border-divider-regular bg-background-default-body p-2">
        {TOOLBAR_ITEMS.map(item => (
          <button
            key={item.type}
            onClick={() => handleAddNode(item.type)}
            className="flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-text-secondary hover:bg-state-base-hover hover:text-text-primary text-xs font-medium"
            title={`Add ${item.label} Node`}
          >
            <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" dangerouslySetInnerHTML={{ __html: item.icon }} />
            <span className="text-[0.625rem]">{item.label}</span>
          </button>
        ))}
        {/* Run button */}
        <div className="mt-auto pt-2 border-t border-divider-regular">
          <button
            onClick={runWorkflow}
            disabled={isRunning}
            className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-state-accent-solid px-2.5 py-2 text-white hover:opacity-90 disabled:opacity-50 text-xs font-medium"
          >
            <svg width="12" height="12" viewBox="0 0 12 12" fill="currentColor">
              <path d="M2 1l9 5-9 5z" />
            </svg>
            {isRunning ? 'Running...' : 'Run All'}
          </button>
        </div>
      </div>

      {/* Canvas */}
      <div className="relative flex-1" id="workflow-container">
        <ReactFlow
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
          isValidConnection={isValidConnection}
          defaultEdgeOptions={{ type: CUSTOM_EDGE }}
          connectionLineComponent={CustomConnectionLine}
          fitView
          snapToGrid
          snapGrid={[15, 15]}
          minZoom={0.1}
          maxZoom={2}
          deleteKeyCode={['Backspace', 'Delete']}
          multiSelectionKeyCode="Shift"
          selectNodesOnDrag={false}
        >
          <Background
            variant={BackgroundVariant.Dots}
            size={1}
            color="#E5E7EB"
            gap={15}
          />
          <Controls position="bottom-right" />
          <MiniMap
            position="bottom-left"
            style={{
              width: 120,
              height: 80,
              border: '1px solid #E5E7EB',
              borderRadius: 8,
            }}
            maskColor="rgba(0,0,0,0.05)"
          />
        </ReactFlow>
      </div>

      {/* Right panel */}
      <div className="w-[360px] border-l border-divider-regular bg-background-default-body">
        <Panel />
      </div>
    </div>
  )
}

function AppInner() {
  const [showWelcome, setShowWelcome] = useState(true)
  const saveProject = useFlowStore(s => s.saveProject)
  const currentProjectName = useFlowStore(s => s.currentProjectName)
  const saveProjectAs = useFlowStore(s => s.saveProjectAs)
  const newProject = useFlowStore(s => s.newProject)
  const isModified = useFlowStore(s => s.isModified)

  const handleGoHome = useCallback(() => {
    setShowWelcome(true)
  }, [])

  const handleStartFromWelcome = useCallback(() => {
    setShowWelcome(false)
  }, [])

  // Keyboard shortcuts
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault()
        if (currentProjectName) {
          saveProject()
        }
        else {
          // Trigger save as — we'll use a simple prompt for the keyboard shortcut
          const name = prompt('Save project as:')
          if (name?.trim()) {
            saveProjectAs(name.trim())
          }
        }
      }
      if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
        e.preventDefault()
        if (isModified) {
          if (!confirm('You have unsaved changes. Discard and create new project?'))
            return
        }
        newProject()
        setShowWelcome(true)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [currentProjectName, saveProject, saveProjectAs, newProject, isModified])

  if (showWelcome) {
    return <WelcomePage onStart={handleStartFromWelcome} />
  }

  return (
    <div className="flex h-screen w-screen flex-col bg-background-body">
      <TopToolbar onGoHome={handleGoHome} />
      <FlowCanvas />
    </div>
  )
}

export default function App() {
  return (
    <ReactFlowProvider>
      <AppInner />
    </ReactFlowProvider>
  )
}

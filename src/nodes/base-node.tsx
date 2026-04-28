import { memo, useMemo } from 'react'
import { Handle, Position } from 'reactflow'
import { NodeStatus, type CommonNodeType, type NodeIOSchema, type PortSchema } from '../types'
import useFlowStore from '../store'

type BaseNodeProps = {
  id: string
  data: CommonNodeType
  children: React.ReactNode
}

const STATUS_STYLES: Record<string, { border: string; bg: string; icon: string }> = {
  [NodeStatus.Running]: {
    border: 'border-[#F79009]',
    bg: 'bg-[#FFFAEB]',
    icon: '●',
  },
  [NodeStatus.Succeeded]: {
    border: 'border-[#12B76A]',
    bg: 'bg-[#ECFDF3]',
    icon: '✓',
  },
  [NodeStatus.Failed]: {
    border: 'border-[#F04438]',
    bg: 'bg-[#FEF3F2]',
    icon: '✗',
  },
}

const CATEGORY_COLORS: Record<string, string> = {
  io: '#296dff',
  pandas: '#12B76A',
  numpy: '#7C3AED',
  streamlit: '#F79009',
  openai: '#10A37F',
  polars: '#8B5CF6',
  datasets: '#EC4899',
  pipeline: '#2969ff',
}

function BaseNode({ id, data, children }: BaseNodeProps) {
  const selected = data.selected
  const status = data._status
  const nodeSchemas = useFlowStore(s => s.nodeSchemas)
  const edges = useFlowStore(s => s.edges)
  const nodes = useFlowStore(s => s.nodes)

  const schema = useMemo<NodeIOSchema | null>(() => {
    return nodeSchemas[data.type] || null
  }, [nodeSchemas, data.type])

  const category = schema?.category || 'io'
  const headerColor = CATEGORY_COLORS[category] || '#296dff'

  // Determine handles from schema
  const inputPorts = schema?.inputs || []
  const outputPorts = schema?.outputs || []

  // If no schema loaded yet, use default single handles
  const useSchemaHandles = !!schema

  const statusStyle = status && status !== NodeStatus.Idle ? STATUS_STYLES[status] : null

  // Check if upstream nodes have results (data flowing in)
  const hasUpstreamData = useMemo(() => {
    const upstreamEdges = edges.filter(e => e.target === id)
    return upstreamEdges.some(e => {
      const srcNode = nodes.find(n => n.id === e.source)
      return srcNode?.data._status === NodeStatus.Succeeded
    })
  }, [edges, nodes, id])

  const isRunning = status === NodeStatus.Running

  return (
    <div
      className={`
        group relative min-w-[180px] max-w-[260px] rounded-2xl border-2 bg-white shadow-sm
        transition-all duration-150
        ${selected ? 'border-[#296dff] shadow-md' : 'border-gray-200 hover:border-gray-300'}
        ${statusStyle ? statusStyle.border : ''}
      `}
    >
      {/* Header */}
      <div
        className="flex items-center gap-2 rounded-t-xl px-3 py-2"
        style={{ backgroundColor: `${headerColor}10` }}
      >
        <div
          className="h-2 w-2 rounded-full"
          style={{ backgroundColor: headerColor }}
        />
        <div className="flex-1 truncate text-xs font-semibold text-text-primary">
          {data.title}
        </div>
        {statusStyle && (
          <span
            className={`text-[0.625rem] font-bold ${
              status === NodeStatus.Running ? 'animate-pulse text-[#F79009]' :
              status === NodeStatus.Succeeded ? 'text-[#12B76A]' :
              'text-[#F04438]'
            }`}
          >
            {statusStyle.icon}
          </span>
        )}
      </div>

      {/* Body */}
      <div className="px-3 py-2">
        {children}
      </div>

      {/* Input Handles */}
      {useSchemaHandles ? (
        inputPorts.length > 0 ? (
          inputPorts.map((port, idx) => {
            const handleId = port.name === 'data' ? 'target' : `target-${port.name}`
            const yPos = 40 + idx * 24
            return (
              <div key={port.name} style={{ position: 'absolute', top: yPos, left: 0 }}>
                {hasUpstreamData && (
                  <div className="absolute -left-1 top-1/2 -translate-y-1/2 h-4 w-4 rounded-full bg-orange-200 animate-ping opacity-50" />
                )}
                <Handle
                  type="target"
                  position={Position.Left}
                  id={handleId}
                  style={{
                    width: 12,
                    height: 12,
                    background: '#F79009',
                    border: '2px solid white',
                    left: -6,
                  }}
                />
                <div className="absolute left-2.5 top-1/2 -translate-y-1/2 whitespace-nowrap text-[0.5rem] font-medium text-[#F79009] pointer-events-none">
                  {port.name}: {port.data_type}
                </div>
              </div>
            )
          })
        ) : null
      ) : (
        <div style={{ position: 'relative' }}>
          {hasUpstreamData && (
            <div className="absolute -left-1 top-1/2 -translate-y-1/2 h-4 w-4 rounded-full bg-orange-200 animate-ping opacity-50" style={{ marginTop: -4 }} />
          )}
          <Handle
            type="target"
            position={Position.Left}
            id="target"
            style={{
              width: 12,
              height: 12,
              background: '#F79009',
              border: '2px solid white',
              left: -6,
              top: '50%',
            }}
          />
        </div>
      )}

      {/* Output Handles */}
      {useSchemaHandles ? (
        outputPorts.length > 0 ? (
          outputPorts.map((port, idx) => {
            const handleId = port.name === 'data' ? 'source' : `source-${port.name}`
            const yPos = 40 + idx * 24
            return (
              <div key={port.name} style={{ position: 'absolute', top: yPos, right: 0 }}>
                <Handle
                  type="source"
                  position={Position.Right}
                  id={handleId}
                  style={{
                    width: 12,
                    height: 12,
                    background: '#296dff',
                    border: '2px solid white',
                    right: -6,
                  }}
                />
                <div className="absolute right-2.5 top-1/2 -translate-y-1/2 whitespace-nowrap text-[0.5rem] font-medium text-[#296dff] pointer-events-none">
                  {port.name}: {port.data_type}
                </div>
              </div>
            )
          })
        ) : null
      ) : (
        <Handle
          type="source"
          position={Position.Right}
          id="source"
          style={{
            width: 12,
            height: 12,
            background: '#296dff',
            border: '2px solid white',
            right: -6,
            top: '50%',
          }}
        />
      )}
    </div>
  )
}

export default memo(BaseNode)

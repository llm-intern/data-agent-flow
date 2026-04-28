import { type FC, memo, useCallback } from 'react'
import { type NodeProps } from 'reactflow'
import useFlowStore from '../store'
import BaseNode from './base-node'

function getNodeColor(type: string): string {
  if (type.startsWith('pandas-')) return '#12B76A'
  if (type.startsWith('streamlit-')) return '#F79009'
  if (type.startsWith('openai-')) return '#10A37F'
  if (type.startsWith('polars-')) return '#8B5CF6'
  if (type.startsWith('datasets-')) return '#EC4899'
  if (type.startsWith('np-')) return '#7C3AED'
  if (type === 'data-reader') return '#296dff'
  if (type === 'json-viewer') return '#296dff'
  if (type === 'data-viz') return '#296dff'
  if (type === 'schema-extractor') return '#296dff'
  if (type === 'data-transform') return '#296dff'
  if (type === 'compile-export') return '#296dff'
  return '#64748b'
}

const SubFlowNodeInner: FC<{ id: string; data: NodeProps['data'] }> = ({ id, data }) => {
  const d = data as any
  const subNodes: any[] = d.subNodes || []
  const subEdges: any[] = d.subEdges || []
  const enterSubFlow = useFlowStore(s => s.enterSubFlow)
  const dissolveSubFlow = useFlowStore(s => s.dissolveSubFlow)
  const selectedNodeId = useFlowStore(s => s.selectedNodeId)

  // Count by category
  const typeCounts: Record<string, number> = {}
  for (const sn of subNodes) {
    const t = sn.data?.type || 'unknown'
    const prefix = t.split('-')[0]
    typeCounts[prefix] = (typeCounts[prefix] || 0) + 1
  }

  const handleDoubleClick = useCallback((e: React.MouseEvent) => {
    e.stopPropagation()
    enterSubFlow(id)
  }, [enterSubFlow, id])

  const handleDissolve = useCallback((e: React.MouseEvent) => {
    e.stopPropagation()
    dissolveSubFlow(id)
  }, [dissolveSubFlow, id])

  const isSelected = selectedNodeId === id

  return (
    <div onDoubleClick={handleDoubleClick}>
      {/* Step count badge */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6,
      }}>
        <span style={{
          fontSize: 10, padding: '2px 8px', borderRadius: 4,
          background: 'rgba(139,92,246,0.2)', color: '#c4b5fd',
        }}>
          {subNodes.length} 个步骤
        </span>
        <span style={{
          fontSize: 10, padding: '2px 8px', borderRadius: 4,
          background: 'rgba(100,116,139,0.2)', color: '#94a3b8',
        }}>
          {subEdges.length} 条连线
        </span>
      </div>

      {/* Type summary pills */}
      {Object.entries(typeCounts).length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 6 }}>
          {Object.entries(typeCounts).map(([prefix, count]) => (
            <span key={prefix} style={{
              fontSize: 9, padding: '1px 6px', borderRadius: 3,
              background: `${getNodeColor(prefix + '-')}20`, color: getNodeColor(prefix + '-'),
            }}>
              {prefix} x{count}
            </span>
          ))}
        </div>
      )}

      {/* Mini pipeline visualization */}
      {subNodes.length > 0 && subNodes.length <= 8 && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 2,
          padding: '4px 0', overflow: 'hidden',
        }}>
          {subNodes.map((sn, i) => (
            <span key={sn.id} style={{ display: 'flex', alignItems: 'center', gap: 2 }}>
              <span style={{
                width: 8, height: 8, borderRadius: 2,
                background: getNodeColor(sn.data?.type || ''),
                flexShrink: 0,
              }} />
              {i < subNodes.length - 1 && (
                <span style={{ color: '#475569', fontSize: 8 }}>→</span>
              )}
            </span>
          ))}
        </div>
      )}

      {/* Action buttons */}
      <div style={{
        display: 'flex', gap: 4, marginTop: 6,
        borderTop: '1px solid rgba(139,92,246,0.15)', paddingTop: 6,
      }}>
        <button
          onClick={handleDoubleClick}
          style={{
            fontSize: 10, padding: '2px 8px', borderRadius: 4,
            background: 'rgba(139,92,246,0.2)', color: '#c4b5fd',
            border: 'none', cursor: 'pointer',
          }}
        >
          进入子图
        </button>
        <button
          onClick={handleDissolve}
          style={{
            fontSize: 10, padding: '2px 8px', borderRadius: 4,
            background: 'rgba(239,68,68,0.15)', color: '#fca5a5',
            border: 'none', cursor: 'pointer',
          }}
        >
          解散子图
        </button>
      </div>

      <div style={{ fontSize: 9, color: '#64748b', marginTop: 4 }}>
        双击进入子图编辑
      </div>
    </div>
  )
}

const SubFlowNode: FC<NodeProps> = ({ id, data }) => (
  <BaseNode id={id} data={data}>
    <SubFlowNodeInner id={id} data={data} />
  </BaseNode>
)

export default memo(SubFlowNode)

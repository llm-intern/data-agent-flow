import { useState, useEffect } from 'react'
import useFlowStore from './store'

const API_BASE = 'http://localhost:8000/api'

type Example = {
  id: string
  name: string
  description: string
  type: 'simple' | 'workflow'
  nodeCount: number
  edgeCount: number
  subFlowCount: number
}

export default function WelcomePage({ onDismiss }: { onDismiss: () => void }) {
  const [examples, setExamples] = useState<Example[]>([])
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<'all' | 'simple' | 'workflow'>('all')
  const loadProject = useFlowStore(s => s.loadProject)
  const setCurrentProjectName = useFlowStore(s => s.setCurrentProjectName)

  useEffect(() => {
    fetch(`${API_BASE}/examples`)
      .then(r => r.json())
      .then(data => {
        const items: Example[] = (data.examples || []).map((e: any) => ({
          id: e.id,
          name: e.name,
          description: e.description || '',
          type: e.type || 'simple',
          nodeCount: e.node_count || e.nodeCount || 0,
          edgeCount: e.edge_count || e.edgeCount || 0,
          subFlowCount: e.sub_flow_count || 0,
        }))
        setExamples(items)
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])

  const handleLoad = (ex: Example) => {
    fetch(`${API_BASE}/examples/${ex.id}/load`)
      .then(r => r.json())
      .then(data => {
        const store = useFlowStore.getState()
        if (ex.type === 'workflow') {
          store.setNodes(data.nodes || [])
          store.setEdges(data.edges || [])
          store.setViewport(data.viewport || { x: 0, y: 0, zoom: 1 })
        } else {
          // Simple example — show code in a json-viewer node
          const nodeId = `example-${Date.now()}`
          store.setNodes([{
            id: nodeId,
            type: 'custom',
            position: { x: 200, y: 200 },
            data: {
              type: 'json-viewer',
              title: data.name || ex.name,
              desc: '',
              paramValues: {},
              _connectedSourceHandleIds: [],
              _connectedTargetHandleIds: [],
              _result: { code: data.code },
              _status: 'succeeded',
            },
          }])
          store.setEdges([])
          store.setViewport({ x: 0, y: 0, zoom: 1 })
        }
        store.setCurrentProjectName(null)
        store.markModified()
        onDismiss()
      })
  }

  const filtered = tab === 'all' ? examples : examples.filter(e => e.type === tab)

  return (
    <div style={{
      position: 'absolute', inset: 0, zIndex: 100,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'linear-gradient(135deg, #0f172a 0%, #1e1b4b 50%, #0f172a 100%)',
    }}>
      <div style={{
        width: 720, maxHeight: '80vh',
        background: 'rgba(30, 27, 75, 0.6)',
        backdropFilter: 'blur(20px)',
        borderRadius: 20, padding: 32,
        border: '1px solid rgba(139, 92, 246, 0.2)',
        boxShadow: '0 25px 50px -12px rgba(0,0,0,0.5)',
        overflow: 'auto',
      }}>
        <h1 style={{
          color: '#e2e8f0', fontSize: 28, fontWeight: 700,
          marginBottom: 4, textAlign: 'center',
        }}>
          Data Agent Flow
        </h1>
        <p style={{
          color: '#94a3b8', fontSize: 14, textAlign: 'center',
          marginBottom: 24,
        }}>
          可视化数据流编排平台
        </p>

        {/* 空白项目按钮 */}
        <div style={{ textAlign: 'center', marginBottom: 16 }}>
          <button onClick={onDismiss} style={{
            padding: '8px 24px', borderRadius: 8, border: 'none',
            background: 'rgba(139,92,246,0.25)', color: '#c4b5fd',
            fontSize: 13, cursor: 'pointer', fontWeight: 500,
          }}>
            创建空白项目
          </button>
        </div>

        {/* Tabs */}
        <div style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
          {(['all', 'simple', 'workflow'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)} style={{
              padding: '6px 16px', borderRadius: 8, border: 'none',
              fontSize: 13, cursor: 'pointer',
              background: tab === t ? 'rgba(139,92,246,0.3)' : 'rgba(255,255,255,0.05)',
              color: tab === t ? '#c4b5fd' : '#94a3b8',
              fontWeight: tab === t ? 600 : 400,
            }}>
              {t === 'all' ? '全部' : t === 'simple' ? '基础示例' : '工作流示例'}
            </button>
          ))}
        </div>

        {loading ? (
          <div style={{ color: '#94a3b8', textAlign: 'center', padding: 40 }}>
            加载中...
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {filtered.map(ex => (
              <div key={ex.id} onClick={() => handleLoad(ex)} style={{
                padding: '14px 18px', borderRadius: 12, cursor: 'pointer',
                background: 'rgba(255,255,255,0.04)',
                border: '1px solid rgba(255,255,255,0.06)',
                transition: 'all 0.15s',
              }}
                onMouseEnter={e => {
                  (e.currentTarget as HTMLDivElement).style.background = 'rgba(139,92,246,0.12)'
                  ;(e.currentTarget as HTMLDivElement).style.borderColor = 'rgba(139,92,246,0.3)'
                }}
                onMouseLeave={e => {
                  (e.currentTarget as HTMLDivElement).style.background = 'rgba(255,255,255,0.04)'
                  ;(e.currentTarget as HTMLDivElement).style.borderColor = 'rgba(255,255,255,0.06)'
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                  <span style={{ color: '#e2e8f0', fontSize: 14, fontWeight: 600 }}>
                    {ex.name}
                  </span>
                  {ex.type === 'workflow' && (
                    <span style={{
                      fontSize: 10, padding: '2px 8px', borderRadius: 4,
                      background: 'rgba(139,92,246,0.25)', color: '#c4b5fd',
                    }}>
                      工作流
                    </span>
                  )}
                  {ex.subFlowCount > 0 && (
                    <span style={{
                      fontSize: 10, padding: '2px 8px', borderRadius: 4,
                      background: 'rgba(16,163,127,0.25)', color: '#6ee7b7',
                    }}>
                      {ex.subFlowCount} 个子图
                    </span>
                  )}
                </div>
                {ex.description && (
                  <div style={{ color: '#94a3b8', fontSize: 12, marginBottom: 6 }}>
                    {ex.description}
                  </div>
                )}
                <div style={{ display: 'flex', gap: 12, fontSize: 11, color: '#64748b' }}>
                  <span>{ex.nodeCount} 个节点</span>
                  <span>{ex.edgeCount} 条连线</span>
                </div>
              </div>
            ))}
            {filtered.length === 0 && (
              <div style={{ color: '#64748b', textAlign: 'center', padding: 30 }}>
                暂无示例
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

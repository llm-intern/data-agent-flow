/**
 * DynamicNodePanel - renders node parameters based on backend schema.
 * Falls back to hardcoded panels if backend schema is not available.
 */
import { type FC } from 'react'
import { type ParamSchema } from '../types'
import useFlowStore from '../store'

const inputStyle: React.CSSProperties = {
  width: '100%', padding: '4px 8px', borderRadius: 6,
  background: 'rgba(255,255,255,0.06)', border: '1px solid rgba(255,255,255,0.1)',
  color: '#e2e8f0', fontSize: 12, outline: 'none',
  boxSizing: 'border-box',
}

function DynamicParamInput({ param, value, onChange }: {
  param: ParamSchema
  value: any
  onChange: (v: any) => void
}) {
  if (param.type === 'select' && param.options?.length) {
    return (
      <select value={value ?? param.default ?? ''} onChange={e => onChange(e.target.value)}
        style={inputStyle}>
        {param.options.map(o => <option key={o} value={o}>{o}</option>)}
      </select>
    )
  }
  if (param.type === 'boolean') {
    return (
      <input type="checkbox" checked={!!(value ?? param.default)}
        onChange={e => onChange(e.target.checked)} />
    )
  }
  if (param.type === 'textarea') {
    return (
      <textarea value={value ?? param.default ?? ''} onChange={e => onChange(e.target.value)}
        rows={3} style={{ ...inputStyle, minHeight: 60, resize: 'vertical' }} />
    )
  }
  if (param.type === 'number') {
    return (
      <input type="number" value={value ?? param.default ?? ''} onChange={e => onChange(e.target.value)}
        style={inputStyle} />
    )
  }
  if (param.type === 'json') {
    return (
      <textarea value={value ?? param.default ?? ''} onChange={e => onChange(e.target.value)}
        rows={4} style={{ ...inputStyle, minHeight: 80, resize: 'vertical' }} />
    )
  }
  return (
    <input type="text" value={value ?? param.default ?? ''} onChange={e => onChange(e.target.value)}
      style={inputStyle} />
  )
}

export function createDynamicPanel(schemas: ParamSchema[]): FC<{ id: string; data: any }> {
  return function DynamicPanel({ id, data }) {
    const updateNode = useFlowStore(s => s.updateNode)
    const pv = data.paramValues || {}

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
        {schemas.map(p => (
          <div key={p.name}>
            <label style={{ fontSize: 11, color: '#94a3b8', marginBottom: 2, display: 'block' }}>
              {p.name}
              {p.description && <span style={{ color: '#64748b', marginLeft: 4 }}>({p.description})</span>}
            </label>
            <DynamicParamInput param={p} value={pv[p.name]}
              onChange={v => updateNode(id, (node: any) => {
                if (!node.data.paramValues) node.data.paramValues = {}
                node.data.paramValues[p.name] = v
              })} />
          </div>
        ))}
      </div>
    )
  }
}
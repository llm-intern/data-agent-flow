import { type FC, useState, useMemo } from 'react'
import { type ParamSchema } from '../types'
import useFlowStore from '../store'

// ── 通用参数面板 ──────────────────────────────────────────────────

function GenericParamInput({ param, value, onChange }: {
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
  return (
    <input type="text" value={value ?? param.default ?? ''} onChange={e => onChange(e.target.value)}
      style={inputStyle} />
  )
}

const inputStyle: React.CSSProperties = {
  width: '100%', padding: '4px 8px', borderRadius: 6,
  background: 'rgba(255,255,255,0.06)', border: '1px solid rgba(255,255,255,0.1)',
  color: '#e2e8f0', fontSize: 12, outline: 'none',
  boxSizing: 'border-box',
}

function createGenericPanel(schemas: ParamSchema[]): FC<{ id: string; data: any }> {
  return function GenericPanel({ id, data }) {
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
            <GenericParamInput param={p} value={pv[p.name]}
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

// ── 子图面板 ──────────────────────────────────────────────────

function SubFlowPanel({ id, data }: { id: string; data: any }) {
  const enterSubFlow = useFlowStore(s => s.enterSubFlow)
  const dissolveSubFlow = useFlowStore(s => s.dissolveSubFlow)
  const addSubFlowNode = useFlowStore(s => s.addSubFlowNode)
  const removeSubFlowNode = useFlowStore(s => s.removeSubFlowNode)
  const nodes = useFlowStore(s => s.nodes)
  const [connectMode, setConnectMode] = useState(false)
  const [connectSource, setConnectSource] = useState<string | null>(null)
  const [addMenuOpen, setAddMenuOpen] = useState(false)

  const d = data as any
  const subNodes: any[] = d.subNodes || []
  const subEdges: any[] = d.subEdges || []

  const handleConnect = (subId: string) => {
    if (!connectMode) return
    if (!connectSource) {
      setConnectSource(subId)
    } else {
      if (connectSource !== subId) {
        addSubFlowNode.length // force re-render
        // Use store directly
        const store = useFlowStore.getState()
        const edgeId = `${connectSource}-source-${subId}-target`
        const srcNode = subNodes.find(n => n.id === connectSource)
        const tgtNode = subNodes.find(n => n.id === subId)
        useFlowStore.getState().updateNode(id, (node: any) => {
          if (!node.data.subEdges) node.data.subEdges = []
          if (node.data.subEdges.some((e: any) => e.id === edgeId)) return
          node.data.subEdges.push({
            id: edgeId, source: connectSource, target: subId,
            sourceHandle: 'source', targetHandle: 'target', type: 'custom',
            data: {
              sourceType: srcNode?.data?.type || '',
              targetType: tgtNode?.data?.type || '',
              _hovering: false, _connectedNodeIsHovering: false, _connectedNodeIsSelected: false,
            },
          })
        })
      }
      setConnectSource(null)
      setConnectMode(false)
    }
  }

  const addCategories = useMemo(() => [
    { label: '输入/输出', types: [
      { type: 'data-reader', label: '数据读取' },
      { type: 'json-viewer', label: 'JSON查看' },
      { type: 'schema-extractor', label: 'Schema提取' },
    ]},
    { label: 'Pandas', types: [
      { type: 'pandas-read-csv', label: '读取CSV' },
      { type: 'pandas-read-json', label: '读取JSON' },
      { type: 'pandas-read-parquet', label: '读取Parquet' },
      { type: 'pandas-filter-rows', label: '过滤行' },
      { type: 'pandas-select-columns', label: '选择列' },
      { type: 'pandas-groupby-agg', label: '分组聚合' },
      { type: 'pandas-merge', label: '合并' },
      { type: 'pandas-fillna', label: '填充空值' },
      { type: 'pandas-dropna', label: '删除空值' },
      { type: 'pandas-sort-values', label: '排序' },
      { type: 'pandas-head', label: '前N行' },
      { type: 'pandas-describe', label: '描述统计' },
      { type: 'pandas-to-csv', label: '导出CSV' },
    ]},
    { label: 'Streamlit', types: [
      { type: 'streamlit-bar-chart', label: '柱状图' },
      { type: 'streamlit-line-chart', label: '折线图' },
      { type: 'streamlit-dataframe', label: '数据表' },
      { type: 'streamlit-metric', label: '指标卡' },
      { type: 'streamlit-markdown', label: 'Markdown' },
    ]},
    { label: 'OpenAI', types: [
      { type: 'openai-chat-completion', label: '对话补全' },
      { type: 'openai-embedding', label: '向量嵌入' },
      { type: 'openai-classify-text', label: '文本分类' },
      { type: 'openai-summarize-text', label: '文本摘要' },
      { type: 'openai-extract-fields', label: '字段提取' },
    ]},
  ], [])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
      {/* 操作按钮 */}
      <div style={{ display: 'flex', gap: 6 }}>
        <button onClick={() => enterSubFlow(id)} style={btnStyle('#8B5CF6')}>
          进入子图编辑
        </button>
        <button onClick={() => dissolveSubFlow(id)} style={btnStyle('#EF4444')}>
          解散子图
        </button>
      </div>

      {/* 统计 */}
      <div style={{ display: 'flex', gap: 8 }}>
        <span style={badgeStyle('#8B5CF6')}>{subNodes.length} 个步骤</span>
        <span style={badgeStyle('#64748b')}>{subEdges.length} 条连线</span>
      </div>

      {/* 添加步骤 */}
      <div style={{ position: 'relative' }}>
        <button onClick={() => setAddMenuOpen(!addMenuOpen)} style={btnStyle('#296dff')}>
          + 添加步骤
        </button>
        {addMenuOpen && (
          <div style={{
            position: 'absolute', top: '100%', left: 0, zIndex: 50,
            background: '#1e1b4b', border: '1px solid rgba(139,92,246,0.3)',
            borderRadius: 8, padding: 8, minWidth: 180,
            maxHeight: 300, overflow: 'auto',
          }}>
            {addCategories.map(cat => (
              <div key={cat.label}>
                <div style={{ fontSize: 10, color: '#94a3b8', padding: '4px 0 2px', fontWeight: 600 }}>
                  {cat.label}
                </div>
                {cat.types.map(t => (
                  <div key={t.type} onClick={() => {
                    addSubFlowNode(id, t.type)
                    setAddMenuOpen(false)
                  }} style={{
                    fontSize: 11, color: '#e2e8f0', padding: '3px 6px', borderRadius: 4,
                    cursor: 'pointer',
                  }}
                    onMouseEnter={e => (e.currentTarget as HTMLDivElement).style.background = 'rgba(139,92,246,0.15)'}
                    onMouseLeave={e => (e.currentTarget as HTMLDivElement).style.background = 'transparent'}
                  >
                    {t.label}
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 连线模式 */}
      <button onClick={() => { setConnectMode(!connectMode); setConnectSource(null) }}
        style={btnStyle(connectMode ? '#10B981' : '#475569')}>
        {connectMode ? (connectSource ? '请点击目标节点' : '连线模式已开启，请点击源节点') : '连线模式'}
      </button>

      {/* 步骤列表 */}
      {subNodes.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 600 }}>步骤列表</div>
          {subNodes.map((sn: any) => (
            <div key={sn.id} style={{
              display: 'flex', alignItems: 'center', gap: 6,
              padding: '4px 8px', borderRadius: 6,
              background: 'rgba(255,255,255,0.04)',
            }}>
              <span style={{
                width: 8, height: 8, borderRadius: 2,
                background: getNodeColor(sn.data?.type || ''),
                flexShrink: 0,
              }} />
              <span style={{ fontSize: 11, color: '#e2e8f0', flex: 1 }}>
                {sn.data?.title || sn.data?.type}
              </span>
              {connectMode && (
                <button onClick={() => handleConnect(sn.id)} style={{
                  fontSize: 9, padding: '1px 6px', borderRadius: 3,
                  background: 'rgba(16,185,129,0.2)', color: '#6ee7b7',
                  border: 'none', cursor: 'pointer',
                }}>
                  {connectSource ? '目标' : '源'}
                </button>
              )}
              <button onClick={() => removeSubFlowNode(id, sn.id)} style={{
                fontSize: 9, padding: '1px 4px', borderRadius: 3,
                background: 'rgba(239,68,68,0.15)', color: '#fca5a5',
                border: 'none', cursor: 'pointer',
              }}>
                ✕
              </button>
            </div>
          ))}
        </div>
      )}

      {/* 结果预览 */}
      {data._result && (
        <div>
          <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 600, marginBottom: 4 }}>执行结果</div>
          <pre style={{
            fontSize: 10, color: '#c4b5fd', background: 'rgba(0,0,0,0.2)',
            padding: 8, borderRadius: 6, maxHeight: 200, overflow: 'auto',
            whiteSpace: 'pre-wrap', wordBreak: 'break-all',
          }}>
            {typeof data._result === 'string' ? data._result : JSON.stringify(data._result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  )
}

function getNodeColor(type: string): string {
  if (type.startsWith('pandas-')) return '#12B76A'
  if (type.startsWith('streamlit-')) return '#F79009'
  if (type.startsWith('openai-')) return '#10A37F'
  if (type.startsWith('polars-')) return '#8B5CF6'
  if (type.startsWith('datasets-')) return '#EC4899'
  if (type.startsWith('np-')) return '#7C3AED'
  return '#296dff'
}

const btnStyle = (color: string): React.CSSProperties => ({
  padding: '4px 12px', borderRadius: 6, border: 'none',
  background: `${color}25`, color: color, fontSize: 11,
  cursor: 'pointer', fontWeight: 500,
})

const badgeStyle = (color: string): React.CSSProperties => ({
  fontSize: 10, padding: '2px 8px', borderRadius: 4,
  background: `${color}20`, color,
})

// ── 面板注册表 ──────────────────────────────────────────────────

const PANEL_REGISTRY: Record<string, FC<{ id: string; data: any }>> = {}

export function registerPanel(nodeType: string, panel: FC<{ id: string; data: any }>) {
  PANEL_REGISTRY[nodeType] = panel
}

export function getPanel(nodeType: string): FC<{ id: string; data: any }> | null {
  return PANEL_REGISTRY[nodeType] || null
}

// ── 子图面板注册 ──────────────────────────────────────────────────
registerPanel('sub-flow', SubFlowPanel)

// ── IO 面板 ──────────────────────────────────────────────────

registerPanel('data-reader', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '文件路径' },
  { name: 'format', type: 'select', default: 'csv', options: ['csv', 'json', 'parquet', 'excel'], description: '文件格式' },
]))

registerPanel('json-viewer', createGenericPanel([]))

registerPanel('data-viz', createGenericPanel([
  { name: 'chart_type', type: 'select', default: 'bar', options: ['bar', 'line', 'scatter', 'pie'], description: '图表类型' },
]))

registerPanel('schema-extractor', createGenericPanel([]))

registerPanel('data-transform', createGenericPanel([
  { name: 'transform_type', type: 'select', default: 'filter', options: ['filter', 'sort', 'rename', 'drop'], description: '转换类型' },
]))

registerPanel('compile-export', createGenericPanel([
  { name: 'output_format', type: 'select', default: 'python', options: ['python', 'notebook', 'script'], description: '输出格式' },
]))

// ── Pandas 面板 ──────────────────────────────────────────────────

registerPanel('pandas-read-csv', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'CSV文件路径' },
  { name: 'delimiter', type: 'text', default: ',', options: [], description: '分隔符' },
  { name: 'encoding', type: 'text', default: 'utf-8', options: [], description: '编码' },
]))
registerPanel('pandas-read-json', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'JSON文件路径' },
  { name: 'orient', type: 'select', default: 'records', options: ['records', 'columns', 'index', 'values'], description: 'JSON格式' },
]))
registerPanel('pandas-read-parquet', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'Parquet文件路径' },
]))
registerPanel('pandas-read-excel', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'Excel文件路径' },
  { name: 'sheet_name', type: 'text', default: '0', options: [], description: '工作表名' },
]))
registerPanel('pandas-select-columns', createGenericPanel([
  { name: 'columns', type: 'text', default: '', options: [], description: '列名(逗号分隔)' },
]))
registerPanel('pandas-rename-columns', createGenericPanel([
  { name: 'mapping', type: 'textarea', default: '', options: [], description: '重命名映射(旧名:新名,每行一个)' },
]))
registerPanel('pandas-drop-columns', createGenericPanel([
  { name: 'columns', type: 'text', default: '', options: [], description: '要删除的列名' },
]))
registerPanel('pandas-filter-rows', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '过滤列名' },
  { name: 'condition', type: 'text', default: '', options: [], description: '过滤条件' },
]))
registerPanel('pandas-query', createGenericPanel([
  { name: 'expr', type: 'textarea', default: '', options: [], description: '查询表达式' },
]))
registerPanel('pandas-assign', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '新列名' },
  { name: 'value', type: 'text', default: '', options: [], description: '列值表达式' },
]))
registerPanel('pandas-astype', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '列名' },
  { name: 'dtype', type: 'text', default: 'float64', options: [], description: '目标类型' },
]))
registerPanel('pandas-fillna', createGenericPanel([
  { name: 'value', type: 'text', default: '', options: [], description: '填充值' },
  { name: 'column', type: 'text', default: '', options: [], description: '列名(空则全部)' },
]))
registerPanel('pandas-dropna', createGenericPanel([
  { name: 'axis', type: 'select', default: '0', options: ['0', '1'], description: '轴(0=行,1=列)' },
]))
registerPanel('pandas-drop-duplicates', createGenericPanel([
  { name: 'subset', type: 'text', default: '', options: [], description: '检查列(空则全部)' },
]))
registerPanel('pandas-sort-values', createGenericPanel([
  { name: 'by', type: 'text', default: '', options: [], description: '排序列' },
  { name: 'ascending', type: 'select', default: 'True', options: ['True', 'False'], description: '升序' },
]))
registerPanel('pandas-merge', createGenericPanel([
  { name: 'on', type: 'text', default: '', options: [], description: '连接键' },
  { name: 'how', type: 'select', default: 'inner', options: ['inner', 'left', 'right', 'outer'], description: '连接方式' },
]))
registerPanel('pandas-concat', createGenericPanel([
  { name: 'axis', type: 'select', default: '0', options: ['0', '1'], description: '轴(0=纵向,1=横向)' },
]))
registerPanel('pandas-groupby-agg', createGenericPanel([
  { name: 'by', type: 'text', default: '', options: [], description: '分组列' },
  { name: 'agg', type: 'select', default: 'sum', options: ['sum', 'mean', 'count', 'min', 'max', 'std'], description: '聚合方式' },
]))
registerPanel('pandas-pivot-table', createGenericPanel([
  { name: 'index', type: 'text', default: '', options: [], description: '行索引' },
  { name: 'columns', type: 'text', default: '', options: [], description: '列索引' },
  { name: 'values', type: 'text', default: '', options: [], description: '值列' },
  { name: 'aggfunc', type: 'select', default: 'mean', options: ['mean', 'sum', 'count', 'min', 'max'], description: '聚合函数' },
]))
registerPanel('pandas-melt', createGenericPanel([
  { name: 'id_vars', type: 'text', default: '', options: [], description: '标识列' },
  { name: 'value_vars', type: 'text', default: '', options: [], description: '值列' },
]))
registerPanel('pandas-explode', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '展开列' },
]))
registerPanel('pandas-head', createGenericPanel([
  { name: 'n', type: 'number', default: 5, options: [], description: '行数' },
]))
registerPanel('pandas-sample', createGenericPanel([
  { name: 'n', type: 'number', default: 5, options: [], description: '采样数' },
  { name: 'seed', type: 'number', default: 42, options: [], description: '随机种子' },
]))
registerPanel('pandas-describe', createGenericPanel([]))
registerPanel('pandas-value-counts', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '统计列' },
]))
registerPanel('pandas-to-csv', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '输出路径' },
]))
registerPanel('pandas-to-json', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '输出路径' },
]))
registerPanel('pandas-to-parquet', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '输出路径' },
]))
registerPanel('pandas-to-excel', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '输出路径' },
]))

// ── NumPy 面板 ──────────────────────────────────────────────────

registerPanel('np-array', createGenericPanel([
  { name: 'data', type: 'textarea', default: '', options: [], description: '数组数据' },
]))
registerPanel('np-reshape', createGenericPanel([
  { name: 'shape', type: 'text', default: '', options: [], description: '目标形状' },
]))
registerPanel('np-stats', createGenericPanel([
  { name: 'operation', type: 'select', default: 'mean', options: ['mean', 'std', 'min', 'max', 'sum', 'median'], description: '统计操作' },
]))
registerPanel('np-arithmetic', createGenericPanel([
  { name: 'operation', type: 'select', default: 'add', options: ['add', 'subtract', 'multiply', 'divide', 'power'], description: '运算' },
]))
registerPanel('np-concat', createGenericPanel([
  { name: 'axis', type: 'select', default: '0', options: ['0', '1'], description: '轴' },
]))

// ── Streamlit 面板 ──────────────────────────────────────────────────

registerPanel('streamlit-file-uploader', createGenericPanel([
  { name: 'label', type: 'text', default: '上传文件', options: [], description: '标签' },
  { name: 'type', type: 'text', default: '', options: [], description: '文件类型' },
]))
registerPanel('streamlit-text-input', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
  { name: 'value', type: 'text', default: '', options: [], description: '默认值' },
]))
registerPanel('streamlit-text-area', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
  { name: 'value', type: 'textarea', default: '', options: [], description: '默认值' },
]))
registerPanel('streamlit-number-input', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
  { name: 'value', type: 'number', default: 0, options: [], description: '默认值' },
  { name: 'min_value', type: 'number', default: 0, options: [], description: '最小值' },
  { name: 'max_value', type: 'number', default: 100, options: [], description: '最大值' },
]))
registerPanel('streamlit-selectbox', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
  { name: 'options', type: 'textarea', default: '', options: [], description: '选项(逗号分隔)' },
]))
registerPanel('streamlit-multiselect', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
  { name: 'options', type: 'textarea', default: '', options: [], description: '选项(逗号分隔)' },
]))
registerPanel('streamlit-slider', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
  { name: 'min_value', type: 'number', default: 0, options: [], description: '最小值' },
  { name: 'max_value', type: 'number', default: 100, options: [], description: '最大值' },
]))
registerPanel('streamlit-checkbox', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '标签' },
]))
registerPanel('streamlit-button', createGenericPanel([
  { name: 'label', type: 'text', default: '按钮', options: [], description: '标签' },
]))
registerPanel('streamlit-write', createGenericPanel([
  { name: 'text', type: 'textarea', default: '', options: [], description: '内容' },
]))
registerPanel('streamlit-markdown', createGenericPanel([
  { name: 'text', type: 'textarea', default: '', options: [], description: 'Markdown内容' },
]))
registerPanel('streamlit-code', createGenericPanel([
  { name: 'code', type: 'textarea', default: '', options: [], description: '代码' },
  { name: 'language', type: 'text', default: 'python', options: [], description: '语言' },
]))
registerPanel('streamlit-json', createGenericPanel([
  { name: 'body', type: 'textarea', default: '', options: [], description: 'JSON内容' },
]))
registerPanel('streamlit-dataframe', createGenericPanel([]))
registerPanel('streamlit-data-editor', createGenericPanel([]))
registerPanel('streamlit-table', createGenericPanel([]))
registerPanel('streamlit-metric', createGenericPanel([
  { name: 'label', type: 'text', default: '', options: [], description: '指标名' },
  { name: 'value', type: 'text', default: '', options: [], description: '指标值' },
  { name: 'delta', type: 'text', default: '', options: [], description: '变化值' },
]))
registerPanel('streamlit-line-chart', createGenericPanel([]))
registerPanel('streamlit-bar-chart', createGenericPanel([]))
registerPanel('streamlit-area-chart', createGenericPanel([]))
registerPanel('streamlit-scatter-chart', createGenericPanel([]))
registerPanel('streamlit-map', createGenericPanel([]))
registerPanel('streamlit-image', createGenericPanel([
  { name: 'caption', type: 'text', default: '', options: [], description: '标题' },
]))
registerPanel('streamlit-audio', createGenericPanel([]))
registerPanel('streamlit-video', createGenericPanel([]))
registerPanel('streamlit-download-button', createGenericPanel([
  { name: 'fileName', type: 'text', default: 'data.csv', options: [], description: '文件名' },
  { name: 'mimeType', type: 'select', default: 'text/csv', options: ['text/csv', 'application/json', 'text/plain', 'application/octet-stream'], description: '文件类型' },
  { name: 'label', type: 'text', default: '下载', options: [], description: '标签' },
  { name: 'data', type: 'text', default: '', options: [], description: '数据' },
]))
registerPanel('streamlit-columns', createGenericPanel([
  { name: 'spec', type: 'text', default: '2', options: [], description: '列数' },
]))
registerPanel('streamlit-tabs', createGenericPanel([
  { name: 'tabs', type: 'textarea', default: '', options: [], description: '标签页(逗号分隔)' },
]))
registerPanel('streamlit-expander', createGenericPanel([
  { name: 'label', type: 'text', default: '展开', options: [], description: '标签' },
]))

// ── OpenAI 面板 ──────────────────────────────────────────────────

registerPanel('openai-chat-completion', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini', 'gpt-3.5-turbo'], description: '模型' },
  { name: 'prompt', type: 'textarea', default: '', options: [], description: '提示词' },
  { name: 'temperature', type: 'number', default: 0.7, options: [], description: '温度' },
]))
registerPanel('openai-responses-create', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'input', type: 'textarea', default: '', options: [], description: '输入' },
]))
registerPanel('openai-text-generation', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'prompt', type: 'textarea', default: '', options: [], description: '提示词' },
]))
registerPanel('openai-embedding', createGenericPanel([
  { name: 'model', type: 'select', default: 'text-embedding-3-small', options: ['text-embedding-3-small', 'text-embedding-3-large'], description: '模型' },
  { name: 'input', type: 'textarea', default: '', options: [], description: '输入文本' },
]))
registerPanel('openai-batch-embedding', createGenericPanel([
  { name: 'model', type: 'select', default: 'text-embedding-3-small', options: ['text-embedding-3-small', 'text-embedding-3-large'], description: '模型' },
]))
registerPanel('openai-image-generation', createGenericPanel([
  { name: 'model', type: 'select', default: 'dall-e-3', options: ['dall-e-3', 'dall-e-2'], description: '模型' },
  { name: 'prompt', type: 'textarea', default: '', options: [], description: '描述' },
  { name: 'size', type: 'select', default: '1024x1024', options: ['1024x1024', '1024x1792', '1792x1024'], description: '尺寸' },
]))
registerPanel('openai-image-edit', createGenericPanel([
  { name: 'model', type: 'select', default: 'dall-e-2', options: ['dall-e-2'], description: '模型' },
  { name: 'prompt', type: 'textarea', default: '', options: [], description: '编辑描述' },
]))
registerPanel('openai-audio-transcription', createGenericPanel([
  { name: 'model', type: 'select', default: 'whisper-1', options: ['whisper-1'], description: '模型' },
]))
registerPanel('openai-audio-translation', createGenericPanel([
  { name: 'model', type: 'select', default: 'whisper-1', options: ['whisper-1'], description: '模型' },
]))
registerPanel('openai-text-to-speech', createGenericPanel([
  { name: 'model', type: 'select', default: 'tts-1', options: ['tts-1', 'tts-1-hd'], description: '模型' },
  { name: 'voice', type: 'select', default: 'alloy', options: ['alloy', 'echo', 'fable', 'onyx', 'nova', 'shimmer'], description: '声音' },
  { name: 'input', type: 'textarea', default: '', options: [], description: '文本' },
]))
registerPanel('openai-structured-output', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'schema_type', type: 'text', default: 'json_schema', options: [], description: 'Schema类型' },
]))
registerPanel('openai-json-schema-parse', createGenericPanel([
  { name: 'schema', type: 'textarea', default: '', options: [], description: 'JSON Schema' },
]))
registerPanel('openai-classify-text', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'categories', type: 'text', default: '', options: [], description: '分类(逗号分隔)' },
]))
registerPanel('openai-extract-fields', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'fields', type: 'text', default: '', options: [], description: '字段(逗号分隔)' },
]))
registerPanel('openai-summarize-text', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'max_length', type: 'number', default: 200, options: [], description: '最大长度' },
]))
registerPanel('openai-rewrite-text', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'style', type: 'select', default: 'professional', options: ['professional', 'casual', 'academic', 'creative'], description: '风格' },
]))
registerPanel('openai-translate-text', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
  { name: 'target_language', type: 'text', default: 'en', options: [], description: '目标语言' },
]))
registerPanel('openai-rerank-like-score', createGenericPanel([
  { name: 'model', type: 'select', default: 'gpt-4o-mini', options: ['gpt-4o', 'gpt-4o-mini'], description: '模型' },
]))
registerPanel('openai-prompt-template', createGenericPanel([
  { name: 'template', type: 'textarea', default: '', options: [], description: '模板' },
]))

// ── Polars 面板 ──────────────────────────────────────────────────

registerPanel('polars-read-csv', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'CSV文件路径' },
]))
registerPanel('polars-read-json', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'JSON文件路径' },
]))
registerPanel('polars-read-parquet', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'Parquet文件路径' },
]))
registerPanel('polars-read-excel', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'Excel文件路径' },
]))
registerPanel('polars-scan-csv', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'CSV文件路径' },
]))
registerPanel('polars-scan-parquet', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'Parquet文件路径' },
]))
registerPanel('polars-scan-ndjson', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'NDJSON文件路径' },
]))
registerPanel('polars-select-columns', createGenericPanel([
  { name: 'columns', type: 'text', default: '', options: [], description: '列名(逗号分隔)' },
]))
registerPanel('polars-rename-columns', createGenericPanel([
  { name: 'mapping', type: 'textarea', default: '', options: [], description: '重命名映射' },
]))
registerPanel('polars-drop-columns', createGenericPanel([
  { name: 'columns', type: 'text', default: '', options: [], description: '要删除的列名' },
]))
registerPanel('polars-filter-rows', createGenericPanel([
  { name: 'condition', type: 'textarea', default: '', options: [], description: '过滤条件' },
]))
registerPanel('polars-with-columns', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '新列名' },
  { name: 'expr', type: 'textarea', default: '', options: [], description: '表达式' },
]))
registerPanel('polars-cast', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '列名' },
  { name: 'dtype', type: 'text', default: 'Float64', options: [], description: '目标类型' },
]))
registerPanel('polars-fill-null', createGenericPanel([
  { name: 'value', type: 'text', default: '', options: [], description: '填充值' },
]))
registerPanel('polars-drop-nulls', createGenericPanel([]))
registerPanel('polars-unique', createGenericPanel([
  { name: 'subset', type: 'text', default: '', options: [], description: '去重列' },
]))
registerPanel('polars-sort', createGenericPanel([
  { name: 'by', type: 'text', default: '', options: [], description: '排序列' },
  { name: 'descending', type: 'select', default: 'False', options: ['True', 'False'], description: '降序' },
]))
registerPanel('polars-join', createGenericPanel([
  { name: 'on', type: 'text', default: '', options: [], description: '连接键' },
  { name: 'how', type: 'select', default: 'inner', options: ['inner', 'left', 'right', 'outer', 'cross'], description: '连接方式' },
]))
registerPanel('polars-concat', createGenericPanel([
  { name: 'how', type: 'select', default: 'vertical', options: ['vertical', 'horizontal', 'diagonal'], description: '拼接方式' },
]))
registerPanel('polars-group-by-agg', createGenericPanel([
  { name: 'by', type: 'text', default: '', options: [], description: '分组列' },
  { name: 'agg', type: 'select', default: 'sum', options: ['sum', 'mean', 'count', 'min', 'max', 'std'], description: '聚合方式' },
]))
registerPanel('polars-pivot', createGenericPanel([
  { name: 'index', type: 'text', default: '', options: [], description: '行索引' },
  { name: 'columns', type: 'text', default: '', options: [], description: '列索引' },
  { name: 'values', type: 'text', default: '', options: [], description: '值列' },
  { name: 'aggregate', type: 'select', default: 'sum', options: ['sum', 'mean', 'count', 'min', 'max'], description: '聚合函数' },
]))
registerPanel('polars-melt', createGenericPanel([
  { name: 'id_vars', type: 'text', default: '', options: [], description: '标识列' },
  { name: 'value_vars', type: 'text', default: '', options: [], description: '值列' },
]))
registerPanel('polars-explode', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '展开列' },
]))
registerPanel('polars-collect', createGenericPanel([]))
registerPanel('polars-head', createGenericPanel([
  { name: 'n', type: 'number', default: 5, options: [], description: '行数' },
]))
registerPanel('polars-sample', createGenericPanel([
  { name: 'n', type: 'number', default: 5, options: [], description: '采样数' },
]))
registerPanel('polars-describe', createGenericPanel([]))
registerPanel('polars-to-pandas', createGenericPanel([]))
registerPanel('polars-to-arrow', createGenericPanel([]))
registerPanel('polars-to-csv', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '输出路径' },
]))
registerPanel('polars-to-parquet', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: '输出路径' },
]))

// ── Datasets 面板 ──────────────────────────────────────────────────

registerPanel('datasets-load-dataset', createGenericPanel([
  { name: 'path', type: 'text', default: '', options: [], description: '数据集路径' },
  { name: 'split', type: 'text', default: 'train', options: [], description: '数据分片' },
]))
registerPanel('datasets-load-from-disk', createGenericPanel([
  { name: 'path', type: 'text', default: '', options: [], description: '磁盘路径' },
]))
registerPanel('datasets-save-to-disk', createGenericPanel([
  { name: 'path', type: 'text', default: '', options: [], description: '保存路径' },
]))
registerPanel('datasets-from-pandas', createGenericPanel([]))
registerPanel('datasets-to-pandas', createGenericPanel([]))
registerPanel('datasets-from-dict', createGenericPanel([
  { name: 'data', type: 'textarea', default: '', options: [], description: '字典数据' },
]))
registerPanel('datasets-from-json', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'JSON路径' },
]))
registerPanel('datasets-from-csv', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'CSV路径' },
]))
registerPanel('datasets-from-parquet', createGenericPanel([
  { name: 'filepath', type: 'text', default: '', options: [], description: 'Parquet路径' },
]))
registerPanel('datasets-map', createGenericPanel([
  { name: 'function', type: 'textarea', default: '', options: [], description: '映射函数' },
]))
registerPanel('datasets-batch-map', createGenericPanel([
  { name: 'function', type: 'textarea', default: '', options: [], description: '批量映射函数' },
  { name: 'batch_size', type: 'number', default: 1000, options: [], description: '批次大小' },
]))
registerPanel('datasets-filter', createGenericPanel([
  { name: 'function', type: 'textarea', default: '', options: [], description: '过滤函数' },
]))
registerPanel('datasets-select', createGenericPanel([
  { name: 'columns', type: 'text', default: '', options: [], description: '选择列' },
]))
registerPanel('datasets-shuffle', createGenericPanel([
  { name: 'seed', type: 'number', default: 42, options: [], description: '随机种子' },
]))
registerPanel('datasets-sort', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '排序列' },
]))
registerPanel('datasets-train-test-split', createGenericPanel([
  { name: 'test_size', type: 'number', default: 0.2, options: [], description: '测试集比例' },
  { name: 'seed', type: 'number', default: 42, options: [], description: '随机种子' },
]))
registerPanel('datasets-shard', createGenericPanel([
  { name: 'num_shards', type: 'number', default: 4, options: [], description: '分片数' },
  { name: 'index', type: 'number', default: 0, options: [], description: '分片索引' },
]))
registerPanel('datasets-rename-column', createGenericPanel([
  { name: 'original', type: 'text', default: '', options: [], description: '原列名' },
  { name: 'new_name', type: 'text', default: '', options: [], description: '新列名' },
]))
registerPanel('datasets-rename-columns', createGenericPanel([
  { name: 'mapping', type: 'textarea', default: '', options: [], description: '重命名映射' },
]))
registerPanel('datasets-remove-columns', createGenericPanel([
  { name: 'columns', type: 'text', default: '', options: [], description: '要删除的列' },
]))
registerPanel('datasets-cast', createGenericPanel([
  { name: 'features', type: 'textarea', default: '', options: [], description: '类型映射' },
]))
registerPanel('datasets-cast-column', createGenericPanel([
  { name: 'column', type: 'text', default: '', options: [], description: '列名' },
  { name: 'feature', type: 'text', default: '', options: [], description: '特征类型' },
]))
registerPanel('datasets-flatten', createGenericPanel([]))
registerPanel('datasets-concatenate-datasets', createGenericPanel([]))
registerPanel('datasets-interleave-datasets', createGenericPanel([]))
registerPanel('datasets-with-format', createGenericPanel([
  { name: 'type', type: 'select', default: 'torch', options: ['torch', 'numpy', 'pandas', 'arrow'], description: '格式类型' },
]))
registerPanel('datasets-set-format', createGenericPanel([
  { name: 'type', type: 'select', default: 'torch', options: ['torch', 'numpy', 'pandas', 'arrow'], description: '格式类型' },
  { name: 'columns', type: 'text', default: '', options: [], description: '格式化列' },
]))
registerPanel('datasets-reset-format', createGenericPanel([]))
registerPanel('datasets-add-column', createGenericPanel([
  { name: 'name', type: 'text', default: '', options: [], description: '列名' },
  { name: 'values', type: 'textarea', default: '', options: [], description: '列值' },
]))
registerPanel('datasets-add-item', createGenericPanel([
  { name: 'item', type: 'textarea', default: '', options: [], description: '数据项' },
]))
registerPanel('datasets-push-to-hub', createGenericPanel([
  { name: 'repo_id', type: 'text', default: '', options: [], description: '仓库ID' },
  { name: 'private', type: 'select', default: 'False', options: ['True', 'False'], description: '私有' },
]))

// ── Pipeline 面板 ──────────────────────────────────────────────────
registerPanel('pipeline-node', createGenericPanel([
  { name: 'name', type: 'text', default: '', options: [], description: '管道名' },
]))

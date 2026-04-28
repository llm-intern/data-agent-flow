import { useState, useCallback, useMemo, type FC } from 'react'
import ReactFlow, {
  type Connection,
  type EdgeChange,
  type NodeChange,
  type Viewport,
  Background,
  Controls,
  MiniMap,
} from 'reactflow'
import 'reactflow/dist/style.css'
import useFlowStore from './store'
import { CUSTOM_EDGE } from './constants'
import { type Node as FlowNode, type Edge, NodeStatus, type SubFlowBreadcrumb } from './types'
import WelcomePage from './welcome-page'

const API_BASE = 'http://localhost:8000/api'

// ── 分类颜色 ──────────────────────────────────────────────────

const CATEGORY_COLORS: Record<string, string> = {
  io: '#296dff',
  pandas: '#12B76A',
  numpy: '#7C3AED',
  streamlit: '#F79009',
  openai: '#10A37F',
  polars: '#8B5CF6',
  datasets: '#EC4899',
  pipeline: '#64748b',
}

const CATEGORY_LABELS: Record<string, string> = {
  io: '输入/输出',
  pandas: 'Pandas',
  numpy: 'NumPy',
  streamlit: 'Streamlit',
  openai: 'OpenAI',
  polars: 'Polars',
  datasets: 'Datasets',
  pipeline: '管道',
}

// ── 工具栏子分组 ──────────────────────────────────────────────────

type ToolbarItem = { type: string; label: string }

type ToolbarSubGroup = {
  label: string
  items: ToolbarItem[]
}

type ToolbarGroup = {
  category: string
  label: string
  color: string
  subGroups: ToolbarSubGroup[]
}

const TOOLBAR_GROUPS: ToolbarGroup[] = [
  {
    category: 'io', label: '输入/输出', color: CATEGORY_COLORS.io,
    subGroups: [
      { label: '基础', items: [
        { type: 'data-reader', label: '数据读取' },
        { type: 'json-viewer', label: 'JSON查看' },
        { type: 'data-viz', label: '数据可视化' },
        { type: 'schema-extractor', label: 'Schema提取' },
        { type: 'data-transform', label: '数据转换' },
        { type: 'compile-export', label: '编译导出' },
        { type: 'sub-flow', label: '子图' },
      ]},
    ],
  },
  {
    category: 'pandas', label: 'Pandas', color: CATEGORY_COLORS.pandas,
    subGroups: [
      { label: '输入', items: [
        { type: 'pandas-read-csv', label: '读取CSV' },
        { type: 'pandas-read-json', label: '读取JSON' },
        { type: 'pandas-read-parquet', label: '读取Parquet' },
        { type: 'pandas-read-excel', label: '读取Excel' },
      ]},
      { label: '列操作', items: [
        { type: 'pandas-select-columns', label: '选择列' },
        { type: 'pandas-rename-columns', label: '重命名列' },
        { type: 'pandas-drop-columns', label: '删除列' },
        { type: 'pandas-filter-rows', label: '过滤行' },
        { type: 'pandas-query', label: '查询' },
      ]},
      { label: '变换', items: [
        { type: 'pandas-assign', label: '新增列' },
        { type: 'pandas-astype', label: '类型转换' },
      ]},
      { label: '清洗', items: [
        { type: 'pandas-fillna', label: '填充空值' },
        { type: 'pandas-dropna', label: '删除空值' },
        { type: 'pandas-drop-duplicates', label: '去重' },
        { type: 'pandas-sort-values', label: '排序' },
      ]},
      { label: '合并', items: [
        { type: 'pandas-merge', label: '合并' },
        { type: 'pandas-concat', label: '拼接' },
        { type: 'pandas-groupby-agg', label: '分组聚合' },
        { type: 'pandas-pivot-table', label: '透视表' },
        { type: 'pandas-melt', label: '逆透视' },
        { type: 'pandas-explode', label: '展开' },
      ]},
      { label: '查看', items: [
        { type: 'pandas-head', label: '前N行' },
        { type: 'pandas-sample', label: '采样' },
        { type: 'pandas-describe', label: '描述统计' },
        { type: 'pandas-value-counts', label: '值计数' },
      ]},
      { label: '输出', items: [
        { type: 'pandas-to-csv', label: '导出CSV' },
        { type: 'pandas-to-json', label: '导出JSON' },
        { type: 'pandas-to-parquet', label: '导出Parquet' },
        { type: 'pandas-to-excel', label: '导出Excel' },
      ]},
    ],
  },
  {
    category: 'numpy', label: 'NumPy', color: CATEGORY_COLORS.numpy,
    subGroups: [
      { label: '基础', items: [
        { type: 'np-array', label: '创建数组' },
        { type: 'np-reshape', label: '变形' },
        { type: 'np-stats', label: '统计' },
        { type: 'np-arithmetic', label: '运算' },
        { type: 'np-concat', label: '拼接' },
      ]},
    ],
  },
  {
    category: 'streamlit', label: 'Streamlit', color: CATEGORY_COLORS.streamlit,
    subGroups: [
      { label: '输入控件', items: [
        { type: 'streamlit-file-uploader', label: '文件上传' },
        { type: 'streamlit-text-input', label: '文本输入' },
        { type: 'streamlit-text-area', label: '文本区域' },
        { type: 'streamlit-number-input', label: '数字输入' },
        { type: 'streamlit-selectbox', label: '下拉选择' },
        { type: 'streamlit-multiselect', label: '多选' },
        { type: 'streamlit-slider', label: '滑块' },
        { type: 'streamlit-checkbox', label: '复选框' },
        { type: 'streamlit-button', label: '按钮' },
      ]},
      { label: '展示', items: [
        { type: 'streamlit-write', label: '文本输出' },
        { type: 'streamlit-markdown', label: 'Markdown' },
        { type: 'streamlit-code', label: '代码' },
        { type: 'streamlit-json', label: 'JSON' },
        { type: 'streamlit-dataframe', label: '数据表' },
        { type: 'streamlit-data-editor', label: '数据编辑' },
        { type: 'streamlit-table', label: '静态表格' },
        { type: 'streamlit-metric', label: '指标卡' },
      ]},
      { label: '图表', items: [
        { type: 'streamlit-line-chart', label: '折线图' },
        { type: 'streamlit-bar-chart', label: '柱状图' },
        { type: 'streamlit-area-chart', label: '面积图' },
        { type: 'streamlit-scatter-chart', label: '散点图' },
        { type: 'streamlit-map', label: '地图' },
      ]},
      { label: '媒体', items: [
        { type: 'streamlit-image', label: '图片' },
        { type: 'streamlit-audio', label: '音频' },
        { type: 'streamlit-video', label: '视频' },
      ]},
      { label: '布局/操作', items: [
        { type: 'streamlit-download-button', label: '下载按钮' },
        { type: 'streamlit-columns', label: '分栏' },
        { type: 'streamlit-tabs', label: '标签页' },
        { type: 'streamlit-expander', label: '展开器' },
      ]},
    ],
  },
  {
    category: 'openai', label: 'OpenAI', color: CATEGORY_COLORS.openai,
    subGroups: [
      { label: '对话', items: [
        { type: 'openai-chat-completion', label: '对话补全' },
        { type: 'openai-responses-create', label: '响应创建' },
        { type: 'openai-text-generation', label: '文本生成' },
      ]},
      { label: '嵌入', items: [
        { type: 'openai-embedding', label: '向量嵌入' },
        { type: 'openai-batch-embedding', label: '批量嵌入' },
      ]},
      { label: '图像', items: [
        { type: 'openai-image-generation', label: '图像生成' },
        { type: 'openai-image-edit', label: '图像编辑' },
      ]},
      { label: '音频', items: [
        { type: 'openai-audio-transcription', label: '语音转文字' },
        { type: 'openai-audio-translation', label: '语音翻译' },
        { type: 'openai-text-to-speech', label: '文字转语音' },
      ]},
      { label: '结构化', items: [
        { type: 'openai-structured-output', label: '结构化输出' },
        { type: 'openai-json-schema-parse', label: 'JSON解析' },
      ]},
      { label: 'NLP', items: [
        { type: 'openai-classify-text', label: '文本分类' },
        { type: 'openai-extract-fields', label: '字段提取' },
        { type: 'openai-summarize-text', label: '文本摘要' },
        { type: 'openai-rewrite-text', label: '文本改写' },
        { type: 'openai-translate-text', label: '文本翻译' },
      ]},
      { label: '工具', items: [
        { type: 'openai-rerank-like-score', label: '重排序' },
        { type: 'openai-prompt-template', label: '提示词模板' },
      ]},
    ],
  },
  {
    category: 'polars', label: 'Polars', color: CATEGORY_COLORS.polars,
    subGroups: [
      { label: '输入', items: [
        { type: 'polars-read-csv', label: '读取CSV' },
        { type: 'polars-read-json', label: '读取JSON' },
        { type: 'polars-read-parquet', label: '读取Parquet' },
        { type: 'polars-read-excel', label: '读取Excel' },
        { type: 'polars-scan-csv', label: '扫描CSV' },
        { type: 'polars-scan-parquet', label: '扫描Parquet' },
        { type: 'polars-scan-ndjson', label: '扫描NDJSON' },
      ]},
      { label: '列操作', items: [
        { type: 'polars-select-columns', label: '选择列' },
        { type: 'polars-rename-columns', label: '重命名列' },
        { type: 'polars-drop-columns', label: '删除列' },
        { type: 'polars-filter-rows', label: '过滤行' },
        { type: 'polars-with-columns', label: '新增列' },
        { type: 'polars-cast', label: '类型转换' },
      ]},
      { label: '清洗', items: [
        { type: 'polars-fill-null', label: '填充空值' },
        { type: 'polars-drop-nulls', label: '删除空值' },
        { type: 'polars-unique', label: '去重' },
        { type: 'polars-sort', label: '排序' },
      ]},
      { label: '合并', items: [
        { type: 'polars-join', label: '连接' },
        { type: 'polars-concat', label: '拼接' },
        { type: 'polars-group-by-agg', label: '分组聚合' },
        { type: 'polars-pivot', label: '透视' },
        { type: 'polars-melt', label: '逆透视' },
        { type: 'polars-explode', label: '展开' },
      ]},
      { label: '查看', items: [
        { type: 'polars-collect', label: '收集' },
        { type: 'polars-head', label: '前N行' },
        { type: 'polars-sample', label: '采样' },
        { type: 'polars-describe', label: '描述统计' },
      ]},
      { label: '转换/输出', items: [
        { type: 'polars-to-pandas', label: '转Pandas' },
        { type: 'polars-to-arrow', label: '转Arrow' },
        { type: 'polars-to-csv', label: '导出CSV' },
        { type: 'polars-to-parquet', label: '导出Parquet' },
      ]},
    ],
  },
  {
    category: 'datasets', label: 'Datasets', color: CATEGORY_COLORS.datasets,
    subGroups: [
      { label: '加载', items: [
        { type: 'datasets-load-dataset', label: '加载数据集' },
        { type: 'datasets-load-from-disk', label: '从磁盘加载' },
        { type: 'datasets-save-to-disk', label: '保存到磁盘' },
      ]},
      { label: '转换', items: [
        { type: 'datasets-from-pandas', label: '从Pandas' },
        { type: 'datasets-to-pandas', label: '转Pandas' },
        { type: 'datasets-from-dict', label: '从字典' },
        { type: 'datasets-from-json', label: '从JSON' },
        { type: 'datasets-from-csv', label: '从CSV' },
        { type: 'datasets-from-parquet', label: '从Parquet' },
      ]},
      { label: '处理', items: [
        { type: 'datasets-map', label: '映射' },
        { type: 'datasets-batch-map', label: '批量映射' },
        { type: 'datasets-filter', label: '过滤' },
        { type: 'datasets-select', label: '选择列' },
        { type: 'datasets-shuffle', label: '打乱' },
        { type: 'datasets-sort', label: '排序' },
        { type: 'datasets-train-test-split', label: '训练/测试分割' },
        { type: 'datasets-shard', label: '分片' },
      ]},
      { label: 'Schema', items: [
        { type: 'datasets-rename-column', label: '重命名列' },
        { type: 'datasets-rename-columns', label: '批量重命名' },
        { type: 'datasets-remove-columns', label: '删除列' },
        { type: 'datasets-cast', label: '类型转换' },
        { type: 'datasets-cast-column', label: '列类型转换' },
        { type: 'datasets-flatten', label: '扁平化' },
      ]},
      { label: '合并', items: [
        { type: 'datasets-concatenate-datasets', label: '拼接数据集' },
        { type: 'datasets-interleave-datasets', label: '交错数据集' },
      ]},
      { label: '格式', items: [
        { type: 'datasets-with-format', label: '设置格式' },
        { type: 'datasets-set-format', label: '格式化' },
        { type: 'datasets-reset-format', label: '重置格式' },
      ]},
      { label: '修改', items: [
        { type: 'datasets-add-column', label: '添加列' },
        { type: 'datasets-add-item', label: '添加项' },
      ]},
      { label: '发布', items: [
        { type: 'datasets-push-to-hub', label: '推送到Hub' },
      ]},
    ],
  },
]

// ── 子图面包屑导航 ──────────────────────────────────────────────────

const SubFlowBreadcrumbBar: FC = () => {
  const subFlowStack = useFlowStore(s => s.subFlowStack)
  const exitSubFlow = useFlowStore(s => s.exitSubFlow)
  const exitSubFlowToLevel = useFlowStore(s => s.exitSubFlowToLevel)

  if (subFlowStack.length === 0) return null

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 6,
      padding: '6px 16px',
      background: 'rgba(139,92,246,0.1)',
      borderBottom: '1px solid rgba(139,92,246,0.2)',
      fontSize: 12, color: '#c4b5fd',
    }}>
      <button onClick={() => exitSubFlowToLevel(0)} style={{
        padding: '2px 10px', borderRadius: 4, border: 'none',
        background: 'rgba(139,92,246,0.2)', color: '#c4b5fd',
        cursor: 'pointer', fontSize: 11,
      }}>
        根图
      </button>
      {subFlowStack.map((crumb: SubFlowBreadcrumb, i: number) => (
        <span key={crumb.nodeId} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ color: '#64748b' }}>›</span>
          <button
            onClick={() => i < subFlowStack.length - 1 ? exitSubFlowToLevel(i + 1) : undefined}
            style={{
              padding: '2px 8px', borderRadius: 4, border: 'none',
              background: i === subFlowStack.length - 1 ? 'rgba(139,92,246,0.3)' : 'rgba(139,92,246,0.1)',
              color: i === subFlowStack.length - 1 ? '#e9d5ff' : '#c4b5fd',
              cursor: i < subFlowStack.length - 1 ? 'pointer' : 'default',
              fontSize: 11,
            }}
          >
            {crumb.title}
          </button>
        </span>
      ))}
      <div style={{ flex: 1 }} />
      <button onClick={() => exitSubFlow()} style={{
        padding: '2px 10px', borderRadius: 4, border: 'none',
        background: 'rgba(139,92,246,0.2)', color: '#c4b5fd',
        cursor: 'pointer', fontSize: 11,
      }}>
        ← 返回上级
      </button>
    </div>
  )
}

// ── 顶部工具栏 ──────────────────────────────────────────────────

const TopToolbar: FC = () => {
  const isRunning = useFlowStore(s => s.isRunning)
  const runWorkflow = useFlowStore(s => s.runWorkflow)
  const newProject = useFlowStore(s => s.newProject)
  const saveProject = useFlowStore(s => s.saveProject)
  const saveProjectAs = useFlowStore(s => s.saveProjectAs)
  const currentProjectName = useFlowStore(s => s.currentProjectName)
  const isModified = useFlowStore(s => s.isModified)
  const nodes = useFlowStore(s => s.nodes)
  const selectedNodeId = useFlowStore(s => s.selectedNodeId)
  const groupToSubFlow = useFlowStore(s => s.groupToSubFlow)

  const selectedCount = nodes.filter(n => n.data?.selected).length

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 8,
      padding: '8px 16px',
      background: 'rgba(15,23,42,0.95)',
      borderBottom: '1px solid rgba(255,255,255,0.06)',
    }}>
      <span style={{ color: '#e2e8f0', fontWeight: 700, fontSize: 14 }}>
        Data Agent Flow
      </span>
      <div style={{ width: 1, height: 20, background: 'rgba(255,255,255,0.1)' }} />
      <button onClick={newProject} style={toolbarBtnStyle}>新建</button>
      <button onClick={saveProject} disabled={!currentProjectName} style={toolbarBtnStyle}>
        保存
      </button>
      <button onClick={() => {
        const name = prompt('请输入项目名称:')
        if (name) saveProjectAs(name)
      }} style={toolbarBtnStyle}>另存为</button>
      <div style={{ width: 1, height: 20, background: 'rgba(255,255,255,0.1)' }} />
      <button
        onClick={runWorkflow}
        disabled={isRunning}
        style={{
          ...toolbarBtnStyle,
          background: isRunning ? 'rgba(139,92,246,0.1)' : 'rgba(16,185,129,0.15)',
          color: isRunning ? '#64748b' : '#6ee7b7',
        }}
      >
        {isRunning ? '运行中...' : '▶ 运行'}
      </button>
      <div style={{ width: 1, height: 20, background: 'rgba(255,255,255,0.1)' }} />
      {selectedCount >= 2 && (
        <button onClick={() => {
          const ids = nodes.filter(n => n.data?.selected).map(n => n.id)
          groupToSubFlow(ids)
        }} style={{
          ...toolbarBtnStyle,
          background: 'rgba(139,92,246,0.15)', color: '#c4b5fd',
        }}>
          合并为子图 ({selectedCount}个节点)
        </button>
      )}
      <div style={{ flex: 1 }} />
      {currentProjectName && (
        <span style={{ color: '#94a3b8', fontSize: 12 }}>
          {currentProjectName}{isModified ? ' *' : ''}
        </span>
      )}
    </div>
  )
}

const toolbarBtnStyle: React.CSSProperties = {
  padding: '4px 12px', borderRadius: 6, border: 'none',
  background: 'rgba(255,255,255,0.06)', color: '#94a3b8',
  cursor: 'pointer', fontSize: 12,
}

// ── 左侧工具栏 ──────────────────────────────────────────────────

const LeftToolbar: FC = () => {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({ io: true })
  const [subExpanded, setSubExpanded] = useState<Record<string, boolean>>({})
  const addNode = useFlowStore(s => s.addNode)

  const handleAdd = useCallback((type: string, label: string) => {
    const id = `${type}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    const node: FlowNode = {
      id,
      type: 'custom',
      position: { x: 200 + Math.random() * 300, y: 150 + Math.random() * 200 },
      data: {
        type: type as any,
        title: label,
        desc: '',
        paramValues: {},
        _connectedSourceHandleIds: [],
        _connectedTargetHandleIds: [],
      },
    }
    addNode(node)
  }, [addNode])

  return (
    <div style={{
      width: 220, overflowY: 'auto',
      background: 'rgba(15,23,42,0.95)',
      borderRight: '1px solid rgba(255,255,255,0.06)',
      padding: '8px 0',
      fontSize: 12,
    }}>
      {TOOLBAR_GROUPS.map(group => (
        <div key={group.category}>
          <div
            onClick={() => setExpanded(p => ({ ...p, [group.category]: !p[group.category] }))}
            style={{
              display: 'flex', alignItems: 'center', gap: 6,
              padding: '6px 12px', cursor: 'pointer',
              color: '#e2e8f0', fontWeight: 600,
            }}
          >
            <span style={{
              width: 8, height: 8, borderRadius: 2,
              background: group.color, flexShrink: 0,
            }} />
            <span style={{ flex: 1 }}>{group.label}</span>
            <span style={{ color: '#64748b', fontSize: 10 }}>
              {expanded[group.category] ? '▼' : '▶'}
            </span>
          </div>
          {expanded[group.category] && group.subGroups.map(sg => (
            <div key={sg.label}>
              {group.subGroups.length > 1 && (
                <div
                  onClick={() => setSubExpanded(p => ({ ...p, [`${group.category}-${sg.label}`]: !p[`${group.category}-${sg.label}`] }))}
                  style={{
                    padding: '4px 12px 2px 28px', cursor: 'pointer',
                    color: '#94a3b8', fontSize: 11, fontWeight: 500,
                  }}
                >
                  {subExpanded[`${group.category}-${sg.label}`] !== false ? '▼' : '▶'} {sg.label}
                </div>
              )}
              {(subExpanded[`${group.category}-${sg.label}`] !== false || group.subGroups.length === 1) &&
                sg.items.map(item => (
                  <div key={item.type}
                    onClick={() => handleAdd(item.type, item.label)}
                    style={{
                      padding: '3px 12px 3px 40px', cursor: 'pointer',
                      color: '#cbd5e1', fontSize: 11,
                    }}
                    onMouseEnter={e => (e.currentTarget as HTMLDivElement).style.background = 'rgba(139,92,246,0.1)'}
                    onMouseLeave={e => (e.currentTarget as HTMLDivElement).style.background = 'transparent'}
                  >
                    {item.label}
                  </div>
                ))
              }
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

// ── 右侧属性面板 ──────────────────────────────────────────────────

const RightPanel: FC = () => {
  const selectedNodeId = useFlowStore(s => s.selectedNodeId)
  const nodes = useFlowStore(s => s.nodes)
  const updateNode = useFlowStore(s => s.updateNode)
  const runSingleNode = useFlowStore(s => s.runSingleNode)
  const { getPanel } = require('./panels')

  const node = nodes.find(n => n.id === selectedNodeId)
  if (!node) {
    return (
      <div style={{
        width: 280, padding: 16,
        background: 'rgba(15,23,42,0.95)',
        borderLeft: '1px solid rgba(255,255,255,0.06)',
        color: '#64748b', fontSize: 12,
      }}>
        选择节点查看属性
      </div>
    )
  }

  const Panel = getPanel(node.data.type)
  const statusColor = node.data._status === NodeStatus.Succeeded ? '#6ee7b7'
    : node.data._status === NodeStatus.Failed ? '#fca5a5'
    : node.data._status === NodeStatus.Running ? '#93c5fd'
    : '#64748b'
  const statusLabel = node.data._status === NodeStatus.Succeeded ? '成功'
    : node.data._status === NodeStatus.Failed ? '失败'
    : node.data._status === NodeStatus.Running ? '运行中'
    : '空闲'

  return (
    <div style={{
      width: 280, overflowY: 'auto',
      background: 'rgba(15,23,42,0.95)',
      borderLeft: '1px solid rgba(255,255,255,0.06)',
      padding: 16,
      display: 'flex', flexDirection: 'column', gap: 10,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <span style={{ color: '#e2e8f0', fontWeight: 600, fontSize: 14, flex: 1 }}>
          {node.data.title}
        </span>
        <span style={{ fontSize: 10, padding: '2px 6px', borderRadius: 4, background: `${statusColor}20`, color: statusColor }}>
          {statusLabel}
        </span>
      </div>
      <div style={{ fontSize: 11, color: '#64748b' }}>
        类型: {node.data.type}
      </div>

      <input
        value={node.data.title}
        onChange={e => updateNode(node.id, (n: any) => { n.data.title = e.target.value })}
        placeholder="节点标题"
        style={{
          padding: '4px 8px', borderRadius: 6,
          background: 'rgba(255,255,255,0.06)', border: '1px solid rgba(255,255,255,0.1)',
          color: '#e2e8f0', fontSize: 12, outline: 'none', width: '100%',
          boxSizing: 'border-box',
        }}
      />

      {Panel && <Panel id={node.id} data={node.data} />}

      <button onClick={() => runSingleNode(node.id)} style={{
        padding: '6px 12px', borderRadius: 6, border: 'none',
        background: 'rgba(16,185,129,0.15)', color: '#6ee7b7',
        cursor: 'pointer', fontSize: 12, marginTop: 4,
      }}>
        ▶ 运行此节点
      </button>

      {node.data._result && (
        <div>
          <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 600, marginBottom: 4 }}>执行结果</div>
          <pre style={{
            fontSize: 10, color: '#c4b5fd', background: 'rgba(0,0,0,0.2)',
            padding: 8, borderRadius: 6, maxHeight: 200, overflow: 'auto',
            whiteSpace: 'pre-wrap', wordBreak: 'break-all',
          }}>
            {typeof node.data._result === 'string' ? node.data._result : JSON.stringify(node.data._result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  )
}

// ── 主应用 ──────────────────────────────────────────────────

export default function App() {
  const nodes = useFlowStore(s => s.nodes)
  const edges = useFlowStore(s => s.edges)
  const onNodesChange = useFlowStore(s => s.onNodesChange)
  const onEdgesChange = useFlowStore(s => s.onEdgesChange)
  const onConnect = useFlowStore(s => s.onConnect)
  const setViewport = useFlowStore(s => s.setViewport)
  const setSelectedNodeId = useFlowStore(s => s.setSelectedNodeId)
  const isValidConnection = useFlowStore(s => s.isValidConnection)
  const fetchNodeSchemas = useFlowStore(s => s.fetchNodeSchemas)
  const [showWelcome, setShowWelcome] = useState(true)

  // Fetch schemas on mount
  useMemo(() => { fetchNodeSchemas() }, [fetchNodeSchemas])

  const nodeTypes = useMemo(() => {
    const { default: CustomNode } = require('./nodes')
    return { custom: CustomNode }
  }, [])

  const edgeTypes = useMemo(() => {
    const { CUSTOM_EDGE_COMPONENT } = require('./edges')
    return { custom: CUSTOM_EDGE_COMPONENT }
  }, [])

  if (showWelcome) {
    return <WelcomePage onDismiss={() => setShowWelcome(false)} />
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', background: '#0f172a' }}>
      <TopToolbar />
      <SubFlowBreadcrumbBar />
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <LeftToolbar />
        <div style={{ flex: 1 }}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onViewportChange={setViewport}
            onNodeClick={(_, n) => setSelectedNodeId(n.id)}
            onPaneClick={() => setSelectedNodeId(null)}
            isValidConnection={isValidConnection}
            nodeTypes={nodeTypes}
            edgeTypes={edgeTypes}
            fitView
          >
            <Background color="#1e293b" gap={20} />
            <Controls style={{ background: 'rgba(15,23,42,0.9)' }} />
            <MiniMap
              nodeColor={(n) => {
                const t = n.data?.type || ''
                for (const [cat, color] of Object.entries(CATEGORY_COLORS)) {
                  if (t.startsWith(cat === 'io' ? '' : cat) || t === 'sub-flow') return color
                }
                return '#64748b'
              }}
              style={{ background: 'rgba(15,23,42,0.9)' }}
            />
          </ReactFlow>
        </div>
        <RightPanel />
      </div>
    </div>
  )
}

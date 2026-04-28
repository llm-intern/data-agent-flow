import { useCallback, useEffect, useMemo, useState, type FC } from 'react'
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  type OnSelectionChangeFunc,
} from 'reactflow'
import 'reactflow/dist/style.css'
import WelcomePage from './welcome-page'
import CustomEdgeComponent from './custom-edge'
import CustomNode from './nodes'
import DownloadButton from './nodes/download-button'
import EChartPreview from './nodes/echart-preview'
import { getPanel } from './panels'
import useFlowStore from './store'
import { BlockEnum, NodeStatus, type Node as FlowNode, type NodeIOSchema, type SubFlowBreadcrumb } from './types'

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

const NODE_LABELS: Record<string, string> = {
  'data-reader': '数据读取',
  'json-viewer': 'JSON查看',
  'data-viz': '数据可视化',
  'schema-extractor': 'Schema提取',
  'data-transform': '数据转换',
  'compile-export': '编译导出',
  'sub-flow': '子图',
  'pandas-read-csv': '读取CSV',
  'pandas-read-json': '读取JSON',
  'pandas-read-parquet': '读取Parquet',
  'pandas-read-excel': '读取Excel',
  'pandas-select-columns': '选择列',
  'pandas-rename-columns': '重命名列',
  'pandas-drop-columns': '删除列',
  'pandas-filter-rows': '过滤行',
  'pandas-query': '查询',
  'pandas-assign': '新增列',
  'pandas-astype': '类型转换',
  'pandas-fillna': '填充空值',
  'pandas-dropna': '删除空值',
  'pandas-drop-duplicates': '去重',
  'pandas-sort-values': '排序',
  'pandas-merge': '合并',
  'pandas-concat': '拼接',
  'pandas-groupby-agg': '分组聚合',
  'pandas-pivot-table': '透视表',
  'pandas-melt': '逆透视',
  'pandas-explode': '展开',
  'pandas-head': '前N行',
  'pandas-sample': '采样',
  'pandas-describe': '描述统计',
  'pandas-value-counts': '值计数',
  'pandas-to-csv': '导出CSV',
  'pandas-to-json': '导出JSON',
  'pandas-to-parquet': '导出Parquet',
  'pandas-to-excel': '导出Excel',
  'np-array': '创建数组',
  'np-reshape': '变形',
  'np-stats': '统计',
  'np-arithmetic': '运算',
  'np-concat': '拼接',
  'streamlit-file-uploader': '文件上传',
  'streamlit-text-input': '文本输入',
  'streamlit-text-area': '文本区域',
  'streamlit-number-input': '数字输入',
  'streamlit-selectbox': '下拉选择',
  'streamlit-multiselect': '多选',
  'streamlit-slider': '滑块',
  'streamlit-checkbox': '复选框',
  'streamlit-button': '按钮',
  'streamlit-write': '文本输出',
  'streamlit-markdown': 'Markdown',
  'streamlit-code': '代码',
  'streamlit-json': 'JSON',
  'streamlit-dataframe': '数据表',
  'streamlit-data-editor': '数据编辑',
  'streamlit-table': '静态表格',
  'streamlit-metric': '指标卡',
  'streamlit-line-chart': '折线图',
  'streamlit-bar-chart': '柱状图',
  'streamlit-area-chart': '面积图',
  'streamlit-scatter-chart': '散点图',
  'streamlit-map': '地图',
  'streamlit-image': '图片',
  'streamlit-audio': '音频',
  'streamlit-video': '视频',
  'streamlit-download-button': '下载按钮',
  'streamlit-columns': '分栏',
  'streamlit-tabs': '标签页',
  'streamlit-expander': '展开器',
  'openai-chat-completion': '对话补全',
  'openai-responses-create': '响应创建',
  'openai-text-generation': '文本生成',
  'openai-embedding': '向量嵌入',
  'openai-batch-embedding': '批量嵌入',
  'openai-image-generation': '图像生成',
  'openai-image-edit': '图像编辑',
  'openai-audio-transcription': '语音转文字',
  'openai-audio-translation': '语音翻译',
  'openai-text-to-speech': '文字转语音',
  'openai-structured-output': '结构化输出',
  'openai-json-schema-parse': 'JSON解析',
  'openai-classify-text': '文本分类',
  'openai-extract-fields': '字段提取',
  'openai-summarize-text': '文本摘要',
  'openai-rewrite-text': '文本改写',
  'openai-translate-text': '文本翻译',
  'openai-rerank-like-score': '重排评分',
  'openai-prompt-template': '提示词模板',
  'polars-read-csv': '读取CSV',
  'polars-read-json': '读取JSON',
  'polars-read-parquet': '读取Parquet',
  'polars-read-excel': '读取Excel',
  'polars-scan-csv': '扫描CSV',
  'polars-scan-parquet': '扫描Parquet',
  'polars-scan-ndjson': '扫描NDJSON',
  'polars-select-columns': '选择列',
  'polars-rename-columns': '重命名列',
  'polars-drop-columns': '删除列',
  'polars-filter-rows': '过滤行',
  'polars-with-columns': '新增列',
  'polars-cast': '类型转换',
  'polars-fill-null': '填充空值',
  'polars-drop-nulls': '删除空值',
  'polars-unique': '去重',
  'polars-sort': '排序',
  'polars-join': '连接',
  'polars-concat': '拼接',
  'polars-group-by-agg': '分组聚合',
  'polars-pivot': '透视',
  'polars-melt': '逆透视',
  'polars-explode': '展开',
  'polars-collect': '收集',
  'polars-head': '前N行',
  'polars-sample': '采样',
  'polars-describe': '描述统计',
  'polars-to-pandas': '转Pandas',
  'polars-to-arrow': '转Arrow',
  'polars-to-csv': '导出CSV',
  'polars-to-parquet': '导出Parquet',
  'datasets-load-dataset': '加载数据集',
  'datasets-load-from-disk': '从磁盘加载',
  'datasets-save-to-disk': '保存到磁盘',
  'datasets-from-pandas': '从Pandas创建',
  'datasets-to-pandas': '转Pandas',
  'datasets-from-dict': '从字典创建',
  'datasets-from-json': '从JSON创建',
  'datasets-from-csv': '从CSV创建',
  'datasets-from-parquet': '从Parquet创建',
  'datasets-map': '映射',
  'datasets-batch-map': '批量映射',
  'datasets-filter': '过滤',
  'datasets-select': '选择',
  'datasets-shuffle': '打乱',
  'datasets-sort': '排序',
  'datasets-train-test-split': '训练/测试拆分',
  'datasets-shard': '分片',
  'datasets-rename-column': '重命名列',
  'datasets-rename-columns': '批量重命名',
  'datasets-remove-columns': '删除列',
  'datasets-cast': '类型转换',
  'datasets-cast-column': '列类型转换',
  'datasets-flatten': '扁平化',
  'datasets-concatenate-datasets': '拼接数据集',
  'datasets-interleave-datasets': '交错数据集',
  'datasets-with-format': '设置格式',
  'datasets-set-format': '格式化',
  'datasets-reset-format': '重置格式',
  'datasets-add-column': '添加列',
  'datasets-add-item': '添加项',
  'datasets-push-to-hub': '推送到Hub',
}

type ToolbarItem = {
  type: string
  label: string
  category: string
}

const toolbarBtnStyle: React.CSSProperties = {
  padding: '4px 12px',
  borderRadius: 6,
  border: 'none',
  background: 'rgba(255,255,255,0.06)',
  color: '#94a3b8',
  cursor: 'pointer',
  fontSize: 12,
}

const ErrorToast: FC = () => {
  const errorMessage = useFlowStore(s => s.errorMessage)
  const clearError = useFlowStore(s => s.clearError)

  if (!errorMessage)
    return null

  return (
    <div style={{
      position: 'absolute',
      top: 14,
      right: 14,
      zIndex: 20,
      maxWidth: 420,
      borderRadius: 10,
      border: '1px solid rgba(248,113,113,0.35)',
      background: 'rgba(127,29,29,0.92)',
      color: '#fee2e2',
      boxShadow: '0 12px 32px rgba(0,0,0,0.35)',
      padding: '10px 12px',
      fontSize: 12,
      lineHeight: 1.5,
    }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
        <div style={{ flex: 1 }}>
          <div style={{ color: '#fecaca', fontWeight: 700, marginBottom: 2 }}>执行失败</div>
          <div style={{ wordBreak: 'break-word', whiteSpace: 'pre-wrap' }}>{errorMessage}</div>
        </div>
        <button
          onClick={clearError}
          style={{
            border: 'none',
            background: 'transparent',
            color: '#fecaca',
            cursor: 'pointer',
            fontSize: 16,
            lineHeight: 1,
          }}
          aria-label="关闭错误提示"
        >
          ×
        </button>
      </div>
    </div>
  )
}

const SubFlowBreadcrumbBar: FC = () => {
  const subFlowStack = useFlowStore(s => s.subFlowStack)
  const exitSubFlow = useFlowStore(s => s.exitSubFlow)
  const exitSubFlowToLevel = useFlowStore(s => s.exitSubFlowToLevel)

  if (subFlowStack.length === 0)
    return null

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      gap: 6,
      padding: '6px 16px',
      background: 'rgba(139,92,246,0.1)',
      borderBottom: '1px solid rgba(139,92,246,0.2)',
      fontSize: 12,
      color: '#c4b5fd',
    }}>
      <button
        onClick={() => exitSubFlowToLevel(0)}
        style={{
          padding: '2px 10px',
          borderRadius: 4,
          border: 'none',
          background: 'rgba(139,92,246,0.2)',
          color: '#c4b5fd',
          cursor: 'pointer',
          fontSize: 11,
        }}
      >
        根图
      </button>
      {subFlowStack.map((crumb: SubFlowBreadcrumb, index: number) => (
        <span key={crumb.nodeId} style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ color: '#64748b' }}>/</span>
          <button
            onClick={() => index < subFlowStack.length - 1 ? exitSubFlowToLevel(index + 1) : undefined}
            style={{
              padding: '2px 8px',
              borderRadius: 4,
              border: 'none',
              background: index === subFlowStack.length - 1 ? 'rgba(139,92,246,0.3)' : 'rgba(139,92,246,0.1)',
              color: index === subFlowStack.length - 1 ? '#e9d5ff' : '#c4b5fd',
              cursor: index < subFlowStack.length - 1 ? 'pointer' : 'default',
              fontSize: 11,
            }}
          >
            {crumb.title}
          </button>
        </span>
      ))}
      <div style={{ flex: 1 }} />
      <button
        onClick={exitSubFlow}
        style={{
          padding: '2px 10px',
          borderRadius: 4,
          border: 'none',
          background: 'rgba(139,92,246,0.2)',
          color: '#c4b5fd',
          cursor: 'pointer',
          fontSize: 11,
        }}
      >
        返回上级
      </button>
    </div>
  )
}

const TopToolbar: FC<{ selectedNodeIds: string[] }> = ({ selectedNodeIds }) => {
  const isRunning = useFlowStore(s => s.isRunning)
  const runWorkflow = useFlowStore(s => s.runWorkflow)
  const newProject = useFlowStore(s => s.newProject)
  const saveProject = useFlowStore(s => s.saveProject)
  const saveProjectAs = useFlowStore(s => s.saveProjectAs)
  const currentProjectName = useFlowStore(s => s.currentProjectName)
  const isModified = useFlowStore(s => s.isModified)
  const groupToSubFlow = useFlowStore(s => s.groupToSubFlow)

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      gap: 8,
      padding: '8px 16px',
      background: 'rgba(15,23,42,0.95)',
      borderBottom: '1px solid rgba(255,255,255,0.06)',
    }}>
      <span style={{ color: '#e2e8f0', fontWeight: 700, fontSize: 14 }}>
        Data Agent Flow
      </span>
      <div style={{ width: 1, height: 20, background: 'rgba(255,255,255,0.1)' }} />
      <button onClick={newProject} style={toolbarBtnStyle}>新建</button>
      <button onClick={saveProject} disabled={!currentProjectName} style={toolbarBtnStyle}>保存</button>
      <button
        onClick={() => {
          const name = prompt('请输入项目名称')
          if (name)
            saveProjectAs(name)
        }}
        style={toolbarBtnStyle}
      >
        另存为
      </button>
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
        {isRunning ? '运行中...' : '运行'}
      </button>
      {selectedNodeIds.length >= 2 && (
        <button
          onClick={() => {
            const name = prompt('请输入子图名称（可留空）')
            if (name !== null)
              groupToSubFlow(selectedNodeIds, name || undefined)
          }}
          style={{
            ...toolbarBtnStyle,
            background: 'rgba(139,92,246,0.18)',
            color: '#c4b5fd',
          }}
        >
          合并为子图（{selectedNodeIds.length}）
        </button>
      )}
      {selectedNodeIds.length < 2 && (
        <span style={{ color: '#64748b', fontSize: 12 }}>
          多选：Shift/Ctrl 点击节点，或在画布空白处拖拽框选
        </span>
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

const LeftToolbar: FC = () => {
  const addNode = useFlowStore(s => s.addNode)
  const nodeSchemas = useFlowStore(s => s.nodeSchemas)
  const [expanded, setExpanded] = useState<Record<string, boolean>>({ io: true })

  const itemsByCategory = useMemo(() => {
    const items: ToolbarItem[] = Object.values(nodeSchemas).map((schema: NodeIOSchema) => ({
      type: schema.node_type,
      label: NODE_LABELS[schema.node_type] || schema.label || schema.node_type,
      category: schema.category || 'io',
    }))

    if (!items.some(item => item.type === BlockEnum.SubFlow)) {
      items.unshift({ type: BlockEnum.SubFlow, label: NODE_LABELS[BlockEnum.SubFlow], category: 'io' })
    }

    const grouped = new Map<string, ToolbarItem[]>()
    for (const item of items.sort((a, b) => a.label.localeCompare(b.label))) {
      if (!grouped.has(item.category))
        grouped.set(item.category, [])
      grouped.get(item.category)!.push(item)
    }
    return grouped
  }, [nodeSchemas])

  const handleAdd = useCallback((type: string, label: string) => {
    const id = `${type}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
    const node: FlowNode = {
      id,
      type: 'custom',
      position: { x: 200 + Math.random() * 300, y: 150 + Math.random() * 200 },
      data: {
        type: type as BlockEnum,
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
      width: 240,
      overflowY: 'auto',
      background: 'rgba(15,23,42,0.95)',
      borderRight: '1px solid rgba(255,255,255,0.06)',
      padding: '8px 0',
      fontSize: 12,
    }}>
      {Array.from(itemsByCategory.entries()).map(([category, items]) => (
        <div key={category}>
          <div
            onClick={() => setExpanded(prev => ({ ...prev, [category]: !prev[category] }))}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 6,
              padding: '6px 12px',
              cursor: 'pointer',
              color: '#e2e8f0',
              fontWeight: 600,
            }}
          >
            <span style={{
              width: 8,
              height: 8,
              borderRadius: 2,
              background: CATEGORY_COLORS[category] || '#64748b',
              flexShrink: 0,
            }} />
            <span style={{ flex: 1 }}>{CATEGORY_LABELS[category] || category}</span>
            <span style={{ color: '#64748b', fontSize: 10 }}>{expanded[category] === false ? '+' : '-'}</span>
          </div>
          {expanded[category] !== false && items.map(item => (
            <div
              key={item.type}
              onClick={() => handleAdd(item.type, item.label)}
              style={{
                padding: '4px 12px 4px 32px',
                cursor: 'pointer',
                color: '#cbd5e1',
                fontSize: 11,
              }}
              onMouseEnter={e => { (e.currentTarget as HTMLDivElement).style.background = 'rgba(139,92,246,0.1)' }}
              onMouseLeave={e => { (e.currentTarget as HTMLDivElement).style.background = 'transparent' }}
            >
              {item.label}
            </div>
          ))}
        </div>
      ))}
    </div>
  )
}

const RightPanel: FC = () => {
  const selectedNodeId = useFlowStore(s => s.selectedNodeId)
  const nodes = useFlowStore(s => s.nodes)
  const updateNode = useFlowStore(s => s.updateNode)
  const runSingleNode = useFlowStore(s => s.runSingleNode)

  const node = nodes.find(n => n.id === selectedNodeId)
  if (!node) {
    return (
      <div style={{
        width: 280,
        padding: 16,
        background: 'rgba(15,23,42,0.95)',
        borderLeft: '1px solid rgba(255,255,255,0.06)',
        color: '#64748b',
        fontSize: 12,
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
  const errorReason = node.data._result?.error
  const statusLabel = node.data._status === NodeStatus.Succeeded ? '成功'
    : node.data._status === NodeStatus.Failed ? '失败'
    : node.data._status === NodeStatus.Running ? '运行中'
    : '空闲'

  return (
    <div style={{
      width: 280,
      overflowY: 'auto',
      background: 'rgba(15,23,42,0.95)',
      borderLeft: '1px solid rgba(255,255,255,0.06)',
      padding: 16,
      display: 'flex',
      flexDirection: 'column',
      gap: 10,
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
        onChange={e => updateNode(node.id, draft => { draft.data.title = e.target.value })}
        placeholder="节点标题"
        style={{
          padding: '4px 8px',
          borderRadius: 6,
          background: 'rgba(255,255,255,0.06)',
          border: '1px solid rgba(255,255,255,0.1)',
          color: '#e2e8f0',
          fontSize: 12,
          outline: 'none',
          width: '100%',
          boxSizing: 'border-box',
        }}
      />
      {Panel && <Panel id={node.id} data={node.data} />}
      {node.data._result?.echartOption && (
        <div style={{
          border: '1px solid rgba(255,255,255,0.08)',
          background: 'rgba(15,23,42,0.45)',
          borderRadius: 8,
          padding: 8,
        }}>
          <EChartPreview option={node.data._result.echartOption} height={240} />
        </div>
      )}
      {node.data._result?.widget?.type === 'download_button' && (
        <div style={{
          border: '1px solid rgba(16,185,129,0.25)',
          background: 'rgba(6,78,59,0.18)',
          borderRadius: 8,
          padding: 8,
        }}>
          <DownloadButton data={node.data._result.output} widget={node.data._result.widget} />
        </div>
      )}
      {errorReason && (
        <div style={{
          border: '1px solid rgba(248,113,113,0.3)',
          background: 'rgba(127,29,29,0.22)',
          color: '#fecaca',
          borderRadius: 8,
          padding: 8,
          fontSize: 11,
          lineHeight: 1.5,
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word',
        }}>
          <div style={{ fontWeight: 700, marginBottom: 4 }}>错误原因</div>
          {String(errorReason)}
        </div>
      )}
      <button
        onClick={() => runSingleNode(node.id)}
        style={{
          padding: '6px 12px',
          borderRadius: 6,
          border: 'none',
          background: 'rgba(16,185,129,0.15)',
          color: '#6ee7b7',
          cursor: 'pointer',
          fontSize: 12,
          marginTop: 4,
        }}
      >
        运行此节点
      </button>
      {node.data._result && (
        <div>
          <div style={{ fontSize: 11, color: '#94a3b8', fontWeight: 600, marginBottom: 4 }}>执行结果</div>
          <pre style={{
            fontSize: 10,
            color: '#c4b5fd',
            background: 'rgba(0,0,0,0.2)',
            padding: 8,
            borderRadius: 6,
            maxHeight: 200,
            overflow: 'auto',
            whiteSpace: 'pre-wrap',
            wordBreak: 'break-all',
          }}>
            {typeof node.data._result === 'string' ? node.data._result : JSON.stringify(node.data._result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  )
}

export default function App() {
  const nodes = useFlowStore(s => s.nodes)
  const edges = useFlowStore(s => s.edges)
  const onNodesChange = useFlowStore(s => s.onNodesChange)
  const onEdgesChange = useFlowStore(s => s.onEdgesChange)
  const onConnect = useFlowStore(s => s.onConnect)
  const setSelectedNodeId = useFlowStore(s => s.setSelectedNodeId)
  const setSelectedNodeIdsInStore = useFlowStore(s => s.setSelectedNodeIds)
  const isValidConnection = useFlowStore(s => s.isValidConnection)
  const fetchNodeSchemas = useFlowStore(s => s.fetchNodeSchemas)
  const groupToSubFlow = useFlowStore(s => s.groupToSubFlow)
  const [showWelcome, setShowWelcome] = useState(true)
  const [selectedNodeIds, setSelectedNodeIds] = useState<string[]>([])

  useEffect(() => {
    fetchNodeSchemas()
  }, [fetchNodeSchemas])

  useEffect(() => {
    const selectedIds = nodes
      .filter(node => (node as any).selected || node.data?.selected)
      .map(node => node.id)
    setSelectedNodeIds(selectedIds)
  }, [nodes])

  const onSelectionChange: OnSelectionChangeFunc = useCallback(({ nodes: selectedNodes }) => {
    const ids = selectedNodes.map(node => node.id)
    setSelectedNodeIds(ids)
    setSelectedNodeIdsInStore(ids)
  }, [setSelectedNodeIdsInStore])

  const handleNodeClick = useCallback((event: React.MouseEvent, node: any) => {
    if (event.shiftKey || event.ctrlKey || event.metaKey) {
      const selected = new Set(selectedNodeIds)
      if (selected.has(node.id))
        selected.delete(node.id)
      else
        selected.add(node.id)
      const ids = Array.from(selected)
      setSelectedNodeIds(ids)
      setSelectedNodeIdsInStore(ids)
      return
    }

    setSelectedNodeId(node.id)
  }, [selectedNodeIds, setSelectedNodeId, setSelectedNodeIdsInStore])

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'g' && selectedNodeIds.length >= 2) {
        e.preventDefault()
        const name = prompt('请输入子图名称（可留空）')
        if (name !== null)
          groupToSubFlow(selectedNodeIds, name || undefined)
      }
    }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [groupToSubFlow, selectedNodeIds])

  const nodeTypes = useMemo(() => ({ custom: CustomNode }), [])
  const edgeTypes = useMemo(() => ({ custom: CustomEdgeComponent }), [])

  if (showWelcome)
    return <WelcomePage onDismiss={() => setShowWelcome(false)} />

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', background: '#0f172a' }}>
      <TopToolbar selectedNodeIds={selectedNodeIds} />
      <SubFlowBreadcrumbBar />
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <LeftToolbar />
        <div style={{ position: 'relative', flex: 1 }}>
          <ErrorToast />
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={handleNodeClick}
            onPaneClick={() => setSelectedNodeId(null)}
            onSelectionChange={onSelectionChange}
            multiSelectionKeyCode={['Shift', 'Control', 'Meta']}
            selectionOnDrag
            isValidConnection={isValidConnection}
            nodeTypes={nodeTypes}
            edgeTypes={edgeTypes}
            fitView
          >
            <Background color="#1e293b" gap={20} />
            <Controls style={{ background: 'rgba(15,23,42,0.9)' }} />
            <MiniMap
              nodeColor={node => {
                const type = String(node.data?.type || '')
                if (type === BlockEnum.SubFlow)
                  return CATEGORY_COLORS.pipeline
                if (type.startsWith('pandas-'))
                  return CATEGORY_COLORS.pandas
                if (type.startsWith('streamlit-'))
                  return CATEGORY_COLORS.streamlit
                if (type.startsWith('openai-'))
                  return CATEGORY_COLORS.openai
                if (type.startsWith('polars-'))
                  return CATEGORY_COLORS.polars
                if (type.startsWith('datasets-'))
                  return CATEGORY_COLORS.datasets
                if (type.startsWith('np-'))
                  return CATEGORY_COLORS.numpy
                return CATEGORY_COLORS.io
              }}
              style={{ background: 'rgba(15,23,42,0.9)' }}
            />
          </ReactFlow>

          {selectedNodeIds.length >= 2 && (
            <div style={{
              position: 'absolute',
              bottom: 60,
              left: '50%',
              transform: 'translateX(-50%)',
              zIndex: 10,
              display: 'flex',
              gap: 8,
              alignItems: 'center',
              background: 'rgba(30, 27, 75, 0.9)',
              backdropFilter: 'blur(12px)',
              padding: '8px 16px',
              borderRadius: 12,
              border: '1px solid rgba(139, 92, 246, 0.4)',
              boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
            }}>
              <span style={{ color: '#c4b5fd', fontSize: 13 }}>
                已选择 {selectedNodeIds.length} 个节点
              </span>
              <button
                onClick={() => {
                  const name = prompt('请输入子图名称（可留空）')
                  if (name !== null) {
                    groupToSubFlow(selectedNodeIds, name || undefined)
                    setSelectedNodeIds([])
                  }
                }}
                style={{
                  padding: '6px 16px',
                  borderRadius: 8,
                  border: 'none',
                  background: 'rgba(139,92,246,0.4)',
                  color: '#e2e8f0',
                  fontSize: 13,
                  cursor: 'pointer',
                  fontWeight: 600,
                }}
              >
                合并为子图
              </button>
              <span style={{ color: '#64748b', fontSize: 11 }}>Ctrl+G</span>
            </div>
          )}
        </div>
        <RightPanel />
      </div>
    </div>
  )
}

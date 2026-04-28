import { memo, useMemo } from 'react'
import { type CommonNodeType, type NodeIOSchema } from '../types'
import useFlowStore from '../store'
import BaseNode from './base-node'
import DownloadButton from './download-button'
import EChartPreview from './echart-preview'

const CATEGORY_COLORS: Record<string, string> = {
  io: '#296dff',
  pandas: '#12B76A',
  numpy: '#7C3AED',
  streamlit: '#F79009',
  openai: '#10A37F',
  polars: '#8B5CF6',
  datasets: '#EC4899',
  pipeline: '#296dff',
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

function GenericInner({ data }: { data: CommonNodeType }) {
  const nodeSchemas = useFlowStore(s => s.nodeSchemas)
  const schema = useMemo<NodeIOSchema | null>(() => {
    return nodeSchemas[data.type] || null
  }, [nodeSchemas, data.type])

  const category = schema?.category || 'io'
  const color = CATEGORY_COLORS[category] || '#296dff'
  const catLabel = CATEGORY_LABELS[category] || category.toUpperCase()

  const result = data._result
  const hasError = result?.error
  const hasEchart = result?.echartOption
  const hasMetric = result?.isMetric && result?.metric
  const hasTable = result?.isTable && result?.preview
  const hasMarkdown = result?.markdown
  const hasStats = result?.stats
  const hasDownload = result?.widget?.type === 'download_button'

  const outputKeys = useMemo(() => {
    if (!result || typeof result !== 'object') return null
    const keys = Object.keys(result).filter(k => !k.startsWith('_') && k !== 'widget' && k !== 'echartOption')
    return keys.length > 0 ? keys : null
  }, [result])

  return (
    <div className="space-y-1">
      <div className="flex items-center gap-1">
        <span
          className="inline-block rounded px-1 py-0.5 text-[0.5rem] font-bold text-white"
          style={{ backgroundColor: color }}
        >
          {catLabel}
        </span>
        {schema?.sub_category && (
          <span className="text-[0.5rem] text-text-tertiary">{schema.sub_category}</span>
        )}
      </div>
      {data.desc && (
        <div className="truncate text-[0.6rem] text-text-secondary">{data.desc}</div>
      )}
      {hasError && (
        <div className="truncate rounded bg-red-50 px-1 py-0.5 text-[0.5rem] text-red-600">{result.error}</div>
      )}
      {hasTable && (
        <div className="text-[0.5rem] text-text-tertiary">{result.rowCount} 行</div>
      )}
      {hasMetric && (
        <div className="text-[0.6rem] font-semibold text-text-primary">{result.metric.label}: {result.metric.value}</div>
      )}
      {hasMarkdown && (
        <div className="line-clamp-3 text-[0.5rem] text-text-secondary">{result.markdown}</div>
      )}
      {hasStats && (
        <div className="text-[0.5rem] text-text-tertiary">均值: {typeof result.stats.mean === 'number' ? result.stats.mean.toFixed(2) : '-'}</div>
      )}
      {hasEchart && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1">
          <EChartPreview option={result.echartOption} height={120} />
        </div>
      )}
      {hasDownload && (
        <DownloadButton data={result.output} widget={result.widget} compact />
      )}
      {outputKeys && (
        <div className="mt-0.5 flex flex-wrap gap-0.5">
          {outputKeys.map(k => (
            <span key={k} className="rounded border border-blue-200 bg-blue-50 px-1 py-px font-mono text-[0.4rem] text-blue-600">
              {k}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

const GenericInnerMemo = memo(GenericInner)

function createGenericNode() {
  function GenericNode({ id, data }: { id: string; data: CommonNodeType }) {
    return (
      <BaseNode id={id} data={data}>
        <GenericInnerMemo data={data} />
      </BaseNode>
    )
  }
  return memo(GenericNode)
}

const GenericNode = createGenericNode()
export default GenericNode

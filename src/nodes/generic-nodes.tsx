import { memo, useMemo } from 'react'
import { type CommonNodeType, type NodeIOSchema } from '../types'
import useFlowStore from '../store'
import BaseNode from './base-node'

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
  io: 'IO',
  pandas: 'Pandas',
  numpy: 'NumPy',
  streamlit: 'Streamlit',
  openai: 'OpenAI',
  polars: 'Polars',
  datasets: 'Datasets',
  pipeline: 'Pipeline',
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

  // Data flow: show output keys from result
  const outputKeys = useMemo(() => {
    if (!result || typeof result !== 'object') return null
    const keys = Object.keys(result).filter(k => !k.startsWith('_') && k !== 'widget')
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
        <div className="rounded bg-red-50 px-1 py-0.5 text-[0.5rem] text-red-600 truncate">{result.error}</div>
      )}
      {hasTable && (
        <div className="text-[0.5rem] text-text-tertiary">{result.rowCount} rows</div>
      )}
      {hasMetric && (
        <div className="text-[0.6rem] font-semibold text-text-primary">{result.metric.label}: {result.metric.value}</div>
      )}
      {hasMarkdown && (
        <div className="text-[0.5rem] text-text-secondary line-clamp-3">{result.markdown}</div>
      )}
      {hasStats && (
        <div className="text-[0.5rem] text-text-tertiary">mean: {typeof result.stats.mean === 'number' ? result.stats.mean.toFixed(2) : '—'}</div>
      )}
      {hasEchart && (
        <div className="text-[0.5rem] text-text-tertiary">Chart ready</div>
      )}
      {/* Data flow: show output keys */}
      {outputKeys && (
        <div className="flex flex-wrap gap-0.5 mt-0.5">
          {outputKeys.map(k => (
            <span key={k} className="rounded bg-blue-50 px-1 py-px text-[0.4rem] font-mono text-blue-600 border border-blue-200">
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

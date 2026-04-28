import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const JsonViewerNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  const code = d._result?.code
  const json = d._result?.json
  return (
    <div className="flex flex-col gap-2">
      {code && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="mb-1 text-[0.625rem] font-medium uppercase text-text-tertiary">
            {d._result?.language || 'code'}
          </div>
          <pre className="max-h-24 overflow-auto whitespace-pre-wrap text-[0.6rem] font-mono text-text-secondary">
            {code}
          </pre>
        </div>
      )}
      {!code && json && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="text-[0.625rem] font-medium uppercase text-text-tertiary mb-1">
            JSON ({d._result.rowCount || 0} rows, {d._result.columns?.length || 0} cols)
          </div>
          <pre className="overflow-hidden text-[0.6rem] font-mono text-text-secondary max-h-20 whitespace-pre-wrap">
            {json.substring(0, 300)}
            {json.length > 300 && '...'}
          </pre>
        </div>
      )}
      {!code && !json && (
        <div className="flex h-16 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <div className="flex flex-col items-center gap-1 text-text-tertiary">
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M3 3h14v14H3z" />
              <path d="M7 7h6v6H7z" />
            </svg>
            <span className="text-[0.625rem]">JSON Viewer</span>
          </div>
        </div>
      )}
    </div>
  )
}

const JsonViewerNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <JsonViewerNodeInner id={id} data={data} />
    </BaseNode>
  )
}

export default memo(JsonViewerNode)

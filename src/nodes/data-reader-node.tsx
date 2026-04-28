import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const DataReaderNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1.5">
        <div className="rounded-md bg-state-accent-solid px-1.5 py-0.5 text-[0.625rem] font-medium uppercase text-text-accent">
          {d.sourceType || 'JSON'}
        </div>
      </div>
      {d._result?.preview && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="text-[0.625rem] font-medium uppercase text-text-tertiary mb-1">
            Preview ({d._result.rowCount || 0} rows)
          </div>
          <div className="overflow-hidden text-xs font-mono text-text-secondary max-h-16">
            {JSON.stringify(d._result.preview.slice(0, 2), null, 1)}
          </div>
        </div>
      )}
      {!d._result?.preview && (
        <div className="flex h-16 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <div className="flex flex-col items-center gap-1 text-text-tertiary">
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
              <ellipse cx="10" cy="5" rx="8" ry="3" />
              <path d="M2 5v10c0 1.7 3.6 3 8 3s8-1.3 8-3V5" />
            </svg>
            <span className="text-[0.625rem]">Data Source</span>
          </div>
        </div>
      )}
    </div>
  )
}

const DataReaderNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <DataReaderNodeInner id={id} data={data} />
    </BaseNode>
  )
}

export default memo(DataReaderNode)

import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const SchemaExtractorNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  return (
    <div className="flex flex-col gap-2">
      {d._result?.schema && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="text-[0.625rem] font-medium uppercase text-text-tertiary mb-1">
            Schema ({d._result.columnCount || 0} columns, {d._result.rowCount || 0} rows)
          </div>
          <div className="flex flex-col gap-0.5 overflow-hidden max-h-20">
            {d._result.schema.slice(0, 4).map((col: any) => (
              <div key={col.name} className="flex items-center gap-1 text-[0.6rem]">
                <span className="font-mono font-medium text-text-primary">{col.name}</span>
                <span className="text-text-tertiary">{col.dtype}</span>
                {col.nullCount > 0 && <span className="text-[#F04438]">null:{col.nullCount}</span>}
              </div>
            ))}
            {d._result.schema.length > 4 && (
              <div className="text-[0.6rem] text-text-tertiary">+{d._result.schema.length - 4} more...</div>
            )}
          </div>
        </div>
      )}
      {!d._result?.schema && (
        <div className="flex h-16 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <div className="flex flex-col items-center gap-1 text-text-tertiary">
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M3 3h14v14H3z" />
              <path d="M3 7h14M3 11h14M3 15h14" />
            </svg>
            <span className="text-[0.625rem]">Schema</span>
          </div>
        </div>
      )}
    </div>
  )
}

const SchemaExtractorNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <SchemaExtractorNodeInner id={id} data={data} />
    </BaseNode>
  )
}

export default memo(SchemaExtractorNode)

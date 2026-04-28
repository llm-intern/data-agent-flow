import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const DataTransformNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  const ops = d.operations || []
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1.5">
        <div className="rounded-md bg-state-accent-solid px-1.5 py-0.5 text-[0.625rem] font-medium uppercase text-text-accent">
          {ops.length} op{ops.length !== 1 ? 's' : ''}
        </div>
      </div>
      {ops.length > 0 && (
        <div className="flex flex-col gap-0.5">
          {ops.slice(0, 3).map((op: any, i: number) => (
            <div key={i} className="text-[0.6rem] font-mono text-text-secondary">
              {op.type === 'drop_column' && `Drop: ${op.columns?.join(', ')}`}
              {op.type === 'rename_column' && `Rename: ${Object.keys(op.mapping || {}).join(', ')}`}
              {op.type === 'filter' && `Filter: ${op.field} ${op.operator} ${op.value}`}
              {op.type === 'modify_value' && `Modify: ${op.field} = ${op.expression}`}
              {op.type === 'fill_na' && `FillNA: ${op.field} = ${op.value}`}
              {op.type === 'cast_type' && `Cast: ${op.field} → ${op.targetType}`}
            </div>
          ))}
          {ops.length > 3 && (
            <div className="text-[0.6rem] text-text-tertiary">+{ops.length - 3} more...</div>
          )}
        </div>
      )}
      {ops.length === 0 && (
        <div className="flex h-12 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <span className="text-[0.625rem] text-text-tertiary">Add operations in panel</span>
        </div>
      )}
    </div>
  )
}

const DataTransformNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <DataTransformNodeInner id={id} data={data} />
    </BaseNode>
  )
}

export default memo(DataTransformNode)

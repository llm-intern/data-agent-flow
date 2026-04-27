import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const SubFlowNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  const subNodes = d.subNodes || []
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1.5">
        <div className="rounded-md bg-state-accent-solid px-1.5 py-0.5 text-[0.625rem] font-medium uppercase text-text-accent">
          {subNodes.length} step{subNodes.length !== 1 ? 's' : ''}
        </div>
      </div>
      <div className="flex h-16 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
        <div className="flex flex-col items-center gap-1 text-text-tertiary">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
            <rect x="2" y="2" width="7" height="7" rx="1" />
            <rect x="11" y="2" width="7" height="7" rx="1" />
            <rect x="6" y="11" width="8" height="7" rx="1" />
          </svg>
          <span className="text-[0.625rem]">Sub-flow Pipeline</span>
        </div>
      </div>
    </div>
  )
}

const SubFlowNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <SubFlowNodeInner />
    </BaseNode>
  )
}

export default memo(SubFlowNode)
import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const DataVizNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1.5">
        <div className="rounded-md bg-state-accent-solid px-1.5 py-0.5 text-[0.625rem] font-medium uppercase text-text-accent">
          {d.chartType || 'Bar'}
        </div>
        {d.xField && (
          <div className="text-[0.625rem] text-text-tertiary">
            {d.xField} → {d.yField}
          </div>
        )}
      </div>
      {d._result?.echartOption && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="text-[0.625rem] font-medium uppercase text-text-tertiary mb-1">Chart Ready</div>
          <div className="flex h-20 items-center justify-center text-xs text-text-secondary">
            View in panel for full chart
          </div>
        </div>
      )}
      {!d._result?.echartOption && (
        <div className="flex h-24 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <div className="flex flex-col items-center gap-1 text-text-tertiary">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <rect x="3" y="12" width="4" height="9" rx="1" />
              <rect x="10" y="7" width="4" height="14" rx="1" />
              <rect x="17" y="3" width="4" height="18" rx="1" />
            </svg>
            <span className="text-[0.625rem]">Chart Preview</span>
          </div>
        </div>
      )}
    </div>
  )
}

const DataVizNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <DataVizNodeInner id={id} data={data} />
    </BaseNode>
  )
}

export default memo(DataVizNode)

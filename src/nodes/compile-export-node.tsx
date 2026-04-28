import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const CompileExportNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  return (
    <div className="flex flex-col gap-2">
      {d._result?.script && (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="text-[0.625rem] font-medium uppercase text-text-tertiary mb-1">
            Compiled Script
          </div>
          <pre className="overflow-hidden text-[0.6rem] font-mono text-text-secondary max-h-20 whitespace-pre-wrap">
            {d._result.script.substring(0, 200)}
            {d._result.script.length > 200 && '...'}
          </pre>
        </div>
      )}
      {!d._result?.script && (
        <div className="flex h-16 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <div className="flex flex-col items-center gap-1 text-text-tertiary">
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.5">
              <path d="M6 3l8 7-8 7" />
            </svg>
            <span className="text-[0.625rem]">Compile to .py</span>
          </div>
        </div>
      )}
    </div>
  )
}

const CompileExportNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <CompileExportNodeInner id={id} data={data} />
    </BaseNode>
  )
}

export default memo(CompileExportNode)

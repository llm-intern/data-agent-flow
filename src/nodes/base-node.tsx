import type { FC, ReactElement } from 'react'
import type { NodeProps } from '../types'
import { cn } from '@/lib/cn'
import { memo, cloneElement } from 'react'
import {
  Handle,
  Position,
} from 'reactflow'
import useFlowStore from '../store'
import { NodeStatus } from '../types'

type NodeChildProps = {
  id: string
  data: NodeProps['data']
}

type BaseNodeProps = {
  children: ReactElement<Partial<NodeChildProps>>
  id: NodeProps['id']
  data: NodeProps['data']
}

const statusColors: Record<string, string> = {
  [NodeStatus.Running]: '#F79009',
  [NodeStatus.Succeeded]: '#12B76A',
  [NodeStatus.Failed]: '#F04438',
}

const statusLabels: Record<string, string> = {
  [NodeStatus.Running]: 'Running...',
  [NodeStatus.Succeeded]: 'Done',
  [NodeStatus.Failed]: 'Error',
}

const BaseNode: FC<BaseNodeProps> = ({
  id,
  data,
  children,
}) => {
  const selectedNodeId = useFlowStore(s => s.selectedNodeId)
  const showSelectedBorder = selectedNodeId === id
  const status = data._status || NodeStatus.Idle

  return (
    <div
      className={cn(
        'relative flex rounded-2xl border',
        showSelectedBorder ? 'border-[#296dff]' : 'border-transparent',
      )}
    >
      <div
        className={cn(
          'group relative pb-1 shadow-xs',
          'rounded-[15px] border border-transparent',
          'w-[240px] bg-workflow-block-bg',
          'hover:shadow-lg',
          showSelectedBorder && 'border-[#296dff]!',
        )}
      >
        {/* Target handle (input) */}
        <Handle
          id="target"
          type="target"
          position={Position.Left}
          className={cn(
            'z-1 h-4! w-4! rounded-none! border-none! bg-transparent! outline-hidden!',
            'after:absolute after:top-1 after:left-1.5 after:h-2 after:w-0.5 after:bg-workflow-link-line-handle',
            'transition-all hover:scale-125',
          )}
        />
        {/* Source handle (output) */}
        <Handle
          id="source"
          type="source"
          position={Position.Right}
          className={cn(
            'group/handle z-1 h-4! w-4! rounded-none! border-none! bg-transparent! outline-hidden!',
            'after:absolute after:top-1 after:right-1.5 after:h-2 after:w-0.5 after:bg-workflow-link-line-handle',
            'transition-all hover:scale-125',
          )}
        />
        {/* Node header */}
        <div className="flex items-center rounded-t-2xl px-3 pt-3 pb-2">
          <div className="mr-1 flex min-w-0 grow items-center text-sm font-semibold uppercase text-text-primary">
            <div title={data.title} className="min-w-0 grow truncate">
              {data.title}
            </div>
          </div>
          {/* Status indicator */}
          {status !== NodeStatus.Idle && (
            <div
              className="flex items-center gap-1 text-[0.625rem] font-medium"
              style={{ color: statusColors[status] }}
            >
              {status === NodeStatus.Running && (
                <span className="inline-block h-1.5 w-1.5 animate-pulse rounded-full" style={{ backgroundColor: statusColors[status] }} />
              )}
              {status === NodeStatus.Succeeded && (
                <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
                  <circle cx="5" cy="5" r="4" fill={statusColors[status]} />
                  <path d="M3 5l1.5 1.5L7 4" stroke="white" strokeWidth="1" />
                </svg>
              )}
              {status === NodeStatus.Failed && (
                <svg width="10" height="10" viewBox="0 0 10 10" fill="none">
                  <circle cx="5" cy="5" r="4" fill={statusColors[status]} />
                  <path d="M3.5 3.5l3 3M6.5 3.5l-3 3" stroke="white" strokeWidth="1" />
                </svg>
              )}
              {statusLabels[status]}
            </div>
          )}
        </div>
        {/* Node body */}
        <div className="px-3 pb-2">
          {cloneElement(children, { id, data } as any)}
        </div>
      </div>
    </div>
  )
}

export default memo(BaseNode)

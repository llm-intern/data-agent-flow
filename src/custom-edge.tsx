import type { EdgeProps } from 'reactflow'
import { cn } from '@/lib/cn'
import { memo, useMemo } from 'react'
import {
  BaseEdge,
  getBezierPath,
  Position,
} from 'reactflow'

const CustomEdge = ({
  id,
  data,
  sourceX,
  sourceY,
  targetX,
  targetY,
  selected,
}: EdgeProps) => {
  const [edgePath] = getBezierPath({
    sourceX: sourceX - 8,
    sourceY,
    sourcePosition: Position.Right,
    targetX: targetX + 8,
    targetY,
    targetPosition: Position.Left,
    curvature: 0.16,
  })

  const stroke = useMemo(() => {
    if (selected)
      return '#2970FF'
    if (data?._connectedNodeIsHovering)
      return '#2970FF'
    return '#D0D5DD'
  }, [data?._connectedNodeIsHovering, selected])

  return (
    <BaseEdge
      id={id}
      path={edgePath}
      style={{
        stroke,
        strokeWidth: 2,
        opacity: data?._dimmed ? 0.3 : 1,
      }}
    />
  )
}

export default memo(CustomEdge)
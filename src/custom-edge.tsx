import type { EdgeProps } from 'reactflow'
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

  const isInvalid = data?._isInvalid

  const { stroke, strokeDasharray } = useMemo(() => {
    if (isInvalid)
      return { stroke: '#F04438', strokeDasharray: '6 3' }
    if (selected)
      return { stroke: '#2970FF', strokeDasharray: undefined }
    if (data?._connectedNodeIsHovering)
      return { stroke: '#2970FF', strokeDasharray: undefined }
    return { stroke: '#D0D5DD', strokeDasharray: undefined }
  }, [data?._connectedNodeIsHovering, selected, isInvalid])

  return (
    <BaseEdge
      id={id}
      path={edgePath}
      style={{
        stroke,
        strokeWidth: 2,
        strokeDasharray,
        opacity: data?._dimmed ? 0.3 : 1,
      }}
    />
  )
}

export default memo(CustomEdge)

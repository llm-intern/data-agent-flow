import type {
  Connection,
  Edge as ReactFlowEdge,
  Node as ReactFlowNode,
  Viewport,
} from 'reactflow'

export enum BlockEnum {
  DataReader = 'data-reader',
  JsonViewer = 'json-viewer',
  DataViz = 'data-viz',
  SchemaExtractor = 'schema-extractor',
  DataTransform = 'data-transform',
  SubFlow = 'sub-flow',
  CompileExport = 'compile-export',
}

export enum ControlMode {
  Pointer = 'pointer',
  Hand = 'hand',
}

export enum NodeStatus {
  Idle = 'idle',
  Running = 'running',
  Succeeded = 'succeeded',
  Failed = 'failed',
}

export type CommonNodeType<T = {}> = {
  _connectedSourceHandleIds?: string[]
  _connectedTargetHandleIds?: string[]
  selected?: boolean
  title: string
  desc: string
  type: BlockEnum
  width?: number
  height?: number
  _status?: NodeStatus
  _result?: any
} & T

export type CommonEdgeType = {
  _hovering?: boolean
  _connectedNodeIsHovering?: boolean
  _connectedNodeIsSelected?: boolean
  sourceType: BlockEnum
  targetType: BlockEnum
}

export type Node<T = {}> = ReactFlowNode<CommonNodeType<T>>
export type NodeProps<T = unknown> = { id: string, data: CommonNodeType<T> }
export type Edge = ReactFlowEdge<CommonEdgeType>

export type WorkflowDataUpdater = {
  nodes: Node[]
  edges: Edge[]
  viewport: Viewport
}

import type { ComponentType } from 'react'
import { type NodeProps } from '../types'
import DataReaderNode from './data-reader-node'
import JsonViewerNode from './json-viewer-node'
import DataVizNode from './data-viz-node'
import SchemaExtractorNode from './schema-extractor-node'
import DataTransformNode from './data-transform-node'
import SubFlowNode from './sub-flow-node'
import CompileExportNode from './compile-export-node'
import GenericNode from './generic-nodes'

const IO_NODES: Record<string, ComponentType<NodeProps>> = {
  'data-reader': DataReaderNode,
  'json-viewer': JsonViewerNode,
  'data-viz': DataVizNode,
  'schema-extractor': SchemaExtractorNode,
  'data-transform': DataTransformNode,
  'sub-flow': SubFlowNode,
  'compile-export': CompileExportNode,
}

function getNodeComponent(type: string): ComponentType<NodeProps> {
  if (IO_NODES[type]) return IO_NODES[type]
  return GenericNode
}

function CustomNode(props: NodeProps) {
  const Component = getNodeComponent(props.data.type)
  return <Component {...props} />
}

export { getNodeComponent }
export default CustomNode

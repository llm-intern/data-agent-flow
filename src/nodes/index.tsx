import { BlockEnum } from '../types'
import { CUSTOM_NODE } from '../constants'
import DataReaderNode from './data-reader-node'
import JsonViewerNode from './json-viewer-node'
import DataVizNode from './data-viz-node'
import SchemaExtractorNode from './schema-extractor-node'
import DataTransformNode from './data-transform-node'
import SubFlowNode from './sub-flow-node'
import CompileExportNode from './compile-export-node'

export {
  DataReaderNode,
  JsonViewerNode,
  DataVizNode,
  SchemaExtractorNode,
  DataTransformNode,
  SubFlowNode,
  CompileExportNode,
}

export const nodeTypes = {
  [CUSTOM_NODE]: (props: any) => {
    const { data } = props
    switch (data.type) {
      case BlockEnum.DataReader:
        return <DataReaderNode {...props} />
      case BlockEnum.JsonViewer:
        return <JsonViewerNode {...props} />
      case BlockEnum.DataViz:
        return <DataVizNode {...props} />
      case BlockEnum.SchemaExtractor:
        return <SchemaExtractorNode {...props} />
      case BlockEnum.DataTransform:
        return <DataTransformNode {...props} />
      case BlockEnum.SubFlow:
        return <SubFlowNode {...props} />
      case BlockEnum.CompileExport:
        return <CompileExportNode {...props} />
      default:
        return <DataReaderNode {...props} />
    }
  },
}

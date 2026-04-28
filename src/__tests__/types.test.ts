import { describe, it, expect } from 'vitest'
import { BlockEnum, NodeCategory, NodeStatus } from '../types'

describe('types', () => {
  it('BlockEnum has core node types', () => {
    expect(BlockEnum.DataReader).toBe('data-reader')
    expect(BlockEnum.JsonViewer).toBe('json-viewer')
    expect(BlockEnum.DataViz).toBe('data-viz')
    expect(BlockEnum.PandasFilterRows).toBe('pandas-filter-rows')
    expect(BlockEnum.PandasGroupbyAgg).toBe('pandas-groupby-agg')
    expect(BlockEnum.SubFlow).toBe('sub-flow')
  })

  it('NodeCategory has all categories', () => {
    expect(NodeCategory.IO).toBe('io')
    expect(NodeCategory.Pandas).toBe('pandas')
    expect(NodeCategory.NumPy).toBe('numpy')
    expect(NodeCategory.Streamlit).toBe('streamlit')
    expect(NodeCategory.OpenAI).toBe('openai')
    expect(NodeCategory.Polars).toBe('polars')
    expect(NodeCategory.Datasets).toBe('datasets')
  })

  it('NodeStatus has all statuses', () => {
    expect(NodeStatus.Idle).toBe('idle')
    expect(NodeStatus.Running).toBe('running')
    expect(NodeStatus.Succeeded).toBe('succeeded')
    expect(NodeStatus.Failed).toBe('failed')
  })
})

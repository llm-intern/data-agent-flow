import { memo, useCallback, useEffect, useRef, useState } from 'react'
import useFlowStore from '../store'
import { BlockEnum, NodeStatus } from '../types'
import type { NodeProps } from '../types'

const API_BASE = 'http://localhost:8000/api'

function PanelContent() {
  const selectedNodeId = useFlowStore(s => s.selectedNodeId)
  const nodes = useFlowStore(s => s.nodes)
  const updateNode = useFlowStore(s => s.updateNode)

  const selectedNode = nodes.find(n => n.id === selectedNodeId)

  if (!selectedNode) {
    return (
      <div className="flex h-full items-center justify-center text-text-tertiary text-sm font-normal">
        Select a node to configure
      </div>
    )
  }

  const { data } = selectedNode

  return (
    <div className="flex flex-col h-full">
      {/* Panel header */}
      <div className="flex items-center gap-2 border-b border-divider-regular px-4 py-3">
        <div className="text-sm font-semibold uppercase text-text-primary">
          {data.title}
        </div>
        <div className="rounded-md bg-state-accent-solid px-1.5 py-0.5 text-[0.625rem] font-medium uppercase text-text-accent">
          {data.type}
        </div>
        {data._status && data._status !== NodeStatus.Idle && (
          <div className="ml-auto text-[0.625rem] font-medium" style={{
            color: data._status === NodeStatus.Succeeded ? '#12B76A'
              : data._status === NodeStatus.Failed ? '#F04438' : '#F79009',
          }}>
            {data._status === NodeStatus.Running ? 'Running...' : data._status === NodeStatus.Succeeded ? 'Done' : 'Error'}
          </div>
        )}
      </div>

      {/* Panel body */}
      <div className="flex-1 overflow-y-auto px-4 py-3">
        {/* Title */}
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            Title
          </label>
          <input
            value={data.title}
            onChange={(e) => {
              updateNode(selectedNode.id, (node) => {
                node.data.title = e.target.value
              })
            }}
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          />
        </div>

        {/* Description */}
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            Description
          </label>
          <input
            value={data.desc}
            onChange={(e) => {
              updateNode(selectedNode.id, (node) => {
                node.data.desc = e.target.value
              })
            }}
            placeholder="Add a description..."
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          />
        </div>

        {/* Node-type-specific config */}
        {data.type === BlockEnum.DataReader && (
          <DataReaderPanel id={selectedNode.id} data={data} />
        )}
        {data.type === BlockEnum.JsonViewer && (
          <JsonViewerPanel id={selectedNode.id} data={data} />
        )}
        {data.type === BlockEnum.DataViz && (
          <DataVizPanel id={selectedNode.id} data={data} />
        )}
        {data.type === BlockEnum.SchemaExtractor && (
          <SchemaExtractorPanel id={selectedNode.id} data={data} />
        )}
        {data.type === BlockEnum.DataTransform && (
          <DataTransformPanel id={selectedNode.id} data={data} />
        )}
        {data.type === BlockEnum.SubFlow && (
          <SubFlowPanel id={selectedNode.id} data={data} />
        )}
        {data.type === BlockEnum.CompileExport && (
          <CompileExportPanel id={selectedNode.id} data={data} />
        )}
      </div>
    </div>
  )
}

// ── Shared run button ────────────────────────────────────────────────

function RunNodeButton({ nodeId }: { nodeId: string }) {
  const runSingleNode = useFlowStore(s => s.runSingleNode)
  const isRunning = useFlowStore(s => s.isRunning)
  return (
    <button
      onClick={() => runSingleNode(nodeId)}
      disabled={isRunning}
      className="mb-3 w-full rounded-lg bg-state-accent-solid px-3 py-1.5 text-xs font-medium text-white hover:opacity-90 disabled:opacity-50"
    >
      {isRunning ? 'Running...' : 'Run This Node'}
    </button>
  )
}

// ── DataReader Panel ─────────────────────────────────────────────────

function DataReaderPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any

  return (
    <>
      <RunNodeButton nodeId={id} />
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          Source Type
        </label>
        <select
          value={d.sourceType || 'inline'}
          onChange={(e) => {
            updateNode(id, (node) => { node.data.sourceType = e.target.value })
          }}
          className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
        >
          <option value="inline">Inline JSON</option>
          <option value="csv">CSV File</option>
          <option value="json">JSON File</option>
          <option value="excel">Excel File</option>
        </select>
      </div>
      {(d.sourceType === 'inline' || !d.sourceType) && (
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            JSON Data
          </label>
          <textarea
            value={d.inlineJson || '[\n  {"name": "Alice", "age": 30, "city": "Beijing"},\n  {"name": "Bob", "age": 25, "city": "Shanghai"},\n  {"name": "Charlie", "age": 35, "city": "Guangzhou"}\n]'}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.inlineJson = e.target.value })
            }}
            rows={8}
            className="w-full resize-none rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-xs font-mono text-text-primary outline-none focus:border-components-input-border-active"
          />
        </div>
      )}
      {d.sourceType && d.sourceType !== 'inline' && (
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            File Path
          </label>
          <input
            value={d.path || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.path = e.target.value })
            }}
            placeholder="/path/to/file.csv"
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-mono text-text-primary outline-none focus:border-components-input-border-active"
          />
        </div>
      )}
      {d._result?.preview && <ResultPreview result={d._result} />}
    </>
  )
}

// ── JsonViewer Panel ─────────────────────────────────────────────────

function JsonViewerPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const d = data as any
  return (
    <>
      <RunNodeButton nodeId={id} />
      {d._result?.json && (
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            JSON Output
          </label>
          <pre className="max-h-64 overflow-auto rounded-lg border border-components-input-border bg-components-input-bg-normal p-2 text-xs font-mono text-text-primary">
            {d._result.json}
          </pre>
        </div>
      )}
    </>
  )
}

// ── DataViz Panel ────────────────────────────────────────────────────

function DataVizPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any

  // Get available columns from upstream result
  const upstreamCols = getUpstreamColumns(id)

  return (
    <>
      <RunNodeButton nodeId={id} />
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          Chart Type
        </label>
        <select
          value={d.chartType || 'Bar'}
          onChange={(e) => {
            updateNode(id, (node) => { node.data.chartType = e.target.value })
          }}
          className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
        >
          <option value="Bar">Bar Chart</option>
          <option value="Line">Line Chart</option>
          <option value="Pie">Pie Chart</option>
          <option value="Scatter">Scatter Plot</option>
        </select>
      </div>
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          X Axis Field
        </label>
        {upstreamCols.length > 0 ? (
          <select
            value={d.xField || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.xField = e.target.value })
            }}
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          >
            <option value="">Select field...</option>
            {upstreamCols.map(col => (
              <option key={col} value={col}>{col}</option>
            ))}
          </select>
        ) : (
          <input
            value={d.xField || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.xField = e.target.value })
            }}
            placeholder="Field name for X axis"
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          />
        )}
      </div>
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          Y Axis Field
        </label>
        {upstreamCols.length > 0 ? (
          <select
            value={d.yField || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.yField = e.target.value })
            }}
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          >
            <option value="">Select field...</option>
            {upstreamCols.map(col => (
              <option key={col} value={col}>{col}</option>
            ))}
          </select>
        ) : (
          <input
            value={d.yField || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.yField = e.target.value })
            }}
            placeholder="Field name for Y axis"
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          />
        )}
      </div>
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          Color/Group Field (optional)
        </label>
        {upstreamCols.length > 0 ? (
          <select
            value={d.colorField || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.colorField = e.target.value })
            }}
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          >
            <option value="">None</option>
            {upstreamCols.map(col => (
              <option key={col} value={col}>{col}</option>
            ))}
          </select>
        ) : (
          <input
            value={d.colorField || ''}
            onChange={(e) => {
              updateNode(id, (node) => { node.data.colorField = e.target.value })
            }}
            placeholder="Field name for grouping"
            className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm font-normal text-text-primary outline-none focus:border-components-input-border-active"
          />
        )}
      </div>
      {/* ECharts rendering */}
      {d._result?.echartOption && (
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            Chart
          </label>
          <div id={`echart-${id}`} className="h-64 w-full rounded-lg border border-components-input-border bg-white" />
          <EChartLoader containerId={`echart-${id}`} option={d._result.echartOption} />
        </div>
      )}
    </>
  )
}

// ── SchemaExtractor Panel ────────────────────────────────────────────

function SchemaExtractorPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const d = data as any
  return (
    <>
      <RunNodeButton nodeId={id} />
      {d._result?.schema && (
        <div className="mb-3">
          <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
            Schema ({d._result.columnCount} columns, {d._result.rowCount} rows)
          </label>
          <div className="overflow-auto max-h-64 rounded-lg border border-components-input-border">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-divider-regular bg-background-section-damp">
                  <th className="px-2 py-1 text-left font-semibold text-text-secondary">Column</th>
                  <th className="px-2 py-1 text-left font-semibold text-text-secondary">Type</th>
                  <th className="px-2 py-1 text-left font-semibold text-text-secondary">Nulls</th>
                  <th className="px-2 py-1 text-left font-semibold text-text-secondary">Unique</th>
                  <th className="px-2 py-1 text-left font-semibold text-text-secondary">Sample</th>
                </tr>
              </thead>
              <tbody>
                {d._result.schema.map((col: any) => (
                  <tr key={col.name} className="border-b border-divider-regular">
                    <td className="px-2 py-1 font-mono font-medium text-text-primary">{col.name}</td>
                    <td className="px-2 py-1 text-text-secondary">{col.dtype}</td>
                    <td className="px-2 py-1" style={{ color: col.nullCount > 0 ? '#F04438' : '#12B76A' }}>{col.nullCount}</td>
                    <td className="px-2 py-1 text-text-secondary">{col.uniqueCount}</td>
                    <td className="px-2 py-1 text-text-tertiary truncate max-w-[80px]">{col.sample?.[0]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  )
}

// ── DataTransform Panel ──────────────────────────────────────────────

function DataTransformPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any
  const ops: any[] = d.operations || []
  const upstreamCols = getUpstreamColumns(id)

  const addOperation = useCallback((type: string) => {
    updateNode(id, (node) => {
      if (!node.data.operations)
        node.data.operations = []
      const defaults: Record<string, any> = {
        drop_column: { type: 'drop_column', columns: [] },
        rename_column: { type: 'rename_column', mapping: {} },
        filter: { type: 'filter', field: '', operator: '==', value: '' },
        modify_value: { type: 'modify_value', field: '', expression: '' },
        fill_na: { type: 'fill_na', field: '', value: '' },
        cast_type: { type: 'cast_type', field: '', targetType: 'str' },
      }
      node.data.operations.push(defaults[type] || { type })
    })
  }, [id, updateNode])

  const updateOperation = useCallback((index: number, updates: Record<string, any>) => {
    updateNode(id, (node) => {
      if (node.data.operations?.[index]) {
        Object.assign(node.data.operations[index], updates)
      }
    })
  }, [id, updateNode])

  const removeOperation = useCallback((index: number) => {
    updateNode(id, (node) => {
      node.data.operations?.splice(index, 1)
    })
  }, [id, updateNode])

  return (
    <>
      <RunNodeButton nodeId={id} />
      <div className="mb-2">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          Operations
        </label>
        <div className="flex flex-wrap gap-1 mb-2">
          <button onClick={() => addOperation('drop_column')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Drop Col</button>
          <button onClick={() => addOperation('rename_column')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Rename</button>
          <button onClick={() => addOperation('filter')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Filter</button>
          <button onClick={() => addOperation('modify_value')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Modify</button>
          <button onClick={() => addOperation('fill_na')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ FillNA</button>
          <button onClick={() => addOperation('cast_type')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Cast</button>
        </div>
      </div>
      {ops.map((op: any, i: number) => (
        <div key={i} className="mb-2 rounded-lg border border-components-input-border p-2">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[0.625rem] font-semibold uppercase text-text-accent">{op.type.replace('_', ' ')}</span>
            <button onClick={() => removeOperation(i)} className="text-[0.625rem] text-[#F04438] hover:underline">Remove</button>
          </div>
          {op.type === 'drop_column' && (
            <input
              value={op.columns?.join(', ') || ''}
              onChange={(e) => {
                updateOperation(i, { columns: e.target.value.split(',').map(s => s.trim()).filter(Boolean) })
              }}
              placeholder="col1, col2, col3"
              className="w-full rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs font-mono text-text-primary outline-none focus:border-components-input-border-active"
            />
          )}
          {op.type === 'rename_column' && (
            <input
              value={Object.entries(op.mapping || {}).map(([k, v]) => `${k}:${v}`).join(', ') || ''}
              onChange={(e) => {
                const mapping: Record<string, string> = {}
                e.target.value.split(',').forEach(pair => {
                  const [k, v] = pair.split(':').map(s => s.trim())
                  if (k && v) mapping[k] = v
                })
                updateOperation(i, { mapping })
              }}
              placeholder="old_name:new_name, ..."
              className="w-full rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs font-mono text-text-primary outline-none focus:border-components-input-border-active"
            />
          )}
          {op.type === 'filter' && (
            <div className="flex gap-1">
              <FieldSelectOrInput field={op.field} columns={upstreamCols} onChange={(v) => updateOperation(i, { field: v })} />
              <select
                value={op.operator}
                onChange={(e) => updateOperation(i, { operator: e.target.value })}
                className="w-16 rounded border border-components-input-border bg-components-input-bg-normal px-1 py-1 text-xs text-text-primary outline-none"
              >
                <option value="==">==</option>
                <option value="!=">!=</option>
                <option value=">">&gt;</option>
                <option value="<">&lt;</option>
                <option value=">=">&gt;=</option>
                <option value="<=">&lt;=</option>
                <option value="contains">contains</option>
              </select>
              <input
                value={op.value}
                onChange={(e) => updateOperation(i, { value: e.target.value })}
                placeholder="value"
                className="flex-1 rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs text-text-primary outline-none"
              />
            </div>
          )}
          {op.type === 'modify_value' && (
            <div className="flex gap-1">
              <FieldSelectOrInput field={op.field} columns={upstreamCols} onChange={(v) => updateOperation(i, { field: v })} />
              <input
                value={op.expression}
                onChange={(e) => updateOperation(i, { expression: e.target.value })}
                placeholder="x * 2"
                className="flex-1 rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs font-mono text-text-primary outline-none"
              />
            </div>
          )}
          {op.type === 'fill_na' && (
            <div className="flex gap-1">
              <FieldSelectOrInput field={op.field} columns={upstreamCols} onChange={(v) => updateOperation(i, { field: v })} />
              <input
                value={op.value}
                onChange={(e) => updateOperation(i, { value: e.target.value })}
                placeholder="fill value"
                className="flex-1 rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs text-text-primary outline-none"
              />
            </div>
          )}
          {op.type === 'cast_type' && (
            <div className="flex gap-1">
              <FieldSelectOrInput field={op.field} columns={upstreamCols} onChange={(v) => updateOperation(i, { field: v })} />
              <select
                value={op.targetType}
                onChange={(e) => updateOperation(i, { targetType: e.target.value })}
                className="rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs text-text-primary outline-none"
              >
                <option value="str">String</option>
                <option value="int">Integer</option>
                <option value="float">Float</option>
              </select>
            </div>
          )}
        </div>
      ))}
      {d._result?.preview && <ResultPreview result={d._result} />}
    </>
  )
}

// ── SubFlow Panel ────────────────────────────────────────────────────

function SubFlowPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any
  const subNodes: any[] = d.subNodes || []
  const subEdges: any[] = d.subEdges || []

  const addSubNode = useCallback((type: string) => {
    updateNode(id, (node) => {
      if (!node.data.subNodes) node.data.subNodes = []
      if (!node.data.subEdges) node.data.subEdges = []
      const subId = `sub-${Date.now()}`
      node.data.subNodes.push({
        id: subId,
        data: { type, title: `${type} step`, desc: '' },
      })
    })
  }, [id, updateNode])

  return (
    <>
      <RunNodeButton nodeId={id} />
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
          Sub-flow Steps ({subNodes.length})
        </label>
        <div className="flex flex-wrap gap-1 mb-2">
          <button onClick={() => addSubNode('data-reader')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Read</button>
          <button onClick={() => addSubNode('data-transform')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Transform</button>
          <button onClick={() => addSubNode('data-viz')} className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover">+ Viz</button>
        </div>
        {subNodes.map((sn: any, i: number) => (
          <div key={sn.id} className="mb-1 flex items-center gap-1 rounded border border-components-input-border px-2 py-1">
            <span className="text-[0.625rem] font-medium text-text-accent">{sn.data.type}</span>
            <span className="text-xs text-text-primary">{sn.data.title}</span>
            <button
              onClick={() => {
                updateNode(id, (node) => {
                  node.data.subNodes.splice(i, 1)
                })
              }}
              className="ml-auto text-[0.625rem] text-[#F04438]"
            >
              x
            </button>
          </div>
        ))}
      </div>
    </>
  )
}

// ── CompileExport Panel ──────────────────────────────────────────────

function CompileExportPanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const nodes = useFlowStore(s => s.nodes)
  const edges = useFlowStore(s => s.edges)
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any

  const handleCompile = useCallback(async () => {
    try {
      const resp = await fetch(`${API_BASE}/compile`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ nodes, edges }),
      })
      const result = await resp.json()
      updateNode(id, (node) => {
        node.data._result = result
      })
    }
    catch (err) {
      console.error('Compile failed:', err)
    }
  }, [nodes, edges, id, updateNode])

  const handleDownload = useCallback(() => {
    if (!d._result?.script)
      return
    const blob = new Blob([d._result.script], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = d._result.filename || 'data_agent_flow.py'
    a.click()
    URL.revokeObjectURL(url)
  }, [d._result])

  return (
    <>
      <button
        onClick={handleCompile}
        className="mb-3 w-full rounded-lg bg-state-accent-solid px-3 py-1.5 text-xs font-medium text-white hover:opacity-90"
      >
        Compile to Python Script
      </button>
      {d._result?.script && (
        <div className="mb-3">
          <div className="flex items-center justify-between mb-1">
            <label className="text-xs font-semibold uppercase text-text-secondary">
              Generated Script
            </label>
            <button
              onClick={handleDownload}
              className="rounded bg-background-section-damp px-2 py-0.5 text-[0.625rem] text-text-secondary hover:bg-state-base-hover"
            >
              Download .py
            </button>
          </div>
          <pre className="max-h-64 overflow-auto rounded-lg border border-components-input-border bg-components-input-bg-normal p-2 text-xs font-mono text-text-primary">
            {d._result.script}
          </pre>
        </div>
      )}
    </>
  )
}

// ── Helper Components ────────────────────────────────────────────────

function ResultPreview({ result }: { result: any }) {
  if (!result?.preview)
    return null
  return (
    <div className="mb-3">
      <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">
        Preview ({result.rowCount} rows, {result.columns?.length || 0} cols)
      </label>
      <div className="overflow-auto max-h-40 rounded-lg border border-components-input-border">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-divider-regular bg-background-section-damp">
              {result.columns?.map((col: string) => (
                <th key={col} className="px-2 py-1 text-left font-mono font-medium text-text-secondary">{col}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {result.preview.slice(0, 5).map((row: any, i: number) => (
              <tr key={i} className="border-b border-divider-regular">
                {result.columns?.map((col: string) => (
                  <td key={col} className="px-2 py-1 text-text-primary truncate max-w-[80px]">{String(row[col] ?? '')}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function FieldSelectOrInput({ field, columns, onChange }: { field: string, columns: string[], onChange: (v: string) => void }) {
  if (columns.length > 0) {
    return (
      <select
        value={field}
        onChange={(e) => onChange(e.target.value)}
        className="rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs text-text-primary outline-none"
      >
        <option value="">Field...</option>
        {columns.map(col => (
          <option key={col} value={col}>{col}</option>
        ))}
      </select>
    )
  }
  return (
    <input
      value={field}
      onChange={(e) => onChange(e.target.value)}
      placeholder="field name"
      className="rounded border border-components-input-border bg-components-input-bg-normal px-2 py-1 text-xs text-text-primary outline-none"
    />
  )
}

function getUpstreamColumns(nodeId: string): string[] {
  const { nodes, edges } = useFlowStore.getState()
  const upstreamEdges = edges.filter(e => e.target === nodeId)
  for (const edge of upstreamEdges) {
    const srcNode = nodes.find(n => n.id === edge.source)
    if (srcNode?.data._result?.columns)
      return srcNode.data._result.columns
  }
  return []
}

// ── ECharts dynamic loader ───────────────────────────────────────────

function EChartLoader({ containerId, option }: { containerId: string, option: any }) {
  const chartRef = useRef<any>(null)
  const containerRef = useRef<HTMLElement | null>(null)

  useEffect(() => {
    let disposed = false
    import('echarts').then((echarts) => {
      if (disposed) return
      const container = document.getElementById(containerId)
      if (!container) return
      containerRef.current = container
      const chart = echarts.init(container)
      chartRef.current = chart
      chart.setOption(option)

      const resizeObserver = new ResizeObserver(() => chart.resize())
      resizeObserver.observe(container)

      return () => {
        resizeObserver.disconnect()
        chart.dispose()
      }
    })
    return () => {
      disposed = true
      if (chartRef.current) {
        chartRef.current.dispose()
        chartRef.current = null
      }
    }
  }, [containerId, option])

  return null
}

const Panel = memo(PanelContent)
export default Panel

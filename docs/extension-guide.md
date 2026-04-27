# 扩展指南

本文档说明如何在 Data Agent Flow 中添加新的节点类型。

详细的 Python 函数集成步骤请参考 [Python 集成指南](./python-integration.md)。

## 添加新节点类型：完整 7 步

### 1. 后端：注册节点执行函数

编辑 `backend/engine/node_executors.py`，添加：

```python
@register_node("your-node-type")
def execute_your_node(params: dict, inputs: list[dict]) -> dict:
    """One-line description of what this node does."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)
    # ... your logic ...
    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }
```

### 2. 前端：添加 BlockEnum

编辑 `src/types.ts`：

```typescript
export enum BlockEnum {
  // ...existing...
  YourNode = 'your-node-type',
}
```

### 3. 前端：创建节点组件

新建 `src/nodes/your-node-node.tsx`：

```tsx
import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const YourNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  return (
    <div className="flex flex-col gap-2">
      {/* 节点内容：显示配置摘要或执行结果 */}
    </div>
  )
}

const YourNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <YourNodeInner />
    </BaseNode>
  )
}

export default memo(YourNode)
```

### 4. 前端：注册到节点分发器

编辑 `src/nodes/index.tsx`：

```tsx
import YourNode from './your-node-node'

// 在 nodeTypes 的 switch 中添加：
case BlockEnum.YourNode:
  return <YourNode {...props} />
```

### 5. 前端：添加面板配置

编辑 `src/panels/index.tsx`，添加面板组件和分发：

```tsx
function YourNodePanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any
  return (
    <>
      <RunNodeButton nodeId={id} />
      {/* 配置表单 */}
      {d._result?.preview && <ResultPreview result={d._result} />}
    </>
  )
}

// 在 PanelContent 中添加：
{data.type === BlockEnum.YourNode && (
  <YourNodePanel id={selectedNode.id} data={data} />
)}
```

### 6. 前端：添加工具栏按钮

编辑 `src/App.tsx`，在 TOOLBAR_ITEMS 数组中添加：

```tsx
{
  type: BlockEnum.YourNode,
  label: 'Your Node',
  icon: '<path d="..."/>',  // SVG path for toolbar icon
},
```

### 7. 后端：添加编译代码生成（可选）

编辑 `backend/engine/node_executors.py` 中的 `execute_compile_export` 函数，为你的节点类型添加代码生成逻辑。

## 面板中可用的共享组件

在 `src/panels/index.tsx` 中已提供以下可复用组件：

| 组件 | 用途 |
|------|------|
| `RunNodeButton` | "Run This Node" 按钮 |
| `ResultPreview` | 数据预览表格（显示前 5 行） |
| `FieldSelectOrInput` | 字段选择下拉框（有上游列时用 select，否则用 input） |
| `EChartLoader` | ECharts 动态加载和渲染 |
| `getUpstreamColumns(nodeId)` | 获取上游节点的列名列表 |

## 自定义边样式

编辑 `src/custom-edge.tsx`，根据 `data.sourceType` 改变边的颜色：

```tsx
const stroke = useMemo(() => {
  if (selected) return '#2970FF'
  if (data?.sourceType === BlockEnum.DataReader) return '#12B76A'
  return '#D0D5DD'
}, [data?.sourceType, selected])
```

## 添加暗色主题

在 `src/index.css` 中添加：

```css
@media (prefers-color-scheme: dark) {
  :root {
    --color-text-primary: #f5f5f5;
    --color-workflow-block-bg: #1e1e2e;
    /* ... */
  }
}
```

## 项目扩展方向

- **撤销/重做**：Zustand temporal middleware
- **协作编辑**：Yjs / CRDT
- **节点搜索**：工具栏搜索框
- **数据持久化**：保存/加载工作流到文件或数据库
- **定时执行**：后端 Celery 定时任务
- **更多图表**：ECharts 地图、热力图、雷达图等

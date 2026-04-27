# Python 集成指南

本文档说明如何将你的 Python 函数接入 Data Agent Flow 的流图节点。

## 核心原理

```
前端节点配置 → POST /api/execute/node → 后端 @register_node 函数 → 返回结果 → 前端展示
```

每个节点类型对应后端一个 Python 函数，通过 `@register_node` 装饰器注册。前端调用 API 时传入节点类型和参数，后端执行并返回结果。

## 快速示例：添加一个"数据聚合"节点

### 第 1 步：在后端注册节点函数

编辑 `backend/engine/node_executors.py`，添加：

```python
@register_node("data-aggregate")
def execute_data_aggregate(params: dict, inputs: list[dict]) -> dict:
    """Aggregate data by group with specified function."""
    inp = _first_input(inputs)
    df = _df_from_input(inp)

    group_by = params.get("groupBy", "")
    agg_field = params.get("aggField", "")
    agg_func = params.get("aggFunc", "sum")  # sum, mean, count, min, max

    if not group_by or not agg_field:
        return {"output": df.to_dict(orient="records"), "error": "Missing groupBy or aggField"}

    result = df.groupby(group_by).agg({agg_field: agg_func}).reset_index()

    return {
        "output": result.to_dict(orient="records"),
        "preview": result.head(20).to_dict(orient="records"),
        "rowCount": len(result),
        "columns": list(result.columns),
    }
```

### 第 2 步：在前端添加节点类型

编辑 `src/types.ts`，在 BlockEnum 中添加：

```typescript
export enum BlockEnum {
  // ...existing types...
  DataAggregate = 'data-aggregate',
}
```

### 第 3 步：创建节点组件

新建 `src/nodes/data-aggregate-node.tsx`：

```tsx
import type { FC } from 'react'
import type { NodeProps } from '../types'
import { memo } from 'react'
import BaseNode from './base-node'

const DataAggregateNodeInner: FC<{ id: string, data: NodeProps['data'] }> = ({ data }) => {
  const d = data as any
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1.5">
        <div className="rounded-md bg-state-accent-solid px-1.5 py-0.5 text-[0.625rem] font-medium uppercase text-text-accent">
          {d.aggFunc || 'sum'}
        </div>
        {d.groupBy && d.aggField && (
          <div className="text-[0.625rem] text-text-tertiary">
            {d.groupBy} → {d.aggField}
          </div>
        )}
      </div>
      {d._result?.preview ? (
        <div className="rounded-lg border border-divider-regular bg-background-section-damp p-1.5">
          <div className="text-[0.625rem] font-medium uppercase text-text-tertiary mb-1">
            Result ({d._result.rowCount} groups)
          </div>
          <div className="overflow-hidden text-xs font-mono text-text-secondary max-h-16">
            {JSON.stringify(d._result.preview.slice(0, 2), null, 1)}
          </div>
        </div>
      ) : (
        <div className="flex h-12 items-center justify-center rounded-lg border border-dashed border-gray-300 bg-background-section-damp">
          <span className="text-[0.625rem] text-text-tertiary">Configure in panel</span>
        </div>
      )}
    </div>
  )
}

const DataAggregateNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <DataAggregateNodeInner />
    </BaseNode>
  )
}

export default memo(DataAggregateNode)
```

### 第 4 步：注册到节点分发器

编辑 `src/nodes/index.tsx`：

```tsx
import DataAggregateNode from './data-aggregate-node'

// 在 nodeTypes 的 switch 中添加：
case BlockEnum.DataAggregate:
  return <DataAggregateNode {...props} />
```

### 第 5 步：添加面板配置

编辑 `src/panels/index.tsx`，添加：

```tsx
function DataAggregatePanel({ id, data }: { id: string, data: NodeProps['data'] }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const d = data as any
  const upstreamCols = getUpstreamColumns(id)

  return (
    <>
      <RunNodeButton nodeId={id} />
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">Group By</label>
        <FieldSelectOrInput field={d.groupBy || ''} columns={upstreamCols} onChange={(v) => {
          updateNode(id, (node) => { node.data.groupBy = v })
        }} />
      </div>
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">Aggregate Field</label>
        <FieldSelectOrInput field={d.aggField || ''} columns={upstreamCols} onChange={(v) => {
          updateNode(id, (node) => { node.data.aggField = v })
        }} />
      </div>
      <div className="mb-3">
        <label className="mb-1 block text-xs font-semibold uppercase text-text-secondary">Function</label>
        <select value={d.aggFunc || 'sum'} onChange={(e) => {
          updateNode(id, (node) => { node.data.aggFunc = e.target.value })
        }} className="w-full rounded-lg border border-components-input-border bg-components-input-bg-normal px-2 py-1.5 text-sm text-text-primary outline-none">
          <option value="sum">Sum</option>
          <option value="mean">Mean</option>
          <option value="count">Count</option>
          <option value="min">Min</option>
          <option value="max">Max</option>
        </select>
      </div>
      {d._result?.preview && <ResultPreview result={d._result} />}
    </>
  )
}
```

在 PanelContent 中添加分发：

```tsx
{data.type === BlockEnum.DataAggregate && (
  <DataAggregatePanel id={selectedNode.id} data={data} />
)}
```

### 第 6 步：添加工具栏按钮

编辑 `src/App.tsx`，在 TOOLBAR_ITEMS 数组中添加：

```tsx
{
  type: BlockEnum.DataAggregate,
  label: 'Aggregate',
  icon: '<path d="M2 12h12M5 8h6M7 4h4"/>',
},
```

完成！重启前后端即可使用新节点。

---

## 函数签名规范

每个节点执行函数必须遵循以下签名：

```python
@register_node("your-node-type")
def execute_your_node(params: dict, inputs: list[dict]) -> dict:
    """
    一行功能描述（会被 /api/execute/nodes 接口返回）
    """
    ...
```

### 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| `params` | `dict` | 节点自身的配置参数（来自右侧面板的表单值） |
| `inputs` | `list[dict]` | 上游节点的输出列表，每个元素是一个上游节点的返回值 |

### 返回值规范

返回值必须是一个 `dict`，推荐包含以下字段：

```python
{
    "output": [...],      # 必须：传递给下游的数据（通常是 records 列表）
    "preview": [...],     # 可选：前 20 行预览数据
    "rowCount": int,      # 可选：数据行数
    "columns": [...],     # 可选：列名列表
    "error": str,         # 可选：错误信息
}
```

特殊节点可以返回额外字段：

- **DataViz**: 返回 `echartOption` 字段（ECharts option 对象）
- **SchemaExtractor**: 返回 `schema` 字段（列信息列表）
- **CompileExport**: 返回 `script` 和 `filename` 字段

## 辅助函数

`node_executors.py` 提供了以下辅助函数：

```python
# 获取第一个上游输入
inp = _first_input(inputs)  # 返回 dict | None

# 将上游输入转为 Pandas DataFrame
df = _df_from_input(inp)    # 自动处理 list/dict/DataFrame/records 格式
```

## 常见 Python 函数接入模式

### 模式 1：纯数据处理（Pandas）

```python
@register_node("my-processor")
def execute_my_processor(params: dict, inputs: list[dict]) -> dict:
    df = _df_from_input(_first_input(inputs))
    # ...你的 Pandas 处理逻辑...
    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }
```

### 模式 2：调用外部 API

```python
@register_node("api-caller")
def execute_api_caller(params: dict, inputs: list[dict]) -> dict:
    import requests
    url = params.get("url", "")
    method = params.get("method", "GET")
    # ...调用 API...
    resp = requests.request(method, url)
    data = resp.json()
    if isinstance(data, list):
        df = pd.DataFrame(data)
    else:
        df = pd.DataFrame([data])
    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }
```

### 模式 3：机器学习推理

```python
@register_node("ml-predict")
def execute_ml_predict(params: dict, inputs: list[dict]) -> dict:
    import joblib
    model_path = params.get("modelPath", "")
    df = _df_from_input(_first_input(inputs))

    model = joblib.load(model_path)
    predictions = model.predict(df)

    df["prediction"] = predictions
    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }
```

### 模式 4：自定义 Python 函数

```python
@register_node("custom-function")
def execute_custom_function(params: dict, inputs: list[dict]) -> dict:
    """Run a user-defined Python expression on each row."""
    df = _df_from_input(_first_input(inputs))
    expression = params.get("expression", "")
    output_field = params.get("outputField", "result")

    if expression:
        df[output_field] = df.apply(
            lambda row: eval(expression, {"row": row, "__builtins__": {}}),
            axis=1
        )

    return {
        "output": df.to_dict(orient="records"),
        "preview": df.head(20).to_dict(orient="records"),
        "rowCount": len(df),
        "columns": list(df.columns),
    }
```

## 编译导出

当流程中包含 Compile Export 节点时，点击 "Compile to Python Script" 会：

1. 前端将所有节点和边发送到 `POST /api/compile`
2. 后端按拓扑排序遍历节点，为每个节点生成对应的 Python 代码
3. 返回一个可直接运行的 `.py` 脚本

如果你添加了自定义节点类型，需要在 `execute_compile_export` 函数中添加对应的代码生成逻辑。

## API 参考

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/execute/node` | POST | 执行单个节点 |
| `/api/execute/workflow` | POST | 执行整个流程 |
| `/api/execute/nodes` | GET | 列出所有已注册节点类型 |
| `/api/schema` | POST | 提取数据 Schema |
| `/api/compile` | POST | 编译流程为 Python 脚本 |
| `/api/compile/download` | POST | 下载编译后的脚本 |
| `/api/health` | GET | 健康检查 |

## Checklist：添加新节点的完整步骤

1. [ ] 后端：在 `node_executors.py` 中添加 `@register_node` 函数
2. [ ] 前端：在 `types.ts` 的 BlockEnum 中添加新类型
3. [ ] 前端：创建 `src/nodes/xxx-node.tsx` 节点组件
4. [ ] 前端：在 `src/nodes/index.tsx` 中注册到 nodeTypes switch
5. [ ] 前端：在 `src/panels/index.tsx` 中添加面板配置组件
6. [ ] 前端：在 `src/App.tsx` 的 TOOLBAR_ITEMS 中添加工具栏按钮
7. [ ] 后端（可选）：在 `execute_compile_export` 中添加代码生成逻辑

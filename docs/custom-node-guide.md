# 自定义 Node 制作指南

> **配套文档**: 如需将 Python pipeline 脚本自动拆解为平台节点，参见 [pipeline-to-nodes-skill.md](pipeline-to-nodes-skill.md)

本文档面向想在 Data Agent Flow 中添加自定义节点的用户和开发者。读完后，你应该可以完成以下事情：

- 新增一个后端 Python 执行节点。
- 让节点自动出现在左侧节点列表。
- 给节点配置输入参数、输入端口、输出端口。
- 在右侧属性面板编辑参数。
- 在画布上运行节点并看到结果。
- 根据需要添加自定义前端展示组件。
- 把自定义节点加入示例 workflow。

## 1. 先理解一个节点由什么组成

一个节点通常由三部分组成：

| 部分 | 位置 | 作用 |
| --- | --- | --- |
| 后端执行函数 | `backend/engine/*.py` | 真正执行数据处理逻辑 |
| 节点 Schema | `PortSchema` / `ParamSchema` / `NodeIOSchema` | 告诉前端节点名称、分类、参数、输入输出端口 |
| 前端展示 | `src/nodes/*` / `src/panels/*` | 展示节点卡片、右侧参数面板和执行结果 |

当前项目的重点设计是：**普通节点只要在后端注册 schema，就会自动出现在前端左侧工具栏，并使用通用节点卡片和通用参数面板。**

也就是说，最小路径通常只需要改后端。

## 2. 推荐目录约定

后端节点可以放在下面几类文件中：

| 类型 | 推荐文件 |
| --- | --- |
| Pandas 节点 | `backend/engine/nodes_pandas.py` |
| NumPy 节点 | `backend/engine/nodes_numpy.py` |
| Streamlit 风格展示节点 | `backend/engine/nodes_streamlit.py` |
| OpenAI 节点 | `backend/engine/nodes_openai.py` |
| Polars 节点 | `backend/engine/nodes_polars.py` |
| HuggingFace Datasets 节点 | `backend/engine/nodes_datasets.py` |
| 轻量通用节点 | `backend/engine/node_executors.py` |
| 你自己的新模块 | 例如 `backend/engine/nodes_custom.py` |

如果你新建了模块，例如 `nodes_custom.py`，必须在 `backend/main.py` 中 import 它，否则装饰器不会执行，节点也不会注册：

```python
# backend/main.py
import engine.nodes_custom
```

## 3. 最小可用示例：新增一个 Pandas 过滤节点

假设我们要添加一个节点：按某列是否包含关键词过滤数据。

### 3.1 添加后端执行函数

可以放到 `backend/engine/nodes_pandas.py`：

```python
@register_node(
    "custom-contains-filter",
    category="pandas",
    sub_category="Custom",
    label="Contains Filter",
    inputs=[
        PortSchema(
            name="data",
            data_type="dataframe",
            description="Input table records",
        ),
    ],
    outputs=[
        PortSchema(
            name="data",
            data_type="dataframe",
            description="Filtered table records",
        ),
    ],
    params=[
        ParamSchema(
            name="column",
            type="text",
            default="",
            description="Column to search",
        ),
        ParamSchema(
            name="keyword",
            type="text",
            default="",
            description="Text keyword",
        ),
        ParamSchema(
            name="caseSensitive",
            type="boolean",
            default=False,
            description="Whether matching is case-sensitive",
        ),
    ],
)
def execute_custom_contains_filter(params: dict, inputs: list[dict]) -> dict:
    inp = _first_input(inputs)
    df = _df_from_input(inp)

    column = params.get("column", "")
    keyword = params.get("keyword", "")
    case_sensitive = bool(params.get("caseSensitive", False))

    if not column:
        return {"output": [], "error": "Missing required param: column"}
    if column not in df.columns:
        return {"output": [], "error": f"Column not found: {column}"}
    if not keyword:
        return {
            "output": df.to_dict(orient="records"),
            "preview": df.head(20).to_dict(orient="records"),
            "rowCount": len(df),
            "columns": list(df.columns),
        }

    mask = df[column].astype(str).str.contains(
        str(keyword),
        case=case_sensitive,
        na=False,
    )
    result = df[mask]

    return {
        "output": result.to_dict(orient="records"),
        "preview": result.head(20).to_dict(orient="records"),
        "rowCount": len(result),
        "columns": list(result.columns),
    }
```

重启后端后，这个节点会自动通过 `/api/nodes/schema` 暴露给前端，并出现在左侧 `Pandas` 分类中。

### 3.2 为什么不用手动改前端？

左侧工具栏读取的是后端 schema：

```text
GET http://localhost:8000/api/nodes/schema
```

前端会把每个 schema 转成工具栏节点：

```ts
type: schema.node_type
label: schema.label
category: schema.category
```

右侧参数面板默认使用 `ParamSchema` 自动生成表单。所以只要你的 `params` 写对了，用户就可以直接编辑参数。

## 4. `@register_node` 参数详解

`register_node` 是最重要的入口。

```python
@register_node(
    node_type="your-node-id",
    category="pandas",
    sub_category="Custom",
    label="Your Node Label",
    inputs=[...],
    outputs=[...],
    params=[...],
)
def execute_your_node(params: dict, inputs: list[dict]) -> dict:
    ...
```

### 4.1 `node_type`

节点的唯一 ID，例如：

```python
"custom-contains-filter"
```

建议使用小写短横线命名：

```text
custom-my-node
pandas-clean-phone
streamlit-kpi-card
openai-my-classifier
```

不要和已有节点重复，否则后注册的会覆盖先注册的。

### 4.2 `category`

决定左侧工具栏里的分类颜色和分组。当前常用值：

| category | 说明 |
| --- | --- |
| `io` | 输入输出 |
| `pandas` | Pandas 数据处理 |
| `numpy` | NumPy |
| `streamlit` | 展示、图表、交互组件 |
| `openai` | OpenAI 调用 |
| `polars` | Polars 数据处理 |
| `datasets` | HuggingFace Datasets |
| `pipeline` | Pipeline / 组合能力 |

### 4.3 `sub_category`

用于进一步说明节点用途，例如：

```python
sub_category="Cleaning"
sub_category="Transform"
sub_category="Inspect"
sub_category="Output"
sub_category="Custom"
```

### 4.4 `label`

用户在左侧工具栏看到的名字：

```python
label="Contains Filter"
```

如果不传 `label`，系统会尝试使用函数 docstring 或 node_type。

## 5. 输入输出端口：`PortSchema`

`PortSchema` 描述一个输入或输出端口：

```python
PortSchema(
    name="data",
    data_type="dataframe",
    required_fields=["salary", "department"],
    description="Input employee table",
)
```

### 5.1 常用 data_type

| data_type | 含义 |
| --- | --- |
| `dataframe` | 列表记录或 Pandas DataFrame |
| `polars_df` | Polars DataFrame / LazyFrame 结果 |
| `dataset` | HuggingFace Dataset |
| `ndarray` | NumPy 数组 |
| `scalar` | 数字、字符串、布尔等标量 |
| `dict` | 字典对象 |
| `text` | 文本 |
| `image` | 图片 URL 或图片结果 |
| `audio` | 音频结果 |
| `embedding` | 向量 |
| `any` | 任意类型 |

连接校验在 `backend/engine/schemas.py` 的 `_COMPATIBILITY` 中定义。

### 5.2 required_fields

如果你的节点要求输入表中必须包含某些列，可以声明：

```python
inputs=[
    PortSchema(
        name="data",
        data_type="dataframe",
        required_fields=["salary", "dept"],
        description="Employee data",
    )
]
```

执行 workflow 时，系统会尽量检查上游输出是否缺少这些字段。

注意：这不是完整的数据验证系统，它主要用于提前发现明显的连接错误。节点内部仍然应该自己判断字段是否存在。

## 6. 参数表单：`ParamSchema`

`ParamSchema` 会自动生成右侧属性面板表单。

```python
ParamSchema(
    name="keyword",
    type="text",
    default="",
    description="Search keyword",
)
```

### 6.1 支持的参数类型

| type | 前端控件 |
| --- | --- |
| `text` | 单行输入框 |
| `textarea` | 多行输入框 |
| `number` | 数字输入框 |
| `select` | 下拉选择 |
| `boolean` | 复选框 |

### 6.2 select 示例

```python
ParamSchema(
    name="method",
    type="select",
    default="mean",
    options=["mean", "sum", "count", "min", "max"],
    description="Aggregation method",
)
```

### 6.3 参数命名建议

推荐前端和后端统一使用 camelCase：

```text
fileName
testSize
groupBy
aggColumn
randomState
```

当前后端有一层兼容逻辑 `normalize_node_params`，会自动把旧名字映射到新名字，例如：

| 旧参数 | 新参数 |
| --- | --- |
| `filepath` | `path` |
| `filename` | `fileName` |
| `file_name` | `fileName` |
| `repo_id` | `repoId` |
| `test_size` | `testSize` |
| `new_name` | `newName` |
| `x` | `xField` |
| `y` | `yField` |
| `value_key` | `valueField` |

如果你新增了常见别名，可以补充 `backend/engine/node_executors.py` 里的 `normalize_node_params`。

## 7. 执行函数的输入格式

执行函数签名固定是：

```python
def execute_your_node(params: dict, inputs: list[dict]) -> dict:
    ...
```

### 7.1 params

`params` 是节点配置，来自：

```ts
node.data.paramValues
```

执行前会被 `normalize_node_params` 合并到顶层，所以函数里可以直接读：

```python
column = params.get("column", "")
```

不要写成：

```python
column = params["paramValues"]["column"]
```

### 7.2 inputs

`inputs` 是上游节点输出列表。每个元素通常长这样：

```python
{
    "output": [...],
    "preview": [...],
    "rowCount": 10,
    "columns": ["a", "b"],
}
```

读取第一个输入：

```python
inp = _first_input(inputs)
```

转换为 Pandas DataFrame：

```python
df = _df_from_input(inp)
```

如果你要处理 Polars，可以参考 `backend/engine/nodes_polars.py` 里的 `_pl_from_input`。

## 8. 返回结果格式

后端返回值必须是 JSON 可序列化的 dict。

最少返回：

```python
return {"output": result}
```

推荐表格类节点返回：

```python
return {
    "output": df.to_dict(orient="records"),
    "preview": df.head(20).to_dict(orient="records"),
    "rowCount": len(df),
    "columns": list(df.columns),
}
```

错误返回：

```python
return {"output": [], "error": "Column not found: salary"}
```

不要直接抛异常给用户。虽然 executor 会兜底捕获异常，但主动返回清晰错误更友好。

### 8.1 图表返回格式

如果你想让前端渲染 ECharts 图表，返回：

```python
return {
    "output": records,
    "echartOption": {
        "xAxis": {"type": "category", "data": labels},
        "yAxis": {"type": "value"},
        "tooltip": {"trigger": "axis"},
        "series": [
            {"type": "bar", "data": values}
        ],
    },
}
```

前端通用节点会自动识别 `echartOption` 并渲染图表。

### 8.2 指标返回格式

Streamlit metric 风格可以返回：

```python
return {
    "output": {"label": "Revenue", "value": 12345, "delta": "+8%"},
    "metric": {"label": "Revenue", "value": 12345, "delta": "+8%"},
    "isMetric": True,
}
```

### 8.3 表格返回格式

```python
return {
    "output": records,
    "preview": records[:20],
    "rowCount": len(records),
    "columns": ["name", "salary"],
    "isTable": True,
}
```

### 8.4 Markdown 返回格式

```python
return {
    "output": markdown,
    "markdown": markdown,
}
```

### 8.5 下载按钮返回格式

下载按钮节点使用：

```python
return {
    "output": csv_text,
    "widget": {
        "type": "download_button",
        "label": "Download Report",
        "fileName": "report.csv",
        "mimeType": "text/csv",
    },
}
```

前端会自动把它渲染为按钮，点击后下载 `output` 内容。

## 9. 注册新模块

如果你创建 `backend/engine/nodes_custom.py`：

```python
from __future__ import annotations

from .schemas import PortSchema, ParamSchema
from .node_executors import register_node, _first_input, _df_from_input


@register_node(
    "custom-row-count",
    category="pandas",
    sub_category="Custom",
    label="Row Count",
    inputs=[PortSchema(name="data", data_type="dataframe", description="Input data")],
    outputs=[PortSchema(name="count", data_type="scalar", description="Number of rows")],
    params=[],
)
def execute_custom_row_count(params: dict, inputs: list[dict]) -> dict:
    df = _df_from_input(_first_input(inputs))
    return {
        "output": len(df),
        "metric": {"label": "Rows", "value": len(df), "delta": None},
        "isMetric": True,
    }
```

然后在 `backend/main.py` 加：

```python
import engine.nodes_custom
```

重启后端：

```powershell
cd C:\Users\acer\Desktop\effective_tools\data-agent-flow\backend
py -3 -m uvicorn main:app --reload --port 8000
```

打开：

```text
http://localhost:8000/api/nodes/schema
```

搜索 `custom-row-count`，能看到就说明注册成功。

## 10. 前端会自动做什么

### 10.1 自动出现在左侧工具栏

左侧工具栏来自后端 schema。只要 schema 中有：

```python
category="pandas"
label="Row Count"
```

它就会出现在对应分类下。

### 10.2 自动生成右侧参数面板

`ParamSchema` 会变成表单。

例如：

```python
ParamSchema(name="topN", type="number", default=10, description="Top N rows")
```

右侧会出现一个数字输入框。

### 10.3 自动使用通用节点卡片

没有专属 React 组件时，`src/nodes/generic-nodes.tsx` 会负责显示：

- 分类标签。
- 节点描述。
- 错误原因。
- 表格行数。
- 指标。
- Markdown。
- ECharts 图表。
- 下载按钮。
- 输出字段 key。

## 11. 什么时候需要写自定义前端组件

大多数数据处理节点不需要写前端组件。

以下情况才建议写：

- 节点卡片需要特殊布局。
- 节点结果需要复杂交互。
- 需要展示图片、音频、地图、复杂控件。
- 参数面板需要动态字段选择、级联选择、按钮组。
- 需要和 React Flow 的选择、拖拽、子图能力深度交互。

## 12. 添加自定义节点卡片

新建：

```text
src/nodes/custom-row-count-node.tsx
```

示例：

```tsx
import { memo } from 'react'
import type { FC } from 'react'
import type { NodeProps } from '../types'
import BaseNode from './base-node'

const CustomRowCountInner: FC<{ data: NodeProps['data'] }> = ({ data }) => {
  const result = data._result as any

  return (
    <div className="flex flex-col gap-2">
      <div className="text-[0.6rem] text-text-tertiary">Custom Metric</div>
      {result?.isMetric ? (
        <div className="text-lg font-bold text-text-primary">
          {result.metric.value}
        </div>
      ) : (
        <div className="text-[0.6rem] text-text-tertiary">
          Run this node to calculate rows
        </div>
      )}
    </div>
  )
}

const CustomRowCountNode: FC<NodeProps> = ({ id, data }) => {
  return (
    <BaseNode id={id} data={data}>
      <CustomRowCountInner data={data} />
    </BaseNode>
  )
}

export default memo(CustomRowCountNode)
```

然后在 `src/nodes/index.tsx` 注册：

```tsx
import CustomRowCountNode from './custom-row-count-node'

const IO_NODES: Record<string, ComponentType<NodeProps>> = {
  // existing...
  'custom-row-count': CustomRowCountNode,
}
```

虽然变量名叫 `IO_NODES`，它本质上是“特殊节点组件映射表”，不是只能放 IO 节点。

## 13. 添加自定义右侧面板

普通参数不需要写面板；`ParamSchema` 会自动生成。

如果你需要复杂面板，可以在 `src/panels/index.tsx` 注册：

```tsx
registerPanel('custom-row-count', createGenericPanel([
  {
    name: 'label',
    type: 'text',
    default: 'Rows',
    options: [],
    description: 'Metric label',
  },
]))
```

如果 `createGenericPanel` 不够用，可以写完整组件：

```tsx
function CustomRowCountPanel({ id, data }: { id: string; data: any }) {
  const updateNode = useFlowStore(s => s.updateNode)
  const pv = data.paramValues || {}

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <label style={{ fontSize: 11, color: '#94a3b8' }}>Label</label>
      <input
        value={pv.label || ''}
        onChange={e => updateNode(id, (node: any) => {
          if (!node.data.paramValues)
            node.data.paramValues = {}
          node.data.paramValues.label = e.target.value
        })}
      />
    </div>
  )
}

registerPanel('custom-row-count', CustomRowCountPanel)
```

## 14. 添加到 TypeScript `BlockEnum` 是否必要

不一定。

如果节点完全来自后端 schema，并使用通用节点，通常不需要改 `src/types.ts`。

建议在以下情况加入 `BlockEnum`：

- 前端代码里需要直接引用这个类型。
- 你要写专属 React 节点组件。
- 你要在示例、固定逻辑、特殊分支中判断该节点。

添加方式：

```ts
export enum BlockEnum {
  // existing...
  CustomRowCount = 'custom-row-count',
}
```

## 15. 添加中文标签

左侧显示优先级通常是：

1. `src/App.tsx` 中 `NODE_LABELS[node_type]`。
2. 后端 schema 的 `label`。
3. `node_type`。

如果你希望显示中文，可以选择两种方式。

方式一：后端 label 直接写中文：

```python
label="行数统计"
```

方式二：前端 `NODE_LABELS` 加映射：

```ts
const NODE_LABELS: Record<string, string> = {
  // existing...
  'custom-row-count': '行数统计',
}
```

推荐方式一，更简单。

## 16. 添加到示例 workflow

workflow JSON 的节点结构大致如下：

```json
{
  "id": "n-custom-1",
  "type": "custom",
  "position": { "x": 500, "y": 200 },
  "data": {
    "title": "行数统计",
    "type": "custom-row-count",
    "_status": "idle",
    "paramValues": {
      "label": "Rows"
    },
    "selected": false
  }
}
```

边结构：

```json
{
  "id": "e1-custom",
  "source": "n1",
  "target": "n-custom-1",
  "sourceHandle": "source",
  "targetHandle": "target",
  "type": "custom",
  "data": {
    "sourceType": "data-reader",
    "targetType": "custom-row-count"
  }
}
```

注意：

- `data.type` 必须等于你的 `node_type`。
- 参数放在 `data.paramValues`。
- `source` / `target` 必须是节点 ID。
- 示例中如果使用文件路径，最好保证项目里有对应文件，或者在 `backend/routers/examples.py` 中为示例补充内联数据。

## 17. 本地测试方式

### 17.1 看 schema 是否注册成功

```powershell
Invoke-RestMethod http://localhost:8000/api/nodes/schema
```

或者浏览器打开：

```text
http://localhost:8000/api/nodes/schema
```

### 17.2 单独执行节点

```powershell
$body = @{
  nodeType = "custom-row-count"
  params = @{}
  inputs = @(
    @{
      output = @(
        @{ name = "Alice"; salary = 100 }
        @{ name = "Bob"; salary = 200 }
      )
    }
  )
} | ConvertTo-Json -Depth 10

Invoke-RestMethod `
  -Uri http://localhost:8000/api/execute/node `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

### 17.3 执行整个 workflow

```powershell
$workflow = Get-Content examples\workflows\sales-dashboard.json -Raw | ConvertFrom-Json
$body = @{
  nodes = $workflow.nodes
  edges = $workflow.edges
} | ConvertTo-Json -Depth 100

Invoke-RestMethod `
  -Uri http://localhost:8000/api/execute/workflow `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

### 17.4 前端验证

1. 启动后端。
2. 启动前端。
3. 打开 `http://localhost:5173`。
4. 左侧找到你的节点。
5. 拖入画布。
6. 连接输入。
7. 右侧配置参数。
8. 点击运行。

## 18. JSON 安全和返回值注意事项

API 返回必须能被 JSON 序列化。

不要直接返回：

- Pandas DataFrame。
- NumPy ndarray。
- NumPy scalar。
- NaN / Infinity。
- 文件句柄。
- bytes。
- 自定义 Python 对象。

推荐转换：

```python
df.to_dict(orient="records")
array.tolist()
float(value)
str(path)
```

项目在 `backend/routers/execute.py` 有 `_json_safe` 兜底，会把部分 NaN / NumPy 类型转换掉，但不要依赖它处理所有复杂对象。

## 19. 常见坑

### 19.1 节点没有出现在左侧

检查：

- 后端是否重启。
- 新模块是否在 `backend/main.py` import。
- `@register_node` 是否真的执行。
- `node_type` 是否重复。
- `/api/nodes/schema` 是否能看到该节点。

### 19.2 右侧没有参数

检查：

- `register_node(..., params=[...])` 是否传了 `ParamSchema`。
- 参数是否写成了合法类型：`text`、`textarea`、`number`、`select`、`boolean`。
- 前端是否刷新了 schema。必要时刷新页面。

### 19.3 参数读不到

执行函数里应该读：

```python
params.get("column")
```

不要读：

```python
params.get("paramValues", {}).get("column")
```

因为执行器已经把 `paramValues` 展开到顶层。

### 19.4 运行后页面刷新

不要把运行时输出文件写到 Vite 监听的项目目录。示例输出现在推荐写到系统临时目录。

如果你新增导出节点，建议输出到：

```python
import tempfile
from pathlib import Path

output_dir = Path(tempfile.gettempdir()) / "data-agent-flow-generated"
output_dir.mkdir(parents=True, exist_ok=True)
```

### 19.5 下载按钮下载的是路径文本

下载按钮需要拿到文件内容，而不是 `"Saved to xxx.csv"`。

推荐 CSV 导出节点返回：

```python
return {
    "output": csv_text,
    "filePath": path,
    "savedMessage": f"Saved to {path}",
    "rowCount": len(df),
}
```

下载按钮节点会把 `output` 作为下载内容。

### 19.6 ECharts 显示 JSON，不显示图表

确认返回字段是：

```python
"echartOption": {...}
```

不是：

```python
"chart": {...}
"option": {...}
```

### 19.7 OpenAI 节点报 API key 错误

这是正常的真实错误。需要设置环境变量：

```powershell
$env:OPENAI_API_KEY="你的 key"
```

或者在节点参数中传 `apiKey`。

## 20. 完整示例：Top N 聚合节点

下面是一个更完整的例子：按分组字段聚合数值列，并取 Top N。

```python
@register_node(
    "custom-topn-agg",
    category="pandas",
    sub_category="Custom",
    label="Top N Aggregation",
    inputs=[
        PortSchema(
            name="data",
            data_type="dataframe",
            description="Input records",
        ),
    ],
    outputs=[
        PortSchema(
            name="data",
            data_type="dataframe",
            description="Aggregated top N records",
        ),
    ],
    params=[
        ParamSchema(name="groupBy", type="text", default="department", description="Group column"),
        ParamSchema(name="valueColumn", type="text", default="salary", description="Numeric value column"),
        ParamSchema(name="method", type="select", default="sum", options=["sum", "mean", "count", "max", "min"], description="Aggregation method"),
        ParamSchema(name="topN", type="number", default=10, description="Number of rows"),
    ],
)
def execute_custom_topn_agg(params: dict, inputs: list[dict]) -> dict:
    df = _df_from_input(_first_input(inputs))

    group_by = params.get("groupBy", "")
    value_column = params.get("valueColumn", "")
    method = params.get("method", "sum")
    top_n = int(params.get("topN", 10))

    if df.empty:
        return {"output": [], "preview": [], "rowCount": 0, "columns": []}
    if group_by not in df.columns:
        return {"output": [], "error": f"Group column not found: {group_by}"}
    if method != "count" and value_column not in df.columns:
        return {"output": [], "error": f"Value column not found: {value_column}"}

    if method == "count":
        result = df.groupby(group_by).size().reset_index(name="count")
        sort_col = "count"
    else:
        numeric = df.copy()
        numeric[value_column] = pd.to_numeric(numeric[value_column], errors="coerce")
        result = numeric.groupby(group_by)[value_column].agg(method).reset_index()
        sort_col = value_column

    result = result.sort_values(sort_col, ascending=False).head(top_n)

    return {
        "output": result.to_dict(orient="records"),
        "preview": result.head(20).to_dict(orient="records"),
        "rowCount": len(result),
        "columns": list(result.columns),
    }
```

## 21. 开发 checklist

添加节点时建议按这个顺序检查：

- 节点 ID 使用小写短横线。
- `@register_node` 有 `category`、`label`、`inputs`、`outputs`、`params`。
- 执行函数签名是 `params: dict, inputs: list[dict]`。
- 参数从 `params.get(...)` 读取。
- 输入用 `_first_input` / `_df_from_input` 处理。
- 返回值包含 `output`。
- 表格结果包含 `preview`、`rowCount`、`columns`。
- 错误返回 `{"output": [], "error": "..."}`。
- 新模块已在 `backend/main.py` import。
- 重启后端。
- `/api/nodes/schema` 能看到节点。
- `/api/execute/node` 可以单独执行。
- 前端左侧能看到节点。
- 连接到上游后 workflow 能正常运行。

## 22. 建议的节点设计原则

- 节点应该只做一件清晰的事情。
- 参数名尽量稳定，不要频繁改名。
- 错误原因要对用户友好。
- 输入为空时尽量返回空结果，而不是崩溃。
- 输出尽量带 `preview`，方便前端快速展示。
- 文件写入不要写到前端监听目录。
- 外部 API 错误不要伪装成功，应该显示真实原因。
- 示例 workflow 应该补齐本地数据，但不要替换真实外部节点。


# 架构设计

## 目录结构

```
data-agent-flow/
├── index.html                  # Vite 入口 HTML
├── package.json                # 前端依赖
├── vite.config.ts              # Vite 配置
├── tsconfig.json               # TypeScript 配置
├── start.bat                   # Windows 一键启动
├── start.sh                    # Linux/Mac 一键启动
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── requirements.txt        # Python 依赖
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── executor.py         # 工作流执行引擎（拓扑排序 + 顺序执行）
│   │   └── node_executors.py   # 节点执行函数注册表（@register_node）
│   └── routers/
│       ├── __init__.py
│       ├── execute.py          # /api/execute/* 路由
│       ├── schema.py           # /api/schema 路由
│       └── compile.py          # /api/compile 路由
├── src/
│   ├── main.tsx                # React 挂载点
│   ├── App.tsx                 # 根组件：工具栏 + 画布 + 面板 + Run 按钮
│   ├── index.css               # Tailwind + 主题 CSS 变量
│   ├── style.css               # 画布动画样式
│   ├── types.ts                # BlockEnum, NodeStatus, Node, Edge 类型
│   ├── constants.ts            # 常量
│   ├── lib/
│   │   └── cn.ts               # clsx + tailwind-merge
│   ├── utils/
│   │   └── index.ts            # genId, getKeyboardKeyNameBySystem
│   ├── store/
│   │   └── index.ts            # Zustand 全局状态 + 执行引擎 API 调用
│   ├── custom-edge.tsx         # 自定义 Bezier 曲线边
│   ├── custom-connection-line.tsx  # 拖拽连线临时线
│   ├── nodes/
│   │   ├── index.tsx           # nodeTypes 注册 + BlockEnum 分发
│   │   ├── base-node.tsx       # 节点包装器（选中边框 + Handle + 状态指示器）
│   │   ├── data-reader-node.tsx
│   │   ├── json-viewer-node.tsx
│   │   ├── data-viz-node.tsx
│   │   ├── schema-extractor-node.tsx
│   │   ├── data-transform-node.tsx
│   │   ├── sub-flow-node.tsx
│   │   └── compile-export-node.tsx
│   └── panels/
│       └── index.tsx           # 右侧属性面板（7 种节点配置 + 结果展示 + ECharts）
└── docs/
```

## 核心模块

### 1. 后端执行引擎

**节点注册表**（`backend/engine/node_executors.py`）：

```
@register_node("data-reader")     → execute_data_reader()
@register_node("json-viewer")     → execute_json_viewer()
@register_node("data-viz")        → execute_data_viz()
@register_node("schema-extractor") → execute_schema_extractor()
@register_node("data-transform")  → execute_data_transform()
@register_node("sub-flow")        → execute_sub_flow()
@register_node("compile-export")  → execute_compile_export()
```

**工作流执行器**（`backend/engine/executor.py`）：

1. 构建邻接表，计算入度
2. Kahn 算法拓扑排序
3. 按序执行每个节点，收集上游输出作为下游输入
4. 返回所有节点的执行结果

### 2. 前端状态管理

`src/store/index.ts` — Zustand Store：

```
FlowState
├── nodes / edges / viewport / selectedNodeId
├── isRunning                    # 工作流是否正在执行
├── 节点/边 CRUD 操作
├── runWorkflow()                # 调用 POST /api/execute/workflow
├── runSingleNode()              # 调用 POST /api/execute/node
├── setNodeStatus() / setNodeResult()
```

### 3. 节点系统

**BaseNode 包装器**：选中边框 + Handle + 标题 + 状态指示器（Running/Succeeded/Failed）

**节点类型分发**：ReactFlow 根据 `node.type='custom'` → switch `data.type` → 具体组件

### 4. 数据流

```
用户点击 "Run All"
  → store.runWorkflow()
  → POST /api/execute/workflow { nodes, edges }
  → 后端拓扑排序 → 逐节点执行
  → 返回 { results: { nodeId: output } }
  → 前端更新每个节点的 _status 和 _result
  → 节点组件重渲染，展示结果/图表
```

```
用户点击 "Run This Node"
  → store.runSingleNode(nodeId)
  → 收集上游 _result 作为 inputs
  → POST /api/execute/node { nodeType, params, inputs }
  → 后端执行单个节点
  → 前端更新该节点 _status 和 _result
```

### 5. 编译导出

```
用户点击 "Compile to Python Script"
  → POST /api/compile { nodes, edges }
  → 后端遍历拓扑排序，为每个节点生成对应 Python 代码
  → 返回完整 .py 脚本
  → 前端展示 + 提供下载按钮
```

编译后的脚本可独立运行，无需前端 UI，效率更高。

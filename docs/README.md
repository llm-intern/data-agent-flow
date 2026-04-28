# Data Agent Flow

基于 React Flow 的数据 Agent 流图编排平台，前后端全栈可运行。

## 项目简介

Data Agent Flow 是一个可视化的数据处理流水线编排平台：

- **无限画布**：基于 React Flow 的节点拖拽、缩放、平移
- **7 种内置节点**：数据读取、JSON 查看、数据可视化、Schema 提取、数据变换、子流程、编译导出
- **Python 后端执行**：FastAPI + Pandas，真实执行数据处理逻辑
- **编译导出**：将可视化流程编译为独立 Python 脚本，脱离 UI 运行
- **ECharts 可视化**：支持 Bar/Line/Pie/Scatter 图表，字段选择交互

## 技术栈

### 前端
| 技术 | 用途 |
|------|------|
| React 19 + TypeScript | UI 框架 |
| React Flow 11 | 流图画布引擎 |
| Zustand 5 + Immer | 全局状态管理 |
| ECharts 5 | 数据可视化 |
| Tailwind CSS 4 | 样式系统 |
| Vite 6 | 构建工具 |

### 后端
| 技术 | 用途 |
|------|------|
| FastAPI | API 服务 |
| Pandas | 数据处理引擎 |
| Uvicorn | ASGI 服务器 |

## 内置节点类型

| 节点 | 类型 ID | 说明 |
|------|---------|------|
| Data Reader | `data-reader` | 读取 JSON/CSV/Excel 数据或内联 JSON |
| JSON Viewer | `json-viewer` | 以 JSON 树/表格形式查看数据 |
| Data Viz | `data-viz` | ECharts 图表可视化，支持字段选择 |
| Schema Extractor | `schema-extractor` | 提取数据 Schema（列名、类型、空值、唯一值） |
| Data Transform | `data-transform` | 数据变换：删列/重命名/过滤/修改值/填充空值/类型转换 |
| Sub-flow | `sub-flow` | 子流程：嵌套执行多个步骤 |
| Compile Export | `compile-export` | 将流程编译为独立 Python 脚本 |

## 快速开始

### 启动

**方式一：一键启动（推荐）**

Windows 双击 `start.bat`，或在 Git Bash 中：
```bash
bash start.sh
```

**方式二：分别启动**

```bash
# 终端 1：启动后端
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000

# 终端 2：启动前端
npm install
npm run dev
```

### 访问

- 前端画布：http://localhost:5173
- 后端 API 文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/health

## 文档索引

- [架构设计](./architecture.md) — 项目结构、核心模块、数据流
- [快速开始](./getting-started.md) — 环境要求、安装、启动、验证
- [Python 集成指南](./python-integration.md) — 如何将 Python 函数接入流程节点
- [扩展指南](./extension-guide.md) — 如何添加新节点类型

## 新增文档

- [自定义 Node 制作指南](./custom-node-guide.md) - 详细说明如何添加后端执行函数、参数面板、前端展示、示例 workflow 与调试方法。

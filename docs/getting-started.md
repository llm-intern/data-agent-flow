# 快速开始

## 环境要求

| 工具 | 最低版本 |
|------|----------|
| Node.js | 18+ |
| Python | 3.10+ |
| pip | 最新 |

## 安装

### 前端

```bash
cd data-agent-flow
npm install
```

### 后端

```bash
cd data-agent-flow/backend
pip install -r requirements.txt
```

## 启动

### 方式一：一键启动

Windows 双击 `start.bat`，或 Git Bash 中运行 `bash start.sh`。

### 方式二：分别启动

**终端 1 — 后端：**
```bash
cd backend
python -m uvicorn main:app --reload --port 8000
```

**终端 2 — 前端：**
```bash
npm run dev
```

### 访问地址

| 服务 | URL |
|------|-----|
| 前端画布 | http://localhost:5173 |
| 后端 API 文档 | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/api/health |

## 功能验证

启动后在浏览器中验证以下功能：

### 画布基础
- [ ] 页面加载后显示 4 个预置节点（Sample Data → Get Schema / JSON View / Age Chart）
- [ ] 拖拽节点移动位置
- [ ] 滚轮缩放，拖拽平移
- [ ] 点击节点选中，右侧面板显示配置

### 节点执行
- [ ] 点击左侧 "Run All" 按钮
- [ ] 节点依次显示 Running → Done 状态
- [ ] Data Reader 节点显示数据预览
- [ ] Schema Extractor 节点显示列信息表
- [ ] JSON Viewer 节点显示 JSON 输出
- [ ] Data Viz 节点显示 ECharts 图表（需先配置 x/y 字段）

### 单节点执行
- [ ] 选中 Data Reader 节点，点击面板中的 "Run This Node"
- [ ] 节点状态变为 Succeeded，显示数据预览
- [ ] 选中下游节点，点击 "Run This Node"，使用上游结果作为输入

### 数据变换
- [ ] 添加 Transform 节点，连接到 Data Reader
- [ ] 在面板中添加 Filter/Drop Column 等操作
- [ ] 运行后查看变换结果

### 编译导出
- [ ] 添加 Compile Export 节点
- [ ] 点击 "Compile to Python Script"
- [ ] 查看生成的 Python 代码
- [ ] 点击 "Download .py" 下载脚本
- [ ] 在终端中运行下载的脚本验证

## 常见问题

### Q: 前端启动后节点无法执行

确保后端已启动在 http://localhost:8000。检查后端健康状态：

```bash
curl http://localhost:8000/api/health
# 应返回 {"status":"ok"}
```

### Q: ECharts 图表不显示

确保已运行 Data Reader 节点，且 Data Viz 节点已配置 x/y 字段。图表需要上游数据才能渲染。

### Q: 编译后的脚本运行报错

编译脚本依赖 `pandas`，确保运行环境已安装：

```bash
pip install pandas
```

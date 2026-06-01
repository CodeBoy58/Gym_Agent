[English](./README_EN.md) | 简体中文

# Gym_Agent

本项目是一个基于 LangGraph 图编排框架构建的多任务 LLM 智能体系统。

系统采用 StateGraph 构建顶层路由图，通过关键词规则实现用户意图识别与任务分流，并调度不同子工作流执行任务，形成“路由层 + 执行层”的两级图结构。

项目集成了联网搜索、3D 动作分析、饮食推荐以及 RAG 知识问答等功能模块，同时结合自实现 MCP Client 与 Milvus 向量数据库，实现外部工具调用与知识检索增强生成（RAG）能力。

---

# ⚙️ 环境配置

运行项目前，请在 `1.5.1` 目录下创建 `config` 文件夹，并在其中创建 `.env` 文件。

目录结构如下：

```text
1.5.1/
├── config/
│   └── .env
├── ...
```

在 `.env` 文件中添加以下内容：

```env
# .env file

LLM_API_KEY=""
LLM_MODEL_ID=""
LLM_BASE_URL=""
TAVILY_API_KEY=""

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

## 配置说明

请将双引号中的内容替换为自己的配置：

| 变量               | 说明                |
| ---------------- | ----------------- |
| `LLM_API_KEY`    | 大模型 API Key       |
| `LLM_MODEL_ID`   | 模型名称或模型 ID        |
| `LLM_BASE_URL`   | 模型接口地址            |
| `TAVILY_API_KEY` | Tavily 搜索 API Key |

示例：

```env
LLM_API_KEY="your_api_key"
LLM_MODEL_ID="gpt-4o-mini"
LLM_BASE_URL="https://api.example.com/v1"
TAVILY_API_KEY="your_tavily_key"
```

---

# 🗄️ Milvus 配置

本项目使用 Milvus 作为向量数据库，用于实现 RAG（检索增强生成）功能。

运行项目前，请确保 Milvus 服务已经启动。

例如：

```bash
docker start milvus-etcd milvus-minio milvus-standalone
```

可通过以下命令查看运行状态：

```bash
docker ps
```

项目默认连接配置如下：

```text
Host: localhost
Port: 19530
Collection: rag_collection
```

---

# 🧠 Embedding Model 配置

本项目使用本地 Embedding Model 配合 Milvus 实现 RAG 检索。

## 第一步：下载模型

推荐模型：

```text
BAAI/bge-base-zh-v1.5
```

下载完成后，将目录重命名为：

```text
bge_model
```

## 第二步：放置模型

项目目录结构如下：

```text
Gym_Agent/
├── bge_model/
│   ├── config.json
│   ├── tokenizer.json
│   ├── modules.json
│   ├── model.safetensors
│   └── ...
├── 1.5.1/
│   ├── config/
│   ├── agents/
│   ├── tools/
│   └── ...
├── README.md
└── .gitignore
```

---

# 📚 首次构建知识库

首次使用 RAG 功能时，需要先构建向量知识库。

在 `milvus_retriever.py` 中取消以下代码注释：

```python
if self.collection.num_entities == 0:
    print("[RAG] empty collection, building index...")
    self.build_index()
```

启动项目并完成建库后，再将该代码重新注释即可。

---

# 🍱 MCP 配置

本项目使用本地 MCP Server，因此需要先安装 Node.js 环境。

安装完成后，可通过以下命令验证：

```bash
node -v
npm -v
```

项目通过以下方式启动 MCP Server：

```python
SimpleMCPClient("npx -y howtocook-mcp")
```

首次运行时，`npx` 会自动下载所需 MCP 服务，无需额外配置。

🙏 致谢

本项目的饮食推荐功能基于以下开源项目：

- @worryzyy/howtocook-mcp：提供 MCP（Model Context Protocol）服务实现
- Anduin2017/HowToCook：提供菜谱与膳食规划数据来源

感谢原作者的开源贡献。

---

# 🚀 启动项目

安装依赖：

```bash
pip install -r requirements.txt
```

运行项目：

```bash
python main.py
```

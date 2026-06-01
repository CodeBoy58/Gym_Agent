English | [简体中文](./README.md)

# Gym_Agent

Gym_Agent is a multi-task LLM agent system built on the LangGraph orchestration framework.

The system uses StateGraph as the top-level routing graph to identify user intents through keyword-based routing and dispatch requests to different workflows, forming a two-layer architecture consisting of a routing layer and an execution layer.

The project integrates web search, 3D motion analysis, meal recommendation, and RAG-based knowledge question answering. It also combines a self-implemented MCP Client with the Milvus vector database to support external tool invocation and Retrieval-Augmented Generation (RAG).

---

# ⚙️ Environment Configuration

Before running the project, create a `config` folder inside the `1.5.1` directory and add a `.env` file.

Directory structure:

```text
1.5.1/
├── config/
│   └── .env
├── ...
```

Add the following content to the `.env` file:

```env
# .env file

LLM_API_KEY=""
LLM_MODEL_ID=""
LLM_BASE_URL=""
TAVILY_API_KEY=""

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

## Configuration Description

Replace the values inside the quotation marks with your own credentials:

| Variable         | Description                   |
| ---------------- | ----------------------------- |
| `LLM_API_KEY`    | API key for your LLM provider |
| `LLM_MODEL_ID`   | Model name or model ID        |
| `LLM_BASE_URL`   | LLM API endpoint              |
| `TAVILY_API_KEY` | Tavily Search API key         |

Example:

```env
LLM_API_KEY="your_api_key"
LLM_MODEL_ID="gpt-4o-mini"
LLM_BASE_URL="https://api.example.com/v1"
TAVILY_API_KEY="your_tavily_key"
```

---

# 🗄️ Milvus Configuration

This project uses Milvus as the vector database for Retrieval-Augmented Generation (RAG).

Before running the project, make sure the Milvus service is running.

For example:

```bash
docker start milvus-etcd milvus-minio milvus-standalone
```

Check the service status:

```bash
docker ps
```

Default connection configuration:

```text
Host: localhost
Port: 19530
Collection: rag_collection
```

---

# 🧠 Embedding Model Configuration

This project uses a local embedding model together with Milvus for RAG retrieval.

## Step 1: Download the Model

Recommended model:

```text
BAAI/bge-base-zh-v1.5
```

After downloading, rename the folder to:

```text
bge_model
```

## Step 2: Place the Model

Expected project structure:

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
├── README_EN.md
└── .gitignore
```

Notes:

* The folder name must be exactly `bge_model`
* It must be placed at the same level as `1.5.1`
* Do not place it inside the `1.5.1` directory

---

# 📚 Initial Knowledge Base Construction

Before using the RAG functionality for the first time, the vector knowledge base must be built.

Uncomment the following code in `milvus_retriever.py`:

```python
if self.collection.num_entities == 0:
    print("[RAG] empty collection, building index...")
    self.build_index()
```

Run the project once to build the knowledge base, then comment the code again after the indexing process is completed.

---

# 🍱 MCP Configuration

This project uses a local MCP Server, so Node.js must be installed beforehand.

Verify the installation:

```bash
node -v
npm -v
```

The MCP Server is started through:

```python
SimpleMCPClient("npx -y howtocook-mcp")
```

During the first execution, `npx` automatically downloads and starts the required MCP service without additional configuration.

## Acknowledgements

The meal recommendation functionality is based on the following open-source projects:

* `@worryzyy/howtocook-mcp` — MCP (Model Context Protocol) server implementation
* `Anduin2017/HowToCook` — Recipe and meal-planning data source

Special thanks to the authors for their contributions to the open-source community.

---

# 🚀 Run the Project

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the project:

```bash
python main.py
```

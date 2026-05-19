本项目是一个基于大语言模型的 Agent 应用实践项目，主要围绕 RAG 问答、多轮对话、工具调用和运维诊断流程进行设计与实现。项目后端使用 FastAPI 构建接口服务，结合 LangChain、LangGraph 完成 Agent 流程编排，并使用 Milvus 作为向量数据库实现文档检索增强。

该项目主要用于学习和实践智能 Agent 系统的完整开发流程，包括大模型接入、知识库构建、向量检索、流式输出、工具调用、状态图编排以及简单的 Web 交互界面。

## 项目背景

在学习大模型应用开发和 Agent 系统设计的过程中，实现一个相对完整的后端项目，而不是只停留在单接口调用或简单聊天 Demo。因此本项目以“知识库问答 + Agent 工具调用 + 运维诊断流程”为主要场景，尝试将 RAG、MCP 工具接入和 Plan-Execute-Replan 思路结合起来。

项目重点关注以下几个方面：

- 如何将大模型能力封装为稳定的后端服务
- 如何实现基于文档的 RAG 问答流程
- 如何通过 LangGraph 组织 Agent 的执行状态
- 如何让 Agent 根据任务进行计划、执行和重新规划
- 如何通过 MCP 接入外部工具，例如日志查询和监控数据查询
- 如何实现支持流式输出的 API 和前端交互

## 主要功能

### 多轮对话

项目支持基础的多轮问答能力，并提供普通返回和流式返回两种方式。流式输出使用 SSE 实现，前端可以实时展示模型生成内容。

### RAG 文档问答

支持上传 Markdown 文档，并对文档进行切分、向量化和索引存储。用户提问时，系统会先从 Milvus 中检索相关文档片段，再将检索结果作为上下文交给大模型生成回答。

RAG 流程主要包括：

1. 文档上传
2. 文档切分
3. 向量化处理
4. 写入 Milvus
5. 用户问题向量检索
6. 构造 Prompt
7. 调用大模型生成回答

### Agent 运维诊断流程

项目中实现了一个简单的 AIOps Agent，用于模拟运维故障诊断流程。整体思路参考 Plan-Execute-Replan 模式：

1. Planner 根据当前任务制定诊断计划
2. Executor 按步骤执行，并调用对应工具
3. Replanner 根据执行结果判断是否继续、调整计划或结束
4. 最终生成诊断结果和处理建议

该部分主要用于练习 Agent 状态管理、工具调用和任务拆解能力。

### MCP 工具接入

项目通过 MCP 协议接入了外部工具服务，主要包括：

- 日志查询工具
- 监控数据查询工具

Agent 在执行诊断任务时，可以根据当前步骤选择调用对应工具，从而模拟真实场景中的“观察数据、分析问题、给出结论”的过程。

### Web 页面

项目提供了一个简单的 Web 页面，用于测试普通问答、流式对话和运维诊断功能。前端使用静态 HTML、CSS 和 JavaScript 实现，主要用于演示接口调用效果。

## 技术栈

后端框架：

- FastAPI
- Uvicorn
- Pydantic

大模型与 Agent 框架：

- LangChain
- LangGraph
- DashScope / 通义千问

向量检索：

- Milvus
- 文档切分
- Embedding 向量化

工具调用：

- MCP
- 自定义 MCP Server

前端：

- HTML
- CSS
- JavaScript
- SSE 流式输出

工程化：

- uv / pip
- Docker Compose
- Makefile
- Loguru

## 项目结构

```text
super_biz_agent_py/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   │   ├── chat.py
│   │   ├── aiops.py
│   │   ├── file.py
│   │   └── health.py
│   ├── services/
│   │   ├── rag_agent_service.py
│   │   ├── aiops_service.py
│   │   ├── vector_store_manager.py
│   │   ├── vector_embedding_service.py
│   │   ├── vector_index_service.py
│   │   ├── vector_search_service.py
│   │   └── document_splitter_service.py
│   ├── agent/
│   │   ├── mcp_client.py
│   │   └── aiops/
│   │       ├── planner.py
│   │       ├── executor.py
│   │       ├── replanner.py
│   │       ├── state.py
│   │       └── utils.py
│   ├── models/
│   │   ├── aiops.py
│   │   ├── document.py
│   │   ├── request.py
│   │   └── response.py
│   ├── tools/
│   │   ├── knowledge_tool.py
│   │   └── time_tool.py
│   ├── core/
│   │   ├── llm_factory.py
│   │   └── milvus_client.py
│   └── utils/
│       └── logger.py
├── static/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── mcp_servers/
│   ├── cls_server.py
│   ├── monitor_server.py
│   └── README.md
├── aiops-docs/
├── logs/
├── uploads/
├── volumes/
├── vector-database.yml
├── pyproject.toml
├── uv.lock
├── Makefile
├── start-windows.bat
├── stop-windows.bat
└── README.md
```

## 环境要求

- Python 3.10+
- Docker / Docker Desktop
- Milvus
- DashScope API Key





### 1. 创建虚拟环境

使用 uv：

```bash
pip install uv
uv venv
source .venv/bin/activate
uv pip install -e .
```

Windows PowerShell：

```powershell
pip install uv
uv venv
.venv\Scripts\activate
uv pip install -e .
```

也可以使用 pip：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Windows PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

### 2. 启动 Milvus

```bash
docker compose -f vector-database.yml up -d
```

### 3. 启动 MCP 服务

日志查询服务：

```bash
python mcp_servers/cls_server.py
```

监控数据服务：

```bash
python mcp_servers/monitor_server.py
```

### 4. 启动 FastAPI 服务

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 9900
```

启动后可以访问：

```text
http://localhost:9900
```

接口文档地址：

```text
http://localhost:9900/docs
```
## RAG 实现思路

项目中的 RAG 模块主要由以下几个部分组成：

### 文档处理

上传文档后，系统会读取文档内容，并按照设定的 chunk 大小进行切分。切分时会保留一定 overlap，减少语义被截断的问题。

### 向量化

切分后的文本片段会调用 Embedding 模型生成向量表示。

### 向量存储

生成的向量会写入 Milvus，保存文本内容、向量信息和相关元数据。

### 检索增强

用户提问时，系统会将问题转换为向量，并在 Milvus 中进行相似度检索，取出 Top-K 相关内容。

### 回答生成

检索结果会作为上下文拼接到 Prompt 中，再调用大模型生成最终回答。

## Agent 诊断流程设计

AIOps Agent 的核心流程由 LangGraph 组织，主要包含三个节点：

### Planner

负责根据任务目标生成初始诊断计划。例如需要检查日志、查询监控指标、分析异常时间点等。

### Executor

负责执行当前步骤。如果当前步骤需要外部数据，则通过 MCP Client 调用对应工具。

### Replanner

负责根据执行结果判断下一步操作。如果信息不足，则继续补充诊断步骤；如果已经能够定位问题，则生成结论。

整体流程如下：

```text
用户发起诊断任务
        |
        v
Planner 生成诊断计划
        |
        v
Executor 执行当前步骤
        |
        v
调用 MCP 工具获取数据
        |
        v
Replanner 判断是否继续
        |
        v
输出诊断结果
```

## MCP 工具说明

项目中实现了两个简单的 MCP Server：

```text
mcp_servers/cls_server.py
mcp_servers/monitor_server.py
```

主要用于模拟运维场景下的工具调用：

- 查询日志
- 查询监控指标
- 返回模拟诊断数据

Agent 不直接写死工具逻辑，而是通过 MCP Client 调用外部工具服务，这样可以让 Agent 和工具实现解耦，后续也方便扩展新的工具。

## 项目收获

通过这个项目，我主要练习了以下内容：

- FastAPI 后端接口开发
- 大模型 API 接入
- LangChain 基础组件使用
- LangGraph 状态图编排
- RAG 文档问答流程实现
- Milvus 向量数据库使用
- SSE 流式输出
- MCP 工具调用
- Agent 任务规划与执行流程
- Docker Compose 管理基础服务

这个项目虽然还不是完整的生产级系统，但覆盖了 Agent 应用开发中比较核心的几个模块，对我理解大模型应用后端开发、RAG 系统和工具调用流程有比较大的帮助。

## 后续优化方向

后续可以继续从以下方向完善：

- 增加用户登录和会话管理
- 优化文档切分策略
- 支持更多格式的文档上传，例如 PDF、DOCX
- 增加检索结果重排序
- 增加 Agent 执行过程可视化
- 接入更多真实工具，例如数据库查询、告警平台、工单系统
- 增加单元测试和接口测试
- 完善异常处理和日志追踪
- 增加 Docker 一键部署配置

## 说明

本项目主要用于个人学习和实习求职展示，重点是展示 RAG、Agent、LangGraph、MCP 和 FastAPI 后端开发相关能力。

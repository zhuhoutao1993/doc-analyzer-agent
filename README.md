# 📄 智能文档分析 Agent

> **一个基于 ReAct 模式的多步推理 AI Agent，自动分析文档并生成结构化报告**

## 🎯 项目简介

智能文档分析 Agent 是一个基于 **Agent 架构**的文档分析工具。它通过多步推理（Multi-step Reasoning）和工具调用（Tool Calling）的 ReAct 模式，自动完成以下流程：

1. **读取文档** → 2. **分析结构** → 3. **提取关键信息** → 4. **深度语义分析** → 5. **生成结构化报告**

**核心价值**：将原本需要人工阅读 + 分析 + 撰写报告的 30-60 分钟流程，缩短至 1-2 分钟。

## 🔧 技术架构

```
用户输入 ──→ Agent 编排器 (ReAct Loop) ──→ 工具调用 ──→ 结构化报告
                 │
                 ├── read_document()    — 读取文档内容
                 ├── analyze_structure() — 分析章节结构
                 ├── extract_entities()  — 提取关键实体/指标
                 └── save_report()       — 保存分析报告
```

### Agent 工作流程（ReAct 模式）

```
用户: "分析这份需求文档"

Step 1: Agent 思考
  → "我需要先读取文档内容"
  → 调用 read_document()
  → 获取文档全文

Step 2: Agent 思考
  → "现在分析文档的结构"
  → 调用 analyze_structure()
  → 获取章节层次

Step 3: Agent 思考
  → "提取关键信息"
  → 调用 extract_entities()
  → 获取日期、指标、项目等

Step 4: Agent 思考
  → "综合所有信息，生成深度分析"
  → 调用 LLM 进行语义分析

Step 5: Agent 思考
  → "保存分析报告"
  → 调用 save_report()
  → 输出到 output/ 目录
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
# 推荐使用 DeepSeek（价格极低）
set LLM_API_KEY=sk-your-api-key
set LLM_BASE_URL=https://api.deepseek.com/v1
set LLM_MODEL=deepseek-chat
```

> 注册 DeepSeek API：https://platform.deepseek.com （新用户送 500 万 Token）

### 3. 运行

```bash
# 分析项目需求文档
python main.py examples/Project_Requirements.md

# 分析会议纪要
python main.py examples/Meeting_Notes.txt
```

## 📊 输出示例

运行后会在 `output/` 目录生成结构化的 Markdown 分析报告，包含：

- 📋 文档基本信息（大小、行数、格式）
- 📝 执行摘要（核心内容一句话总结）
- 🏗️ 结构分析（章节层级、段落统计）
- 🔑 关键信息提取（日期、指标、项目列表）
- 📊 深度分析（LLM 语义级分析）
- 💡 改进建议（3-5 条可执行建议）

## 🧠 Agent 能力亮点

| 能力 | 说明 |
|------|------|
| **多步推理** | 每步思考后再行动，不跳步、不遗漏 |
| **工具调用** | Agent 自主决定调用哪些工具以及顺序 |
| **结构化输出** | 所有分析结果以结构化报告呈现 |
| **可扩展** | 可以轻松添加新的分析工具 |
| **模型无关** | 兼容任何 OpenAI 格式的 API（OpenAI / DeepSeek / Ollama 等） |

## 📁 项目结构

```
doc-analyzer-agent/
├── main.py                 # CLI 入口
├── requirements.txt        # 依赖
├── .env.example           # 环境变量模板
├── agent/
│   ├── __init__.py
│   ├── llm.py             # LLM 客户端封装
│   ├── tools.py           # 工具定义与实现
│   ├── prompts.py         # 系统提示词模板
│   └── orchestrator.py    # Agent 编排器（ReAct 循环）
├── examples/
│   ├── Project_Requirements.md   # 示例：需求文档
│   └── Meeting_Notes.txt         # 示例：会议纪要
├── output/                       # 分析报告输出目录
└── docs/
    └── demo_output.md            # Demo 运行效果展示
```

## 🔮 扩展方向

- **更多文档格式**：支持 PDF、Word、Excel
- **批量分析**：批量处理整个目录的文档
- **Web 界面**：提供 Gradio / Streamlit 前端
- **数据库 Agent**：自动将提取的结构化信息存入数据库
- **多 Agent 协作**：文档分析 Agent + 数据库 Agent + 报告 Agent 联合工作

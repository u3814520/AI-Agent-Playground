# AI-Agent-Playground

在 2026 年 2 月期間，針對 AI Agent 系統架構進行的完整實作學習與驗證。

學習範圍涵蓋：

- MCP（Model Context Protocol）
- OpenAI Agent SDK
- Semantic Kernel Agent Framework
- Multi-Agent Orchestration
- Guardrails 安全機制
- Streaming 串流回應
- Lifecycle Hooks 監控機制

本專案不是單純閱讀筆記，而是從 Protocol 層、Framework 層到 System Design 層的完整動手實驗。

---

# 🏗 架構學習分層

本專案的學習分為三個技術層級：

---

## 🔹 Layer 1 — MCP Protocol 層

目標：理解 AI 如何透過標準協議呼叫外部工具。

實作內容：

- 使用 FastMCP 建立 MCP Server
- 支援 stdio 與 SSE 兩種 transport 模式
- 串接 Weather API（httpx 非同步請求）
- Claude Desktop config 整合
- 建立自訂工具（@mcp.tool）
- 使用 MCPStdioPlugin 與 MCPServerSse 連接工具

理解重點：

- Tool Schema 如何轉換為 JSON
- LLM 如何決定是否呼叫工具
- MCP 解決跨語言、跨框架工具重寫問題

---

## 🔹 Layer 2 — Agent Framework 層

目標：掌握多種 Agent 協作模式。

使用框架：

- Semantic Kernel Agent Framework
- OpenAI Agent SDK

實作模式：

### 1️⃣ Single Agent + Function Calling
- @kernel_function
- ChatHistory 記憶管理
- FunctionChoiceBehavior.Auto()
- Streaming 回應處理（chunk list 陷阱修正）

---

### 2️⃣ HandoffOrchestration（動態路由）

- LLM 根據問題決定轉接對象
- OrchestrationHandoffs 設計轉接規則
- InProcessRuntime 控制生命週期
- Callback 過濾重複訊息

適用場景：
企業客服、問題分類、Router Agent Pattern

---

### 3️⃣ SequentialOrchestration（固定順序疊加）

- 固定順序依序執行
- 後方 Agent 保留前方意見
- 文件審查、多層審批流程

關鍵設計：
instructions 必須明確保留前面意見，否則會覆蓋。

---

### 4️⃣ ConcurrentOrchestration（並行執行）

- 多 Agent 同時執行
- 各自獨立
- 回傳 list[str]

適用場景：
多專家獨立評估、風險分析

---

## 🔹 Layer 3 — AI System Design 層

目標：建立可控、可監控、可擴充的 AI 系統。

實作能力包含：

### 🛡 Guardrails

- 使用 @input_guardrail
- Pydantic 結構化輸出
- InputGuardrailTripwireTriggered 例外處理
- 審查 Agent 設計

---

### 🌊 Streaming

- Runner.run_streamed()
- ResponseTextDeltaEvent
- 即時逐字輸出

---

### 🔍 Lifecycle Hooks

- on_tool_start
- on_tool_end
- on_handoff
- AuditHooks 設計

用途：
日誌監控、成本分析、行為追蹤

---

### ⚡ 平行任務優化

- asyncio.gather
- 將 N 個任務時間從 N 倍縮短為 1 倍
- 多分店庫存查詢實驗

---

### 📊 Agent Graph Visualization

- draw_graph()
- 視覺化 Agent 架構
- 理解工具使用與 Handoff 流程

---

# 📊 四種協作模式對照

| 模式 | 路由方式 | 執行方式 | 回傳格式 |
|------|-----------|------------|------------|
| Single Agent | 無 | 單次呼叫 | string |
| HandoffOrchestration | LLM 動態決定 | 單一路由 | string |
| SequentialOrchestration | 固定順序 | 依序執行 | string（合併） |
| ConcurrentOrchestration | 無 | 同時並行 | list[str] |

---

# 🛠 技術堆疊

- Python 3.13
- FastMCP
- Semantic Kernel
- OpenAI Agent SDK
- OpenAI Responses API
- httpx
- asyncio
- Graphviz
- ngrok
- Git / GitHub
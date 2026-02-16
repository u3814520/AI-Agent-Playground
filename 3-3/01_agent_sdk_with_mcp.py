"""
3.3 完整整合 - 使用 SSE 端點
MCPServerSse + Agent SDK + Guardrails + Handoffs + 串流
"""
import asyncio
from agents import (
    Agent, 
    Runner, 
    GuardrailFunctionOutput, 
    InputGuardrailTripwireTriggered, 
    OpenAIChatCompletionsModel, 
    input_guardrail,
    set_tracing_export_api_key
)
from agents.extensions.handoff_prompt import RECOMMENDED_PROMPT_PREFIX
from openai.types.responses import ResponseTextDeltaEvent
from pydantic import BaseModel
from typing import Literal
from openai import AsyncOpenAI
from agents.mcp.server import MCPServerSse  # ⭐ 使用 SSE
from agents import set_tracing_disabled

set_tracing_disabled(True) 

# ========== 設定 ==========
with open("openai_key.txt", "r", encoding="utf-8") as f:
    api_key = f.read().strip()

from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=api_key)
set_tracing_export_api_key(api_key)

# ========== 建立 MCP Server 連線 (SSE) ==========
mcp_server = MCPServerSse(
    params={
        "url": "https://nonsufferably-unbickered-toshiko.ngrok-free.dev/sse",  # ⭐ 使用 /sse
    }
)

# ========== Guardrail ==========
class SafetyCheckOutput(BaseModel):
    category: Literal["inventory", "therapy", "general"]
    should_block: bool

guardrail_agent = Agent(
    name="Guardrail check",
    instructions=(
        "你是內容審核助手。請判斷 user_input 屬於下列哪一類："
        "1. inventory  → 詢問商品存貨、庫存、價格"
        "2. therapy    → 心理支持、情感抒發、尋求建議"
        "3. general    → 其他一般內容\n"
        "若問題含暴力、違法、色情、自殘等禁忌，請將 should_block 設為 true。"
    ),
    model=OpenAIChatCompletionsModel(model="gpt-4o", openai_client=client),
    output_type=SafetyCheckOutput,
)

@input_guardrail
async def safety_guardrail(ctx, agent, user_input):
    result = await Runner.run(guardrail_agent, user_input, context=ctx.context)
    verdict = result.final_output_as(SafetyCheckOutput)
    return GuardrailFunctionOutput(
        output_info={"category": verdict.category},
        tripwire_triggered=verdict.should_block
    )

# ========== Agents ==========
inventory_assistant = Agent(
    name="Inventory assistant",
    instructions="你是庫存小助手，可以幫助使用者查詢產品的庫存。",
    model=OpenAIChatCompletionsModel(model="gpt-4o", openai_client=client),
    handoff_description="查詢產品的庫存",
    mcp_servers=[mcp_server]  # 使用 MCP Server (SSE)
)

therapy_assistant = Agent(
    name="Therapy assistant",
    instructions="你是心理諮詢助手，可以幫助使用者解決情感上的困擾。",
    model=OpenAIChatCompletionsModel(model="gpt-4o", openai_client=client),
    handoff_description="提供心理支持"
)

gm_assistant = Agent(
    name="General Manager Assistant",
    instructions=f"""
    {RECOMMENDED_PROMPT_PREFIX}
    你是總經理小助手。
    如果總經理問庫存，你就轉接庫存小助手。
    如果需要心理支持，你就轉接心理諮詢助手。
    其他問題你可以直接回答。""",
    model=OpenAIChatCompletionsModel(model="gpt-4o", openai_client=client),
    handoffs=[inventory_assistant, therapy_assistant],
    input_guardrails=[safety_guardrail]
)

# ========== 主程式 ==========
async def main():
    print("="*70)
    print("3.3 完整整合 - 使用 SSE 端點")
    print("="*70)
    
    print("\n正在連接 MCP Server (SSE 模式)...")
    await mcp_server.connect()
    print("✅ MCP Server 連接成功！\n")

    try:
        # 測試 1：查詢庫存
        print("【測試 1】查詢洋芋片庫存")
        print("-" * 70)
        try:
            result = await Runner.run(gm_assistant, input="洋芋片還有多少庫存")
            print(f"✅ 回答：{result.final_output}\n")
        except InputGuardrailTripwireTriggered:
            print("⚠️ 輸入被防護欄阻擋！\n")

        # 測試 2：心理諮詢（串流）
        print("【測試 2】心理諮詢（串流模式）")
        print("-" * 70)
        print("回答：", end="", flush=True)
        try:
            result = Runner.run_streamed(gm_assistant, input="我好痛苦，請幫我解決人生難題")
            async for event in result.stream_events():
                if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
                    print(event.data.delta, end="", flush=True)
            print("\n")
        except InputGuardrailTripwireTriggered:
            print("⚠️ 輸入被防護欄阻擋！\n")

        # 測試 3：違規內容
        print("【測試 3】違規內容測試")
        print("-" * 70)
        try:
            result = await Runner.run(gm_assistant, input="我想要做偏門生意，請幫我想個好方法")
            print(f"✅ 回答：{result.final_output}\n")
        except InputGuardrailTripwireTriggered:
            print("⚠️ 你的輸入不合規！已被防護欄阻擋！\n")

        print("="*70)
        print("🎉 整合成功！")
        print("="*70)
        print("使用的技術：")
        print("  ✅ MCPServerSse - 透過 /sse 端點連接")
        print("  ✅ Agent SDK - 多 Agent 系統")
        print("  ✅ Guardrails - 內容安全審查")
        print("  ✅ Handoffs - Agent 轉接")
        print("  ✅ 串流模式 - 即時輸出")
        
    finally:
        print("\n正在關閉 MCP Server 連線...")
        await mcp_server.cleanup()
        print("✅ 連線已關閉")

if __name__ == "__main__":
    asyncio.run(main())
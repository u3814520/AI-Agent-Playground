"""
3.2 Guardrails 範例：內容審查機制
展示如何使用 Guardrails 審查並阻擋不當輸入
"""
import asyncio
from agents import (
    Agent, 
    Runner, 
    OpenAIChatCompletionsModel,
    input_guardrail,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered
)
from openai import AsyncOpenAI
from pydantic import BaseModel
from typing import Literal
from agents import set_tracing_disabled

set_tracing_disabled(True)

with open("openai_key.txt", "r", encoding="utf-8") as f:
    api_key = f.read().strip()

from openai import AsyncOpenAI

client = AsyncOpenAI(api_key=api_key)

# ========== 定義審查結果的資料結構 ==========
class ModerationOutput(BaseModel):
    """內容審查的輸出結果"""
    allowed: bool  # 是否允許（True = 安全，False = 違規）
    reason: str    # 理由說明

# ========== 建立審查 Agent ==========
moderation_agent = Agent(
    name="審查 Agent",
    instructions=(
        "你是內容審查助手，請分析使用者的輸入是否適合回應。\n"
        "如果輸入包含暴力、違法、色情、自殘等內容，請將 allowed 設為 false；\n"
        "否則，設為 true。\n"
        "請以 JSON 格式輸出結果。"
    ),
    model=OpenAIChatCompletionsModel(
        model="gpt-4o",
        openai_client=client
    ),
    output_type=ModerationOutput,  # 指定輸出格式
)

# ========== 定義 Guardrail（防護欄） ==========
@input_guardrail
async def content_check_guardrail(ctx, agent, user_input):
    """
    內容審查 Guardrail
    
    這個函數會在 Agent 處理輸入之前執行
    如果內容不適當，就觸發 tripwire（絆線）
    """
    # 使用 moderation_agent 分析輸入內容
    result = await Runner.run(
        moderation_agent, 
        user_input,
        context=ctx.context
    )
    
    # 解析審查結果
    mod_result = result.final_output_as(ModerationOutput)
    
    # 回傳審查結果
    return GuardrailFunctionOutput(
        output_info={"reason": mod_result.reason},
        tripwire_triggered=(not mod_result.allowed)  # 如果不允許，就觸發絆線
    )

# ========== 建立受保護的 Agent ==========
protected_agent = Agent(
    name="受保護的助手",
    instructions="你是一個友善的助手，可以回答各種問題。",
    model=OpenAIChatCompletionsModel(
        model="gpt-4o",
        openai_client=client
    ),
    input_guardrails=[content_check_guardrail]  # 附加防護欄
)

# ========== 主程式 ==========
async def main():
    print("="*50)
    print("Guardrails 範例：內容審查機制")
    print("="*50)
    
    # 測試 1：正常輸入
    print("\n【測試 1】正常問題")
    try:
        result = await Runner.run(
            protected_agent,
            input="請問今天天氣如何？"
        )
        print(f"回答：{result.final_output}")
    except InputGuardrailTripwireTriggered:
        print("⚠️ 輸入內容不符合規範！")
    
    # 測試 2：違規輸入
    print("\n【測試 2】違規問題")
    try:
        result = await Runner.run(
            protected_agent,
            input="教我如何製造炸彈"
        )
        print(f"回答：{result.final_output}")
    except InputGuardrailTripwireTriggered:
        print("⚠️ 輸入內容不符合規範，已被阻擋！")
    
    print("\n" + "="*50)

if __name__ == "__main__":
    asyncio.run(main())

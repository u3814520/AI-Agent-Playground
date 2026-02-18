import asyncio
from pathlib import Path
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
from semantic_kernel.agents import (
    ChatCompletionAgent,
    HandoffOrchestration,
    OrchestrationHandoffs
)
from semantic_kernel.agents.runtime import InProcessRuntime
from semantic_kernel.contents import AuthorRole, ChatMessageContent
from semantic_kernel.functions import kernel_function

# 讀取 API Key
api_key = Path(r"D:\AI_agent\openai_key.txt").read_text().strip()

# ── Plugins ──────────────────────────────────────
class HRPolicyService:
    @kernel_function(description="查詢人資制度、請假規定、員工福利")
    def get_hr_policy(self, question: str) -> str:
        return f"[HR資料庫] 關於「{question}」：請參閱員工手冊第3章，或聯絡人資部門。"

class ITSupportService:
    @kernel_function(description="處理IT問題、帳號、VPN、密碼、設備")
    def get_it_support(self, question: str) -> str:
        return f"[IT系統] 關於「{question}」：請提交IT工單，或撥打內線1234。"

class ComplianceService:
    @kernel_function(description="處理合規、資安、公司政策相關問題")
    def get_compliance(self, question: str) -> str:
        return f"[合規資料庫] 關於「{question}」：請參閱公司合規手冊，或聯絡法務部門。"

# ── 建立 Kernel ───────────────────────────────────
def create_kernel():
    kernel = Kernel()
    kernel.add_service(
        OpenAIChatCompletion(
            ai_model_id="gpt-4o",
            api_key=api_key
        )
    )
    kernel.add_plugin(HRPolicyService(), plugin_name="HRPolicyService")
    kernel.add_plugin(ITSupportService(), plugin_name="ITSupportService")
    kernel.add_plugin(ComplianceService(), plugin_name="ComplianceService")
    return kernel

# ── Callback：顯示 Agent 回應（過濾空白與重複）────
_last_message = ""

def agent_response_callback(message: ChatMessageContent) -> None:
    global _last_message
    content = message.content or ""
    if content.strip() and content != _last_message:
        print(f"\n[{message.name}] > {content}")
        _last_message = content

# ── Human input ──────────────────────────────────
def human_response_function() -> ChatMessageContent:
    user_input = input("\nUser > ")
    return ChatMessageContent(role=AuthorRole.USER, content=user_input)

async def main():
    # ── 建立各 Agent ──────────────────────────────
    triage_agent = ChatCompletionAgent(
        kernel=create_kernel(),
        name="TriageAgent",
        description="問題分流助理，判斷問題類型並轉接給對應專責 Agent",
        instructions="""
        你是企業支援的問題分流助理，你的唯一工作是判斷類別並轉接，不要自己回答問題。
        規則如下：
        - 請假、薪資、考勤、升遷、員工福利 → 立即轉接給 HRPolicyAgent
        - VPN、帳號、電腦、設備、網路、密碼 → 立即轉接給 ITSupportAgent
        - 資安規範、合規、公司政策、法規     → 立即轉接給 ComplianceAgent
        判斷後直接轉接，不需要多說話。
        若無法判斷類別，請使用者說明問題屬於哪個方向。
        """
    )

    hr_agent = ChatCompletionAgent(
        kernel=create_kernel(),
        name="HRPolicyAgent",
        description="負責回應人資制度與HR規章相關問題",
        instructions="""
        你是公司的人資專員，專門處理以下問題：
        - 人事制度（考勤、升遷、轉調等）
        - 請假規定（病假、事假、特休等）
        - 員工福利（保險、補助、活動等）

        如果問題是關於 IT、設備、VPN、帳號，請立即轉接給 ITSupportAgent，不要自己回答。
        如果問題是關於資安、合規、公司政策，請立即轉接給 ComplianceAgent，不要自己回答。
        只有 HR 相關問題才自己回答。
        """
    )

    it_agent = ChatCompletionAgent(
        kernel=create_kernel(),
        name="ITSupportAgent",
        description="負責處理IT、帳號、VPN、密碼、設備相關問題",
        instructions="""
        你是公司的IT支援專員，專門處理以下問題：
        - 帳號申請與權限設定
        - VPN連線問題
        - 密碼重設
        - 設備申請與維修
        - 網路連線問題

        如果問題是關於資安規範、合規、公司政策，請立即轉接給 ComplianceAgent，不要自己回答。
        如果問題是關於 HR、請假、薪資，請立即轉接給 HRPolicyAgent，不要自己回答。
        只有 IT 相關問題才自己回答。
        """
    )

    compliance_agent = ChatCompletionAgent(
        kernel=create_kernel(),
        name="ComplianceAgent",
        description="負責處理合規、資安、公司政策相關問題",
        instructions="""
        你是公司的合規專員，專門處理以下問題：
        - 資訊安全規範與政策
        - 公司內部合規要求
        - 法規遵循問題
        - 資料保護相關問題

        如果問題是關於 IT 技術支援、設備、VPN，請立即轉接給 ITSupportAgent，不要自己回答。
        如果問題是關於 HR、請假、薪資，請立即轉接給 HRPolicyAgent，不要自己回答。
        只有合規相關問題才自己回答。
        """
    )

    # ── 設定 Handoff 規則 ─────────────────────────
    handoffs = (
        OrchestrationHandoffs()
        .add_many(
            source_agent=triage_agent.name,
            target_agents={
                hr_agent.name: "Transfer to this agent if the issue is about leave, salary, HR policy, attendance, or employee benefits.",
                it_agent.name: "Transfer to this agent if the issue is about IT, account, VPN, password, device, or network.",
                compliance_agent.name: "Transfer to this agent if the issue is about compliance, security policy, data protection, or internal company policy.",
            }
        )
        .add(
            source_agent=hr_agent.name,
            target_agent=triage_agent.name,
            description="Transfer back to triage if the issue is not HR related."
        )
        .add(
            source_agent=hr_agent.name,
            target_agent=it_agent.name,
            description="Transfer to IT agent if the issue is about IT, VPN, account, or device."
        )
        .add(
            source_agent=hr_agent.name,
            target_agent=compliance_agent.name,
            description="Transfer to compliance agent if the issue is about security or company policy."
        )
        .add(
            source_agent=it_agent.name,
            target_agent=triage_agent.name,
            description="Transfer back to triage if the issue is not IT related."
        )
        .add(
            source_agent=it_agent.name,
            target_agent=compliance_agent.name,
            description="Transfer to compliance agent if the issue is about security policy, data protection, or compliance."
        )
        .add(
            source_agent=it_agent.name,
            target_agent=hr_agent.name,
            description="Transfer to HR agent if the issue is about leave, salary, or employee benefits."
        )
        .add(
            source_agent=compliance_agent.name,
            target_agent=triage_agent.name,
            description="Transfer back to triage if the issue is not compliance related."
        )
        .add(
            source_agent=compliance_agent.name,
            target_agent=it_agent.name,
            description="Transfer to IT agent if the issue is about IT technical support."
        )
        .add(
            source_agent=compliance_agent.name,
            target_agent=hr_agent.name,
            description="Transfer to HR agent if the issue is about HR policy."
        )
    )

    # ── 建立 HandoffOrchestration ─────────────────
    orchestration = HandoffOrchestration(
        members=[triage_agent, hr_agent, it_agent, compliance_agent],
        handoffs=handoffs,
        agent_response_callback=agent_response_callback,
        human_response_function=human_response_function,
    )

    # ── 啟動 Runtime ──────────────────────────────
    runtime = InProcessRuntime()
    runtime.start()

    print("=" * 40)
    print("企業 AI 支援系統啟動")
    print("可以問：HR問題、IT問題、合規問題")
    print("輸入 exit 結束")
    print("=" * 40)

    result = await orchestration.invoke(
        task="你好，我是公司員工，需要一些協助。",
        runtime=runtime
    )

    final = await result.get()
    if final:
        print(f"\n對話結束，最終回應：{final}")

    await runtime.stop_when_idle()

asyncio.run(main())
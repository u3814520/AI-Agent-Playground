import asyncio
from pathlib import Path
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
from semantic_kernel.contents.chat_history import ChatHistory
from semantic_kernel.connectors.mcp import MCPStdioPlugin

api_key = Path(r"D:\AI_agent\openai_key.txt").read_text().strip()

async def main():
    kernel = Kernel()
    kernel.add_service(
        OpenAIChatCompletion(
            ai_model_id="gpt-4o",
            api_key=api_key
        )
    )

    print("正在連接 MCP Server...")
    async with MCPStdioPlugin(
        name="OrderServer",
        description="訂單查詢服務",
        command=".venv\\Scripts\\python.exe",
        args=["lab55_server.py"],
    ) as mcp_plugin:

        kernel.add_plugin(mcp_plugin)
        plugin_in_kernel = kernel.plugins["OrderServer"]

        history = ChatHistory()
        history.add_system_message("你是一個訂單查詢助理，可以幫使用者查詢訂單資料。")

        chat_service = kernel.get_service(type=OpenAIChatCompletion)
        settings = OpenAIChatPromptExecutionSettings(
            function_choice_behavior=FunctionChoiceBehavior.Auto()
        )

        print("\n訂單查詢系統啟動（輸入 exit 結束）")
        print("-" * 40)

        while True:
            user_input = input("User > ")
            if not user_input or user_input.lower() == "exit":
                break

            history.add_user_message(user_input)

            print("Assistant > ", end="")
            full_message = ""
            async for chunk in chat_service.get_streaming_chat_message_contents(
                chat_history=history,
                settings=settings,
                kernel=kernel
            ):
                for item in chunk:
                    print(item.content, end="", flush=True)
                    full_message += item.content or ""

            print()
            history.add_assistant_message(full_message)

    print("Bye!")

asyncio.run(main())
import asyncio
from pathlib import Path
import httpx
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
from semantic_kernel.contents.chat_history import ChatHistory
from semantic_kernel.functions import kernel_function, KernelArguments
from semantic_kernel.prompt_template import PromptTemplateConfig

# 讀取 API Key
api_key = Path(r"D:\AI_agent\openai_key.txt").read_text().strip()

# 天氣服務
class WeatherService:
    @kernel_function(description="取得指定城市的即時天氣")
    def get_weather(self, city: str) -> str:
        city_coords = {
            "台北": (25.04, 121.53),
            "台中": (24.15, 120.67),
            "高雄": (22.63, 120.30),
            "東京": (35.68, 139.69),
            "大阪": (34.69, 135.50),
            "多倫多": (43.65, -79.38),
            "溫哥華": (49.25, -123.12),
            "紐約": (40.71, -74.01),
            "倫敦": (51.51, -0.13),
            "首爾": (37.57, 126.98),
        }

        if city not in city_coords:
            return f"抱歉，目前不支援 {city}，支援城市：{', '.join(city_coords.keys())}"

        lat, lon = city_coords[city]
        url = (
            f"https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m,weathercode"
        )
        response = httpx.get(url)
        data = response.json()
        temp = data["current"]["temperature_2m"]
        humidity = data["current"]["relative_humidity_2m"]
        code = data["current"]["weathercode"]
        weather_desc = {
            0: "晴天", 1: "大致晴朗", 2: "部分多雲", 3: "陰天",
            45: "有霧", 51: "小毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
            71: "小雪", 73: "中雪", 75: "大雪",
            80: "陣雨", 81: "中陣雨", 82: "大陣雨", 95: "雷雨",
        }.get(code, "天氣未知")

        return f"{city} 目前天氣：{weather_desc}，氣溫 {temp}°C，濕度 {humidity}%"


async def main():
    kernel = Kernel()
    kernel.add_service(
        OpenAIChatCompletion(
            ai_model_id="gpt-4o",
            api_key=api_key
        )
    )

    # 註冊天氣 Plugin
    kernel.add_plugin(WeatherService(), plugin_name="WeatherService")

    # 建立村上春樹風格寫作 prompt-based function
    writer_prompt = """
    採用村上春樹風格，為主題「{{$title}}」創作一篇短文，全長約 200 字。
    請使用村上春樹的獨特風格，包含隱喻、象徵和富有詩意的語言。
    請注意，這篇短文應該是完整的敘事，並且能夠引起讀者的共鳴。
    """

    writer_function = kernel.add_function(
        function_name="WriteMurakamiStyleEssay",
        plugin_name="WriterPlugin",
        prompt=writer_prompt,
        description="Write a short essay with a title provided by the user, in Murakami style.",
        prompt_execution_settings=OpenAIChatPromptExecutionSettings(
            temperature=0.7,
            max_tokens=2000,
        )
    )

    # 建立對話歷史
    history = ChatHistory()
    chat_service = kernel.get_service(type=OpenAIChatCompletion)

    settings = OpenAIChatPromptExecutionSettings(
        function_choice_behavior=FunctionChoiceBehavior.Auto()
    )

    print("開始對話（輸入 exit 結束）")
    print("提示：可以問天氣，或請 AI 寫村上春樹風格短文")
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
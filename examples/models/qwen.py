import os

from dotenv import load_dotenv

from browser_use import Agent, ChatOpenAI

load_dotenv()
import asyncio

# get an api key (DASHSCOPE_API_KEY) from https://bailian.console.aliyun.com/
# OpenAI 兼容地址（工作空间: ws-jxzc22kycl2i3abe，华北 2 - 北京）
api_key = os.getenv('DASHSCOPE_API_KEY')
base_url = 'https://ws-jxzc22kycl2i3abe.cn-beijing.maas.aliyuncs.com/compatible-mode/v1'

# qwen3.7-plus: 多模态智能体模型，尚未在本仓库中被官方验证过 action schema 合规性，需自行实测
# 如果发现 action 参数被拍扁（如 {"navigate": "google.com"} 而不是 {"navigate": {"url": "google.com"}}），
# 可以给 ChatOpenAI 加 add_schema_to_system_prompt=True 或 remove_min_items_from_schema=True 兜底
llm = ChatOpenAI(model='qwen3.7-plus', api_key=api_key, base_url=base_url)


async def main():
	agent = Agent(task='go find the founders of browser-use', llm=llm, use_vision=True, max_actions_per_step=1)
	await agent.run()


if '__main__' == __name__:
	asyncio.run(main())

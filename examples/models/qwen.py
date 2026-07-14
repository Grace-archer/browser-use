import asyncio
import os
import re
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

# TASK = 'go find the founders of browser-use'
# TASK = 'go find the latest news of alibaba'
TASK = """1. Go to https://books.toscrape.com/
2. Use click to open the "Travel" category
3. Use extract to extract the title and price of every book in that category, as a table"""
MODEL_NAME = 'qwen3.7-plus'
BASE_URL = 'https://ws-jxzc22kycl2i3abe.cn-beijing.maas.aliyuncs.com/compatible-mode/v1'
RUNS_ROOT = Path(__file__).resolve().parent / 'runs'


def task_slug(task: str, max_length: int = 80) -> str:
	"""Create a readable, filesystem-safe slug from the task text."""
	slug = re.sub(r'[^a-zA-Z0-9]+', '_', task.lower()).strip('_')
	return (slug or 'agent_run')[:max_length]


def create_run_dir(task: str, runs_root: Path = RUNS_ROOT) -> Path:
	"""Create a timestamped directory for one agent run."""
	timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
	base_name = f'{timestamp}_{task_slug(task)}'
	runs_root.mkdir(parents=True, exist_ok=True)

	for attempt in range(100):
		candidate = runs_root / base_name if attempt == 0 else runs_root / f'{base_name}_{attempt:02d}'
		try:
			candidate.mkdir(parents=True, exist_ok=False)
			(candidate / 'conversations').mkdir(exist_ok=True)
			return candidate
		except FileExistsError:
			continue

	raise RuntimeError(f'Could not create a unique run directory under {runs_root}')


def configure_run_logging(run_dir: Path) -> None:
	"""Route browser-use logs for this script run into the run directory."""
	os.environ['BROWSER_USE_DEBUG_LOG_FILE'] = str(run_dir / 'debug.log')
	os.environ['BROWSER_USE_INFO_LOG_FILE'] = str(run_dir / 'info.log')
	os.environ.setdefault('BROWSER_USE_LOGGING_LEVEL', 'info')


async def main():
	load_dotenv()

	run_dir = create_run_dir(TASK)
	configure_run_logging(run_dir)

	# Import browser-use after log paths are configured, because importing it initializes logging.
	from browser_use import Agent, ChatOpenAI

	# get an api key (DASHSCOPE_API_KEY) from https://bailian.console.aliyun.com/
	api_key = os.getenv('DASHSCOPE_API_KEY')
	if not api_key:
		raise RuntimeError('DASHSCOPE_API_KEY is required to run this Qwen example.')

	# qwen3.7-plus: 多模态智能体模型，尚未在本仓库中被官方验证过 action schema 合规性，需自行实测
	# 如果发现 action 参数被拍扁（如 {"navigate": "google.com"} 而不是 {"navigate": {"url": "google.com"}}），
	# 可以给 ChatOpenAI 加 add_schema_to_system_prompt=True 或 remove_min_items_from_schema=True 兜底
	llm = ChatOpenAI(model=MODEL_NAME, api_key=api_key, base_url=BASE_URL)

	agent = Agent(
		task=TASK,
		llm=llm,
		use_vision=True,
		max_actions_per_step=1,
		save_conversation_path=run_dir / 'conversations',
		generate_gif=str(run_dir / 'agent_history.gif'),
		calculate_cost=True,
	)

	try:
		return await agent.run()
	finally:
		agent.save_history(run_dir / 'history.json')
		print(f'\n📁 Agent run artifacts saved to: {run_dir}')
		print('   - info.log / debug.log')
		print('   - history.json')
		print('   - conversations/')
		print('   - agent_history.gif')


if '__main__' == __name__:
	asyncio.run(main())

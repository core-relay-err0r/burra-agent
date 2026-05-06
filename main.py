from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from agent.core import Agent
from agent.executor import ToolExecutor
from agent.planner import Planner
from agent.reflection import ReflectionManager
from agent.safety import SafetyManager
from integrations.telegram_bot import TelegramBotRunner
from llm.ollama_client import OllamaClient
from memory.sqlite_memory import SQLiteMemory
from tools import build_tool_registry


def load_config(project_root: Path) -> dict[str, Any]:
    load_dotenv(project_root / ".env")
    config_path = project_root / "config.yaml"
    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}

    config.setdefault("agent", {})
    config.setdefault("llm", {})
    config.setdefault("logging", {})
    config.setdefault("memory", {})
    config.setdefault("safety", {})

    config["project_root"] = str(project_root.resolve())
    config["agent"]["name"] = str(config["agent"].get("name", "Burra Agent"))
    config["agent"]["identity"] = str(
        config["agent"].get(
            "identity",
            "Ты Burra Agent — собранный, инициативный AI-напарник для разработки.",
        )
    )
    config["agent"]["style"] = str(
        config["agent"].get(
            "style",
            "Говори по делу и доводи задачу до результата короткими понятными шагами.",
        )
    )
    config["agent"]["max_steps"] = int(os.getenv("MAX_STEPS", config["agent"].get("max_steps", 8)))
    config["agent"]["json_repair_attempts"] = int(
        os.getenv("JSON_REPAIR_ATTEMPTS", config["agent"].get("json_repair_attempts", 2))
    )
    config["agent"]["shell_timeout"] = int(config["agent"].get("shell_timeout", 10))
    config["llm"]["model"] = os.getenv("AGENT_MODEL", "qwen3:32b")
    config["llm"]["endpoint"] = os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434/api/chat")
    config["llm"]["timeout"] = int(os.getenv("LLM_TIMEOUT", "60"))
    config["memory"]["database_path"] = os.getenv("DATABASE_PATH", config["memory"].get("database_path", "data/agent.db"))
    config["telegram"] = {
        "bot_token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
        "poll_interval": float(os.getenv("TELEGRAM_POLL_INTERVAL", "1.5")),
        "long_poll_timeout": int(os.getenv("TELEGRAM_LONG_POLL_TIMEOUT", "20")),
    }
    return config


def setup_logging(project_root: Path, config: dict[str, Any]) -> logging.Logger:
    log_path = project_root / config["logging"].get("agent_log_path", "logs/agent.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    return logging.getLogger("autonomous_qwen_agent")


def build_agent(project_root: Path) -> Agent:
    config = load_config(project_root)
    logger = setup_logging(project_root, config)
    safety = SafetyManager(
        project_root=project_root,
        blocked_patterns=config["safety"].get("blocked_command_patterns", []),
        shell_timeout=config["agent"]["shell_timeout"],
    )
    memory = SQLiteMemory(project_root / config["memory"]["database_path"])
    llm_client = OllamaClient(
        endpoint=config["llm"]["endpoint"],
        model=config["llm"]["model"],
        timeout=config["llm"]["timeout"],
    )
    tool_registry = build_tool_registry(
        project_root=project_root,
        safety=safety,
        memory=memory,
        tool_log_path=project_root / config["logging"].get("tool_log_path", "logs/tool_calls.jsonl"),
    )
    executor = ToolExecutor(tool_registry=tool_registry, logger=logger)
    planner = Planner()
    reflection = ReflectionManager(memory=memory, logger=logger)
    return Agent(
        llm_client=llm_client,
        planner=planner,
        executor=executor,
        reflection_manager=reflection,
        memory=memory,
        config=config,
        logger=logger,
    )


def print_banner(agent_name: str) -> None:
    print(f"{agent_name} CLI")
    print("Commands: /self_improve, /exit")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Burra Agent")
    parser.add_argument(
        "--telegram",
        action="store_true",
        help="Run the agent as a Telegram bot using TELEGRAM_BOT_TOKEN from .env",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = Path(__file__).resolve().parent
    agent = build_agent(project_root)

    if args.telegram:
        token = agent.config["telegram"]["bot_token"]
        if not token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is missing. Put it in .env before starting Telegram mode.")
        runner = TelegramBotRunner(
            token=token,
            agent=agent,
            logger=agent.logger,
            agent_name=agent.config["agent"]["name"],
            poll_interval=agent.config["telegram"]["poll_interval"],
            long_poll_timeout=agent.config["telegram"]["long_poll_timeout"],
        )
        runner.run()
        return

    print_banner(agent.config["agent"]["name"])

    while True:
        try:
            user_input = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not user_input:
            continue

        if user_input == "/exit":
            print("Bye.")
            break

        if user_input == "/self_improve":
            result = agent.run_self_improve()
            print(json.dumps(result, ensure_ascii=False, indent=2))
            continue

        result = agent.run(user_input)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

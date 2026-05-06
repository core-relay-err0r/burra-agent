# Burra Agent

Minimal local AI coding agent in Python for CLI workflows. The project runs against a local Ollama-compatible model endpoint and executes a safe `plan -> act -> observe -> reflect` loop inside a single project root.

## Features

- Interactive CLI chat
- Telegram bot mode via long polling
- Modular agent loop with planning, tool execution, observation, reflection, and final answer
- Local LLM backend via Ollama-compatible API
- File tools for reading, writing, appending, listing, and text search
- Safe shell command execution with timeout and dangerous-command blocking
- SQLite long-term memory for memories, tasks, reflections, and tool logs
- Session memory for short-term context
- Structured logs in `logs/agent.log` and `logs/tool_calls.jsonl`
- Safe `self_improve` mode for small local improvements inside `project_root`
- `pytest` test suite for safety, memory, tools, and loop behavior

## Limits

- MVP only: no web UI, no Docker, no background workers
- Tools intentionally stay small and local
- Shell execution is conservative and blocks clearly dangerous commands
- Memory retrieval uses simple SQL `LIKE` search instead of embeddings
- `self_improve` mode is intentionally narrow and prefers safe config or test changes

## Requirements

- Python 3.11+
- Ollama or any OpenAI-compatible local chat endpoint
- A locally available model such as `qwen3:32b`

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Ollama Setup

1. Install [Ollama](https://ollama.com/).
2. Pull the default model:

```bash
ollama pull qwen3:32b
```

3. Ensure Ollama is running locally.

Default endpoint:

```text
http://localhost:11434/api/chat
```

If `qwen3:32b` is too large, try:

- `qwen3:14b`
- `qwen2.5-coder:14b`
- `qwen2.5-coder:32b`
- `deepseek-coder`
- `llama3.1`

## Run

```bash
python3 main.py
```

Useful commands inside the CLI:

- Regular prompt: ask the agent to inspect files, write code, search text, create tasks, or run a safe command
- `/self_improve`: analyze recent logs, propose one safe improvement, run tests, and update the changelog if successful
- `/exit`: quit the CLI

## Telegram Bot Mode

Put your bot token into `.env`:

```text
TELEGRAM_BOT_TOKEN=your_bot_token_here
```

Then start the bot:

```bash
python3 main.py --telegram
```

The bot uses Telegram long polling, keeps a separate short-term session per `chat_id`, and routes normal text messages into the same Burra Agent loop.

Important: do not hardcode the token into source files. If a token was pasted into chat or committed anywhere, rotate it in BotFather and place the new one only in `.env`.

## Example Requests

```text
Inspect the repository and summarize open tasks.
Create a notes file with a short plan for this project.
Search for TODO in the current directory.
Run pytest -q
```

## Self Improve Mode

`/self_improve` does not grant unrestricted self-editing. The mode:

1. Reads recent logs
2. Looks for repeated, low-risk failures
3. Proposes one small improvement
4. Applies only safe local changes inside `project_root`
5. Adds or updates a test when relevant
6. Runs `pytest`
7. Updates `CHANGELOG.md` only if tests pass

If the change appears risky, the agent writes a patch file instead of applying it directly.

## Safety Warning

This project blocks high-risk commands and denies filesystem access outside the configured `project_root`, but it is still an automation system that can modify files and run shell commands. Review its outputs, keep it inside a controlled workspace, and do not point it at sensitive directories.

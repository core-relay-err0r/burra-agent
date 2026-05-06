# Architecture

## Agent Loop

The core loop lives in `agent/core.py` and follows:

1. Build context from the system prompt, user request, session memory, and recent tool observations
2. Ask the LLM for a JSON action
3. Parse and validate the JSON
4. If the action is a tool call, execute it through the executor
5. Observe the result and store it in session memory
6. Repeat until the model returns `final_answer`
7. Save a short reflection in SQLite

The planner, executor, and reflection modules are intentionally thin wrappers so they can evolve independently without rewriting the loop.

## Tools

Each tool implements the same `BaseTool` interface:

- name
- description
- validate arguments
- return structured results

Tools are registered in a tool registry and invoked by name. Current modules:

- `tools/file_tools.py`
- `tools/shell_tools.py`
- `tools/search_tools.py`
- `tools/task_tools.py`
- `tools/memory_tools.py`

Every tool call is logged to:

- `logs/tool_calls.jsonl`
- SQLite `tool_logs`

## Memory

Long-term memory is implemented in `memory/sqlite_memory.py` with the schema in `memory/schema.sql`.

Tables:

- `memories`
- `tasks`
- `reflections`
- `tool_logs`

The database is created automatically on first run at `data/agent.db`. Retrieval uses simple text matching with `LIKE`, which keeps the MVP dependency-free.

Short-term memory is kept in-process as a list of recent events for the current CLI session.
For Telegram mode, short-term memory is split by `chat_id`, so conversations do not overwrite each other.

## Safety Layer

`agent/safety.py` provides:

- project-root path checks
- write path validation
- dangerous shell command detection
- shell timeout defaults

The safety layer is used by both file tools and shell tools, so all file reads, writes, and shell commands are constrained consistently.

## Telegram Interface

`integrations/telegram_bot.py` adds a lightweight Telegram transport without extra bot frameworks:

- uses long polling via the Telegram Bot API
- parses text messages only
- maps each `chat_id` to its own agent session
- supports `/start`, `/help`, and `/self_improve`

This keeps the MVP local and dependency-light while making the agent usable from a bot chat.

## Add a New Tool

1. Create a class that inherits from `BaseTool`
2. Define `name`, `description`, and `run(arguments)`
3. Use `SafetyManager` when touching files or shell
4. Return structured JSON-serializable data
5. Register the tool in `tools/__init__.py`
6. Add a test in `tests/`

## Replace the LLM Backend

The LLM abstraction is in `llm/client.py`. To add a new backend:

1. Implement a class that inherits from `LLMClient`
2. Return plain text from `chat(messages)`
3. Handle transport errors and timeouts cleanly
4. Instantiate the backend in `main.py` or a factory function based on config

Because the agent loop consumes only the generic client interface, backends can be swapped without changing the rest of the codebase.

## Self Improve

`/self_improve` is a guarded maintenance workflow:

1. Read recent agent and tool logs
2. Detect repeated low-risk issues
3. Pick one small improvement
4. Prefer safe config or test updates inside `project_root`
5. Run `pytest`
6. Update `CHANGELOG.md` only if tests pass

If the suggested improvement is risky, the system writes a patch file instead of applying it directly. The mode never installs dependencies or pushes code automatically.

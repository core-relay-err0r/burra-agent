# Burra Agent Quickstart

1. Install Ollama.
2. Download a model:

```bash
ollama pull qwen3:32b
```

3. Create a virtual environment:

```bash
python -m venv .venv
```

4. Activate it.

macOS/Linux:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Create `.env` from `.env.example`.

```bash
cp .env.example .env
```

7. Run the agent:

```bash
python3 main.py
```

Optional: run it as a Telegram bot after you add `TELEGRAM_BOT_TOKEN` to `.env`:

```bash
python3 main.py --telegram
```

If `qwen3:32b` is too heavy, try one of these model names in `.env`:

- `qwen3:14b`
- `qwen2.5-coder:14b`
- `qwen2.5-coder:32b`
- `deepseek-coder`
- `llama3.1`

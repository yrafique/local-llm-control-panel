<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
    <img src="docs/assets/hero-light.svg" width="760" alt="Local LLM control panel: a model on your Mac that can use tools. The question 'Show me the price history of Apple stock over the last 6 months' becomes the tool call get_stock_history with AAPL and 6mo, which returns seven price candles from $308.91 to $342.12.">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-8a35c2" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-555" alt="Python 3.11 or later">
  <img src="https://img.shields.io/badge/macOS-Apple_silicon-555" alt="macOS on Apple silicon">
</p>

> **Built on [mlx-omni-server](https://github.com/madroidmaq/mlx-omni-server) by madroidmaq.** That project runs the model and provides the OpenAI-style API. It is installed as a dependency, not copied here. This repository adds what sits around it: the control panel, the tools, document search and the scripts that run it all.

A language model on its own cannot look up a price or read your files. This project gives a small model, running on your own Mac, a set of tools it can ask for, and a chat window where you can watch it use them. The model stays on your machine; only the tools that need live data go online.

## See it

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-dark.png">
    <img src="docs/assets/panel-light.png" width="838" alt="The control panel in a browser. Real-time Finance is switched on, the user asks for six months of Apple stock prices, and the panel shows a candlestick chart with volume.">
  </picture>
</p>

A real session with a 1.5-billion-parameter model (`Qwen2.5-1.5B-Instruct-4bit`) on an M2 Pro with 16 GB of memory. The model chose the tool and its arguments. The panel ran it and drew the result.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-dark.svg">
    <img src="docs/assets/architecture-light.svg" width="680" alt="The control panel sends a question to mlx-omni-server, which runs an MLX model and returns a tool call. The panel runs the tool from a registry of 18 tools in 8 groups, which fetches prices, web results or documents. A script starts and stops the panel and the server. The panel, tools and script are in this repository; the rest are other projects.">
  </picture>
</p>

1. The panel sends your question to the server, with a description of each tool you switched on.
2. The model answers directly, or replies with a tool name and arguments.
3. The panel checks that the arguments are valid JSON and runs the tool.
4. It shows the result, or sends it back to the model for a written answer.

| Tool group | What it does | In the chat panel |
|---|---|---|
| Finance | Stock prices and history (Yahoo Finance), crypto prices (CoinGecko) | Yes |
| Web search, two groups | DuckDuckGo results, raw or summarised by the local model | Yes |
| Tables | Turns data into Markdown tables | With finance or web search |
| Voice | Speech to text (Whisper), text to speech | Yes |
| Documents | Splits PDF, text, Markdown and YouTube transcripts, stores them in ChromaDB and searches them | Adding files works; [asking does not yet](#limits) |
| Python code | Runs code and captures output and plots | From code only |
| File analysis | Summarises CSV, Excel, JSON and images | From code only |

Every tool registers its description and its function in [`server/tools/registry.py`](server/tools/registry.py), so adding one means adding a module and one entry there.

## Quick start

You need a Mac with Apple silicon, Python 3.11 or later (tested on 3.12) and [Poetry](https://python-poetry.org).

```bash
git clone https://github.com/yrafique/AI-Tools-MLX-Omni-Server.git
cd AI-Tools-MLX-Omni-Server

cp .env.example .env
sed -i '' -e 's/^LOG_LEVEL=.*/LOG_LEVEL=INFO/' \
          -e 's/_HOST=0.0.0.0/_HOST=127.0.0.1/' \
          -e 's#^DEFAULT_MODEL=.*#DEFAULT_MODEL=mlx-community/Qwen2.5-1.5B-Instruct-4bit#' .env

poetry lock && poetry install
./scripts/orchestrate.sh --start
```

The `sed` line fixes a log level that stops the server from starting, keeps both ports private to your Mac, and picks a small model. The first start downloads that model, under 1 GB. Then open <http://localhost:7006>.

```bash
./scripts/orchestrate.sh --status
./scripts/orchestrate.sh --stop
```

### Call it from code

Ask the server directly, and it returns the tool call for you to run:

```bash
curl -s http://localhost:7007/v1/chat/completions -H "Content-Type: application/json" -d '{
  "model": "mlx-community/Qwen2.5-1.5B-Instruct-4bit",
  "temperature": 0.1,
  "messages": [{"role": "user", "content": "What is 15 * 23 + 47?"}],
  "tools": [{"type": "function", "function": {
    "name": "calculate", "description": "Evaluate a mathematical expression",
    "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}}}]
}' | python3 -m json.tool
```

```json
"tool_calls": [{
  "id": "call_fac9d497",
  "type": "function",
  "function": {"name": "calculate", "arguments": "{\"expression\": \"15 * 23 + 47\"}"}
}]
```

Keep the temperature low. With 0.1 this request produced the right call 20 times out of 20. With the server default it managed 13; in one other run the model skipped the tool and answered 423, when the right answer is 392.

[`examples/tool_call_round_trip.py`](examples/tool_call_round_trip.py) shows the whole loop with the OpenAI SDK. The other [examples](examples/README.md) use LangChain.

Search your own documents without the chat:

```python
from server.tools.registry import execute_tool

execute_tool("ingest_document", {"file_path": "docs/CONFIGURATION_GUIDE.md"})
hits = execute_tool("query_knowledge_base", {"query": "How do I change the port?", "k": 3})
```

### Settings

These are the settings in `.env` that the running code reads. The file lists others that have no effect yet.

| Setting | Meaning |
|---|---|
| `DEFAULT_MODEL` | Model for the start-up test and for summarising web results |
| `API_HOST`, `API_PORT` | Where the server listens |
| `UI_HOST`, `UI_PORT` | Where the panel listens |
| `OPENAI_API_BASE` | Address the web search tool uses to reach the server; change it if you change the port |
| `LOG_LEVEL` | Must be upper case, for example `INFO` |
| `UI_ENABLED`, `AUTO_START_UI`, `RUN_SELFTEST` | What the start script does |

The chat uses the first model it finds in your Hugging Face cache, not `DEFAULT_MODEL`. See [larger models](docs/LARGER_MODELS.md).

## How well do small models choose tools?

Model size matters more than anything else here. In a spot check, ten questions were asked five times each, with eight finance and document tools on offer:

| Model | Right tool | Right tool and arguments |
|---|---:|---:|
| Qwen2.5 1.5B, 4-bit | 44 of 50 | 44 of 50 |
| Qwen2.5 0.5B, 4-bit | 28 of 50 | 22 of 50 |

The larger model failed every time on one question, "Search my documents for the refund policy". Ten questions are far too few for a benchmark, but they show where to look. Repeat it with [`tests/tool_choice_check.py`](tests/tool_choice_check.py); every answer is in [`docs/tool_choice_check.json`](docs/tool_choice_check.json).

## Design decisions

- **Use a maintained server, and build around it.** An earlier version had its own server, still in `server/app.py`, that looked for tool calls by matching text. `mlx-omni-server` parses them properly for each model family, so the start script now runs that instead.
- **Tools are off until you switch them on.** Small models use whatever they are offered, even to answer "hi". Fewer tools gives better answers.
- **Show tool results directly.** Prices and charts go straight to the screen, so the model cannot misquote them.
- **Treat tool arguments as untrusted.** Models send broken JSON and wrong types. [Five bugs](docs/BUG_FIXES.md) came from forgetting that.

<a id="limits"></a>

## Limits

- **Asking about documents in the chat fails.** The search runs, but its result goes back to the server in the wrong format. Searching from code works.
- **Python code runs without a sandbox**, with your permissions and no time limit. It is not connected to the chat. Keep it that way for a model you do not trust.
- **There is no login.** `REQUIRE_API_KEY` is not enforced, so keep both ports on `127.0.0.1`.
- **The sliders on the Settings tab are not connected** to the chat yet.
- **Web search quality is poor** with the current search package, which often returns unrelated pages.
- **The older tests do not pass.** `tests/test_chat.py` and `tests/test_direct_tool.py` were written for the earlier server.
- **Voice was not checked** for this page. It also needs `ffmpeg`.

## Project layout

```text
ui/ControlPanel.py     the Streamlit panel
server/tools/          the tools and their registry
scripts/orchestrate.sh start, stop, status
examples/              OpenAI SDK and LangChain examples
tests/                 spot check, older tests
docs/                  configuration, voice, bug notes
server/app.py, smart_router.py, agents/   earlier versions, not used by the start script
```

## Credits and licence

The code in this repository is under the [MIT licence](LICENSE).

- **[mlx-omni-server](https://github.com/madroidmaq/mlx-omni-server)**, MIT, copyright 2025 madroidmaq: the model server.
- **[MLX](https://github.com/ml-explore/mlx)** by Apple: the machine-learning framework underneath.
- **[chat-with-mlx](https://github.com/qnguyen3/chat-with-mlx)** and **mlx-chat-app**, both MIT: ideas for the document search. No code was copied.
- **[LangChain](https://github.com/langchain-ai/langchain), [ChromaDB](https://github.com/chroma-core/chroma) and [Streamlit](https://github.com/streamlit/streamlit)**: document search and the panel.

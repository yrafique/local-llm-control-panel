<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/hero-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/hero-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
    <img src="docs/assets/hero-light.svg" width="830" alt="Local LLM control panel. The question 'What is the default API port?' becomes a search. It lands on a map of 29 stored passages in four groups, one per document. Four passages are found. The first, from CONFIGURATION_GUIDE.md, contains the line API Port: 7007, and the model answers: The default API port is 7007.">
  </picture>
</p>

<p align="center">
  A chat panel, tools and document search for a language model that runs on your own Mac.<br>
  <a href="#see-it">See it</a> &nbsp;·&nbsp; <a href="#architecture">Architecture</a> &nbsp;·&nbsp; <a href="#quick-start">Quick start</a> &nbsp;·&nbsp; <a href="#limits">Limits</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-8a35c2" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-555" alt="Python 3.11 or later">
  <img src="https://img.shields.io/badge/macOS-Apple_silicon-555" alt="macOS on Apple silicon">
</p>

> **Built on [mlx-omni-server](https://github.com/madroidmaq/mlx-omni-server) by madroidmaq** (MIT). That project runs the model and serves the OpenAI-style API. It is installed as a dependency, and no code from it is copied here. This repository adds the control panel, the tools, the document search and the start script.

The picture above is a recorded run, not a mock-up. Each page is one stored passage, placed by the meaning of its text (the first two principal components of its embedding, which show 37% of the variation). The search, the four passages found and the answer are [in this file](docs/document_question_runs.json).

## See it

**Ask for live data.** The model picks `get_stock_history` and writes its arguments. The panel runs the tool and draws the result.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-chat-dark.webp">
    <img src="docs/assets/panel-chat-light.webp" width="830" alt="The chat. The user asks for the price history of Apple stock over the last six months, and the panel shows a candlestick chart with trading volume.">
  </picture>
</p>

**Ask your own files.** The model writes the search, reads four passages and answers in one sentence. This runs from the command line; [the chat cannot do it yet](#limits).

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/document-run-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/document-run-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/document-run-dark.svg">
    <img src="docs/assets/document-run-light.svg" width="830" alt="A recorded terminal run. The question is: Why did web search fail with a type error? The model searches the knowledge base, four passages come back from three files, and the answer is that the model sent max_results as the string 5 and the search library compared it with a number.">
  </picture>
</p>

**Add a document in the panel.** It is cut into passages, embedded and stored on disk.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-documents-dark.webp">
    <img src="docs/assets/panel-documents-light.webp" width="830" alt="The knowledge base page. CONFIGURATION_GUIDE.md has been uploaded, and a message says: Ingested 11 chunks.">
  </picture>
</p>

<details>
<summary><b>Two more views:</b> the raw tool call, and the model settings</summary>

<br>

The Tools tab shows exactly what the model sent back. Here it asks for `calculate` with `15 * 23 + 47`.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-tools-dark.webp">
    <img src="docs/assets/panel-tools-light.webp" width="830" alt="The Tools tab. The calculator is offered, the prompt is Calculate 15 * 23 + 47, and the JSON reply contains a tool call named calculate with that expression.">
  </picture>
</p>

The sidebar shows the loaded model. The sliders on this tab [are not connected to the chat yet](#limits).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-settings-dark.webp">
    <img src="docs/assets/panel-settings-light.webp" width="830" alt="The Settings tab, with the active model in the sidebar and controls for temperature, top-p and maximum tokens.">
  </picture>
</p>

</details>

Every view is real output, captured on 23 December 2026 with `Qwen2.5-1.5B-Instruct-4bit` on an M2 Pro with 16 GB of memory.

## Architecture

<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/architecture-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/architecture-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-dark.svg">
    <img src="docs/assets/architecture-light.svg" width="830" alt="On your Mac: the Streamlit control panel on port 7006 sends messages and a tool list to mlx-omni-server on port 7007, which runs the MLX model on the GPU and returns a tool call or text. The panel calls the tools, which use document search. Document search uses the MiniLM embedding model on the CPU and a Chroma database on disk. Online: Yahoo Finance, CoinGecko and DuckDuckGo over HTTPS, and Hugging Face for model files on the first run. The panel, tools and document search are in this repository.">
  </picture>
</p>

The server never runs a tool. It returns the tool's name and arguments, and the panel decides what happens next. [`scripts/orchestrate.sh`](scripts/orchestrate.sh) starts, checks and stops both processes.

## What happens in a tool call

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/tool-loop-dark.svg">
    <img src="docs/assets/tool-loop-light.svg" width="500" alt="Flow chart. A question goes to the model with a tool list. If the model asks for no tool, the panel asks again with streaming and prints the text. If the arguments are not valid JSON, the call is skipped. The tool runs, and failures become error results. Prices, tables and summaries are drawn as they came. Other results go back to the model in a second request; document results fail there with error 422. If the model asks for another tool, the panel stops with a warning.">
  </picture>
</p>

One question gets one round of tools. That keeps a small model from looping, and it also means the model cannot chain two lookups.

## How a document becomes an answer

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/documents-dark.svg">
    <img src="docs/assets/documents-light.svg" width="500" alt="Flow chart. Adding a file: PDF, text or Markdown only, cut into passages of 1,000 characters with 200 shared, turned into 384 numbers each, stored in Chroma. Asking: the model must write a search, the 20 nearest passages are found, 4 that differ are kept, and the model answers from those 4 with their sources.">
  </picture>
</p>

The top half is [`server/tools/rag.py`](server/tools/rag.py). The bottom half is [`examples/document_question.py`](examples/document_question.py), which stops when there is no search or no passage, so the model never answers from nothing.

## Under the hood

### Running the model

[MLX](https://github.com/ml-explore/mlx) is Apple's array library for Apple silicon, and `mlx-lm` generates text with it. `mlx-omni-server` puts a FastAPI service in front, with a tool-call reader for each model family. Speaking the OpenAI format means the panel, the OpenAI SDK, LangChain and `curl` can all use the same port.

### Calling tools safely, up to a point

Each tool is a JSON schema plus a Python function, listed in [`server/tools/registry.py`](server/tools/registry.py). The model's arguments are untrusted input, so [the panel](ui/ControlPanel.py) checks them before anything runs:

```python
try:
    tool_args = json.loads(tool_call["function"]["arguments"])
except json.JSONDecodeError as e:
    st.error(f"⚠️ Error parsing tool arguments: {e}")
```

Tools run inside the panel's own process, with your permissions. That is fine for a price lookup, but it is not a sandbox. The chat never offers the Python tool.

| Tool group | What it does | In the chat |
|---|---|---|
| Finance | Stock prices and history (Yahoo Finance), crypto prices (CoinGecko) | Yes |
| Web search, two groups | DuckDuckGo results, raw or summarised by the local model | Yes |
| Tables | Turns data into Markdown tables | With finance or web search |
| Voice | Speech to text (Whisper), text to speech | Yes |
| Documents | Adds and searches PDF, text and Markdown files | Adding works, asking does not |
| Python code | Runs code, captures output and plots | From code only |
| File analysis | Summarises CSV, Excel, JSON and images | From code only |

### Searching documents

```python
self.text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    length_function=len,
)
```

- **Passage size.** The embedding model, `all-MiniLM-L6-v2`, reads at most 256 tokens, and 1,000 characters is often more. In the recorded run, 21 of 29 passages ran over, so the search never saw their last lines. The language model still gets the whole passage. Shorter passages are the next thing to try.
- **Embedding on the CPU.** The model is about 90 MB, so it leaves the GPU to the language model.
- **Four passages that differ.** Maximal marginal relevance (MMR) takes the 20 nearest passages and keeps 4 that do not repeat each other. In the hero, that is why it picked one from each file.

That last choice has a cost, and the recorded runs show it. Seven questions over four files gave **three right answers, one partly right and three wrong**. For "Why did saying hi trigger a tool?", MMR dropped the passage with the answer; plain nearest-neighbour search finds it. Seven questions is a spot check, not a benchmark, and [every answer is here](docs/document_question_runs.json).

### Does a small model pick the right tool?

Model size matters more than anything else here. In a spot check, ten questions were asked five times each, with eight finance and document tools on offer:

| Model | Right tool | Right tool and arguments |
|---|---:|---:|
| Qwen2.5 1.5B, 4-bit | 44 of 50 | 44 of 50 |
| Qwen2.5 0.5B, 4-bit | 28 of 50 | 22 of 50 |

The larger model failed every time on one question, "Search my documents for the refund policy". Ten questions are far too few for a benchmark, but they show where to look. Repeat it with [`tests/tool_choice_check.py`](tests/tool_choice_check.py); every answer is in [`docs/tool_choice_check.json`](docs/tool_choice_check.json).


<details>
<summary>Every library and what it does here</summary>

| Library | Locked version | Job |
|---|---|---|
| [mlx-omni-server](https://github.com/madroidmaq/mlx-omni-server) | 0.3.4 | OpenAI-style API, model loading, reading tool calls |
| [MLX](https://github.com/ml-explore/mlx), mlx-lm | 0.29.3, 0.21.5 | Arrays on the GPU, text generation |
| [Streamlit](https://github.com/streamlit/streamlit) | 1.50.0 | The panel |
| [LangChain](https://github.com/langchain-ai/langchain) | 0.3.27 | File loaders, text splitter, Chroma wrapper |
| [Chroma](https://github.com/chroma-core/chroma) | 0.5.0 | Vector database in `./chroma_db` |
| sentence-transformers | 5.1.1 | Runs the embedding model |
| Plotly | 6.3.1 | Price charts |
| duckduckgo-search | 8.1.1 | Web results, no key needed |

</details>

## Quick start

You need a Mac with Apple silicon, Python 3.11 or later (tested on 3.12) and [Poetry](https://python-poetry.org).

```bash
git clone https://github.com/yrafique/local-llm-control-panel.git
cd local-llm-control-panel

cp .env.example .env
sed -i '' -e 's/_HOST=0.0.0.0/_HOST=127.0.0.1/' \
          -e 's#^DEFAULT_MODEL=.*#DEFAULT_MODEL=mlx-community/Qwen2.5-1.5B-Instruct-4bit#' .env

poetry lock && poetry install
./scripts/orchestrate.sh --start
```

The `sed` line keeps both ports private to your Mac and picks a small model. `poetry lock` is needed because the lock file is older than `pyproject.toml`. The first start downloads the model, under 1 GB. Then open <http://localhost:7006>.

```bash
./scripts/orchestrate.sh --status
./scripts/orchestrate.sh --stop
```

### Ask your own files

```bash
PYTHONPATH=. poetry run python examples/document_question.py \
  "Why did web search fail with a type error?" docs/BUG_FIXES.md
```

It prints the search, the passages with their file names, and the answer, as JSON. The first run downloads the embedding model, about 90 MB.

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

<details>
<summary>Settings in <code>.env</code> that the code reads</summary>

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

</details>

## Tests

| Check | Result, 23 December 2026 |
|---|---|
| Start script self-test: model list, then one chat reply | Passed |
| `examples/document_question.py`, seven questions | Three right, one partly, three wrong |
| `pytest tests` | 2 failed, 8 errors, 3 skipped: written for the earlier server |

`tests/tool_choice_check.py` gave the tool-choice table above.

## Design decisions

- **Use a maintained server, and build around it.** An earlier version had its own server, still in `server/app.py`. `mlx-omni-server` handles each model family, so the start script now runs that instead.
- **Tools are off until you switch them on.** Small models use whatever they are offered, even to answer "hi". Fewer tools gives better answers.
- **Show prices directly.** They go straight to the screen, so the model cannot misquote them.
- **Treat tool arguments as untrusted.** Models send broken JSON and wrong types. [Five bugs](docs/BUG_FIXES.md) came from forgetting that.

<a id="limits"></a>

## Limits

**Not finished**
- **Asking about documents in the chat fails** with error 422, because the search result goes back as an object and the server wants text. Clear the chat to continue.
- **Some controls do nothing yet:** the sliders on the Settings tab, the MMR switch, and the button that confirms clearing the knowledge base.
- **YouTube transcripts cannot be added.** The locked `youtube-transcript-api` no longer has the function the code calls.
- **Adding a file twice stores it twice.**
- **Web search quality is uneven.** The current search package sometimes returns unrelated pages.
- **Voice was not checked** for this page. It also needs `ffmpeg`.

**Security**
- **There is no login.** `REQUIRE_API_KEY` is not enforced, so keep both ports on `127.0.0.1`.
- **Python code runs without a sandbox**, with your permissions. Its `timeout` setting is ignored. Keep it away from a model you do not trust.
- **With document search on, the model can act on its own.** It may ask to add any PDF, text or Markdown file you can read, or to clear the knowledge base, and the panel does not ask you first.
- **Conversations are written to `logs/api.log`** in plain text.
- **Not everything stays offline.** Live-data tools send your query to outside services. Chroma and Streamlit have usage statistics switched on by default, and this project does not turn them off.
- **Load only models you trust.** The server allows a model repository to run its own code.

## Project layout

```text
ui/ControlPanel.py     the Streamlit panel
server/tools/          the tools and their registry
scripts/orchestrate.sh start, stop, status
examples/              document questions, OpenAI SDK and LangChain
tests/                 tool-choice check, older tests
docs/                  configuration, voice, bug notes, recorded runs
docs/assets/           pictures, and the scripts that make them
server/app.py, smart_router.py, agents/   earlier versions, not used by the start script
```

## Credits and licence

The code in this repository is under the [MIT licence](LICENSE).

- **[mlx-omni-server](https://github.com/madroidmaq/mlx-omni-server)**, MIT, copyright 2025 madroidmaq: the model server.
- **[MLX](https://github.com/ml-explore/mlx)** by Apple: the machine-learning framework underneath.
- **[chat-with-mlx](https://github.com/qnguyen3/chat-with-mlx)** and **mlx-chat-app**, both MIT: ideas for the document search. No code was copied.
- **[LangChain](https://github.com/langchain-ai/langchain), [ChromaDB](https://github.com/chroma-core/chroma) and [Streamlit](https://github.com/streamlit/streamlit)**: document search and the panel.

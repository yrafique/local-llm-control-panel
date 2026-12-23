<p align="center">
  <picture>
    <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="docs/assets/hero-phone-dark.svg">
    <source media="(max-width: 600px)" srcset="docs/assets/hero-phone-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.svg">
    <img src="docs/assets/hero-light.svg" width="830" alt="Local LLM control panel. The question 'What is the default API port?' becomes a search. It lands on a map of 38 stored passages in four groups, one per document. Four passages are found, all from the configuration guide. The first contains the line API_PORT=7007, and the model answers: The default API port is 7007.">
  </picture>
</p>

<p align="center">
  A chat panel, tools and document search for a language model that runs on your own Mac.<br>
  <a href="#see-it">See it</a> &nbsp;·&nbsp; <a href="#architecture">Architecture</a> &nbsp;·&nbsp; <a href="#quick-start">Quick start</a> &nbsp;·&nbsp; <a href="#limits">Limits</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-8a35c2" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.11_to_3.13-555" alt="Python 3.11 to 3.13">
  <img src="https://img.shields.io/badge/macOS-Apple_silicon-555" alt="macOS on Apple silicon">
</p>

> **Built on [mlx-omni-server](https://github.com/madroidmaq/mlx-omni-server) by madroidmaq** (MIT). That project runs the model and serves the OpenAI-style API. It is installed as a dependency, and no code from it is copied here. This repository adds the control panel, the tools, the document search and the start script.

The picture above is a recorded run, not a mock-up. Each page is one stored passage, placed by the meaning of its text (the first two principal components of its embedding, which show 35% of the variation). The search, the four passages found and the answer are [in this file](docs/document_question_runs.json).

## See it

**Ask for live data.** The model picks `get_stock_history` and writes its arguments. The panel runs the tool and draws the result.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-chat-dark.webp">
    <img src="docs/assets/panel-chat-light.webp" width="830" alt="The chat. The user asks for the price history of Apple stock over the last six months, and the panel shows a candlestick chart with trading volume.">
  </picture>
</p>

**Ask your own files.** The model writes the search, reads four passages and answers in one sentence. The second question has no answer in the documents, and it says so. That is at temperature 0; it [does not always](#fifty-questions-about-five-documents).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-ask-dark.webp">
    <img src="docs/assets/panel-ask-light.webp" width="830" alt="The chat, with documents switched on. Which days is the library closed? The model calls query_knowledge_base with the query library hours, and answers: The library is closed on Sunday and Monday. What is the library's Wi-Fi password? It answers: The library's Wi-Fi password is not specified in the documents provided.">
  </picture>
</p>

**Add a document in the panel.** It is cut into passages, embedded and stored on disk. These are the five sample documents from [`tests/documents`](tests/documents).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/panel-documents-dark.webp">
    <img src="docs/assets/panel-documents-light.webp" width="830" alt="The knowledge base page. walking_club_guide.md has been uploaded, and a message says: Ingested 3 chunks.">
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

The sidebar shows the loaded model. The values on this tab go with every message.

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
    <img src="docs/assets/tool-loop-light.svg" width="500" alt="Flow chart. A question goes to the model with a tool list. If the model asks for no tool, the panel asks again with streaming and prints the text. If the arguments are not valid JSON, the call is skipped. The tool runs; a failure, or a tool that is switched off, becomes an error result. Prices, tables and summaries are drawn as they came. Other results go back to the model in a second request, document passages as plain text. If the model asks for another tool, the panel stops with a warning.">
  </picture>
</p>

One question gets one round of tools. That keeps a small model from looping, and it also means the model cannot chain two lookups.

## How a document becomes an answer

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/documents-dark.svg">
    <img src="docs/assets/documents-light.svg" width="500" alt="Flow chart. Adding a file: PDF, text or Markdown only, cut into passages of up to 254 tokens with 50 shared, turned into 384 numbers each, stored in Chroma. Asking: the model must write a search, the 20 nearest passages are found, 4 that differ are kept, and the model answers in one sentence. If the answer is not in them it should say so, but may guess.">
  </picture>
</p>

Adding and searching are in [`server/tools/rag.py`](server/tools/rag.py), and asking is in [the panel](ui/ControlPanel.py). With documents switched on, the panel makes the model search first. Left to choose, the 1.5B model never searched in 50 questions and answered from memory.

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

The panel also refuses a tool that is not switched on, because small models sometimes name one.

Tools run with your permissions. The Python tool gets a process of its own, and when its time is up that process is killed together with everything it started. That is a time limit, [not a sandbox](#limits). The chat never offers the Python tool.

| Tool group | What it does | In the chat |
|---|---|---|
| Finance | Stock prices and history (Yahoo Finance), crypto prices (CoinGecko) | Yes |
| Web search, two groups | DuckDuckGo results, raw or summarised by the local model | Yes |
| Tables | Turns data into Markdown tables | With finance or web search |
| Voice | Speech to text (Whisper), text to speech | Yes |
| Documents | Adds PDF, text and Markdown files and YouTube transcripts, and searches them | Yes; the model can only search |
| Python code | Runs code with a time limit, captures output and plots | From code only |
| File analysis | Summarises CSV, Excel, JSON and images | From code only |

### Searching documents

```python
self.text_splitter = RecursiveCharacterTextSplitter.from_huggingface_tokenizer(
    model.tokenizer,
    chunk_size=model.max_seq_length - 2,
    chunk_overlap=50,
)
```

- **Passage size.** The embedding model, `all-MiniLM-L6-v2`, reads at most 256 tokens, two of them markers. Passages used to be 1,000 characters, and 21 of 29 ran over in an earlier recording, so the search never saw their last lines. Now they are measured in the model's own tokens and none does.
- **Embedding on the CPU.** The model is about 90 MB, so it leaves the GPU to the language model.
- **Four passages that differ.** Maximal marginal relevance (MMR) takes the 20 nearest passages and keeps 4 that do not repeat each other. Turned up too far, it throws away the right one: at the usual weight of 0.5 it lost the answer to 2 of 24 questions, at 0.8 to none.

### Fifty questions about five documents

[Fifty fixed questions](tests/document_questions.json) about [five invented documents](tests/documents), asked in the real chat, a new conversation each time. Forty have an answer in the documents. Ten do not, and there the right answer is to say so. The questions and the pass rule were written before any tuning; 30 were used to tune, and 20 were held out.

| Right answers in each run | Before | After |
|---|---:|---:|
| **All 50** | 9, 8, 9 | **44, 43, 43, 44** |
| Used for tuning, 30 | 4, 4, 5 | 26, 24, 25, 24 |
| Held out, 20 | 5, 4, 4 | 18, 19, 18, 20 |
| Has an answer, 40 | 3, 1, 3 | 38, 36, 38, 37 |
| Has no answer, 10 | 6, 7, 6 | 6, 7, 5, 7 |

"Before" is the same chat with only the error that blocked document questions fixed. Both sides used the 1.5B model at temperature 0.7.

- **Most of the gain is that it searches at all.** Before, it never searched the documents and mostly answered from memory.
- **Finding is easy here.** The right passage was among the four in 159 of 160 tries, but these are five short documents. A large collection will be harder.
- **It still invents answers.** Asked something the documents do not say, it failed to say so in 15 of 40 tries, and mostly made something up, such as a founding year for the walking club.
- **The rule only looks for words.** It passes an answer that contradicts itself if the right words are there. In a hand check of ten verdicts, eight were fair and two too kind. It can also be too strict.

Every question, search, passage, answer and verdict is in [`docs/document_question_check.json`](docs/document_question_check.json), and the tuning steps are in [`docs/document_question_tuning.json`](docs/document_question_tuning.json). Real documents are harder: seven questions about this project's own technical notes gave [three right answers, one partly right and three wrong](docs/document_question_runs.json).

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

You need a Mac with Apple silicon, Python 3.11 to 3.13 (tested on 3.12) and [Poetry](https://python-poetry.org).

```bash
git clone https://github.com/yrafique/local-llm-control-panel.git
cd local-llm-control-panel

cp .env.example .env
sed -i '' -e 's/_HOST=0.0.0.0/_HOST=127.0.0.1/' \
          -e 's#^DEFAULT_MODEL=.*#DEFAULT_MODEL=mlx-community/Qwen2.5-1.5B-Instruct-4bit#' .env

poetry install
./scripts/orchestrate.sh --start
```

The `sed` line keeps both ports private to your Mac and picks a small model. The first start downloads the model, under 1 GB. Then open <http://localhost:7006>.

```bash
./scripts/orchestrate.sh --status
./scripts/orchestrate.sh --stop
```

### Ask your own files

In the panel, switch on **RAG**, add a file and ask. From the command line:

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
| `LOG_LEVEL` | How much the server logs, for example `INFO` |
| `TEMPERATURE`, `TOP_P`, `MAX_TOKENS` | Where the controls on the Settings tab start |
| `UI_ENABLED`, `AUTO_START_UI`, `RUN_SELFTEST` | What the start script does |

The chat uses the first model it finds in your Hugging Face cache, not `DEFAULT_MODEL`. See [larger models](docs/LARGER_MODELS.md).

</details>

## Tests

| Check | Result, 23 December 2026 |
|---|---|
| Start script self-test: model list, then one chat reply | Passed |
| `poetry run pytest`, with the server running and `ffmpeg` installed | 42 passed, 1 skipped |
| `tests/document_question_check.py`, 50 questions | 43 or 44 right, [see above](#fifty-questions-about-five-documents) |
| Every control in the real panel, YouTube import, Python time limit | [Recorded here](docs/panel_check.json) |

The skipped test needs two models. The web search test also skips when the search service does not answer, which happened in one run. `tests/tool_choice_check.py` gave the tool-choice table above.

## Design decisions

- **Use a maintained server, and build around it.** An earlier version had its own server, still in `server/app.py`. `mlx-omni-server` handles each model family, so the start script now runs that instead.
- **Tools are off until you switch them on.** Small models use whatever they are offered, even to answer "hi". Fewer tools gives better answers.
- **Show prices directly.** They go straight to the screen, so the model cannot misquote them.
- **Treat tool arguments as untrusted.** Models send broken JSON and wrong types. [Five bugs](docs/BUG_FIXES.md) came from forgetting that.

<a id="limits"></a>

## Limits

**Not finished**
- **Small models guess.** With documents on, a wrong or invented answer looks as sure as a right one. Open "Tool result" in the chat to read the passages.
- **With documents on, every message triggers a search,** even "hi", and every search stays in the conversation. Clear the chat now and then.
- **Adding a file twice stores it twice.**
- **YouTube sometimes refuses.** It blocked some of the requests while this was tested, and the same video worked a minute later. Only English captions are read.
- **Web search quality is uneven.** The current search package sometimes returns unrelated pages.
- **Voice is only partly checked.** Speech to text read the sample recording correctly; the microphone and the spoken replies were not tried. It needs `ffmpeg`.

**Security**
- **There is no login.** `REQUIRE_API_KEY` is not enforced, so keep both ports on `127.0.0.1`.
- **The Python tool is not a sandbox.** The code can read and change your files, use the network and see your environment variables, and nothing limits its memory. Only its running time is limited, to 30 seconds unless you ask for more, and never above 120. A program written to detach itself fully could outlive that. Keep the tool away from a model you do not trust.
- **Conversations are written to `logs/api.log`** in plain text.
- **Not everything stays offline.** Live-data tools send your query to outside services. Chroma and Streamlit have usage statistics switched on by default, and this project does not turn them off.
- **Load only models you trust.** The server allows a model repository to run its own code.

## Project layout

```text
ui/ControlPanel.py     the Streamlit panel
server/tools/          the tools and their registry
scripts/orchestrate.sh start, stop, status
examples/              document questions, OpenAI SDK and LangChain
tests/                 pytest suite, 50 document questions, tool-choice check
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

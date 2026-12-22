# Five bugs worth remembering

Short notes on five problems found while using the panel with 3B models, in October 2025.
Each one is a case of trusting model output or an outside service too much.

| Symptom | Cause | Fix | Where |
|---|---|---|---|
| Web search failed with `'>=' not supported between instances of 'int' and 'str'` | The model sent `max_results` as the string `"5"`, and the search library compared it with a number | Convert the argument to an integer before use, and fall back to 5 | `server/tools/enhanced_web_search.py`, `search_web_enhanced` |
| Web search returned "no results" at random | DuckDuckGo sometimes answers the first request with an empty list | Up to three attempts, waiting 1 s and then 2 s, with a log line for each and a message that explains rate limits | `server/tools/enhanced_web_search.py`, `search_web_enhanced` |
| "Is Apple a buy or sell?" went to web search instead of the stock tool | The tool description only mentioned ticker symbols | A company-name-to-ticker table, and a tool description and system prompt that say names work | `server/tools/financial_data.py`, `get_stock_price` |
| The whole panel crashed on some questions | The model produced invalid JSON for a tool call, and the panel parsed it without a guard | Catch the parse error, show the raw arguments, skip that call and carry on | `ui/ControlPanel.py`, tool-call loop |
| Saying "hi" triggered a tool | The table formatter was offered to the model on every request, even with every switch off | Offer it only when web search or finance is on, and tell the model when not to use tools | `ui/ControlPanel.py`, tool selection |

## What they have in common

- **Tool arguments are untrusted input.** The model picks the types and sometimes breaks the JSON, so every tool should check what it receives.
- **Offer fewer tools.** A small model uses whatever it is given. Leaving a tool out works better than asking the model not to use it.
- **The description is the interface.** The model only knows what a tool can do from its description text.

One of these is still open in part: the panel's prompt asks the model to search instead of inventing figures, but nothing checks that it did.

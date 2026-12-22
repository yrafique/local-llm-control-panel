# Using a larger model

The server loads a model when a request names it, not when it starts. Any MLX model that `mlx-omni-server`
supports works: send its Hugging Face name in the `model` field, and the first request downloads and loads it.

```bash
curl -s http://localhost:7007/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "lmstudio-community/gpt-oss-20b-MLX-8bit",
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 100
  }' | python3 -m json.tool
```

## What to expect

- `gpt-oss-20b` at 8 bits is about 12 GB on disk and needs at least that much free memory. Close other apps on a 16 GB Mac, or pick a 7B model.
- The first request waits for the model to load. Later requests reuse it.
- Tool calling depends on the model. Test yours with `examples/tool_call_round_trip.py` before relying on it.

## Which model the panel uses

`DEFAULT_MODEL` in `.env` is used by the start-up self-test and by enhanced web search. The chat in the panel uses
the **first model the server lists**, taken from your Hugging Face cache in no fixed order. If you have several,
check the "Active Model" box in the sidebar.

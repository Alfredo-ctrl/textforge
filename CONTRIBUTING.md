# Contributing

textforge grows by adding text operations. An operation is one function in `textforge/text.py` plus one CLI command and one MCP tool when it makes sense.

Rules:

- One operation does one thing. Keep it under 30 lines if you can.
- Pure stdlib: no new dependencies unless there is no other way.
- Never break the JSON contract: every command must keep printing valid JSON.
- Add a test in `tests/test_text.py` that exercises the new operation.
- Run `python -m unittest` before opening a PR.

That's it.

# Contributing

textforge grows by adding text functions. One function is one entry in `textforge/text.py` plus one CLI subcommand.

Rules:

- One function does one thing. Pure stdlib, no downloads.
- Never break the JSON contract: every command prints JSON, errors go to stderr as `{"error": ...}`.
- A new feature touches code, test, README, MCP description and example in the same commit.
- Add a test in `tests/test_text.py` for anything new.
- Run `python -m unittest discover -s tests` before opening a PR.
- One commit per change, with a message that says why, not just what.

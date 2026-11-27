"""MCP server over stdio. Hand-rolled JSON-RPC, no MCP SDK.

Tools: clean_text, tokenize, sentences, word_freq, ngrams, keywords,
stats, summarize, describe, slugify.
"""

import json
import sys

from . import (
    __version__,
    clean_text,
    describe,
    keywords,
    ngrams,
    sentences,
    slugify,
    stats,
    summarize,
    tokenize,
    word_freq,
)

TOOLS = [
    {
        "name": "clean_text",
        "description": "Tidy a string: collapse whitespace, lowercase, optional punctuation removal.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to clean"},
                "lower": {"type": "boolean", "description": "Lowercase (default true)"},
                "strip_punct": {"type": "boolean", "description": "Drop punctuation (default false)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "tokenize",
        "description": "Split text into word tokens.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to split"},
                "keep_punct": {"type": "boolean", "description": "Keep punctuation as tokens (default false)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "sentences",
        "description": "Split text into sentences.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to split"}},
            "required": ["text"],
        },
    },
    {
        "name": "word_freq",
        "description": "Word counts, most common first. Optional stopwords filter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to count"},
                "n": {"type": "integer", "description": "How many words to return"},
                "stopwords": {"type": "boolean", "description": "Drop filler words (default false)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "ngrams",
        "description": "n-grams with counts, most common first (default bigrams).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to scan"},
                "n": {"type": "integer", "description": "n for n-grams (default 2)"},
                "stopwords": {"type": "boolean", "description": "Drop filler words first (default false)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "keywords",
        "description": "Top content words by frequency, filler words dropped.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to scan"},
                "n": {"type": "integer", "description": "How many keywords (default 10)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "stats",
        "description": "Counts and averages: words, sentences, reading time, lexical diversity.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to measure"}},
            "required": ["text"],
        },
    },
    {
        "name": "summarize",
        "description": "Extractive summary: the n sentences with the most frequent content words.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to summarize"},
                "n": {"type": "integer", "description": "How many sentences (default 3)"},
            },
            "required": ["text"],
        },
    },
    {
        "name": "describe",
        "description": "Stats plus top 5 keywords in one dict.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to describe"}},
            "required": ["text"],
        },
    },
    {
        "name": "slugify",
        "description": "Turn a title into a URL slug.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Title to slugify"}},
            "required": ["text"],
        },
    },
]


def _text_result(payload):
    return {"content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}]}


def _dispatch_tool(name, args):
    if name == "clean_text":
        return _text_result({"text": clean_text(args["text"], lower=args.get("lower", True),
                                         strip_punct=args.get("strip_punct", False))})
    if name == "tokenize":
        return _text_result({"tokens": tokenize(args["text"], keep_punct=args.get("keep_punct", False))})
    if name == "sentences":
        return _text_result({"sentences": sentences(args["text"])})
    if name == "word_freq":
        freq = word_freq(args["text"], n=args.get("n"), stopwords=args.get("stopwords", False))
        return _text_result({"freq": [[w, c] for w, c in freq]})
    if name == "ngrams":
        grams = ngrams(args["text"], n=args.get("n", 2), stopwords=args.get("stopwords", False))
        return _text_result({"ngrams": [[g, c] for g, c in grams]})
    if name == "keywords":
        return _text_result({"keywords": [[w, c] for w, c in keywords(args["text"], n=args.get("n", 10))]})
    if name == "stats":
        return _text_result(stats(args["text"]))
    if name == "summarize":
        return _text_result({"summary": summarize(args["text"], n=args.get("n", 3))})
    if name == "describe":
        out = describe(args["text"])
        out["top_keywords"] = [[w, c] for w, c in out["top_keywords"]]
        return _text_result(out)
    if name == "slugify":
        return _text_result({"slug": slugify(args["text"])})
    raise ValueError(f"unknown tool '{name}'")


def run():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method", "")
        req_id = req.get("id")
        if method in ("notifications/initialized", "notifications/cancelled"):
            continue
        if method == "initialize":
            result = {
                "protocolVersion": req.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "textforge", "version": __version__},
            }
            resp = {"result": result}
        elif method == "ping":
            resp = {"result": {}}
        elif method == "tools/list":
            resp = {"result": {"tools": TOOLS}}
        elif method == "tools/call":
            try:
                resp = {"result": _dispatch_tool(req["params"]["name"], req["params"].get("arguments", {}))}
            except Exception as e:
                resp = {"result": {"content": [{"type": "text", "text": json.dumps({"error": str(e)})}], "isError": True}}
        else:
            resp = {"error": {"code": -32601, "message": f"method not found: {method}"}}
        if req_id is not None:
            print(json.dumps({"jsonrpc": "2.0", "id": req_id, **resp}), flush=True)

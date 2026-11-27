"""textforge command line. JSON in, JSON out.

Text comes from --text, --input (a file) or stdin, in that order.
"""

import argparse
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


def _exit_error(msg):
    print(json.dumps({"error": msg}), file=sys.stderr)
    raise SystemExit(1)


def _print_result(payload):
    print(json.dumps(payload, ensure_ascii=False))


def _read_text(args):
    if args.text is not None:
        return args.text
    if args.input:
        try:
            with open(args.input, encoding="utf-8") as f:
                return f.read()
        except (OSError, UnicodeDecodeError) as e:
            _exit_error(f"can't read '{args.input}': {e}")
    data = sys.stdin.read()
    if not data:
        _exit_error("give text with --text, --input, or pipe it in")
    return data


def cmd_clean(args):
    try:
        out = clean_text(_read_text(args), lower=args.lower,
                         strip_punct=args.strip_punct)
    except ValueError as e:
        _exit_error(str(e))
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(out)
        except OSError as e:
            _exit_error(f"can't write '{args.output}': {e}")
    _print_result({"text": out})


def cmd_tokens(args):
    try:
        _print_result({"tokens": tokenize(_read_text(args), keep_punct=args.keep_punct)})
    except ValueError as e:
        _exit_error(str(e))


def cmd_sentences(args):
    try:
        _print_result({"sentences": sentences(_read_text(args))})
    except ValueError as e:
        _exit_error(str(e))


def cmd_freq(args):
    try:
        freq = word_freq(_read_text(args), n=args.n,
                         stopwords=args.stopwords)
        _print_result({"freq": [[w, c] for w, c in freq]})
    except ValueError as e:
        _exit_error(str(e))


def cmd_ngrams(args):
    try:
        grams = ngrams(_read_text(args), n=args.n, stopwords=args.stopwords)
        _print_result({"ngrams": [[g, c] for g, c in grams]})
    except ValueError as e:
        _exit_error(str(e))


def cmd_keywords(args):
    try:
        _print_result({"keywords": [[w, c] for w, c in keywords(_read_text(args), n=args.n)]})
    except ValueError as e:
        _exit_error(str(e))


def cmd_stats(args):
    try:
        _print_result(stats(_read_text(args)))
    except ValueError as e:
        _exit_error(str(e))


def cmd_summary(args):
    try:
        _print_result({"summary": summarize(_read_text(args), n=args.n)})
    except ValueError as e:
        _exit_error(str(e))


def cmd_describe(args):
    try:
        out = describe(_read_text(args))
        out["top_keywords"] = [[w, c] for w, c in out["top_keywords"]]
        _print_result(out)
    except ValueError as e:
        _exit_error(str(e))


def cmd_slug(args):
    try:
        _print_result({"slug": slugify(_read_text(args))})
    except ValueError as e:
        _exit_error(str(e))


def cmd_mcp(args):
    from .mcp_server import run

    run()


def _text_args(p):
    p.add_argument("--text", help="Text to work on")
    p.add_argument("--input", "-i", help="Read text from this file")
    return p


def main(argv=None):
    parser = argparse.ArgumentParser(prog="textforge", description="Small text tools: clean, count, rank and summarize.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = _text_args(sub.add_parser("clean", help="Tidy text: lowercase, collapse whitespace, optional punctuation."))
    p.add_argument("--no-lower", dest="lower", action="store_false", help="Keep the original case")
    p.add_argument("--strip-punct", action="store_true", help="Drop punctuation")
    p.add_argument("--output", "-o", help="Also write the clean text to this file")
    p.set_defaults(func=cmd_clean, lower=True)

    p = _text_args(sub.add_parser("tokens", help="Split text into word tokens."))
    p.add_argument("--keep-punct", action="store_true", help="Keep punctuation as tokens too")
    p.set_defaults(func=cmd_tokens)

    p = _text_args(sub.add_parser("sentences", help="Split text into sentences."))
    p.set_defaults(func=cmd_sentences)

    p = _text_args(sub.add_parser("freq", help="Word counts, most common first."))
    p.add_argument("-n", type=int, help="How many words to show")
    p.add_argument("--stopwords", action="store_true", help="Drop filler words")
    p.set_defaults(func=cmd_freq)

    p = _text_args(sub.add_parser("ngrams", help="n-grams with counts, most common first."))
    p.add_argument("-n", type=int, default=2, help="n for n-grams (default 2)")
    p.add_argument("--stopwords", action="store_true", help="Drop filler words first")
    p.set_defaults(func=cmd_ngrams)

    p = _text_args(sub.add_parser("keywords", help="Top content words by frequency."))
    p.add_argument("-n", type=int, default=10, help="How many keywords (default 10)")
    p.set_defaults(func=cmd_keywords)

    p = _text_args(sub.add_parser("stats", help="Counts and averages for a text."))
    p.set_defaults(func=cmd_stats)

    p = _text_args(sub.add_parser("summary", help="Extractive summary: the n most informative sentences."))
    p.add_argument("-n", type=int, default=3, help="How many sentences (default 3)")
    p.set_defaults(func=cmd_summary)

    p = _text_args(sub.add_parser("describe", help="Stats plus top 5 keywords in one dict."))
    p.set_defaults(func=cmd_describe)

    p = _text_args(sub.add_parser("slug", help="Turn a title into a URL slug."))
    p.set_defaults(func=cmd_slug)

    p = sub.add_parser("mcp", help="Start the MCP server on stdio.")
    p.set_defaults(func=cmd_mcp)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()

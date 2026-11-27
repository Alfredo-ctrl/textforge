"""Tests for textforge. Pure stdlib, no fixtures needed."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from textforge import (  # noqa: E402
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

TEXT = "The quick brown fox jumps over the lazy dog. The dog was not amused. The fox ran away fast."
SPANISH = "El gato persiguió al ratón por la casa. El ratón se escondió detrás del sofá."


class TestClean(unittest.TestCase):
    def test_collapse_and_lower(self):
        self.assertEqual(clean_text("  Hello   WORLD\n\n"), "hello world")

    def test_no_lower(self):
        self.assertEqual(clean_text("Hello World", lower=False), "Hello World")

    def test_strip_punct(self):
        self.assertEqual(clean_text("Hello, world!", strip_punct=True), "hello world")

    def test_empty(self):
        self.assertEqual(clean_text("   "), "")

    def test_not_a_string(self):
        with self.assertRaises(ValueError):
            clean_text(42)


class TestTokenize(unittest.TestCase):
    def test_words(self):
        self.assertEqual(tokenize("Hello, world!"), ["Hello", "world"])

    def test_keep_punct(self):
        self.assertEqual(tokenize("Hi, there!", keep_punct=True),
                         ["Hi", ",", "there", "!"])

    def test_apostrophe(self):
        self.assertIn("don't", tokenize("I don't know"))

    def test_spanish_accents(self):
        self.assertIn("ratón", tokenize(SPANISH))


class TestSentences(unittest.TestCase):
    def test_split(self):
        self.assertEqual(len(sentences(TEXT)), 3)

    def test_empty(self):
        self.assertEqual(sentences(""), [])

    def test_one(self):
        self.assertEqual(sentences("Just one."), ["Just one."])


class TestFreq(unittest.TestCase):
    def test_most_common_first(self):
        freq = word_freq(TEXT)
        self.assertEqual(freq[0], ("the", 4))

    def test_limit(self):
        self.assertEqual(len(word_freq(TEXT, n=2)), 2)

    def test_stopwords(self):
        freq = word_freq(TEXT, stopwords=True)
        words = [w for w, _ in freq]
        self.assertNotIn("the", words)
        self.assertIn("fox", words)

    def test_bad_n(self):
        with self.assertRaises(ValueError):
            word_freq(TEXT, n=0)


class TestNgrams(unittest.TestCase):
    def test_bigrams(self):
        grams = ngrams("a b a b a", n=2)
        self.assertEqual(grams[0], ("a b", 2))

    def test_trigrams(self):
        grams = ngrams("a b c a b c", n=3)
        self.assertEqual(grams[0], ("a b c", 2))

    def test_too_short(self):
        self.assertEqual(ngrams("one", n=2), [])

    def test_bad_n(self):
        with self.assertRaises(ValueError):
            ngrams(TEXT, n=0)


class TestKeywords(unittest.TestCase):
    def test_top_words(self):
        kws = keywords(TEXT, n=3)
        self.assertEqual(kws[0][0], "fox")
        self.assertTrue(all(w not in ("the", "was", "not") for w, _ in kws))

    def test_spanish(self):
        kws = keywords(SPANISH, n=2)
        self.assertIn("ratón", [w for w, _ in kws])


class TestStats(unittest.TestCase):
    def test_counts(self):
        s = stats(TEXT)
        self.assertEqual(s["words"], 19)
        self.assertEqual(s["sentences"], 3)
        self.assertEqual(s["chars"], len(TEXT))
        self.assertGreater(s["lexical_diversity"], 0.5)
        self.assertLess(s["lexical_diversity"], 1.0)

    def test_empty(self):
        s = stats("")
        self.assertEqual(s["words"], 0)
        self.assertEqual(s["reading_time_minutes"], 0)

    def test_reading_time(self):
        s = stats("word " * 400)
        self.assertEqual(s["reading_time_minutes"], 2.0)


class TestSummarize(unittest.TestCase):
    def test_picks_top_sentences(self):
        s = summarize(TEXT, n=1)
        self.assertEqual(len(s), 1)
        self.assertIn("fox", s[0])

    def test_keeps_order(self):
        s = summarize(TEXT, n=2)
        self.assertEqual(s, sorted(s, key=TEXT.index))

    def test_more_than_available(self):
        self.assertEqual(len(summarize("One sentence.", n=5)), 1)

    def test_empty(self):
        self.assertEqual(summarize("", n=2), [])

    def test_bad_n(self):
        with self.assertRaises(ValueError):
            summarize(TEXT, n=0)


class TestDescribeAndSlug(unittest.TestCase):
    def test_describe(self):
        d = describe(TEXT)
        self.assertEqual(d["words"], 19)
        self.assertEqual(len(d["top_keywords"]), 5)

    def test_slug(self):
        self.assertEqual(slugify("Análisis y Minería de Datos!"), "analisis-y-mineria-de-datos")

    def test_slug_empty(self):
        self.assertEqual(slugify("!!!"), "")


class TestCli(unittest.TestCase):
    def test_stats_cli(self):
        res = subprocess.run(
            [sys.executable, "-m", "textforge.cli", "stats", "--text", TEXT],
            capture_output=True, text=True,
            cwd=os.path.join(os.path.dirname(__file__), ".."),
            env={**os.environ, "PYTHONPATH": os.path.join(os.path.dirname(__file__), "..")},
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["words"], 19)

    def test_clean_cli_from_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("  HELLO   world  ")
            path = f.name
        try:
            res = subprocess.run(
                [sys.executable, "-m", "textforge.cli", "clean", "--input", path],
                capture_output=True, text=True,
                cwd=os.path.join(os.path.dirname(__file__), ".."),
                env={**os.environ, "PYTHONPATH": os.path.join(os.path.dirname(__file__), "..")},
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(json.loads(res.stdout)["text"], "hello world")
        finally:
            os.unlink(path)

    def test_mcp_list(self):
        proc = subprocess.Popen(
            [sys.executable, "-m", "textforge.cli", "mcp"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            cwd=os.path.join(os.path.dirname(__file__), ".."),
            env={**os.environ, "PYTHONPATH": os.path.join(os.path.dirname(__file__), "..")},
        )
        req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        out, _ = proc.communicate(req, timeout=10)
        names = [t["name"] for t in json.loads(out)["result"]["tools"]]
        self.assertIn("summarize", names)
        self.assertIn("word_freq", names)


if __name__ == "__main__":
    unittest.main()

"""Clean a messy paragraph, count its words, pull keywords and a summary."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from textforge import clean_text, describe, keywords, summarize  # noqa: E402

RAW = """
    The quick brown fox jumps over the lazy dog. The dog was not amused
at all, and the fox knew it. The fox ran away fast, laughing all the way
home, while the dog stayed behind, thinking about what just happened.
"""

print("clean:", clean_text(RAW))
print("describe:", describe(RAW))
print("keywords:", keywords(RAW, n=5))
print("summary:", summarize(RAW, n=2))

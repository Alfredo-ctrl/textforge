"""Text tools. Pure stdlib, no models, no downloads.

Clean, count, rank and summarize plain text, so an agent can prep
a corpus before doing anything fancier with it.
"""

import math
import re
import string
import unicodedata
from collections import Counter

# short lists, just the usual filler words. English + Spanish, since
# Freddy works in both.
STOPWORDS_EN = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "of", "at",
    "by", "for", "with", "about", "as", "into", "like", "through", "after",
    "over", "between", "out", "against", "during", "without", "before",
    "under", "around", "among", "to", "from", "in", "on", "is", "are", "was",
    "were", "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "will", "would", "shall", "should", "can", "could", "may", "might",
    "must", "i", "you", "he", "she", "it", "we", "they", "me", "him", "her",
    "us", "them", "my", "your", "his", "its", "our", "their", "this", "that",
    "these", "those", "am", "not", "no", "yes", "so", "too", "very", "just",
    "also", "than", "then", "there", "here", "when", "where", "who", "whom",
    "which", "what", "how", "why", "all", "any", "both", "each", "few",
    "more", "most", "other", "some", "such", "only", "own", "same",
}

STOPWORDS_ES = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del",
    "en", "y", "o", "u", "que", "es", "son", "se", "su", "sus", "al", "lo",
    "como", "más", "pero", "por", "para", "con", "sin", "sobre", "entre",
    "cuando", "donde", "quien", "cual", "qué", "cómo", "porque", "si", "no",
    "ya", "también", "muy", "esto", "esta", "estos", "estas", "eso", "esa",
    "ese", "aquel", "aquella", "yo", "tú", "él", "ella", "nosotros",
    "vosotros", "ellos", "ellas", "me", "te", "le", "nos", "os", "les",
    "mi", "tu", "mis", "tus", "nuestro", "vuestro", "haber", "ser", "estar",
    "tener", "hacer", "poder", "decir", "ir", "ver", "dar", "saber",
    "querer", "llegar", "pasar", "deber", "poner", "parecer", "quedar",
    "creer", "hablar", "llevar", "dejar", "seguir", "encontrar", "llamar",
}

STOPWORDS = STOPWORDS_EN | STOPWORDS_ES

_WORD_RE = re.compile(r"\b[\w']+\b", re.UNICODE)
_SENT_RE = re.compile(r"(?<=[.!?])\s+")
_WS_RE = re.compile(r"\s+")


def _check_text(text):
    if not isinstance(text, str):
        raise ValueError("'text' has to be a string")
    return text


def clean_text(text, lower=True, strip_punct=False, collapse_ws=True):
    """Tidy a string: collapse whitespace, optional lowercase and punctuation."""
    text = _check_text(text)
    if collapse_ws:
        text = _WS_RE.sub(" ", text)
    text = text.strip()
    if strip_punct:
        text = text.translate(str.maketrans("", "", string.punctuation))
        text = _WS_RE.sub(" ", text).strip()
    if lower:
        text = text.lower()
    return text


def tokenize(text, keep_punct=False):
    """Split text into word tokens. Punctuation tokens only with keep_punct."""
    text = _check_text(text)
    words = _WORD_RE.findall(text)
    if not keep_punct:
        return words
    punct = re.findall(r"[^\w\s]", text)
    return words + punct


def sentences(text):
    """Split text into sentences on . ! ? followed by whitespace."""
    text = _check_text(text)
    text = _WS_RE.sub(" ", text).strip()
    if not text:
        return []
    return [s.strip() for s in _SENT_RE.split(text) if s.strip()]


def word_freq(text, n=None, stopwords=None):
    """Word counts, most common first. Pass stopwords=True to drop filler words."""
    tokens = [t.lower() for t in tokenize(text)]
    if stopwords:
        keep = STOPWORDS if stopwords is True else set(stopwords)
        tokens = [t for t in tokens if t not in keep]
    counts = Counter(tokens)
    if n is not None:
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise ValueError("'n' has to be a whole number from 1 up")
        return counts.most_common(n)
    return counts.most_common()


def ngrams(text, n=2, stopwords=False):
    """n-grams (default bigrams) with counts, most common first."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("'n' has to be a whole number from 1 up")
    tokens = [t.lower() for t in tokenize(text)]
    if stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    if len(tokens) < n:
        return []
    grams = Counter(tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1))
    return [(" ".join(g), c) for g, c in grams.most_common()]


def keywords(text, n=10, stopwords=True):
    """Top content words by frequency, filler words dropped by default."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("'n' has to be a whole number from 1 up")
    return word_freq(text, n=n, stopwords=stopwords)


def stats(text):
    """Counts and averages: words, sentences, reading time, lexical diversity."""
    text = _check_text(text)
    toks = tokenize(text)
    sents = sentences(text)
    words = len(toks)
    unique = len({t.lower() for t in toks})
    chars = len(text)
    avg_word = round(sum(len(t) for t in toks) / words, 2) if words else 0
    avg_sent = round(words / len(sents), 2) if sents else 0
    return {
        "chars": chars,
        "words": words,
        "sentences": len(sents),
        "unique_words": unique,
        "lexical_diversity": round(unique / words, 3) if words else 0,
        "avg_word_length": avg_word,
        "avg_sentence_length": avg_sent,
        "reading_time_minutes": round(words / 200, 2),
    }


def summarize(text, n=3):
    """Extractive summary: the n sentences with the most frequent content words."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 1:
        raise ValueError("'n' has to be a whole number from 1 up")
    sents = sentences(text)
    if not sents:
        return []
    if n >= len(sents):
        return sents
    freq = Counter(
        t.lower() for t in tokenize(text) if t.lower() not in STOPWORDS
    )
    if not freq:
        return sents[:n]
    scored = []
    for i, s in enumerate(sents):
        words = [t.lower() for t in tokenize(s)]
        # longer sentences get a small boost for content, not just length
        score = sum(freq.get(w, 0) for w in words) / math.sqrt(max(len(words), 1))
        scored.append((score, i, s))
    top = sorted(scored, key=lambda x: (-x[0], x[1]))[:n]
    return [s for _, _, s in sorted(top, key=lambda x: x[1])]


def describe(text):
    """One dict with the stats plus the top 5 keywords."""
    text = _check_text(text)
    out = stats(text)
    out["top_keywords"] = keywords(text, n=5)
    return out


def slugify(text):
    """Turn a title into a URL slug: lowercase, ascii, words joined with dashes."""
    text = _check_text(text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return text

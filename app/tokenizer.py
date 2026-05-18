"""
Agathiyam Tokenizer — Sandhi-aware Tamil tokenizer.
Handles vowel fusion, consonant doubling, and morphophonemic transformations.
"""

import re
import time
from dataclasses import dataclass, field
from typing import List, Dict, Tuple

# ---------------------------------------------------------------------------
# Tamil Unicode ranges
# ---------------------------------------------------------------------------
TAMIL_VOWELS      = "அஆஇஈஉஊஎஏஐஒஓஔ"
TAMIL_CONSONANTS  = "கங சஞடணதந பமயரலவழளறன"
TAMIL_VOWEL_MARKS = "\u0BBE\u0BBF\u0BC0\u0BC1\u0BC2\u0BC6\u0BC7\u0BC8\u0BCA\u0BCB\u0BCC"
PULLI             = "\u0BCD"   # virama / pulli

SANDHI_RULES: List[Tuple[str, str]] = [
    # Vowel sandhi: trailing vowel + leading vowel → fusion
    (r"([அஆ])([இஈ])", r"\1\2"),   # a + i variants
    (r"([உஊ])([அஆ])", r"வ"),      # u + a → va (approximant insertion)
    # Consonant doubling after short vowel before stop
    (r"([கசடதப])\1",  r"\1\1"),   # already doubled — keep
    # Pulli elision before vowel-initial suffixes
    (r"([க-ஹ])" + PULLI + r"([அ-ஔ])", r"\1\2"),
]

@dataclass
class Token:
    surface:   str
    start:     int
    end:       int
    tag:       str        = "WORD"   # WORD | PUNCT | NUM | UNK
    sandhi:    bool       = False    # was a sandhi transformation applied?
    morphemes: List[str]  = field(default_factory=list)


@dataclass
class TokenizerResult:
    tokens:          List[Token]
    original:        str
    sandhi_count:    int
    elapsed_ms:      float
    word_count:      int
    unique_tokens:   int
    oov_count:       int           # tokens with no known morpheme split


# ---------------------------------------------------------------------------
# Sandhi detector
# ---------------------------------------------------------------------------

def _apply_sandhi(text: str) -> Tuple[str, int]:
    """Apply all sandhi rules, return normalised text + number of changes."""
    changes = 0
    for pattern, replacement in SANDHI_RULES:
        new_text, n = re.subn(pattern, replacement, text)
        changes += n
        text = new_text
    return text, changes


# ---------------------------------------------------------------------------
# Morpheme splitter (rule-based, language-agnostic fallback)
# ---------------------------------------------------------------------------

# Common Tamil suffixes (verb/noun markers)
SUFFIXES = [
    "கள்", "இல்", "இன்", "ஆல்", "உடன்", "க்கு", "ஐ", "கிறேன்",
    "கிறான்", "கிறாள்", "கிறது", "கிறார்கள்", "ந்த", "ட்ட",
]

def _split_morphemes(token: str) -> List[str]:
    """Greedy suffix stripping to identify morpheme boundaries."""
    for suffix in sorted(SUFFIXES, key=len, reverse=True):
        if token.endswith(suffix) and len(token) > len(suffix):
            stem = token[: len(token) - len(suffix)]
            return [stem, suffix]
    return [token]


# ---------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------

_WORD_RE  = re.compile(r"[\u0B80-\u0BFF]+")   # Tamil Unicode block
_PUNCT_RE = re.compile(r"[.,!?;:\"'()\[\]{}\-–—/\\]")
_NUM_RE   = re.compile(r"\d+")


def tokenize(text: str, apply_sandhi: bool = True) -> TokenizerResult:
    """
    Tokenize Tamil text with optional sandhi normalisation.

    Parameters
    ----------
    text          : raw Tamil (or mixed) input string
    apply_sandhi  : whether to apply morphophonemic transformation rules

    Returns
    -------
    TokenizerResult with tokens, stats, and timing.
    """
    t0 = time.perf_counter()

    sandhi_count = 0
    working = text

    if apply_sandhi:
        working, sandhi_count = _apply_sandhi(text)

    tokens: List[Token] = []
    pos = 0

    for m in re.finditer(r"[\u0B80-\u0BFF]+|\d+|[.,!?;:()\[\]{}\-]|\S+", working):
        surface = m.group()
        start, end = m.span()

        if re.fullmatch(r"[\u0B80-\u0BFF]+", surface):
            tag      = "WORD"
            morphs   = _split_morphemes(surface)
        elif re.fullmatch(r"\d+", surface):
            tag, morphs = "NUM", [surface]
        elif re.fullmatch(r"[.,!?;:()\[\]{}\-]", surface):
            tag, morphs = "PUNCT", [surface]
        else:
            tag, morphs = "UNK", [surface]

        tokens.append(Token(
            surface=surface, start=start, end=end,
            tag=tag, sandhi=(sandhi_count > 0 and tag == "WORD"),
            morphemes=morphs,
        ))
        pos = end

    elapsed_ms   = (time.perf_counter() - t0) * 1000
    surfaces     = [t.surface for t in tokens]
    oov_count    = sum(1 for t in tokens if t.tag == "WORD" and len(t.morphemes) == 1)

    return TokenizerResult(
        tokens=tokens,
        original=text,
        sandhi_count=sandhi_count,
        elapsed_ms=round(elapsed_ms, 3),
        word_count=sum(1 for t in tokens if t.tag == "WORD"),
        unique_tokens=len(set(surfaces)),
        oov_count=oov_count,
    )


def batch_tokenize(texts: List[str], apply_sandhi: bool = True) -> List[TokenizerResult]:
    return [tokenize(t, apply_sandhi) for t in texts]

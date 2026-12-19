"""Evidence-preserving recovery of contaminated Chinese keyboard input."""

from .anomaly import AnomalyReport, analyze
from .candidates import HanziResult, reconstruct, resolve_all
from .lexicon import Lexicon, load_lexicon
from .normalize import Candidate, analyze_text
from .pinyin_engine import DecodeCandidate, DecodedText, Token, decode_text

__all__ = [
    "Candidate",
    "analyze_text",
    "DecodeCandidate",
    "DecodedText",
    "Token",
    "decode_text",
    "HanziResult",
    "reconstruct",
    "resolve_all",
    "Lexicon",
    "load_lexicon",
    "AnomalyReport",
    "analyze",
]

__version__ = "0.5.1"

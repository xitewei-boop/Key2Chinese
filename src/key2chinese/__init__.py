"""Evidence-preserving recovery of contaminated Chinese keyboard input."""

from .normalize import Candidate, analyze_text
from .pinyin_engine import DecodeCandidate, DecodedText, Token, decode_text

__all__ = [
    "Candidate",
    "analyze_text",
    "DecodeCandidate",
    "DecodedText",
    "Token",
    "decode_text",
]

__version__ = "0.2.0"

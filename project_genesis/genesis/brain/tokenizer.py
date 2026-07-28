"""
Character-level tokenizer.

Deliberately simple: the vocabulary is just every distinct character
that appears in your training corpus, plus nothing else. There is no
external tokenizer, no subword-merge table downloaded from anywhere --
even the notion of what a "word" is has to be learned by the network
itself from raw characters. This is part of what makes the brain
fully self-contained: nothing about language is handed to it in
advance.
"""

from __future__ import annotations

import json
from pathlib import Path


class CharTokenizer:
    """Maps characters to integer ids and back, based on a fixed
    vocabulary captured from a training corpus."""

    def __init__(self, vocab: list[str]) -> None:
        self.vocab = vocab
        self.stoi: dict[str, int] = {ch: i for i, ch in enumerate(vocab)}
        self.itos: dict[int, str] = {i: ch for i, ch in enumerate(vocab)}

    @classmethod
    def build(cls, text: str) -> "CharTokenizer":
        """Build a tokenizer from every distinct character in ``text``."""
        vocab = sorted(set(text))
        return cls(vocab)

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)

    def encode(self, text: str) -> list[int]:
        """Characters not seen during training are silently dropped
        rather than raising, so a stray unicode character in a prompt
        doesn't crash generation."""
        return [self.stoi[ch] for ch in text if ch in self.stoi]

    def decode(self, ids: list[int]) -> str:
        return "".join(self.itos[int(i)] for i in ids)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(self.vocab, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "CharTokenizer":
        vocab = json.loads(path.read_text(encoding="utf-8"))
        return cls(vocab)

"""
Runtime wrapper around the trained neural brain.

This is the "thinking" step: given some input text, it loads the
weights trained by train.py (nothing pretrained, nothing downloaded)
and generates a continuation, one character at a time, based entirely
on patterns it learned from your training corpus. No network call, no
external AI API -- once data/brain/model.pt exists, this runs
completely offline.

Loading is lazy (only happens on first .generate() call) so that
importing this module -- and therefore booting the rest of Genesis --
never requires torch or a trained model to be present.
"""

from __future__ import annotations

from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
BRAIN_DIR = _REPO_ROOT / "data" / "brain"


class BrainNotTrained(RuntimeError):
    """Raised when generate() is called before a model has been trained."""


class NeuralBrain:
    """Loads data/brain/model.pt + vocab.json on first use and turns a
    prompt into generated text."""

    def __init__(self, brain_dir: Path | None = None) -> None:
        self._brain_dir = brain_dir or BRAIN_DIR
        self._model = None
        self._tokenizer = None

    @property
    def is_trained(self) -> bool:
        return (self._brain_dir / "model.pt").exists() and (self._brain_dir / "vocab.json").exists()

    def _load(self) -> None:
        if self._model is not None:
            return
        if not self.is_trained:
            raise BrainNotTrained(
                f"No trained brain found at {self._brain_dir}. Run "
                "`python -m genesis.brain.train` first."
            )

        import torch

        from genesis.brain.model import MiniGPT
        from genesis.brain.tokenizer import CharTokenizer

        checkpoint = torch.load(self._brain_dir / "model.pt", map_location="cpu")
        self._tokenizer = CharTokenizer.load(self._brain_dir / "vocab.json")
        model = MiniGPT(**checkpoint["config"])
        model.load_state_dict(checkpoint["model_state"])
        model.eval()
        self._model = model

    def think(
        self,
        prompt: str,
        max_new_tokens: int = 200,
        temperature: float = 0.8,
        top_k: int = 40,
    ) -> str:
        """Generate a continuation of ``prompt``. Returns only the newly
        generated text, not the prompt itself."""
        import torch

        self._load()
        assert self._model is not None and self._tokenizer is not None

        ids = self._tokenizer.encode(prompt)
        if not ids:
            # Nothing in the prompt survived encoding (e.g. all-unseen
            # characters) -- seed with a single space instead of crashing.
            ids = self._tokenizer.encode(" ") or [0]

        idx = torch.tensor([ids], dtype=torch.long)
        out = self._model.generate(idx, max_new_tokens=max_new_tokens, temperature=temperature, top_k=top_k)
        generated_ids = out[0].tolist()[len(ids):]
        return self._tokenizer.decode(generated_ids)

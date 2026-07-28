"""
A small, decoder-only Transformer language model -- the same family of
architecture behind GPT-style models, just tiny (hundreds of thousands
to a few million parameters instead of hundreds of billions).

Nothing here is pretrained. Every weight starts random and is learned
from your training corpus by genesis/brain/train.py. That's what makes
this "the AI's own brain" rather than a call out to somebody else's
model: PyTorch here is only a math/tensor library (matrix
multiplication, automatic differentiation) -- it has no built-in
knowledge and makes no network calls. All the "knowledge" this model
ends up with comes entirely from the text you train it on.

Being small and trained on a small corpus means its output will be far
less coherent than a large model like Claude or GPT -- expect it to
pick up structure, tone, and some real patterns, but also produce
rambling or nonsensical stretches, especially early in training or
with little data. Quality improves with more training data and more
training steps.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class SelfAttentionHead(nn.Module):
    """A single causal self-attention head: each position can only
    attend to itself and earlier positions, so the model can never
    "peek" at the character it's supposed to predict."""

    def __init__(self, embed_dim: int, head_dim: int, block_size: int, dropout: float) -> None:
        super().__init__()
        self.key = nn.Linear(embed_dim, head_dim, bias=False)
        self.query = nn.Linear(embed_dim, head_dim, bias=False)
        self.value = nn.Linear(embed_dim, head_dim, bias=False)
        self.register_buffer("causal_mask", torch.tril(torch.ones(block_size, block_size)))
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, seq_len, _ = x.shape
        k = self.key(x)
        q = self.query(x)
        weights = q @ k.transpose(-2, -1) * (k.shape[-1] ** -0.5)
        weights = weights.masked_fill(self.causal_mask[:seq_len, :seq_len] == 0, float("-inf"))
        weights = F.softmax(weights, dim=-1)
        weights = self.dropout(weights)
        v = self.value(x)
        return weights @ v


class MultiHeadAttention(nn.Module):
    """Several attention heads run in parallel, each free to learn a
    different kind of relationship between characters, then combined."""

    def __init__(self, num_heads: int, embed_dim: int, block_size: int, dropout: float) -> None:
        super().__init__()
        head_dim = embed_dim // num_heads
        self.heads = nn.ModuleList(
            [SelfAttentionHead(embed_dim, head_dim, block_size, dropout) for _ in range(num_heads)]
        )
        self.proj = nn.Linear(embed_dim, embed_dim)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = torch.cat([head(x) for head in self.heads], dim=-1)
        return self.dropout(self.proj(out))


class FeedForward(nn.Module):
    """Per-position fully-connected network, applied after attention so
    the model can transform what attention gathered."""

    def __init__(self, embed_dim: int, dropout: float) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(embed_dim, 4 * embed_dim),
            nn.GELU(),
            nn.Linear(4 * embed_dim, embed_dim),
            nn.Dropout(dropout),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class TransformerBlock(nn.Module):
    """One Transformer block: attention, then feed-forward, each with
    a residual connection and layer norm."""

    def __init__(self, embed_dim: int, num_heads: int, block_size: int, dropout: float) -> None:
        super().__init__()
        self.ln1 = nn.LayerNorm(embed_dim)
        self.attn = MultiHeadAttention(num_heads, embed_dim, block_size, dropout)
        self.ln2 = nn.LayerNorm(embed_dim)
        self.ff = FeedForward(embed_dim, dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln1(x))
        x = x + self.ff(self.ln2(x))
        return x


class MiniGPT(nn.Module):
    """The full model: token + positional embeddings, a stack of
    Transformer blocks, then a linear layer predicting the next
    character's probability distribution over the vocabulary."""

    def __init__(
        self,
        vocab_size: int,
        block_size: int,
        embed_dim: int = 128,
        num_heads: int = 4,
        num_layers: int = 4,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.block_size = block_size
        self.token_embedding = nn.Embedding(vocab_size, embed_dim)
        self.position_embedding = nn.Embedding(block_size, embed_dim)
        self.blocks = nn.Sequential(
            *[TransformerBlock(embed_dim, num_heads, block_size, dropout) for _ in range(num_layers)]
        )
        self.ln_f = nn.LayerNorm(embed_dim)
        self.head = nn.Linear(embed_dim, vocab_size)

    def forward(self, idx: torch.Tensor, targets: torch.Tensor | None = None):
        _, seq_len = idx.shape
        tok_emb = self.token_embedding(idx)
        pos_emb = self.position_embedding(torch.arange(seq_len, device=idx.device))
        x = tok_emb + pos_emb
        x = self.blocks(x)
        x = self.ln_f(x)
        logits = self.head(x)

        loss = None
        if targets is not None:
            batch, time_, channels = logits.shape
            loss = F.cross_entropy(logits.view(batch * time_, channels), targets.view(batch * time_))
        return logits, loss

    @torch.no_grad()
    def generate(
        self,
        idx: torch.Tensor,
        max_new_tokens: int,
        temperature: float = 0.8,
        top_k: int | None = 40,
    ) -> torch.Tensor:
        """Autoregressively sample ``max_new_tokens`` more characters,
        one at a time, feeding each generated character back in as
        input for the next one -- the standard way these models
        produce text."""
        self.eval()
        for _ in range(max_new_tokens):
            idx_cond = idx[:, -self.block_size :]
            logits, _ = self(idx_cond)
            logits = logits[:, -1, :] / max(temperature, 1e-6)
            if top_k is not None:
                top_values, _ = torch.topk(logits, min(top_k, logits.size(-1)))
                logits[logits < top_values[:, [-1]]] = float("-inf")
            probs = F.softmax(logits, dim=-1)
            next_id = torch.multinomial(probs, num_samples=1)
            idx = torch.cat([idx, next_id], dim=1)
        return idx

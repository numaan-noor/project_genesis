"""
Train Genesis's neural brain from scratch on your own text.

This is the entire training loop for the small Transformer defined in
model.py. It reads every ``*.txt`` file in ``data/corpus/``, builds a
character vocabulary from that text, and trains the network to predict
"what character comes next" over and over, which is how these models
learn structure, style, and (loosely, at this size) facts from raw
text -- no external AI model or API is involved at any point.

Usage:
    python -m genesis.brain.train
    python -m genesis.brain.train --steps 6000 --embed-dim 192 --num-layers 6

More/better text in data/corpus/, and more --steps, generally produce
more coherent output. This will still be far rougher than a large
model like Claude or GPT -- it's a genuinely tiny, from-scratch network.

Output:
    data/brain/model.pt    -- trained weights + architecture config
    data/brain/vocab.json  -- the learned character vocabulary
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import torch

from genesis.brain.model import MiniGPT
from genesis.brain.tokenizer import CharTokenizer

# Two directories up from this file (genesis/brain/train.py -> repo root) + data/...
_REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIR = _REPO_ROOT / "data" / "corpus"
BRAIN_DIR = _REPO_ROOT / "data" / "brain"


def load_corpus() -> str:
    texts = []
    for path in sorted(CORPUS_DIR.glob("*.txt")):
        texts.append(path.read_text(encoding="utf-8", errors="ignore"))
    if not texts:
        raise SystemExit(
            f"No training text found in {CORPUS_DIR}. Add one or more .txt "
            "files there (the more the better) and re-run this."
        )
    combined = "\n\n".join(texts)
    print(f"Loaded {len(texts)} file(s) from {CORPUS_DIR}, {len(combined):,} characters total.")
    return combined


def get_batch(data: torch.Tensor, block_size: int, batch_size: int, device: str):
    ix = torch.randint(len(data) - block_size - 1, (batch_size,))
    x = torch.stack([data[i : i + block_size] for i in ix])
    y = torch.stack([data[i + 1 : i + block_size + 1] for i in ix])
    return x.to(device), y.to(device)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Genesis's self-contained neural brain.")
    parser.add_argument("--steps", type=int, default=3000, help="number of training steps")
    parser.add_argument("--block-size", type=int, default=128, help="context length in characters")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--embed-dim", type=int, default=128)
    parser.add_argument("--num-heads", type=int, default=4)
    parser.add_argument("--num-layers", type=int, default=4)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--eval-every", type=int, default=200)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    text = load_corpus()
    tokenizer = CharTokenizer.build(text)
    data = torch.tensor(tokenizer.encode(text), dtype=torch.long)

    if len(data) < args.block_size * 2:
        raise SystemExit(
            f"Corpus is too small ({len(data)} characters) for block-size "
            f"{args.block_size}. Add more text to data/corpus/ or pass a "
            "smaller --block-size."
        )

    split = int(0.9 * len(data))
    train_data, val_data = data[:split], data[split:]

    model = MiniGPT(
        vocab_size=tokenizer.vocab_size,
        block_size=args.block_size,
        embed_dim=args.embed_dim,
        num_heads=args.num_heads,
        num_layers=args.num_layers,
        dropout=args.dropout,
    ).to(device)

    num_params = sum(p.numel() for p in model.parameters())
    print(f"Vocabulary: {tokenizer.vocab_size} distinct characters")
    print(f"Model: {num_params:,} parameters, training on {device}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)

    start = time.time()
    for step in range(1, args.steps + 1):
        xb, yb = get_batch(train_data, args.block_size, args.batch_size, device)
        _, loss = model(xb, yb)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()

        if step % args.eval_every == 0 or step == args.steps:
            model.eval()
            with torch.no_grad():
                vx, vy = get_batch(val_data, args.block_size, args.batch_size, device)
                _, val_loss = model(vx, vy)
            model.train()
            elapsed = time.time() - start
            print(
                f"step {step:>5}/{args.steps}  train_loss {loss.item():.3f}  "
                f"val_loss {val_loss.item():.3f}  ({elapsed:.0f}s elapsed)"
            )

    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state": model.state_dict(),
            "config": {
                "vocab_size": tokenizer.vocab_size,
                "block_size": args.block_size,
                "embed_dim": args.embed_dim,
                "num_heads": args.num_heads,
                "num_layers": args.num_layers,
                "dropout": args.dropout,
            },
        },
        BRAIN_DIR / "model.pt",
    )
    tokenizer.save(BRAIN_DIR / "vocab.json")
    print(f"Done. Saved trained brain to {BRAIN_DIR}/model.pt")
    print("Restart Genesis (or just chat again) to start using it.")


if __name__ == "__main__":
    main()

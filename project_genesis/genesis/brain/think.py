"""
A bare-bones, standalone way to see the neural brain think, with none
of the rest of Genesis (kernel, organs, chat UI) involved. This talks
directly to the trained Transformer: whatever you type is fed in as a
prompt, and it generates a continuation character-by-character based
purely on what it learned from your training corpus.

Usage:
    python -m genesis.brain.think
    python -m genesis.brain.think --max-new-tokens 300 --temperature 1.0

Train a brain first with:
    python -m genesis.brain.train
"""

from __future__ import annotations

import argparse

from genesis.brain.brain import BrainNotTrained, NeuralBrain


def main() -> None:
    parser = argparse.ArgumentParser(description="Talk directly to Genesis's neural brain.")
    parser.add_argument("--max-new-tokens", type=int, default=200, help="how many characters to generate")
    parser.add_argument("--temperature", type=float, default=0.8, help="higher = more random/creative")
    parser.add_argument("--top-k", type=int, default=40, help="only sample from the top-k likely next characters")
    args = parser.parse_args()

    brain = NeuralBrain()
    if not brain.is_trained:
        print("No trained brain found yet.")
        print("Train one first with: python -m genesis.brain.train")
        return

    print("=" * 50)
    print("  Genesis's neural brain -- direct mode")
    print("  (no chat organ, no memory, no rules -- just the")
    print("   raw trained network thinking from your prompt)")
    print("=" * 50)
    print("Type a prompt and press Enter. Type 'exit' to quit.\n")

    while True:
        try:
            prompt = input("Prompt: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if prompt.strip().lower() in {"exit", "quit"}:
            break
        if not prompt.strip():
            continue

        try:
            continuation = brain.think(
                prompt,
                max_new_tokens=args.max_new_tokens,
                temperature=args.temperature,
                top_k=args.top_k,
            )
        except BrainNotTrained as exc:
            print(f"\n{exc}\n")
            continue

        print(f"Brain: {prompt}{continuation}\n")


if __name__ == "__main__":
    main()

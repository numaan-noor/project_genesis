"""
Chat with the neural brain, with every message stored in a real
database (see database.py) so conversations survive restarts and can
be folded back into training later (see learn.py).

Usage:
    python -m genesis.brain.chat

Train a brain first with:
    python -m genesis.brain.train
"""

from __future__ import annotations

from genesis.brain.brain import BrainNotTrained, NeuralBrain
from genesis.brain.database import BrainDatabase

# The training corpus is formatted as "User: ...\nGenesis: ...\n\n"
# blocks, so prompting with the same shape and stopping generation at
# the next occurrence of either label keeps replies from running on
# into a hallucinated new turn of the conversation.
_STOP_SEQUENCES = ("\nUser:", "\nGenesis:")


def _build_prompt(db: BrainDatabase, user_text: str, context_turns: int = 3) -> str:
    """Recreate the training format, seeded with a little real
    conversation history so replies have some continuity from one
    message to the next."""
    recent = db.recent_messages(limit=context_turns * 2)
    lines = [f"{'User' if role == 'user' else 'Genesis'}: {text}" for role, text in recent]
    lines.append(f"User: {user_text}")
    lines.append("Genesis:")
    return "\n".join(lines)


def _clean_reply(raw: str) -> str:
    """The network has no built-in notion of when to stop talking --
    cut its output at the first sign it's started generating a new
    turn, and keep only the first paragraph so a small model's
    tendency to ramble doesn't produce a huge wall of text."""
    text = raw
    for stop in _STOP_SEQUENCES:
        idx = text.find(stop)
        if idx != -1:
            text = text[:idx]
    return text.strip().split("\n\n")[0].strip()


def main() -> None:
    brain = NeuralBrain()
    db = BrainDatabase()

    if not brain.is_trained:
        print("No trained brain found yet.")
        print("Train one first with: python -m genesis.brain.train")
        return

    print("=" * 50)
    print("  Genesis -- chatting with the neural brain")
    print(f"  ({db.message_count()} messages remembered from before)")
    print("=" * 50)
    print("Type a message and press Enter. Type 'exit' to quit.")
    print("Everything you say is stored in the database (data/db/brain_memory.db).\n")

    try:
        while True:
            try:
                user_text = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break
            if user_text.lower() in {"exit", "quit"}:
                break
            if not user_text:
                continue

            db.log_message("user", user_text)
            prompt = _build_prompt(db, user_text)

            try:
                raw_reply = brain.think(prompt, max_new_tokens=200, temperature=0.8, top_k=40)
            except BrainNotTrained as exc:
                print(f"\n{exc}\n")
                continue

            reply = _clean_reply(raw_reply) or "..."
            db.log_message("genesis", reply)
            print(f"Genesis: {reply}\n")
    finally:
        db.close()


if __name__ == "__main__":
    main()

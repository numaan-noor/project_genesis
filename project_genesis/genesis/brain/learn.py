"""
Fold logged conversations back into the training corpus.

This is what makes the database more than a transcript: it turns
everything you've chatted about into new training text, formatted the
same way as the rest of the corpus, so the next run of train.py
actually learns from it.

Usage:
    python -m genesis.brain.learn
    python -m genesis.brain.train      # retrain, now including this data
"""

from __future__ import annotations

from pathlib import Path

from genesis.brain.database import BrainDatabase

_REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_PATH = _REPO_ROOT / "data" / "corpus" / "learned_from_chat.txt"


def main() -> None:
    db = BrainDatabase()
    messages = db.all_messages()
    db.close()

    if not messages:
        print("No conversation history yet -- nothing to learn from.")
        print("Chat a bit first with: python -m genesis.brain.chat")
        return

    blocks: list[str] = []
    pending_user: str | None = None
    for role, text in messages:
        if role == "user":
            pending_user = text
        elif role == "genesis" and pending_user is not None:
            blocks.append(f"User: {pending_user}\nGenesis: {text}\n")
            pending_user = None

    if not blocks:
        print("No complete user/reply pairs found yet -- nothing to learn from.")
        return

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Overwrite (not append) each time -- this file always reflects the
    # full current conversation history, so re-running never duplicates.
    OUTPUT_PATH.write_text("\n".join(blocks), encoding="utf-8")
    print(f"Wrote {len(blocks)} conversation turn(s) to {OUTPUT_PATH}")
    print("Run `python -m genesis.brain.train` to retrain including this new data.")


if __name__ == "__main__":
    main()

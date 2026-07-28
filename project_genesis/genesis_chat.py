"""
Genesis Chat
============

This single file is the entire "Chat" interface to Genesis. It contains
no memory, reasoning, or identity logic of its own — it only talks to the
Mind (genesis_mind.py) through GenesisMind.think(), and prints the reply.

Run:
    python genesis_chat.py
"""

from __future__ import annotations

import asyncio

from genesis_mind import GenesisMind

BANNER = """\
================================================
  GENESIS
  A Digital Life Framework
  Creator: Numaan
================================================
Type your message and press Enter.
Type 'status' to see Genesis's internal state.
Type 'exit' or 'quit' to end the session.
"""


async def run_chat() -> None:
    mind = GenesisMind()
    print(BANNER)

    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGenesis: Session ended.")
            break

        if not user_text:
            continue

        if user_text.lower() in {"exit", "quit"}:
            print("Genesis: Goodbye.")
            break

        if user_text.lower() == "status":
            print(f"Genesis: {mind.status()}")
            continue

        reply = await mind.think(user_text)
        print(f"Genesis: {reply}")


def main() -> None:
    asyncio.run(run_chat())


if __name__ == "__main__":
    main()

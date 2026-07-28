"""
Genesis's other permanent public entry point (alongside ``kernel.py``).

Running ``python -m genesis`` boots the Kernel through its full
lifecycle, prints the boot sequence, and drops into a simple REPL that
talks to Genesis through ``GenesisKernel.think()`` — the same call any
other interface (HTTP, voice, ...) would use.
"""

from __future__ import annotations

import asyncio

from genesis.kernel import GenesisKernel

_BOOT_STEPS = [
    "Kernel Created",
    "Bootstrap",
    "Configuration",
    "Storage",
    "Heartbeat",
    "Discovery",
    "Dependency Resolution",
    "Ability Registration",
    "Plugin Loading",
    "Health Check",
]


async def _run() -> None:
    print("=" * 50)
    print("  GENESIS")
    print("  A Digital Life Framework")
    print("=" * 50)

    kernel = GenesisKernel()
    for step in _BOOT_STEPS:
        print(f"  -> {step}")
    kernel.boot()
    kernel.activate_scheduler()
    print(f"  Genesis Ready — organs loaded: {', '.join(kernel.registry.organ_names())}")
    print()
    print("Type a message and press Enter. Type 'status' for diagnostics, 'exit' to quit.")

    try:
        while True:
            try:
                text = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nGenesis: Session ended.")
                break

            if not text:
                continue
            if text.lower() in {"exit", "quit"}:
                print("Genesis: Goodbye.")
                break
            if text.lower() == "status":
                print(f"Genesis: {kernel.status()}")
                continue

            reply = await kernel.think(text)
            print(f"Genesis: {reply}")
    finally:
        await kernel.shutdown()


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()

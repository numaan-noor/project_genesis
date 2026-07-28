# Project Genesis

Two generations of the same Digital Life Framework live in this
repository, side by side. Nothing from the first generation was
deleted or modified to build the second.

## Generation 1 — the original prototype (unchanged)

- `genesis_mind.py` — single-file Kernel + Memory + Reasoning
- `genesis_chat.py` — text REPL: `python genesis_chat.py`
- `genesis_server.py` — bridges genesis_mind.py to the browser: `python genesis_server.py`
- `genesis_brain_3d.html` — the 3D neuron visualization (works standalone too)

## Generation 2 — the production architecture (new)

- `genesis/` — the full package: Kernel, event bus, organ registry,
  scheduler, lifecycle, diagnostics, security, storage abstraction
  (JSON/SQLite real; Postgres/Mongo/Redis honest-about-missing-drivers),
  and nine independent organs (chat, memory, reasoning, learning,
  reflection, planning, vision, voice, internet), plus an example
  third-party plugin.

Run it:

```bash
python -m genesis                              # text REPL against the full Kernel
python -m genesis.interfaces.http_server        # same 3D visualization, now driven by the new Kernel
```

Run the test suite (45 tests: unit, integration, and architecture):

```bash
pip install pytest pytest-asyncio
python -m pytest genesis/tests/ -v
```

See `genesis/docs/ARCHITECTURE.md` for the full design write-up,
including an honest account of what's fully implemented vs. what's
wired-in-but-not-yet-capable (Vision, Voice, and advanced Internet
features) and why.

## Configuration

Zero config needed to run. To customize, drop a JSON file (see
`genesis/core/configuration/config.py` for keys) or set environment
variables prefixed `GENESIS_`, e.g. `GENESIS_STORAGE_BACKEND=sqlite`.

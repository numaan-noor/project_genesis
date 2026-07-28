# Genesis Architecture

Genesis is a Digital Life Framework, not a chatbot. Chat is one organ
among many, attached to a Kernel that never changes when a new organ
is added.

## Layers

```
genesis/
    kernel.py          <- lifecycle, event bus, DI, organ registry, scheduler orchestration
    main.py             <- python -m genesis: boots the kernel, runs a REPL
    __main__.py

    core/               <- infrastructure the Kernel is built from
        lifecycle.py            BOOT -> INITIALIZING -> READY -> WORKING -> IDLE
                                 -> SLEEPING -> SHUTDOWN, with RECOVERY reachable
                                 from most states
        events/bus.py            async pub/sub EventBus + shared DI context
        registry/organ_registry.py   discovery (pkgutil.walk_packages),
                                      dependency-ordered loading, attach()
        scheduler/scheduler.py    periodic async jobs: heartbeat, reflection,
                                   memory cleanup
        diagnostics/diagnostics.py  CPU/RAM/heartbeat/event-count snapshot
                                     (stdlib `resource` only)
        security/permissions.py  PermissionManager, CapabilityGrant,
                                   PluginValidator
        configuration/config.py  JSON file + GENESIS_* env var overrides
        storage/                 JSON + SQLite (real), Postgres/Mongo/Redis
                                   (real classes, honest "driver not
                                   installed" errors — see below)

    interfaces/         <- Protocols the Kernel and organs depend on,
                            never on each other's concrete classes
        organ.py, memory.py, reasoning.py, learning.py, planning.py, storage.py

    organs/             <- every capability, independently pluggable
        chat/           sessions, input/output formatting
        memory/         working (ephemeral) + short-term (bounded buffer)
                        + long-term (semantic facts + episodic log,
                        with compression) memory
        reasoning/      context_builder -> goal_analyzer -> (inference_engine
                        | problem_solver | decision_engine -> memory events)
        learning/       frequency-based pattern discovery over observed intents
        reflection/     periodic review of recent memory + learning patterns
        planning/       real goal decomposition (splits on "then"/";"/newlines)
        vision/         wired in, honestly NotImplementedError (needs an
                        external model or CV stack this project doesn't have)
        voice/          wired in, honestly NotImplementedError (needs an
                        external model or audio I/O this project doesn't have)
        internet/       HTTP fetch is real (stdlib urllib); browse/search
                        honestly NotImplementedError (need a JS engine /
                        search provider not configured here)

    plugins/example_echo/   proves third-party plugins load exactly like
                              built-in organs, with zero kernel.py changes

    tests/              unit + integration + architecture tests (45 passing)
```

## Why the Kernel stays small

`kernel.py` never imports anything under `genesis.organs` or
`genesis.plugins` by name — `test_architecture.py` enforces this by
parsing the Kernel's own AST and failing if it ever does. Organs are
found by `OrganRegistry.load_all(["genesis.organs", "genesis.plugins"])`,
which walks both packages, validates each module exposes an
`ORGAN_CLASS`, topologically sorts by declared `depends_on` names, then
instantiates and attaches each one. Adding organ #10 means adding a
directory; it does not mean touching `kernel.py`.

## Dependency injection

Organs never instantiate each other. The Kernel populates
`EventBus.context` with shared infrastructure (`config`,
`storage_backend`, `security`, `registry_lookup`) before organs load;
an organ's `__init__` reads what it needs from `self.bus.context`. The
one exception is the Reflection organ, which reads (never
instantiates) the Learning organ via `registry_lookup("learning")` to
pull `top_patterns()` — a read, not a construction.

## Event flow example

```
User types "remember Numaan is my creator"
    -> GenesisKernel.think(text)
    -> bus.emit("user.message", ...)        Memory logs it (short-term + episodic)
    -> ReasoningOrgan.generate_reply(text)
         -> ContextBuilder.build()           asks Memory for recent turns
         -> GoalAnalyzer.classify()          -> Intent.MEMORY_STORE
         -> DecisionEngine.decide()
              -> bus.emit("memory.remember", {...})   Memory stores the fact
         -> bus.emit("learning.observe", {...})        Learning counts the intent
    <- reply returned to whichever interface called think() (REPL, HTTP, ...)
```

## Storage backends: what's real vs. honest-about-limits

- **JSON** and **SQLite**: fully implemented, no external dependency,
  tested (`test_storage_backends.py`), used by default.
- **PostgreSQL / MongoDB / Redis**: real, interface-conformant classes
  in `core/storage/unavailable_backends.py`. They attempt to import
  their driver (`psycopg`, `pymongo`, `redis`) at construction and
  raise `StorageBackendUnavailable` with an install hint if it's
  missing — no fake success, no silent no-op.
- A future vector-database backend for semantic search should follow
  the exact same pattern.

## Vision / Voice / advanced Internet: what's real vs. honest-about-limits

Real image/speech capability needs either an external AI model
(explicitly disallowed by this project's own ground rules) or a native
CV/audio stack this environment doesn't have. Rather than fabricate a
stub that silently returns fake results, `VisionOrgan` and `VoiceOrgan`
are fully wired into the Kernel's registry and diagnostics — they load,
attach, and appear in `status()` — but their capability methods raise
`NotImplementedError` with a specific explanation. `InternetOrgan`
follows the same rule per-method: `fetch()` is real (stdlib
`urllib`), `browse()` and `search()` are not, and each says so.

## Interfaces (two generations, both working)

- **Legacy** (untouched): `genesis_mind.py` / `genesis_chat.py` /
  `genesis_server.py` / `genesis_brain_3d.html` at the project root —
  the original two-file-mind prototype, still fully functional.
- **Evolved**: `genesis/main.py` (REPL via `python -m genesis`) and
  `genesis/interfaces/http_server.py` (`python -m
  genesis.interfaces.http_server`), which bridges the same
  `genesis_brain_3d.html` visualization to the full production Kernel
  instead of the original `GenesisMind`. Both were driven through a
  real headless browser during development, not just import-tested.

## Known gaps / next steps

- Reflection and learning cycles are simple by design (frequency
  counting, event-count summaries) — real "skill acquisition" or
  statistical pattern learning would replace `LearningOrgan`'s
  internals without any other organ needing to change, since only
  `LearningInterface` is depended upon.
- No sandboxing is implemented yet for third-party plugins beyond
  `PluginValidator`'s structural check (does the module expose
  `ORGAN_CLASS`); real process/capability sandboxing is future work.
- Postgres/Mongo/Redis backends are untested against a live server in
  this environment (none is available here) — they're tested only for
  the "driver missing" failure path.

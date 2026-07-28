# Running Project Genesis in Docker (from Windows)

## What was actually broken

1. **The web server only listened on `localhost` inside the container.**
   Both `genesis_server.py` (Gen 1) and `genesis/interfaces/http_server.py`
   (Gen 2) hard-coded `HOST = "localhost"`. Inside a Docker container that
   means the server refuses connections from anywhere except itself — so
   even with the port published (`-p 8765:8765`), your Windows browser
   would get "connection refused". Fixed to bind `0.0.0.0` by default
   (still prints a normal `http://localhost:8765` link).
2. **The storage-backend wiring had a latent bug.** The Kernel always
   passed a file `path=` to the storage backend constructor, even for
   Postgres/MongoDB/Redis, which need a connection string instead. Using
   any backend other than the defaults (`json`/`sqlite`) would crash with
   a confusing `KeyError` instead of a clear error. Fixed so each backend
   gets the right arguments, and Postgres now genuinely works if you want
   it (see below).
3. **No "database" was ever created automatically outside of a container**,
   because the default JSON/SQLite storage just writes a file next to the
   code — there's nothing to run or provision. In Docker, that file needs
   to live somewhere that survives `docker compose down` / rebuilds, which
   is what the setup below does.

Nothing else in the app was broken — the kernel, all 9 organs, the event
bus, and both the Gen 1 and Gen 2 servers ran correctly in testing.

## Prerequisites

- Install **Docker Desktop for Windows** (uses the WSL2 backend) if you
  haven't already: https://www.docker.com/products/docker-desktop/
- Open **PowerShell** and `cd` into this project folder (the one with
  `Dockerfile` and `docker-compose.yml` in it).

## Run it (recommended: SQLite, zero extra setup)

```powershell
docker compose up --build
```

Then open **http://localhost:8765** in your browser — that's the 3D
visualization, now backed by the Gen 2 production Kernel.

- A real SQLite database file (`genesis_state.db`) is created
  automatically on first boot inside a Docker-managed volume named
  `genesis_data`, so your data survives restarts and rebuilds.
- Stop it with `Ctrl+C`, or from another terminal: `docker compose down`
  (add `-v` to also delete the stored data and start fresh).
- Run it in the background instead: `docker compose up --build -d`, then
  `docker compose logs -f` to watch it.

## Run the text REPL instead (Gen 2)

```powershell
docker compose run --rm genesis python -m genesis
```

## Run the original Gen 1 prototype instead

```powershell
docker compose run --rm --service-ports genesis python genesis_server.py
```

(`--service-ports` re-publishes port 8765 since `run` doesn't do that by default.)

## Run the test suite

```powershell
docker compose run --rm genesis python -m pytest genesis/tests/ -v
```

## The neural brain (new)

`genesis/brain/` is a small, from-scratch Transformer neural network —
not a call to any outside AI. It starts knowing nothing and learns
purely from text files you put in `data/corpus/`. A starter corpus
(`data/corpus/seed_dialogues.txt`, ~300 short original dialogue
exchanges) is included so it has something to learn from immediately.

This is **not yet wired into the chat interface** — right now it's a
standalone brain you can train and talk to directly, so you can see it
actually think before anything else is layered on top.

Train it:

```powershell
docker compose run --rm genesis python -m genesis.brain.train
```

This trains for 3000 steps by default (a few minutes on a normal CPU
with the included corpus) and saves the result into the
`genesis_brain_data` volume. You'll see the training loss printed
every 200 steps — it should go down over time.

Talk to the trained brain directly (no memory, no rules, no chat UI —
just the raw network generating text from your prompt):

```powershell
docker compose run --rm genesis python -m genesis.brain.think
```

Improve it by adding more `.txt` files to the `data/corpus/` folder on
your Windows machine (it's bind-mounted, so no rebuild needed), then
re-running the training command. More/better text and more `--steps`
generally means more coherent output — e.g.:

```powershell
docker compose run --rm genesis python -m genesis.brain.train --steps 6000
```

Expect rough, sometimes rambling output at this size and with a small
corpus — it's a genuine trained network, not a scripted response, but
it's a long way from ChatGPT/Claude-scale in both size and training data.



The built-in SQLite file is a genuine database and is enough for normal
use. If you specifically want a client-server Postgres instance instead:

1. Uncomment `psycopg[binary]` in `requirements.txt`.
2. In `docker-compose.yml`, change the `genesis` service's `environment`
   block to:
   ```yaml
   GENESIS_STORAGE_BACKEND: postgres
   GENESIS_STORAGE_DSN: postgresql://genesis:genesis@postgres:5432/genesis
   GENESIS_HTTP_HOST: 0.0.0.0
   GENESIS_HTTP_PORT: 8765
   ```
3. Start both services together:
   ```powershell
   docker compose --profile postgres up --build -d
   ```
   The `genesis` service depends on the `postgres` container; Postgres'
   tables (`facts`, `event_log`) are created automatically on first
   connection — nothing to run by hand.

## Troubleshooting

- **"port is already allocated"** — something on your machine is already
  using port 8765. Change the left-hand side of the port mapping in
  `docker-compose.yml`, e.g. `"8000:8765"`, then open
  http://localhost:8000 instead.
- **Changes to the code don't show up** — `docker compose up --build`
  rebuilds the image from the current source. Plain `docker compose up`
  reuses the last build.
- **Want a clean slate** — `docker compose down -v` removes the containers
  *and* the stored data volume.

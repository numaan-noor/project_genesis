FROM python:3.12-slim

# Prevent .pyc files and force stdout/stderr to be unbuffered so logs
# show up immediately in `docker compose logs` / `docker logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer and skip
# re-downloading everything every time only the source code changes.
COPY requirements.txt .
# torch's default PyPI wheel bundles CUDA libraries that add several GB
# for no benefit in a CPU-only container -- install the CPU build
# explicitly first, then let the rest of requirements.txt install
# normally (pip will see torch is already satisfied and skip it).
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

# Now copy the actual project.
COPY . .

# Data subfolders: db/ (sqlite file), brain/ (trained weights),
# corpus/ (training text) -- created here so they exist even before
# any volume is attached to them.
RUN mkdir -p /app/data/db /app/data/brain /app/data/corpus

EXPOSE 8765

# Default: run the Gen 2 production kernel's web server + 3D visualization.
# Override the command (see README-DOCKER.md) to run the REPL or Gen 1 instead.
CMD ["python", "-m", "genesis.interfaces.http_server"]

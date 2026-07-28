"""Enables ``python -m genesis`` by delegating to genesis.main.main()."""

from __future__ import annotations

from genesis.main import main

if __name__ == "__main__":
    main()

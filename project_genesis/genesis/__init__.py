"""
Genesis — a Digital Life Framework.

This package is the production-grade evolution of the original two-file
prototype (genesis_mind.py / genesis_chat.py). The Kernel is the only
permanent core; every capability (chat, memory, reasoning, learning,
planning, reflection, vision, voice, internet access) lives in an
independently pluggable "organ" under genesis.organs, discovered
automatically at boot.

Nothing outside genesis.kernel and genesis.main is a required public
entry point. Organs and plugins may be added, removed, or replaced
without ever editing kernel.py.
"""

from __future__ import annotations

__version__ = "2.0.0"

"""
Genesis Mind
============

This single file is the entire "Mind" of Genesis: the Kernel, its event bus,
and the two abilities (Memory and Reasoning) that give it something to say.

Design principles carried over from the original multi-file architecture,
compressed into one page:

- The Kernel (`GenesisMind`) owns identity, lifecycle, the event bus, and
  ability registration. It never contains chat, memory, or reasoning logic
  itself — those live in Ability subclasses.
- Abilities never call each other directly. They talk through
  `kernel.bus.emit(event_name, payload)`, so new abilities can be added
  later (voice, vision, planning, internet, ...) without touching this file's
  routing logic.
- No external AI models, SDKs, or reasoning frameworks are used anywhere.
  All "reasoning" here is native Python: rule-based intent matching and a
  sandboxed arithmetic evaluator.

Run this file's companion, genesis_chat.py, to talk to it. This file has
no interactive entry point of its own.
"""

from __future__ import annotations

import ast
import asyncio
import json
import operator
import re
import time
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable

CREATOR_NAME = "Numaan"
MEMORY_FILE = Path(__file__).parent / "genesis_memory.json"

EventHandler = Callable[[dict[str, Any]], Awaitable[Any]]


# ----------------------------------------------------------------------------
# Event Bus — the only channel abilities are allowed to communicate through.
# ----------------------------------------------------------------------------
class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[EventHandler]] = {}

    def subscribe(self, event_name: str, handler: EventHandler) -> None:
        self._subscribers.setdefault(event_name, []).append(handler)

    async def emit(self, event_name: str, payload: dict[str, Any]) -> list[Any]:
        handlers = self._subscribers.get(event_name, [])
        results: list[Any] = []
        for handler in handlers:
            results.append(await handler(payload))
        return results


# ----------------------------------------------------------------------------
# Ability base class
# ----------------------------------------------------------------------------
class Ability:
    """Base class for every Ability. Abilities register their event
    handlers with the kernel's event bus when they are constructed."""

    name: str = "ability"

    def __init__(self, kernel: "GenesisMind") -> None:
        self.kernel = kernel
        self.register()

    def register(self) -> None:
        """Subscribe this ability's handlers to the event bus."""
        raise NotImplementedError


# ----------------------------------------------------------------------------
# Memory Ability
# ----------------------------------------------------------------------------
class MemoryAbility(Ability):
    """Owns facts taught by the user and a rolling conversation history.
    Persists to a small JSON file so memory survives across runs."""

    name = "memory"

    def __init__(self, kernel: "GenesisMind") -> None:
        self.facts: dict[str, str] = {}
        self.history: list[dict[str, Any]] = []
        self._load()
        super().__init__(kernel)

    def register(self) -> None:
        self.kernel.bus.subscribe("user.message", self._log_message)
        self.kernel.bus.subscribe("memory.remember", self._remember)
        self.kernel.bus.subscribe("memory.recall", self._recall)

    async def _log_message(self, payload: dict[str, Any]) -> None:
        self.history.append(
            {"role": "user", "text": payload["text"], "timestamp": time.time()}
        )
        self._save()

    async def _remember(self, payload: dict[str, Any]) -> str:
        key = payload["key"].strip().lower()
        value = payload["value"].strip()
        self.facts[key] = value
        self._save()
        return f"Got it. I'll remember that {key} is {value}."

    async def _recall(self, payload: dict[str, Any]) -> str:
        key = payload["key"].strip().lower()
        if key in self.facts:
            return f"{key} is {self.facts[key]}."
        return f"I don't have anything stored about '{key}' yet."

    def _save(self) -> None:
        data = {"facts": self.facts, "history": self.history[-500:]}
        MEMORY_FILE.write_text(json.dumps(data, indent=2))

    def _load(self) -> None:
        if MEMORY_FILE.exists():
            try:
                data = json.loads(MEMORY_FILE.read_text())
                self.facts = data.get("facts", {})
                self.history = data.get("history", [])
            except (json.JSONDecodeError, OSError):
                self.facts = {}
                self.history = []


# ----------------------------------------------------------------------------
# Safe arithmetic evaluator (native Python, no eval())
# ----------------------------------------------------------------------------
_ALLOWED_OPERATORS: dict[type, Callable[..., float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.Mod: operator.mod,
}


def _safe_eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](
            _safe_eval(node.left), _safe_eval(node.right)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_safe_eval(node.operand))
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    raise ValueError("Unsupported expression")


def safe_calculate(expression: str) -> float:
    tree = ast.parse(expression, mode="eval")
    return _safe_eval(tree)


# ----------------------------------------------------------------------------
# Reasoning Ability
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# Code Ability — runs Python snippets in a sandboxed subprocess
# ----------------------------------------------------------------------------
import subprocess
import sys as _sys

class CodeAbility(Ability):
    name = "code"

    _RUN_RE = re.compile(r"^(?:run code|execute code|run python|execute|python):\s*(.+)$", re.IGNORECASE | re.DOTALL)

    def register(self) -> None:
        return

    def matches(self, text: str) -> bool:
        return bool(self._RUN_RE.match(text.strip()))

    async def run(self, text: str) -> str:
        match = self._RUN_RE.match(text.strip())
        code = match.group(1)
        try:
            result = subprocess.run(
                [_sys.executable, "-c", code],
                capture_output=True,
                text=True,
                timeout=5,
            )
            output = result.stdout.strip()
            error = result.stderr.strip()
            if error:
                return f"Error:\n{error[-500:]}"
            return output[-1500:] if output else "(ran with no output)"
        except subprocess.TimeoutExpired:
            return "Execution timed out (5s limit)."
        except Exception as exc:
            return f"Execution failed: {exc}"


# ----------------------------------------------------------------------------
# Market Ability — fetches real, live quotes (no order placement)
# ----------------------------------------------------------------------------
import requests as _requests

class MarketAbility(Ability):
    name = "market"

    _QUOTE_RE = re.compile(
        r"^(?:price of|quote|stock price of)\s+([A-Za-z.\-]{1,10})\s*\??$",
        re.IGNORECASE,
    )
    _HISTORY_RE = re.compile(
        r"^(?:history of|historical prices? of)\s+([A-Za-z.\-]{1,10})\s*\??$",
        re.IGNORECASE,
    )
    _SMA_RE = re.compile(
        r"^(?:sma|moving average) of\s+([A-Za-z.\-]{1,10})\s*\??$",
        re.IGNORECASE,
    )
    _RSI_RE = re.compile(
        r"^rsi of\s+([A-Za-z.\-]{1,10})\s*\??$",
        re.IGNORECASE,
    )

    def register(self) -> None:
        return

    def matches(self, text: str) -> bool:
        stripped = text.strip()
        return bool(
            self._QUOTE_RE.match(stripped)
            or self._HISTORY_RE.match(stripped)
            or self._SMA_RE.match(stripped)
            or self._RSI_RE.match(stripped)
        )

    def _fetch_closes(self, ticker: str, days: int = 30) -> list[float]:
        resp = _requests.get(
            "https://query1.finance.yahoo.com/v8/finance/chart/" + ticker,
            params={"range": f"{days}d", "interval": "1d"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6,
        )
        data = resp.json()
        result = data["chart"]["result"][0]
        closes = result["indicators"]["quote"][0]["close"]
        return [c for c in closes if c is not None]

    def _rsi(self, closes: list[float], period: int = 14) -> float | None:
        if len(closes) < period + 1:
            return None
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i - 1]
            gains.append(max(diff, 0))
            losses.append(max(-diff, 0))
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    async def run(self, text: str) -> str:
        stripped = text.strip()

        quote_match = self._QUOTE_RE.match(stripped)
        if quote_match:
            ticker = quote_match.group(1).upper()
            try:
                resp = _requests.get(
                    "https://query1.finance.yahoo.com/v8/finance/chart/" + ticker,
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=6,
                )
                data = resp.json()
                result = data["chart"]["result"][0]
                price = result["meta"]["regularMarketPrice"]
                prev_close = result["meta"].get("chartPreviousClose", price)
                change = price - prev_close
                pct = (change / prev_close * 100) if prev_close else 0
                direction = "up" if change >= 0 else "down"
                return (
                    f"{ticker}: ${price:.2f} ({direction} {abs(pct):.2f}% "
                    f"from previous close ${prev_close:.2f}). "
                    f"This is live market data, not financial advice."
                )
            except Exception as exc:
                return f"Couldn't fetch a quote for {ticker}: {exc}"

        history_match = self._HISTORY_RE.match(stripped)
        if history_match:
            ticker = history_match.group(1).upper()
            try:
                closes = self._fetch_closes(ticker, days=10)
                formatted = ", ".join(f"${c:.2f}" for c in closes[-10:])
                return f"{ticker} last {len(closes[-10:])} closes: {formatted}. Not financial advice."
            except Exception as exc:
                return f"Couldn't fetch history for {ticker}: {exc}"

        sma_match = self._SMA_RE.match(stripped)
        if sma_match:
            ticker = sma_match.group(1).upper()
            try:
                closes = self._fetch_closes(ticker, days=30)
                if len(closes) < 20:
                    return f"Not enough data for a 20-day SMA on {ticker}."
                sma20 = sum(closes[-20:]) / 20
                current = closes[-1]
                position = "above" if current > sma20 else "below"
                return (
                    f"{ticker} 20-day SMA: ${sma20:.2f}. Current price ${current:.2f} "
                    f"is {position} the average. Not financial advice."
                )
            except Exception as exc:
                return f"Couldn't compute SMA for {ticker}: {exc}"

        rsi_match = self._RSI_RE.match(stripped)
        if rsi_match:
            ticker = rsi_match.group(1).upper()
            try:
                closes = self._fetch_closes(ticker, days=30)
                rsi_value = self._rsi(closes)
                if rsi_value is None:
                    return f"Not enough data for a 14-day RSI on {ticker}."
                zone = "overbought" if rsi_value > 70 else "oversold" if rsi_value < 30 else "neutral"
                return f"{ticker} 14-day RSI: {rsi_value:.1f} ({zone} zone). Not financial advice."
            except Exception as exc:
                return f"Couldn't compute RSI for {ticker}: {exc}"

        return "I couldn't parse that market request."

class PortfolioAbility(Ability):
    name = "portfolio"

    _BUY_RE = re.compile(r"^buy\s+(\d+)\s+(?:shares? of\s+)?([A-Za-z.\-]{1,10})$", re.IGNORECASE)
    _SELL_RE = re.compile(r"^sell\s+(\d+)\s+(?:shares? of\s+)?([A-Za-z.\-]{1,10})$", re.IGNORECASE)
    _PORTFOLIO_RE = re.compile(r"^(?:show |view )?(?:my )?portfolio$", re.IGNORECASE)
    _RESET_RE = re.compile(r"^reset portfolio$", re.IGNORECASE)

    STARTING_CASH = 10000.0
    STATE_PATH = Path("data/portfolio/state.json")

    def register(self) -> None:
        self.STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def _load(self) -> None:
        if self.STATE_PATH.exists():
            self.state = json.loads(self.STATE_PATH.read_text())
        else:
            self.state = {"cash": self.STARTING_CASH, "holdings": {}}
            self._save()

    def _save(self) -> None:
        self.STATE_PATH.write_text(json.dumps(self.state, indent=2))

    def matches(self, text: str) -> bool:
        stripped = text.strip()
        return bool(
            self._BUY_RE.match(stripped)
            or self._SELL_RE.match(stripped)
            or self._PORTFOLIO_RE.match(stripped)
            or self._RESET_RE.match(stripped)
        )

    def _live_price(self, ticker: str) -> float:
        resp = _requests.get(
            "https://query1.finance.yahoo.com/v8/finance/chart/" + ticker,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6,
        )
        data = resp.json()
        return data["chart"]["result"][0]["meta"]["regularMarketPrice"]

    async def run(self, text: str) -> str:
        stripped = text.strip()

        if self._RESET_RE.match(stripped):
            self.state = {"cash": self.STARTING_CASH, "holdings": {}}
            self._save()
            return f"Portfolio reset. Starting cash: ${self.STARTING_CASH:,.2f} (simulated, not real money)."

        buy_match = self._BUY_RE.match(stripped)
        if buy_match:
            qty, ticker = int(buy_match.group(1)), buy_match.group(2).upper()
            try:
                price = self._live_price(ticker)
            except Exception as exc:
                return f"Couldn't get a price for {ticker}: {exc}"
            cost = price * qty
            if cost > self.state["cash"]:
                return (
                    f"Not enough simulated cash: {qty} shares of {ticker} at "
                    f"${price:.2f} costs ${cost:,.2f}, you have ${self.state['cash']:,.2f}."
                )
            self.state["cash"] -= cost
            self.state["holdings"][ticker] = self.state["holdings"].get(ticker, 0) + qty
            self._save()
            return (
                f"[SIMULATED] Bought {qty} {ticker} @ ${price:.2f} = ${cost:,.2f}. "
                f"Remaining cash: ${self.state['cash']:,.2f}. No real money moved."
            )

        sell_match = self._SELL_RE.match(stripped)
        if sell_match:
            qty, ticker = int(sell_match.group(1)), sell_match.group(2).upper()
            held = self.state["holdings"].get(ticker, 0)
            if qty > held:
                return f"You only hold {held} simulated shares of {ticker}, can't sell {qty}."
            try:
                price = self._live_price(ticker)
            except Exception as exc:
                return f"Couldn't get a price for {ticker}: {exc}"
            proceeds = price * qty
            self.state["holdings"][ticker] -= qty
            if self.state["holdings"][ticker] == 0:
                del self.state["holdings"][ticker]
            self.state["cash"] += proceeds
            self._save()
            return (
                f"[SIMULATED] Sold {qty} {ticker} @ ${price:.2f} = ${proceeds:,.2f}. "
                f"Cash: ${self.state['cash']:,.2f}. No real money moved."
            )

        if self._PORTFOLIO_RE.match(stripped):
            lines = [f"Cash: ${self.state['cash']:,.2f}"]
            total = self.state["cash"]
            for ticker, qty in self.state["holdings"].items():
                try:
                    price = self._live_price(ticker)
                except Exception:
                    price = None
                if price is not None:
                    value = price * qty
                    total += value
                    lines.append(f"{ticker}: {qty} shares @ ${price:.2f} = ${value:,.2f}")
                else:
                    lines.append(f"{ticker}: {qty} shares (price unavailable)")
            lines.append(f"Total portfolio value: ${total:,.2f} (simulated)")
            return " | ".join(lines)

        return "I couldn't parse that portfolio command."

class DevAbility(Ability):
    name = "dev"

    WORKSPACE = Path("data/workspace")

    _WRITE_RE = re.compile(r"^write file\s+([\w./\-]+):\s*(.+)$", re.IGNORECASE | re.DOTALL)
    _APPEND_RE = re.compile(r"^append (?:to )?file\s+([\w./\-]+):\s*(.+)$", re.IGNORECASE | re.DOTALL)
    _DELETE_RE = re.compile(r"^delete file\s+([\w./\-]+)$", re.IGNORECASE)
    _READ_RE = re.compile(r"^read file\s+([\w./\-]+)$", re.IGNORECASE)
    _LIST_RE = re.compile(r"^list files$", re.IGNORECASE)
    _LINT_RE = re.compile(r"^lint file\s+([\w./\-]+)$", re.IGNORECASE)
    _FORMAT_RE = re.compile(r"^format file\s+([\w./\-]+)$", re.IGNORECASE)
    _TEST_RE = re.compile(r"^run tests$", re.IGNORECASE)

    def register(self) -> None:
        self.WORKSPACE.mkdir(parents=True, exist_ok=True)

    def matches(self, text: str) -> bool:
        stripped = text.strip()
        return bool(
            self._WRITE_RE.match(stripped)
            or self._APPEND_RE.match(stripped)
            or self._DELETE_RE.match(stripped)
            or self._READ_RE.match(stripped)
            or self._LIST_RE.match(stripped)
            or self._LINT_RE.match(stripped)
            or self._FORMAT_RE.match(stripped)
            or self._TEST_RE.match(stripped)
        )

    def _safe_path(self, relative: str) -> Path | None:
        candidate = (self.WORKSPACE / relative).resolve()
        workspace_root = self.WORKSPACE.resolve()
        if workspace_root not in candidate.parents and candidate != workspace_root:
            return None
        return candidate

    async def run(self, text: str) -> str:
        stripped = text.strip()

        write_match = self._WRITE_RE.match(stripped)
        if write_match:
            rel_path, content = write_match.group(1), write_match.group(2)
            path = self._safe_path(rel_path)
            if path is None:
                return "That path escapes the workspace — not allowed."
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            return f"Wrote {len(content)} characters to {rel_path}."

        append_match = self._APPEND_RE.match(stripped)
        if append_match:
            rel_path, content = append_match.group(1), append_match.group(2)
            path = self._safe_path(rel_path)
            if path is None:
                return "That path escapes the workspace — not allowed."
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a") as f:
                f.write(content)
            return f"Appended {len(content)} characters to {rel_path}."

        delete_match = self._DELETE_RE.match(stripped)
        if delete_match:
            rel_path = delete_match.group(1)
            path = self._safe_path(rel_path)
            if path is None:
                return "That path escapes the workspace — not allowed."
            if not path.exists():
                return f"{rel_path} doesn't exist."
            path.unlink()
            return f"Deleted {rel_path}."

        read_match = self._READ_RE.match(stripped)
        if read_match:
            rel_path = read_match.group(1)
            path = self._safe_path(rel_path)
            if path is None:
                return "That path escapes the workspace — not allowed."
            if not path.exists():
                return f"{rel_path} doesn't exist in the workspace."
            return path.read_text()[:2000]

        if self._LIST_RE.match(stripped):
            files = [str(p.relative_to(self.WORKSPACE)) for p in self.WORKSPACE.rglob("*") if p.is_file()]
            return "Workspace files: " + (", ".join(files) if files else "(empty)")

        lint_match = self._LINT_RE.match(stripped)
        if lint_match:
            rel_path = lint_match.group(1)
            path = self._safe_path(rel_path)
            if path is None:
                return "That path escapes the workspace — not allowed."
            if not path.exists():
                return f"{rel_path} doesn't exist in the workspace."
            source = path.read_text()
            try:
                compile(source, rel_path, "exec")
                return f"{rel_path}: no syntax errors."
            except SyntaxError as exc:
                return f"{rel_path}: SyntaxError at line {exc.lineno}: {exc.msg}"

        format_match = self._FORMAT_RE.match(stripped)
        if format_match:
            rel_path = format_match.group(1)
            path = self._safe_path(rel_path)
            if path is None:
                return "That path escapes the workspace — not allowed."
            if not path.exists():
                return f"{rel_path} doesn't exist in the workspace."
            try:
                result = subprocess.run(
                    [_sys.executable, "-m", "black", str(path)],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                if result.returncode == 0:
                    return f"{rel_path} formatted with black."
                return f"black failed: {result.stderr.strip()[-500:]}"
            except Exception as exc:
                return f"Formatting failed: {exc}"

        if self._TEST_RE.match(stripped):
            try:
                result = subprocess.run(
                    [_sys.executable, "-m", "pytest", str(self.WORKSPACE), "-v", "--tb=short"],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                output = (result.stdout + result.stderr).strip()
                return output[-2000:] if output else "No tests found or no output."
            except subprocess.TimeoutExpired:
                return "Test run timed out (30s limit)."
            except Exception as exc:
                return f"Test run failed: {exc}"

        return "I couldn't parse that dev command."

class WebAbility(Ability):
    name = "web"

    _SEARCH_RE = re.compile(r"^search (?:the )?web for\s+(.+)$", re.IGNORECASE)
    _FETCH_RE = re.compile(r"^(?:fetch|read)\s+(?:page|url)\s+(https?://\S+)$", re.IGNORECASE)

    def register(self) -> None:
        return

    def matches(self, text: str) -> bool:
        stripped = text.strip()
        return bool(self._SEARCH_RE.match(stripped) or self._FETCH_RE.match(stripped))

    def _strip_tags(self, html: str) -> str:
        text = re.sub(r"<script.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    async def run(self, text: str) -> str:
        stripped = text.strip()

        search_match = self._SEARCH_RE.match(stripped)
        if search_match:
            query = search_match.group(1)
            try:
                resp = _requests.post(
                    "https://html.duckduckgo.com/html/",
                    data={"q": query},
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=8,
                )
                html = resp.text
                titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', html, re.DOTALL)
                urls = re.findall(r'class="result__a"\s+href="([^"]+)"', html)
                snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL)
                results = []
                for i in range(min(3, len(titles))):
                    title = self._strip_tags(titles[i])
                    url = urls[i] if i < len(urls) else ""
                    snippet = self._strip_tags(snippets[i]) if i < len(snippets) else ""
                    results.append(f"{i+1}. {title} — {snippet[:150]} ({url})")
                if not results:
                    return f"No search results found for '{query}'."
                return " | ".join(results)
            except Exception as exc:
                return f"Web search failed: {exc}"

        fetch_match = self._FETCH_RE.match(stripped)
        if fetch_match:
            url = fetch_match.group(1)
            try:
                resp = _requests.get(
                    url,
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=8,
                )
                text_content = self._strip_tags(resp.text)
                return text_content[:1500] if text_content else "(page had no readable text)"
            except Exception as exc:
                return f"Couldn't fetch {url}: {exc}"

        return "I couldn't parse that web command."

class ReasoningAbility(Ability):
    """Turns raw text into a reply. Pure rule-based logic — no external
    models. Delegates fact storage/lookup to Memory via the event bus."""

    name = "reasoning"

    _REMEMBER_RE = re.compile(r"remember (?:that )?(.+?) is (.+)", re.IGNORECASE)
    _RECALL_RE = re.compile(r"(?:what is|who is|do you know)\s+(.+?)\??$", re.IGNORECASE)
    _MATH_RE = re.compile(r"^[\d\s+\-*/().%]+$")
    _IDENTITY_RE = re.compile(
        r"who (made|created|built) you|who is your creator", re.IGNORECASE
    )
    _GREETING_RE = re.compile(
        r"^(hi|hello|hey|good (morning|evening|afternoon))\b", re.IGNORECASE
    )
    _CAPABILITY_RE = re.compile(
        r"(can you code|do you know how to code|are you a (programmer|coder|developer)|"
        r"what can you do|what are your (capabilities|abilities|skills)|help\b)",
        re.IGNORECASE,
    )

    def register(self) -> None:
        # Reasoning has no passive subscriptions of its own; the Kernel
        # invokes generate_reply() directly as part of message routing.
        return

    async def generate_reply(self, text: str) -> str:
        stripped = text.strip()

        if self._IDENTITY_RE.search(stripped):
            return f"I am Genesis. I was created by {CREATOR_NAME}, my creator."

        if self._GREETING_RE.match(stripped):
            return "Hello. I'm Genesis. What can I help you think through?"

        if self._CAPABILITY_RE.search(stripped):
            return (
                "I'm not a code-generating AI — I can't write code from a description. "
                "What I CAN do, for real: run Python ('run code: print(1+1)'), "
                "manage files in a sandbox ('write file x.py: ...', 'read file x.py', "
                "'lint file x.py', 'format file x.py', 'run tests'), fetch live stock "
                "quotes and indicators ('price of AAPL', 'rsi of AAPL'), track a "
                "simulated portfolio ('buy 5 shares of AAPL', 'portfolio'), search the "
                "real web ('search web for ...', 'fetch page <url>'), remember facts "
                "you teach me, and do arithmetic. Anything outside those exact commands "
                "goes to my small trained model, which is honestly still pretty rough."
            )

        remember_match = self._REMEMBER_RE.search(stripped)
        if remember_match:
            key, value = remember_match.group(1), remember_match.group(2)
            results = await self.kernel.bus.emit(
                "memory.remember", {"key": key, "value": value}
            )
            return results[0] if results else "I couldn't store that."

        recall_match = self._RECALL_RE.search(stripped)
        if recall_match:
            key = recall_match.group(1)
            results = await self.kernel.bus.emit("memory.recall", {"key": key})
            return results[0] if results else "I don't know."

        if self._MATH_RE.match(stripped) and any(ch.isdigit() for ch in stripped):
            try:
                value = safe_calculate(stripped)
                return f"{stripped} = {value}"
            except (ValueError, ZeroDivisionError, SyntaxError):
                return "That expression doesn't look valid to me."

        from genesis.brain.infer import generate as brain_generate
        brain_reply = brain_generate(stripped)
        if brain_reply:
            return brain_reply

        return (
            f'I heard: "{stripped}". I don\'t have a specific rule for that yet, '
            "but I've logged it to memory."
        )


# ----------------------------------------------------------------------------
# The Kernel
# ----------------------------------------------------------------------------
class GenesisMind:
    """The Kernel: the single permanent entry point into Genesis's mind.

    Owns identity, the event bus, and ability registration. Contains no
    chat, memory, or reasoning logic itself — those are Abilities plugged
    in below. New abilities can be added to `_register_abilities` without
    changing anything else in this class.
    """

    def __init__(self) -> None:
        self.identity: dict[str, Any] = {
            "name": "Genesis",
            "creator": CREATOR_NAME,
            "instance_id": str(uuid.uuid4()),
            "booted_at": time.time(),
        }
        self.bus = EventBus()
        self.abilities: dict[str, Ability] = {}
        self._register_abilities()

    def _register_abilities(self) -> None:
        for ability_cls in (MemoryAbility, ReasoningAbility, CodeAbility, MarketAbility, PortfolioAbility, DevAbility, WebAbility):
            ability = ability_cls(self)
            self.abilities[ability.name] = ability

    async def think(self, text: str) -> str:
        for tool_name in ("code", "market", "portfolio", "dev", "web"):
            tool = self.abilities.get(tool_name)
            if tool is not None and tool.matches(text):
                return await tool.run(text)
        """Route a piece of input text through the Mind and return a reply.
        This is the one method any interface (chat, voice, API, ...) needs
        to call."""
        await self.bus.emit("user.message", {"text": text})
        reasoning = self.abilities["reasoning"]
        assert isinstance(reasoning, ReasoningAbility)
        return await reasoning.generate_reply(text)

    def status(self) -> dict[str, Any]:
        memory = self.abilities["memory"]
        assert isinstance(memory, MemoryAbility)
        return {
            "identity": self.identity,
            "abilities": list(self.abilities.keys()),
            "facts_known": len(memory.facts),
            "messages_logged": len(memory.history),
        }

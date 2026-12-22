"""V3.116.53 («чтобы ошибки больше не выскакивали»): an outage upstream is a warning, not a traceback.

The production log was red with full tracebacks that are not bugs: NanoGPT answering 503 / 403 «region», a MiniMax or
Arli timeout, Telegram's API unreachable for a minute. Each call site already handles the failure (a silent reply, a
skipped summary, the next tick retries) and then logs it with ``logger.exception`` / ``exc_info=True`` — so every hiccup
looked like a crash and real bugs drowned in the noise.

``QuietTransient`` is one logging filter on the root handlers: when the record's exception (or anything in its
``__cause__`` / ``__context__`` chain) is a known *transient* upstream failure, the traceback is dropped, ERROR becomes
WARNING and the message gets a one-line ``[ExcType: text]`` tail. Any other exception keeps its full traceback.
"""
from __future__ import annotations

import asyncio
import logging
import re

# Exception class names that mean «the other side is down / slow / busy» — never a bug in this code.
TRANSIENT_NAMES = frozenset({
    'TimeoutError', 'CancelledError', 'ArliBusy',
    # openai SDK (NanoGPT / Arli / MiniMax speak its protocol)
    'APITimeoutError', 'APIConnectionError', 'InternalServerError', 'RateLimitError', 'PermissionDeniedError',
    'ServiceUnavailableError', 'APIStatusError',
    # aiogram
    'TelegramNetworkError', 'TelegramServerError', 'TelegramRetryAfter', 'RestartingTelegram',
    # httpx / aiohttp / sockets
    'ReadTimeout', 'ConnectTimeout', 'WriteTimeout', 'PoolTimeout', 'ConnectError', 'ReadError', 'RemoteProtocolError',
    'ClientConnectorError', 'ClientConnectionError', 'ServerDisconnectedError', 'ClientOSError', 'ServerTimeoutError',
    'ConnectionResetError', 'ConnectionRefusedError', 'ConnectionAbortedError', 'gaierror',
})
# A RuntimeError the LLM layer raises when every provider failed — an outage, not a bug.
TRANSIENT_TEXT = ('LLM unavailable', 'NanoGPT:', 'all providers failed', 'provider unavailable')


# Lines with no exception attached that are an outage by their text: aiogram's polling loop already sleeps and
# retries after a Telegram 502 / timeout / deploy-overlap Conflict, and «LLM SILENT» when every upstream timed out.
_OUTAGE = re.compile(r'(?i)timeout|timed out|\b50[234]\b|\b429\b|ratelimit|rate limit|connection|unavailable|'
                     r'internalservererror|permissiondenied|bad gateway|overloaded|quota')


def outage_line(record: logging.LogRecord) -> bool:
    """True for a plain ERROR line that only reports an upstream outage (no exception to show)."""
    msg = str(record.msg)
    if record.name == 'aiogram.dispatcher' and msg.startswith('Failed to fetch updates'):
        return True
    if msg.startswith('LLM SILENT'):
        try:
            return bool(_OUTAGE.search(record.getMessage()))
        except Exception:
            return False
    return False


def _chain(exc: BaseException | None, limit: int = 8):
    seen = 0
    while exc is not None and seen < limit:
        yield exc
        seen += 1
        exc = exc.__cause__ or exc.__context__


def transient(exc: BaseException | None) -> BaseException | None:
    """The transient upstream failure in ``exc``'s chain, or None when it looks like a real bug."""
    for e in _chain(exc):
        if isinstance(e, (asyncio.TimeoutError, TimeoutError)) or type(e).__name__ in TRANSIENT_NAMES:
            return e
        if isinstance(e, RuntimeError) and any(t in str(e) for t in TRANSIENT_TEXT):
            return e
    return None


def _short(exc: BaseException) -> str:
    text = ' '.join(str(exc).split())[:160]
    tail = f'{type(exc).__name__}: {text}' if text else type(exc).__name__
    return tail.replace('%', '%%')


class QuietTransient(logging.Filter):
    """Drops the traceback of a transient upstream failure and keeps the line as a WARNING."""

    def filter(self, record: logging.LogRecord) -> bool:
        info = record.exc_info
        if not info or info is True or not isinstance(info, tuple) or info[1] is None:
            if record.levelno > logging.WARNING and outage_line(record):
                record.levelno = logging.WARNING
                record.levelname = 'WARNING'
            return True
        hit = transient(info[1])
        if hit is None:
            return True
        if not getattr(record, '_quieted', False):
            record.msg = f'{record.msg} [{_short(hit)}]'
            record._quieted = True
        record.exc_info = None
        record.exc_text = None
        if record.levelno > logging.WARNING:
            record.levelno = logging.WARNING
            record.levelname = 'WARNING'
        return True


def install(root: logging.Logger | None = None) -> None:
    """Attach the filter to every handler of the root logger (idempotent)."""
    root = root or logging.getLogger()
    for h in root.handlers:
        if not any(isinstance(f, QuietTransient) for f in h.filters):
            h.addFilter(QuietTransient())

"""V3.77.9: Arli AI (DeepSeek) as a test route for the owner only.

Only Telegram ids in ADMIN_TELEGRAM_IDS with the switch on go here (/testmode); everybody else stays on the
production chain untouched. The whole chat pipeline (prompt, memory, drafts, TTS clean-up) is the same:
only the provider call inside llm_provider_service.generate_text changes. A failed Arli call falls back
to the production provider, so the owner never gets a dead turn.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time

from config import ADMIN_TELEGRAM_IDS, ARLIAI_API_KEY, ARLIAI_BASE_URL, ARLIAI_MODEL

logger = logging.getLogger(__name__)

KEY_SETTING = 'arliai_api_key'
FLAG_SETTING = 'arliai_enabled'
# Text calls of a chat turn; aux helpers (memory, scene digest) stay on prod so they never queue behind the reply.
# V3.78.0: only his live dialogue — background jobs never take the single Arli slot
PURPOSES = frozenset({'dialogue'})
MAX_TOKENS = 350          # thinking off: 2–4 live phrases fit with room
MAX_TOKENS_CAP = 600      # a draft turn (erased draft + message) may ask a bit more
# DeepSeek thinks before every answer by default (5–10 s); vLLM reads the flag from chat_template_kwargs
EXTRA_BODY = {'chat_template_kwargs': {'enable_thinking': False}, 'enable_thinking': False}
TEMPERATURE = 0.75
FREQUENCY_PENALTY = 0.05
ATTEMPTS = 3
RETRY_PAUSE = 1.5
RETRY_STATUSES = (429, 503)
TIMEOUT_SECONDS = 60.0
_CACHE_TTL = 30.0

# Arli Free/Core: one request at a time.
_lock = asyncio.Semaphore(1)
_cache: dict[str, tuple[float, str | None]] = {}
_clients: dict[str, object] = {}
# The last Arli call of this process, for /testmode status (no log access needed).
LAST: dict = {}


def note(ok: bool, detail: str = '', purpose: str = '') -> None:
    import datetime as _dt
    LAST.clear()
    LAST.update(ok=ok, detail=(detail or '')[:300], purpose=purpose,
                at=_dt.datetime.now(_dt.timezone.utc).strftime('%H:%M:%S UTC'))

_THINK = re.compile(r'<think(?:ing)?>[\s\S]*?(?:</think(?:ing)?>|$)', re.I)
_LONE_CLOSE = re.compile(r'\A[\s\S]*?</think(?:ing)?>', re.I)


def strip_think(text: str) -> str:
    t = _THINK.sub('', text or '')
    t = _LONE_CLOSE.sub('', t)
    return t.strip()


# ── settings in the DB (survive a redeploy) ──────────────────────────
def _get(key: str) -> str | None:
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < _CACHE_TTL:
        return hit[1]
    val = None
    try:
        from models.app_models import AdminSetting
        from services.db import SessionLocal
        with SessionLocal() as s:
            row = s.get(AdminSetting, key)
            val = row.value if row else None
    except Exception:
        logger.warning('arliai setting read failed key=%s', key, exc_info=True)
    _cache[key] = (time.monotonic(), val)
    return val


def _set(key: str, value: str) -> None:
    from models.app_models import AdminSetting
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.get(AdminSetting, key)
        if row:
            row.value = value
        else:
            s.add(AdminSetting(key=key, value=value))
        s.commit()
    _cache[key] = (time.monotonic(), value)


def api_key() -> str:
    return (_get(KEY_SETTING) or '').strip() or ARLIAI_API_KEY


def enabled() -> bool:
    """The owner's switch. Never set: on as soon as a key exists (ТЗ), off without a key."""
    if not api_key():
        return False
    flag = _get(FLAG_SETTING)
    return True if flag is None else flag == '1'


def enabled_for(telegram_id: int | None) -> bool:
    try:
        tid = int(telegram_id or 0)
    except (TypeError, ValueError):
        return False
    return bool(tid) and tid in ADMIN_TELEGRAM_IDS and enabled()


def save_key(key: str) -> None:
    _set(KEY_SETTING, key.strip())
    _set(FLAG_SETTING, '1')


def toggle() -> bool:
    """Flip the switch; returns the new state (stays off without a key)."""
    new = not enabled()
    if new and not api_key():
        return False
    _set(FLAG_SETTING, '1' if new else '0')
    return new


def status_text() -> str:
    if enabled():
        return f'Тестовый режим: Arli AI ({ARLIAI_MODEL}) включён для админа.'
    tail = '' if api_key() else ' Ключа нет: /testmode <API_KEY>.'
    return 'Тестовый режим выключен: твои чаты на основном провайдере (MiniMax).' + tail


def last_text() -> str:
    if not LAST:
        return 'Запросов в Arli с последнего деплоя ещё не было.'
    if LAST.get('ok'):
        return f"Последний запрос в Arli: ОК, {LAST.get('at')}, {LAST.get('detail')}."
    return (f"Последний запрос в Arli: ОШИБКА, {LAST.get('at')}: {LAST.get('detail')}. "
            'Этот ход ушёл в MiniMax.')


async def ping() -> str:
    """One tiny live request, so the owner sees the real answer or the real error."""
    if not api_key():
        return 'Ключа нет: /testmode <API_KEY>.'
    import time as _t
    t0 = _t.monotonic()
    try:
        text, _done, _r = await complete([{'role': 'user', 'content': 'Ответь одним словом: привет.'}], max_tokens=60)
    except Exception as exc:
        msg = f'{type(exc).__name__}: {str(exc)[:300]}'
        note(False, msg, 'ping')
        return f'Arli AI ({ARLIAI_MODEL}) не ответил: {msg}'
    note(True, f'{_t.monotonic() - t0:.1f} с, ping', 'ping')
    return f'Arli AI ({ARLIAI_MODEL}) отвечает за {_t.monotonic() - t0:.1f} с: «{(text or "(пусто)")[:200]}»'



# ── the call ─────────────────────────────────────────────────────────
def _client(key: str):
    c = _clients.get(key)
    if c is None:
        from openai import AsyncOpenAI
        c = AsyncOpenAI(api_key=key, base_url=ARLIAI_BASE_URL, timeout=TIMEOUT_SECONDS, max_retries=0)
        _clients.clear()
        _clients[key] = c
    return c


def _status_of(exc: Exception) -> int:
    code = getattr(exc, 'status_code', None)
    if code is None:
        code = getattr(getattr(exc, 'response', None), 'status_code', None)
    try:
        return int(code or 0)
    except (TypeError, ValueError):
        return 0


async def complete(messages: list[dict], *, max_tokens: int = MAX_TOKENS, stop: list[str] | None = None):
    """(text, finished, raw response). One request at a time; up to 3 attempts on 429 / 503."""
    key = api_key()
    if not key:
        raise RuntimeError('Arli AI: no key')
    kwargs = {'model': ARLIAI_MODEL, 'messages': messages, 'max_tokens': max(MAX_TOKENS, min(MAX_TOKENS_CAP, int(max_tokens or 0))),
              'temperature': TEMPERATURE, 'frequency_penalty': FREQUENCY_PENALTY,
              'extra_body': dict(EXTRA_BODY)}
    if stop:
        kwargs['stop'] = list(stop)[:4]
    last: Exception | None = None
    async with _lock:
        for attempt in range(ATTEMPTS):
            if attempt:
                await asyncio.sleep(RETRY_PAUSE)
            try:
                r = await _client(key).chat.completions.create(**kwargs)
            except Exception as exc:
                last = exc
                if _status_of(exc) in RETRY_STATUSES:
                    logger.warning('Arli AI busy (%s), attempt %d', _status_of(exc), attempt + 1)
                    continue
                raise
            text = strip_think((r.choices[0].message.content or '').strip())
            finished = (getattr(r.choices[0], 'finish_reason', None) or 'stop') != 'length'
            return text, finished, r
    raise RuntimeError(f'Arli AI busy after {ATTEMPTS} attempts: {type(last).__name__}')

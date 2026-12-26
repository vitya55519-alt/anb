"""V3.116.20: «одна подписка, одна модель» — every text call of the bot on NanoGPT.

The owner pays for one NanoGPT subscription and wants one model for everything: her replies, the helper calls
(memory, summaries, pulse…) and the eyes on a photo the user sends. Engine 'nanogpt' (DIALOGUE_ENGINE env or the
owner's /testmode engine) routes them all here; Arli AI and MiniMax stay in the code only as a rollback.

The subscription allows 16 requests at a time and 60 a minute. A small limiter keeps us under both: her reply
(and a photo reaction) may take every slot, the background helpers leave RESERVE slots free so a live turn never
queues behind memory extraction. A failed reply tries the fallback model once (same subscription).
"""
from __future__ import annotations

import asyncio
import logging
import re
import time
from collections import deque

from config import (NANOGPT_API_KEY, NANOGPT_BASE_URL, NANOGPT_MODEL, NANOGPT_FALLBACK_MODEL, NANOGPT_CONCURRENCY,
                    NANOGPT_RPM, NANOGPT_TIMEOUT, NANOGPT_QUEUE_WAIT, NANOGPT_PROD_FALLBACK,
                    NANOGPT_USD_PER_M_INPUT, NANOGPT_USD_PER_M_OUTPUT)

logger = logging.getLogger(__name__)

MODEL = NANOGPT_MODEL
FALLBACK_MODEL = NANOGPT_FALLBACK_MODEL
CONCURRENCY = NANOGPT_CONCURRENCY
RPM = NANOGPT_RPM
PROD_FALLBACK = NANOGPT_PROD_FALLBACK
RESERVE = 4                      # slots the helpers never take
RPM_RESERVE = 10                 # requests a minute the helpers never take
AUX_QUEUE_WAIT = 4.0             # a helper waits this long for a slot, then skips
# + VISION_PURPOSES (a reaction to his photo is part of the turn); V3.116.95: the judges of his reply too — her
# answer waits for them
PRIORITY_PURPOSES = frozenset({'dialogue', 'persuade_judge', 'wife_judge'})
DIALOGUE_MAX_TOKENS = 550        # same live-reply room as the Arli route
DIALOGUE_MAX_TOKENS_CAP = 650
# V3.116.27: a touch warmer for a livelier voice (1.0 drifted into side topics in the A/B, 0.9 kept the scene)
DIALOGUE_PARAMS = {'temperature': 0.9, 'top_p': 0.92, 'frequency_penalty': 0.25, 'presence_penalty': 0.2}
EXTRA_BODY = {'reasoning': {'enabled': False}}
KEY_SETTING = 'nanogpt_api_key'

_inflight = [0]
_starts: deque = deque()
_clients: dict = {}
_stats = {'ok': 0, 'fail': 0, 'fallback': 0, 'busy': 0, 'waited': 0, 'lang': 0}
_CJK = re.compile(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]')
LANG_NOTE = {'role': 'system', 'content': 'Пиши только по-русски, кириллицей. Никаких китайских, японских или корейских символов.'}


def _flat(messages: list[dict]) -> str:
    out = []
    for m in messages or []:
        c = m.get('content')
        if isinstance(c, str):
            out.append(c)
        elif isinstance(c, list):
            out.extend(str(p.get('text') or '') for p in c if isinstance(p, dict))
    return '\n'.join(out)


class NanoBusy(RuntimeError):
    """No slot within the wait (16 at once / 60 a minute)."""


def api_key() -> str:
    try:
        from services import arliai_route
        db = (arliai_route._get(KEY_SETTING) or '').strip()
    except Exception:
        db = ''
    return db or NANOGPT_API_KEY


def active() -> bool:
    """Engine 'nanogpt' and a key: every text call of the bot goes here."""
    if not api_key():
        return False
    try:
        from services import arliai_route
        return arliai_route.engine() == 'nanogpt'
    except Exception:
        return False


def is_priority(purpose: str) -> bool:
    try:
        from services.llm_provider_service import VISION_PURPOSES
    except Exception:
        VISION_PURPOSES = frozenset()
    return purpose in PRIORITY_PURPOSES or purpose in VISION_PURPOSES


def _prune(now: float) -> None:
    while _starts and now - _starts[0] >= 60.0:
        _starts.popleft()


def load() -> tuple[int, int]:
    """(requests in flight, requests started in the last minute)."""
    _prune(time.monotonic())
    return _inflight[0], len(_starts)


async def _acquire(priority: bool, wait: float) -> None:
    cap = CONCURRENCY if priority else max(1, CONCURRENCY - RESERVE)
    rpm = RPM if priority else max(1, RPM - RPM_RESERVE)
    started = time.monotonic()
    deadline = started + max(0.0, wait)
    while True:
        now = time.monotonic()
        _prune(now)
        if _inflight[0] < cap and len(_starts) < rpm:
            _inflight[0] += 1
            _starts.append(now)
            if now - started > 0.5:
                _stats['waited'] += 1
                logger.info('NanoGPT slot after %.1fs (priority=%s)', now - started, priority)
            return
        if now >= deadline:
            _stats['busy'] += 1
            raise NanoBusy(f'NanoGPT busy: {_inflight[0]}/{cap} at once, {len(_starts)}/{rpm} a minute')
        await asyncio.sleep(0.25)


def _release() -> None:
    _inflight[0] = max(0, _inflight[0] - 1)


def _client(key: str):
    c = _clients.get(key)
    if c is None:
        from openai import AsyncOpenAI
        c = AsyncOpenAI(api_key=key, base_url=NANOGPT_BASE_URL, timeout=NANOGPT_TIMEOUT, max_retries=0)
        _clients.clear()
        _clients[key] = c
    return c


def _dialogue_cap() -> int:
    try:
        from services import scene_mode
        if scene_mode.ACTIVE.get():
            return scene_mode.SCENE_MAX_TOKENS
    except Exception:
        pass
    return DIALOGUE_MAX_TOKENS_CAP


def _strip(text: str) -> str:
    try:
        from services.arliai_route import strip_think
        return strip_think(text or '').strip()
    except Exception:
        return (text or '').strip()


def record(purpose: str, model: str, raw) -> None:
    """Ledger row at the subscription price (0 by default) — the daily money brake must not count fake spend."""
    usage = getattr(raw, 'usage', None)
    if usage is None:
        return
    pin = int(getattr(usage, 'prompt_tokens', 0) or 0)
    pout = int(getattr(usage, 'completion_tokens', 0) or 0)
    try:
        from services import spend_service
        spend_service.record_llm_usage(
            purpose, 'nanogpt', model, prompt_tokens=pin, completion_tokens=pout,
            cost_usd=pin / 1e6 * NANOGPT_USD_PER_M_INPUT + pout / 1e6 * NANOGPT_USD_PER_M_OUTPUT)
    except Exception:
        logger.debug('nanogpt usage record failed', exc_info=True)


async def complete(messages: list[dict], *, purpose: str = 'dialogue', max_tokens: int = DIALOGUE_MAX_TOKENS,
                   temperature: float | None = None, top_p: float | None = None, stop: list[str] | None = None,
                   budget: float | None = None, model: str | None = None):
    """(text, finished, raw, model). Raises when nothing came back (NanoBusy, provider error, empty).
    ``model`` (V3.116.88, services/warm_card) goes first; the usual model then backs it up."""
    key = api_key()
    if not key:
        raise RuntimeError('NanoGPT: no key')
    priority = is_priority(purpose)
    vision = False
    try:
        from services.llm_provider_service import VISION_PURPOSES
        vision = purpose in VISION_PURPOSES
    except Exception:
        pass
    if purpose == 'dialogue':
        params = dict(DIALOGUE_PARAMS)
        tokens = max(DIALOGUE_MAX_TOKENS, min(_dialogue_cap(), int(max_tokens or 0)))
    else:
        params = {'temperature': 0.7 if temperature is None else float(temperature)}
        if top_p is not None:
            params['top_p'] = float(top_p)
        tokens = max(16, int(max_tokens or 0) or 400)
    primary = model or MODEL
    models = [primary]
    # the fallback model reads photos badly (tests: 145 s and nothing) — a photo call stays on the main model
    backup = MODEL if primary != MODEL else FALLBACK_MODEL
    if purpose == 'dialogue' and backup and backup != primary:
        models.append(backup)
    errors: list[str] = []
    t0 = time.monotonic()
    queue = [(m, messages) for m in models]
    cjk_in = bool(_CJK.search(_flat(messages)))
    lang_retry = False
    i = -1
    while queue:
        model, msgs = queue.pop(0)
        i += 1
        left = (budget - (time.monotonic() - t0)) if budget else NANOGPT_TIMEOUT + NANOGPT_QUEUE_WAIT
        if i and left < 4.0:
            errors.append(f'{model}: no time left for another try')
            break
        wait = min(NANOGPT_QUEUE_WAIT if priority else AUX_QUEUE_WAIT, max(0.5, left - 3.0))
        try:
            await _acquire(priority, wait)
        except NanoBusy as exc:
            errors.append(str(exc))
            break
        remaining = (budget - (time.monotonic() - t0)) if budget else NANOGPT_TIMEOUT
        timeout = max(3.0, min(NANOGPT_TIMEOUT, remaining - 1.0))
        started = time.monotonic()
        try:
            kwargs = {'model': model, 'messages': msgs, 'max_tokens': tokens, 'extra_body': dict(EXTRA_BODY),
                      **params}
            if stop:
                kwargs['stop'] = list(stop)[:4]
            raw = await asyncio.wait_for(_client(key).chat.completions.create(timeout=timeout, **kwargs),
                                         timeout + 2.0)
        except Exception as exc:
            errors.append(f'{model}: {type(exc).__name__}: {str(exc)[:200]} [{time.monotonic() - started:.1f}s]')
            continue
        finally:
            _release()
        choice = raw.choices[0] if getattr(raw, 'choices', None) else None
        text = _strip(getattr(getattr(choice, 'message', None), 'content', '') or '') if choice else ''
        if text and not cjk_in and _CJK.search(text):
            # DeepSeek now and then answers a Russian chat in Chinese (seen on a photo description) —
            # one more try with an explicit language line, then the hieroglyphs are cut out
            if not lang_retry:
                lang_retry = True
                _stats['lang'] += 1
                logger.info('NanoGPT answered in CJK purpose=%s — retry in Russian', purpose)
                queue.insert(0, (model, [LANG_NOTE] + list(msgs)))
                continue
            text = _CJK.sub('', text).strip()
        if text:
            _stats['ok'] += 1
            if model != primary:
                _stats['fallback'] += 1
            done = getattr(choice, 'finish_reason', 'stop') != 'length'
            return text, done, raw, model
        errors.append(f'{model}: empty text (finish={getattr(choice, "finish_reason", "?") if choice else "?"})')
    _stats['fail'] += 1
    raise RuntimeError('NanoGPT: ' + '; '.join(errors or ['no answer']))


def status_line() -> str:
    busy, minute = load()
    return (f'NanoGPT ({MODEL}): ok {_stats["ok"]}, сбоев {_stats["fail"]}, запасная модель {_stats["fallback"]}, '
            f'ждали слот {_stats["waited"]}, занято {_stats["busy"]}; сейчас {busy}/{CONCURRENCY}, '
            f'за минуту {minute}/{RPM}')

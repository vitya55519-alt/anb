"""V3.77.9: Arli AI (DeepSeek) as a test route for the owner only.

Only Telegram ids in ADMIN_TELEGRAM_IDS with the switch on go here (/testmode); everybody else stays on the
production chain untouched. The whole chat pipeline (prompt, memory, drafts, TTS clean-up) is the same:
only the provider call inside llm_provider_service.generate_text changes. A failed Arli call falls back
to the production provider, so the owner never gets a dead turn.
"""
from __future__ import annotations

import asyncio
import os
import logging
import re
import time

from config import (ADMIN_TELEGRAM_IDS, ARLI_DUO, ARLI_MODEL_ROMANCE, ARLI_MODEL_UNCENSORED, ARLIAI_API_KEY,
                    ARLIAI_BASE_URL, ARLIAI_MODEL, DIALOGUE_ENGINE)

logger = logging.getLogger(__name__)

KEY_SETTING = 'arliai_api_key'
FLAG_SETTING = 'arliai_enabled'
# V3.93.0: every user's live dialogue goes to Arli (GLM); /testmode prod off sends them back to MiniMax
PROD_SETTING = 'arliai_prod'
MODEL_SETTING = 'arliai_model'   # V3.78.4: /testmode model <name>
# V3.116.16: 'minimax' keeps the compact Arli-route prompt (NPC partner, roles, style) but skips the Arli call
ENGINE_SETTING = 'dialogue_engine'
ENGINES = ('arli', 'minimax', 'nanogpt')   # V3.116.20: + nanogpt (every text call on the NanoGPT subscription)
KNOWN_MODELS = ('GLM-4.6-Derestricted-v5', 'DeepSeek-V4.1-Flash-1017')
# Text calls of a chat turn; aux helpers (memory, scene digest) stay on prod so they never queue behind the reply.
# V3.78.0: only his live dialogue — background jobs never take the single Arli slot
PURPOSES = frozenset({'dialogue'})
MAX_TOKENS = 550          # thinking off: 2–4 live phrases fit with room
MAX_TOKENS_CAP = 650      # a draft turn (erased draft + message) may ask a bit more
# DeepSeek thinks before every answer by default (5–10 s); vLLM reads the flag from chat_template_kwargs
# V3.78.2: Arli reads the switch only inside chat_template_kwargs (a root-level key is ignored);
# «thinking» is the DeepSeek V3.1+ template name, «enable_thinking» the Qwen-style one
EXTRA_BODY = {'chat_template_kwargs': {'enable_thinking': False, 'thinking': False}}
TTS_SETTING = 'arliai_tts'
TEMPERATURE = 0.85   # V3.104.0: owner spec for GLM-4.6-Derestricted
TOP_P = 0.92
FREQUENCY_PENALTY = 0.25   # V3.100.0: 0.05 let GLM loop on one action and phrase
PRESENCE_PENALTY = 0.15
ATTEMPTS = 1              # V3.93.0: 429 / 503 overflow straight to the fallback, nobody waits for a retry
RETRY_PAUSE = 1.5
RETRY_STATUSES = (429, 503)
# V3.78.3: a live chat turn must not hang for a minute; past this the turn goes to MiniMax
TIMEOUT_SECONDS = max(5.0, min(30.0, float(os.getenv('ARLIAI_TIMEOUT', '15') or 15)))
# V3.93.0: Arli Core runs one request at a time (Pro: 2). A turn that waits for a slot longer than this
# goes to the fallback provider at once, so nobody sits in the queue at the evening peak.
CONCURRENCY = max(1, int(os.getenv('ARLIAI_CONCURRENCY', '1') or 1))
QUEUE_TIMEOUT = max(0.5, float(os.getenv('ARLIAI_QUEUE_TIMEOUT', '3.5') or 3.5))
# V3.116.19 (owner: «Qwen one request at a time — what about the others?»): a turn waits for the Qwen slot
# while the expected wait is short (one reply ahead ≈ 8 s), and overflows to MiniMax at once when it is long —
# instead of always giving up after 3.5 s. ARLIAI_CONCURRENCY follows the Arli plan (Pro 2, Max 6).
MAX_WAIT = max(0.0, min(25.0, float(os.getenv('ARLIAI_MAX_WAIT', '12') or 12)))
AVG_INIT = 9.0
_CACHE_TTL = 30.0

_lock = asyncio.Semaphore(CONCURRENCY)
_inflight: dict[int, float] = {}     # request -> monotonic start
_queue = [0]                         # turns waiting for a slot
_avg = [AVG_INIT]                    # running Qwen reply time, seconds
STATS: dict = {'day': ''}


def _stat(key: str) -> None:
    import datetime as _dt
    day = _dt.datetime.now(_dt.timezone.utc).strftime('%Y-%m-%d')
    if STATS.get('day') != day:
        STATS.clear()
        STATS.update(day=day, ok=0, waited=0, busy=0, error=0)
    STATS[key] = STATS.get(key, 0) + 1


def expected_wait(now: float | None = None) -> float:
    """Seconds a new turn would wait for a free Qwen slot: replies in flight finish at about the running
    average, every turn already queued takes the earliest slot for one more average reply."""
    import heapq
    if len(_inflight) < CONCURRENCY and not _queue[0]:
        return 0.0
    now = time.monotonic() if now is None else now
    avg = _avg[0]
    slots = [max(1.0, avg - (now - t)) for t in _inflight.values()]
    slots += [0.0] * max(0, CONCURRENCY - len(slots))
    heapq.heapify(slots)
    for _ in range(_queue[0]):
        heapq.heapreplace(slots, slots[0] + avg)
    return round(slots[0], 1)


def note_latency(seconds: float) -> None:
    _avg[0] = max(2.0, min(30.0, 0.7 * _avg[0] + 0.3 * float(seconds)))


def queue_line() -> str:
    s = STATS if STATS.get('day') else {}
    return (f"Сегодня: Qwen ответил {s.get('ok', 0)} раз (ждали в очереди {s.get('waited', 0)}), "
            f"в MiniMax ушло: очередь {s.get('busy', 0)}, ошибка/таймаут {s.get('error', 0)}. "
            f'Средний ответ Qwen {_avg[0]:.1f} с.')

# V3.113.0 (owner ТЗ): two Qwen3.8 models through the SAME slot above. chat_service marks the turn
# 'uncensored' when «Без цензуры» is on; everything else is 'romance'. Each model has its own sampling.
import contextvars as _cv
_MODE: _cv.ContextVar[str] = _cv.ContextVar('arli_mode', default='romance')
MODE_PARAMS = {
    'romance': {'temperature': 0.80, 'top_p': 0.90, 'frequency_penalty': 0.08, 'presence_penalty': 0.15},
    # V3.116.8 (owner ТЗ): DarkIdol opens its vocabulary without sliding into nonsense
    'uncensored': {'temperature': 0.82, 'top_p': 0.90, 'frequency_penalty': 0.30, 'presence_penalty': 0.15},
}
# vLLM-only samplers: the OpenAI client takes them through extra_body
MODE_EXTRA = {'uncensored': {'min_p': 0.06, 'repetition_penalty': 1.10}}
# a model Arli does not know (404 / 400 «model») is remembered for this long; the turn retries on ARLIAI_MODEL
BAD_MODEL_TTL = 600.0
_bad_models: dict[str, float] = {}


def set_mode(mode: str) -> None:
    _MODE.set('uncensored' if mode == 'uncensored' else 'romance')


def mode() -> str:
    return _MODE.get()


def _duo_model(m: str) -> str:
    return ARLI_MODEL_UNCENSORED if m == 'uncensored' else ARLI_MODEL_ROMANCE


def _model_ok(name: str) -> bool:
    t = _bad_models.get(name)
    if t is None:
        return True
    if time.monotonic() - t > BAD_MODEL_TTL:
        _bad_models.pop(name, None)
        return True
    return False


class ArliBusy(RuntimeError):
    """No free Arli slot within QUEUE_TIMEOUT, or Arli said 429 / 503: the turn goes to the fallback."""
_cache: dict[str, tuple[float, str | None]] = {}
_clients: dict[str, object] = {}
# The last Arli call of this process, for /testmode status (no log access needed).
LAST: dict = {}


LAST_TTS: dict = {}


def reasoning_of(raw) -> int:
    """Hidden thinking of a response: reasoning tokens, or a rough count from reasoning_content."""
    try:
        det = getattr(getattr(raw, 'usage', None), 'completion_tokens_details', None)
        n = int(getattr(det, 'reasoning_tokens', 0) or 0)
        if n:
            return n
        msg = raw.choices[0].message
        rc = getattr(msg, 'reasoning_content', None) or getattr(msg, 'reasoning', None) or ''
        return len(str(rc)) // 3
    except Exception:
        return 0


def usage_of(raw) -> tuple[int, int]:
    """(prompt tokens, completion tokens) of a response; zeros when the server sent no usage."""
    u = getattr(raw, 'usage', None)
    try:
        return int(getattr(u, 'prompt_tokens', 0) or 0), int(getattr(u, 'completion_tokens', 0) or 0)
    except (TypeError, ValueError):
        return 0, 0


def note(ok: bool, detail: str = '', purpose: str = '', *, seconds: float | None = None, raw=None) -> None:
    import datetime as _dt
    LAST.clear()
    LAST.update(ok=ok, detail=(detail or '')[:300], purpose=purpose,
                at=_dt.datetime.now(_dt.timezone.utc).strftime('%H:%M:%S UTC'))
    if seconds is not None:
        LAST['seconds'] = round(float(seconds), 1)
    if raw is not None:
        LAST['tok_in'], LAST['tok_out'] = usage_of(raw)
        LAST['think'] = reasoning_of(raw)
    LAST_TTS.clear()          # a new turn: its voice timing comes later


def note_tts(seconds: float, ok: bool = True) -> None:
    LAST_TTS.clear()
    LAST_TTS.update(seconds=round(float(seconds), 1), ok=bool(ok))


def timing_line() -> str:
    """«LLM: 1.8 сек (tokens: 1650/74) | TTS: 3.1 сек» — the owner sees which part is slow."""
    if 'seconds' not in LAST:
        return ''
    llm = f"LLM: {LAST['seconds']:.1f} сек"
    if LAST.get('tok_in') or LAST.get('tok_out'):
        llm += f" (tokens: {LAST.get('tok_in', 0)}/{LAST.get('tok_out', 0)}"
        llm += (f", размышления: {LAST['think']})" if LAST.get('think') else ')')
    if not tts_on():
        tts = 'TTS: выключен'
    elif LAST_TTS:
        tts = f"TTS: {LAST_TTS['seconds']:.1f} сек" + ('' if LAST_TTS.get('ok') else ' (ошибка)')
    else:
        tts = 'TTS: —'
    return f'{llm} | {tts}'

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


def prod_on() -> bool:
    """V3.93.0: Arli for every user (on by default once a key exists); /testmode prod flips it."""
    return bool(api_key()) and _get(PROD_SETTING) != '0'


def toggle_prod() -> bool:
    new = not prod_on()
    if new and not api_key():
        return False
    _set(PROD_SETTING, '1' if new else '0')
    return new


def engine() -> str:
    """V3.116.16: 'arli' (Arli first, MiniMax on overflow) or 'minimax' (compact prompt straight to MiniMax).
    The owner's /testmode engine (DB) beats DIALOGUE_ENGINE from the environment."""
    raw = (_get(ENGINE_SETTING) or '').strip().lower() or DIALOGUE_ENGINE
    if raw in _NANO_NAMES:
        return 'nanogpt'
    return 'minimax' if raw in ('minimax', 'mm', 'минимакс') else 'arli'


_NANO_NAMES = ('nanogpt', 'nano', 'deepseek', 'дипсик', 'нано')


def set_engine(name: str) -> str:
    n = (name or '').strip().lower()
    if n in ('reset', 'default', 'сброс', ''):
        _set(ENGINE_SETTING, '')
        return engine()
    if n in ('mm', 'минимакс'):
        n = 'minimax'
    if n in ('арли',):
        n = 'arli'
    if n in _NANO_NAMES:
        n = 'nanogpt'
    if n not in ENGINES:
        raise ValueError(name)
    _set(ENGINE_SETTING, n)
    return n


def calls_arli() -> bool:
    """Does a routed turn actually call Arli? False = the compact prompt goes straight to MiniMax."""
    return engine() == 'arli'


def enabled_for(telegram_id: int | None) -> bool:
    """Is this user's live dialogue routed to Arli? The owner keeps his own /testmode switch."""
    try:
        tid = int(telegram_id or 0)
    except (TypeError, ValueError):
        return False
    if not tid:
        return False
    try:   # V3.116.20: engine 'nanogpt' — everyone gets the short clean chat prompt, NanoGPT answers it
        from services import nanogpt_route
        if nanogpt_route.active():
            return True
    except Exception:
        pass
    if tid in ADMIN_TELEGRAM_IDS:
        return enabled()
    return prod_on()


def model() -> str:
    """The Arli model of this turn: V3.113.0 the duo model of the turn's mode (unless Arli rejected it),
    else the owner's /testmode model choice, else config."""
    if ARLI_DUO:
        m = _duo_model(mode())
        if _model_ok(m):
            return m
    return (_get(MODEL_SETTING) or '').strip() or ARLIAI_MODEL


def params() -> dict:
    """Sampling of this turn: the duo mode's own, or the single-model V3.104.0 set."""
    if ARLI_DUO and model() == _duo_model(mode()):
        return dict(MODE_PARAMS[mode()])
    return {'temperature': TEMPERATURE, 'top_p': TOP_P, 'frequency_penalty': FREQUENCY_PENALTY,
            'presence_penalty': PRESENCE_PENALTY}


def extra_params() -> dict:
    """V3.116.8: min_p / repetition_penalty of the duo mode (only when its own model answers)."""
    if ARLI_DUO and model() == _duo_model(mode()):
        return dict(MODE_EXTRA.get(mode(), {}))
    return {}


def set_model(name: str) -> str:
    """Save the model name; a known name is matched case-insensitively to its exact spelling."""
    name = (name or '').strip()
    for known in KNOWN_MODELS:
        if known.lower() == name.lower():
            name = known
            break
    _set(MODEL_SETTING, name)
    return name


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


def tts_on() -> bool:
    """/testmode tts: voice notes on the owner's test route (on by default)."""
    return _get(TTS_SETTING) != '0'


def toggle_tts() -> bool:
    new = not tts_on()
    _set(TTS_SETTING, '1' if new else '0')
    return new


def tts_allowed_for(telegram_id) -> bool:
    """False only for the owner on the test route with /testmode tts switched off."""
    try:
        tid = int(telegram_id or 0)
        return not (tid in ADMIN_TELEGRAM_IDS and enabled_for(tid) and not tts_on())
    except Exception:
        return True


def status_text() -> str:
    prod = (f'\nПрод: все пользователи на Arli ({model()}), слотов {CONCURRENCY}: ждут Qwen, если очередь '
            f'до {MAX_WAIT:.0f} с, иначе сразу MiniMax.\n' + queue_line() if prod_on() else '\nПрод: пользователи на MiniMax (/testmode prod — включить Arli).')
    if not calls_arli():
        prod += '\nДвижок диалогов: MiniMax (Arli не вызывается; /testmode engine arli — вернуть).'
    if enabled():
        return f'Тестовый режим: Arli AI ({model()}) включён для админа.' + prod
    tail = '' if api_key() else ' Ключа нет: /testmode <API_KEY>.'
    return ('Тестовый режим выключен: твои чаты на основном провайдере (MiniMax).' + tail + prod
            + f'\nМодель Arli: {model()}')


def last_text() -> str:
    if not LAST:
        return 'Запросов в Arli с последнего деплоя ещё не было.'
    if LAST.get('ok'):
        line = timing_line()
        return f"Последний запрос в Arli: ОК, {LAST.get('at')}, {LAST.get('detail')}." + (f'\n{line}' if line else '')
    return (f"Последний запрос в Arli: ОШИБКА, {LAST.get('at')}: {LAST.get('detail')}. "
            'Этот ход ушёл в MiniMax.')


async def _ping_once(thinking_off: bool) -> str:
    import time as _t
    t0 = _t.monotonic()
    label = 'thinking выключен' if thinking_off else 'без флага thinking'
    try:
        text, _done, r = await complete([{'role': 'user', 'content': 'Ответь одним словом: привет.'}],
                                        max_tokens=60, thinking_off=thinking_off)
    except Exception as exc:
        took = _t.monotonic() - t0
        msg = f'{type(exc).__name__}: {str(exc)[:200]}'
        note(False, f'{msg} через {took:.1f} с', 'ping')
        return f'[{label}] нет ответа через {took:.1f} сек: {msg}'
    took = _t.monotonic() - t0
    note(True, f'ping, {label}', 'ping', seconds=took, raw=r)
    tin, tout = usage_of(r)
    think = reasoning_of(r)
    return (f'[{label}] LLM: {took:.1f} сек (tokens: {tin}/{tout}, скрытые размышления: {think}) '
            f'— «{(text or "(пусто)")[:80]}»')


async def ping() -> str:
    """Live requests, so the owner sees the real answer or the real error. If the request with the
    thinking switch fails or still thinks, a second one without the switch shows which part is at fault."""
    if not api_key():
        return 'Ключа нет: /testmode <API_KEY>.'
    first = await _ping_once(True)
    lines = [f'Arli AI ({model()}), таймаут {TIMEOUT_SECONDS:.0f} сек:', first]
    if 'нет ответа' in first or 'скрытые размышления: 0)' not in first:
        lines.append(await _ping_once(False))
    lines.append(f'TTS: {"включён" if tts_on() else "выключен"}')
    return '\n'.join(lines)



# ── the call ─────────────────────────────────────────────────────────
def _client(key: str):
    c = _clients.get(key)
    if c is None:
        from openai import AsyncOpenAI
        c = AsyncOpenAI(api_key=key, base_url=ARLIAI_BASE_URL, timeout=TIMEOUT_SECONDS, max_retries=0)
        _clients.clear()
        _clients[key] = c
    return c


def _unknown_model(exc: Exception) -> bool:
    code = _status_of(exc)
    text = str(exc).lower()
    return code == 404 or (code in (400, 422) and 'model' in text)


def _status_of(exc: Exception) -> int:
    code = getattr(exc, 'status_code', None)
    if code is None:
        code = getattr(getattr(exc, 'response', None), 'status_code', None)
    try:
        return int(code or 0)
    except (TypeError, ValueError):
        return 0


def _cap() -> int:
    """V3.116.9: a «🎬 Описать сцену» turn may take 1000 tokens (2–3 paragraphs + closed tags)."""
    try:
        from services import scene_mode
        if scene_mode.ACTIVE.get():
            return scene_mode.SCENE_MAX_TOKENS
    except Exception:
        pass
    return MAX_TOKENS_CAP


async def complete(messages: list[dict], *, max_tokens: int = MAX_TOKENS, stop: list[str] | None = None,
                   thinking_off: bool = True):
    """(text, finished, raw response). CONCURRENCY requests at a time; a turn waits for a slot only while the
    expected wait is within MAX_WAIT (V3.116.19), otherwise ArliBusy at once and the turn goes to MiniMax.
    V3.116.20: engine 'nanogpt' — the direct callers (long memory, world captions, /testmode compare) go to NanoGPT."""
    try:
        from services import nanogpt_route
        if nanogpt_route.active():
            text, done, raw, n_model = await nanogpt_route.complete(messages, purpose='arli_direct',
                                                                    max_tokens=max_tokens, stop=stop)
            nanogpt_route.record('arli_direct', n_model, raw)
            return text, done, raw
    except ImportError:
        pass
    key = api_key()
    if not key:
        raise RuntimeError('Arli AI: no key')
    kwargs = {'model': model(), 'messages': messages, 'max_tokens': max(MAX_TOKENS, min(_cap(), int(max_tokens or 0))),
              **params()}
    if thinking_off:
        kwargs['extra_body'] = dict(EXTRA_BODY)
    _extra = extra_params()
    if _extra:
        kwargs['extra_body'] = {**kwargs.get('extra_body', {}), **_extra}
    if stop:
        kwargs['stop'] = list(stop)[:4]
    wait = expected_wait()
    if wait > MAX_WAIT:
        _stat('busy')
        raise ArliBusy(f'Arli AI queue ~{wait:.0f}s > {MAX_WAIT:.0f}s')
    _queue[0] += 1
    queued = time.monotonic()
    try:
        await asyncio.wait_for(_lock.acquire(), wait + QUEUE_TIMEOUT)
    except asyncio.TimeoutError:
        _stat('busy')
        raise ArliBusy(f'Arli AI queue > {wait + QUEUE_TIMEOUT:.1f}s') from None
    finally:
        _queue[0] -= 1
    if time.monotonic() - queued > 0.5:
        _stat('waited')
        logger.info('Arli AI slot after %.1fs in the queue', time.monotonic() - queued)
    started = time.monotonic()
    _inflight[id(kwargs)] = started
    try:
        out = await _request(key, kwargs)
    except Exception:
        _stat('error')
        raise
    finally:
        _inflight.pop(id(kwargs), None)
        _lock.release()
    note_latency(time.monotonic() - started)
    _stat('ok')
    return out


async def _request(key: str, kwargs: dict):
    """The Arli call inside the slot (V3.93.0: a 429 / 503 overflows at once, no retry)."""
    last: Exception | None = None
    for attempt in range(ATTEMPTS):
        if attempt:
            await asyncio.sleep(RETRY_PAUSE)
        try:
            r = await _client(key).chat.completions.create(**kwargs)
        except Exception as exc:
            last = exc
            if _unknown_model(exc) and kwargs['model'] != ARLIAI_MODEL:
                # V3.113.0: the duo model is not on this Arli plan — remember it, answer on ARLIAI_MODEL now
                logger.warning('Arli AI model %s rejected (%s), falling back to %s', kwargs['model'],
                               _status_of(exc), ARLIAI_MODEL)
                _bad_models[kwargs['model']] = time.monotonic()
                kwargs.update(model=ARLIAI_MODEL, temperature=TEMPERATURE, top_p=TOP_P,
                              frequency_penalty=FREQUENCY_PENALTY, presence_penalty=PRESENCE_PENALTY)
                try:
                    r = await _client(key).chat.completions.create(**kwargs)
                except Exception as exc2:
                    last = exc2
                    raise
                text = strip_think((r.choices[0].message.content or '').strip())
                return text, (getattr(r.choices[0], 'finish_reason', None) or 'stop') != 'length', r
            if _status_of(exc) in RETRY_STATUSES:
                logger.warning('Arli AI busy (%s), attempt %d', _status_of(exc), attempt + 1)
                continue
            raise
        text = strip_think((r.choices[0].message.content or '').strip())
        finished = (getattr(r.choices[0], 'finish_reason', None) or 'stop') != 'length'
        return text, finished, r
    raise ArliBusy(f'Arli AI busy after {ATTEMPTS} attempts: {type(last).__name__}')

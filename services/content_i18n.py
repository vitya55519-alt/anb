"""V3.116.70: «доделывай перевод» — the server's own texts in the app language.

The Mini App chrome speaks eight languages (V3.116.57+), but most of what the server sends — heroine cards,
worlds, plots, wardrobe, scenes, missions, the constructor — was written in Russian (some of it in English too).
A Madrid or Tokyo user read Russian bios and Russian world chips.

How it works:
* the app sends its interface language with every API call (header ``X-App-Lang``); a middleware puts it into
  ``REQ_LANG`` for the request (and everything the request starts);
* handlers that already know Russian and English pick English for every non-Russian app language
  (``content_lang``);
* for es / it / fr / zh / ja / bn (and for Russian leftovers in English) the middleware translates the JSON it
  sends: every display string (ids, urls, codes, prompts, chat text are left alone) is looked up in the shipped
  dictionary ``data/i18n/<lang>.json`` (exact text, text without its leading emoji, or a template with
  ``{placeholders}``) and in the runtime cache;
* a text nobody translated yet goes out as it is this once, and a background job translates it with the
  same NanoGPT model the chat uses — saved in ``content_translations``, so the next open is translated.
Russian users never pass through any of it.
"""
from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
import logging
import os
import re
import time
from collections import deque
from pathlib import Path

logger = logging.getLogger(__name__)

REQ_LANG: contextvars.ContextVar[str] = contextvars.ContextVar('app_content_lang', default='')
REQ_USER: contextvars.ContextVar[str] = contextvars.ContextVar('app_content_user', default='')

APP_LANGS = ('ru', 'en', 'es', 'it', 'fr', 'zh', 'ja', 'bn')
TARGETS = ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn')
LANG_NAMES = {'en': 'English', 'es': 'Spanish (Español)', 'it': 'Italian (Italiano)', 'fr': 'French (Français)',
              'zh': 'Simplified Chinese (简体中文)', 'ja': 'Japanese (日本語)', 'bn': 'Bengali (বাংলা)'}
DATA_DIR = Path(__file__).resolve().parent.parent / 'data' / 'i18n'

# JSON keys whose values are never shown as text (or are sent back / used as a prompt / are chat lines)
SKIP_KEYS = frozenset((
    'id', 'ids', 'character_id', 'char_id', 'world_id', 'place_id', 'item_id', 'event_id', 'plot_id', 'story_id',
    'photo', 'photos', 'anime_card', 'url', 'urls', 'href', 'src', 'image', 'img',
    'images', 'art', 'video', 'gif', 'thumb', 'cover', 'avatar', 'bg', 'file', 'audio', 'voice', 'poster',
    'path', 'kind', 'type', 'code', 'key', 'keys', 'status', 'emoji', 'icon', 'color', 'tone', 'slug', 'sku',
    'prompt', 'prompts', 'params', 'backstory', 'outfit_name_ru', 'outfit_prompt', 'look_prompt', 'say',
    'content', 'last_message', 'history', 'messages', 'reply', 'init_data', 'token', 'hash', 'username',
    'link', 'share_url', 'invoice', 'invoice_link', 'pay_url', 'payload', 'mode', 'lang', 'ref', 'refs_raw',
    'frame', 'value', 'author_id', 'tg_id', 'telegram_id', 'user_id', 'uid', 'ts', 'date', 'time', 'at',
    'created_at', 'updated_at', 'until', 'expires', 'expires_at', 'version', 'v', 'currency', 'price_label_raw',
))

_CY = re.compile('[А-Яа-яЁё]')
_LAT_WORD = re.compile('[A-Za-z]{2,}')
_CODE = re.compile(r'^[a-z0-9_\-.:/?=&%#+@,]*$')         # rom, new_world_colonies, premium_month, a/b/c
_URL = re.compile(r'^(https?://|/|data:|tg://)')
_PH = re.compile(r'\{[A-Za-z0-9_]*\}')
_LEAD = re.compile(r'^([^\w\s]+\s*)(?=\w)')               # «🍺 » / «✓ » before the text
_NUM = re.compile(r'(?<![#\d])\d+')
SEP = ' · '
MAX_STR = 3000
MEM_CAP = 60000

_dicts: dict[str, dict[str, str]] = {}
_tpls: dict[str, list[tuple[str, re.Pattern, list[str], str]]] = {}
_db_loaded: set[str] = set()
_neg: dict[str, dict[str, float]] = {}                       # lang -> text -> when a template scan missed it
_pending: dict[str, dict[str, None]] = {}
_failed: dict[tuple[str, str], float] = {}
_tasks: dict[str, asyncio.Task] = {}
_LOOP: list = []          # the app's event loop (texts missed inside a worker thread start the drain there)
_calls: deque = deque()
_sem: list = []
stats = {'hit': 0, 'tpl': 0, 'miss': 0, 'llm_ok': 0, 'llm_fail': 0, 'saved': 0}

BATCH = 28
BATCH_CHARS = 3200
CALLS_PER_HOUR = int(os.environ.get('CONTENT_I18N_CALLS_PER_HOUR', '360') or 360)
FAIL_PAUSE = 1800.0
PENDING_CAP = 3000


# ── the request's language ────────────────────────────────────────────────────────────────────────────────

def norm(lang: str | None) -> str:
    code = (lang or '').strip().lower().replace('_', '-').split('-')[0]
    return code if code in APP_LANGS else ''


def set_request(lang: str | None, telegram_id=None):
    """Called by the middleware; returns the tokens to reset."""
    try:
        loop = asyncio.get_running_loop()
        if not _LOOP or _LOOP[0] is not loop:
            _LOOP[:] = [loop]
    except RuntimeError:
        pass
    return REQ_LANG.set(norm(lang)), REQ_USER.set(str(telegram_id or ''))


def reset_request(tokens) -> None:
    try:
        REQ_LANG.reset(tokens[0])
        REQ_USER.reset(tokens[1])
    except Exception:
        pass


def request_lang() -> str:
    return REQ_LANG.get()


def content_lang(fallback: str = '', telegram_id=None) -> str:
    """'ru' / 'en' for the handlers that know both: the app's language when the request carries one
    (every non-Russian app language reads English), else ``fallback``. With ``telegram_id`` the request's
    language is used only for that same user (a push to somebody else keeps his own language)."""
    lang = REQ_LANG.get()
    if not lang:
        return fallback
    if telegram_id is not None and REQ_USER.get() and str(telegram_id) != REQ_USER.get():
        return fallback
    return 'ru' if lang == 'ru' else 'en'


# ── dictionaries ──────────────────────────────────────────────────────────────────────────────────────────

def _h(text: str) -> str:
    return hashlib.sha1(text.encode('utf-8')).hexdigest()


def _tpl_pattern(src: str) -> tuple[re.Pattern, list[str], str] | None:
    names = _PH.findall(src)
    if not names:
        return None
    parts = _PH.split(src)
    anchor = max(parts, key=len)
    if len(anchor.strip()) < 4:
        return None
    rx, seen = '^', {}
    for i, part in enumerate(parts):
        rx += re.escape(part)
        if i < len(names):
            nm = names[i][1:-1] or f'p{i}'
            if nm in seen:
                rx += f'(?P={seen[nm]})'
            else:
                g = f'g{len(seen)}'
                seen[nm] = g
                rx += f'(?P<{g}>.+?)'
    rx += '$'
    try:
        return re.compile(rx, re.S), [n[1:-1] for n in names], anchor
    except re.error:
        return None


def _load(lang: str) -> dict[str, str]:
    d = _dicts.get(lang)
    if d is not None:
        return d
    d, tpls = {}, []
    path = DATA_DIR / f'{lang}.json'
    try:
        raw = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    except Exception:
        logger.warning('content_i18n: bad dictionary %s', path, exc_info=True)
        raw = {}
    for src, dst in (raw or {}).items():
        if not isinstance(src, str) or not isinstance(dst, str) or not dst.strip():
            continue
        d[src.strip()] = dst
        if '{' in src:
            pat = _tpl_pattern(src.strip())
            if pat:
                rx, names, anchor = pat
                tpls.append((anchor, rx, names, dst))
    tpls.sort(key=lambda t: -len(t[0]))
    # «🌲 Forest» → «🌲 Bosque» also answers a bare «Forest» (a place name inside a hint or a sentence)
    for src, dst in list(d.items()):
        m = _LEAD.match(src)
        if m and dst.startswith(m.group(1).strip()):
            core, lead = src[m.end():].strip(), m.group(1).strip()
            if core and core not in d:
                d[core] = dst[len(lead):].strip()
    _dicts[lang] = d
    _tpls[lang] = tpls
    return d


def _load_db(lang: str) -> None:
    if lang in _db_loaded:
        return
    _db_loaded.add(lang)
    try:
        from sqlalchemy import select
        from models.app_models import ContentTranslation
        from services.db import SessionLocal
        with SessionLocal() as s:
            rows = s.execute(select(ContentTranslation.src, ContentTranslation.dst)
                             .where(ContentTranslation.lang == lang)).all()
        d = _load(lang)
        for src, dst in rows:
            if src and dst and src.strip() not in d and valid(src, dst, lang):
                d[src.strip()] = dst
    except Exception:
        logger.debug('content_i18n: db cache read failed for %s', lang, exc_info=True)


def wants(text: str, lang: str) -> bool:
    """Is this a display text that should change for ``lang``?"""
    if not isinstance(text, str) or len(text) < 2 or len(text) > MAX_STR:
        return False
    if _CY.search(text):
        return lang != 'ru'
    if lang in ('ru', 'en', ''):
        return False
    s = text.strip()
    if not _LAT_WORD.search(s) or _URL.match(s) or _CODE.match(s):
        return False
    return True


def _plain(core: str, lang: str) -> str | None:
    """One stripped text: exact → without its leading emoji → numbers as «#»."""
    d = _load(lang)
    hit = d.get(core)
    if hit is not None:
        return hit
    m = _LEAD.match(core)
    if m:
        hit = d.get(core[m.end():])
        if hit is not None:
            return m.group(1) + hit
    if _NUM.search(core):
        nums = _NUM.findall(core)
        key = _NUM.sub('#', core)
        hit = d.get(key)
        if hit is None and m:
            hit = d.get(_NUM.sub('#', core[m.end():]))
            if hit is not None:
                hit = m.group(1) + hit
        if hit is not None and hit.count('#') == len(nums):
            for n in nums:
                hit = hit.replace('#', n, 1)
            return hit
    return None


def _tpl(core: str, lang: str) -> str | None:
    """A text built from a template with {placeholders} (the values are translated when known)."""
    neg = _neg.setdefault(lang, {})
    if core in neg:
        return None
    for anchor, rx, names, dst in _tpls.get(lang, ()):
        if anchor not in core:
            continue
        mm = rx.match(core)
        if not mm:
            continue
        uniq = []
        for nm in names:
            if nm not in uniq:
                uniq.append(nm)
        out = dst
        for (_g, val), nm in zip(mm.groupdict().items(), uniq):
            v = (val or '').strip()
            tv = resolve(v, lang)[0] if v and len(v) < len(core) else None
            out = out.replace('{' + nm + '}', tv if tv is not None else (val or ''))
        return out
    if len(neg) > MEM_CAP:
        neg.clear()
    neg[core] = time.time()
    return None


def key_of(text: str) -> str:
    """The dictionary key a missing text is translated under (numbers as «#»)."""
    core = text.strip()
    return _NUM.sub('#', core) if _NUM.search(core) else core


def resolve(text: str, lang: str) -> tuple[str | None, list[str]]:
    """(translation or None, the units still missing). «A · B · C» goes part by part."""
    core = text.strip()
    if not core:
        return None, []
    lead_ws = text[:len(text) - len(text.lstrip())]
    trail_ws = text[len(text.rstrip()):]
    hit = _plain(core, lang)
    if hit is None and SEP in core:
        parts, missing = [], []
        for seg in core.split(SEP):
            st = seg.strip()
            if not st or not (_CY.search(st) or (lang != 'en' and _LAT_WORD.search(st))) or _URL.match(st):
                parts.append(seg)
                continue
            t = _plain(st, lang)
            if t is None:
                t = _tpl(st, lang)
            if t is None:
                missing.append(key_of(st))
                parts.append(seg)
            else:
                parts.append(seg[:len(seg) - len(seg.lstrip())] + t + seg[len(seg.rstrip()):])
        if not missing:
            hit = SEP.join(parts)
        elif _tpl(core, lang) is None:
            return None, missing
    if hit is None:
        hit = _tpl(core, lang)
    if hit is None:
        return None, [key_of(core)]
    stats['hit'] += 1
    return lead_ws + hit + trail_ws, []


def lookup(text: str, lang: str) -> str | None:
    return resolve(text, lang)[0]


def tr(ru: str, en: str = '', lang: str | None = None) -> str:
    """One display string in the current request's language: Russian for ru (or no app language), else the
    English text through the dictionary (a miss is queued for the translator and stays English meanwhile)."""
    lang = norm(lang) if lang else REQ_LANG.get()
    if not lang or lang == 'ru':
        return ru
    text = en or ru
    if lang == 'en' and not _CY.search(text):
        return text
    if not text or len(text) > MAX_STR:      # a caller-picked display line: no guessing whether it is a code
        return text
    if lang != 'en' and ru and ru != text:   # straight from Russian keeps her gender («tranquila», not «tranquilo»)
        direct = _load(lang).get(ru.strip())
        if direct:
            return direct
    out, miss = resolve(text, lang)
    if miss:
        schedule(lang, miss)
    return out or text


def remember(lang: str, src: str, dst: str) -> None:
    d = _load(lang)
    if len(d) > MEM_CAP * 2:
        return
    d[src.strip()] = dst
    _neg.get(lang, {}).pop(src.strip(), None)


# ── the payload ───────────────────────────────────────────────────────────────────────────────────────────

def translate_payload(obj, lang: str):
    """(new object, [texts nobody translated yet]). Dicts/lists are rebuilt, the input is not changed."""
    lang = norm(lang)
    misses: dict[str, None] = {}
    if not lang or lang == 'ru':
        return obj, []
    _load(lang)

    def walk(o, key: str = ''):
        if isinstance(o, dict):
            return {k: (v if (isinstance(k, str) and (k in SKIP_KEYS or k.endswith(('_id', '_url', '_ids'))))
                        else walk(v, k)) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v, key) for v in o]
        if isinstance(o, str) and wants(o, lang):
            t, miss = resolve(o, lang)
            if t is not None:
                return t
            stats['miss'] += 1
            for u in miss:
                misses[u] = None
        return o

    return walk(obj), list(misses)


# ── the background translator ─────────────────────────────────────────────────────────────────────────────

def llm_enabled() -> bool:
    if os.environ.get('CONTENT_I18N_LLM', '1') == '0' or os.environ.get('PYTEST_CURRENT_TEST'):
        return False
    try:
        from services import nanogpt_route
        return bool(nanogpt_route.api_key())
    except Exception:
        return False


def schedule(lang: str, texts) -> None:
    """Queue texts nobody translated yet; one background drain per language."""
    lang = norm(lang)
    if not lang or lang == 'ru' or not texts or not llm_enabled():
        return
    now = time.time()
    pend = _pending.setdefault(lang, {})
    for t in texts:
        if len(pend) >= PENDING_CAP:
            break
        if _failed.get((lang, t), 0) > now:
            continue
        pend[t] = None
    if pend:
        try:
            asyncio.get_running_loop()
            _start(lang)
        except RuntimeError:      # a worker thread (asyncio.to_thread): hand the start to the app's loop
            loop = _LOOP[0] if _LOOP else None
            if loop is not None and loop.is_running():
                loop.call_soon_threadsafe(_start, lang)


def _start(lang: str) -> None:
    task = _tasks.get(lang)
    if _pending.get(lang) and (task is None or task.done()):
        _tasks[lang] = asyncio.get_running_loop().create_task(_drain(lang))


def _budget_ok() -> bool:
    now = time.time()
    while _calls and now - _calls[0] > 3600:
        _calls.popleft()
    return len(_calls) < CALLS_PER_HOUR


def _system(lang: str) -> str:
    return (f'You translate the interface texts of a romantic chat app for adults (18+) into {LANG_NAMES[lang]}. '
            'The input is a JSON array of strings in Russian or English: names of heroines and places, short '
            'descriptions, buttons, hints, story lines. Answer with ONLY a JSON array of the same length, the '
            'translations in the same order. Keep every emoji, number, line break, the punctuation style and every '
            '{placeholder} or ⟦…⟧ exactly as they are. Keep the tone: warm, playful, short like the source; flirty '
            'or explicit words stay as frank as the source. Names of people: write them in the target language\'s '
            'usual form or script. A text already in the target language comes back unchanged. No notes.')


def parse_answer(raw: str, n: int) -> list | None:
    s = (raw or '').strip()
    if s.startswith('```'):
        s = re.sub(r'^```[a-zA-Z]*\s*|\s*```$', '', s)
    a, b = s.find('['), s.rfind(']')
    if a < 0 or b <= a:
        return None
    try:
        arr = json.loads(s[a:b + 1])
    except Exception:
        return None
    if not isinstance(arr, list) or len(arr) != n:
        return None
    return arr


def valid(src: str, dst, lang: str) -> bool:
    if not isinstance(dst, str) or not dst.strip():
        return False
    if sorted(_PH.findall(src)) != sorted(_PH.findall(dst)):
        return False
    if src.count('⟦') != dst.count('⟦') or src.count('#') != dst.count('#'):
        return False
    if lang != 'ru' and _CY.search(dst):
        return False
    if len(dst) > max(80, len(src) * 4):
        return False
    return _right_script(src, dst, lang)


# V3.116.70: the model sometimes answers in a neighbour's script (Chinese for Japanese, a Hangul or
# Chinese word inside Bengali). Such an answer is dropped, the text stays English until a clean one comes.
_KANA = re.compile('[\u3040-\u30ff]')
_HAN = re.compile('[\u4e00-\u9fff]')
_HANGUL = re.compile('[\uac00-\ud7af\u1100-\u11ff]')
_BENGALI = re.compile('[\u0980-\u09ff]')
_ZH_ONLY = re.compile('[们这说么吗给让从还过对边时为现见你她个游爱气开办军罗风连兹摄头关闭无门问间听觉认识读请谁语词话长'
                      '马鸟鱼东车买卖电动场发钱银铁钟错队阳阴陈陆难题颜飞饭馆脸处务业专乐习乡书亲众伤惊战热环呢吧啊帮惯'
                      '爷妈闪应该]|植入')   # simplified forms / words Japanese never writes
_ZH_NAME = re.compile('^[卡米拉娜莎斯尔丽妮亚伊克维塔莉索菲达里奥戈纳莱玛萨薇埃格罗曼尼娃基洛波利特德]{2,}$')   # «卡米拉» = a Chinese-spelled name


def _right_script(src: str, dst: str, lang: str) -> bool:
    if lang not in ('zh', 'ja', 'bn') and (_KANA.search(dst) or _HAN.search(dst) or _HANGUL.search(dst)
                                           or _BENGALI.search(dst)):
        return False
    if lang == 'bn':
        return not (_KANA.search(dst) or _HAN.search(dst) or _HANGUL.search(dst))
    if lang == 'zh':
        return not (_KANA.search(dst) or _HANGUL.search(dst) or _BENGALI.search(dst))
    if lang == 'ja':
        if _HANGUL.search(dst) or _BENGALI.search(dst) or _ZH_ONLY.search(dst):
            return False
        if not _KANA.search(dst) and (len(_HAN.findall(dst)) >= 10 or _ZH_NAME.match(dst.strip())
                                      or ('的' in dst and len(_HAN.findall(dst)) >= 3)):
            return False
    return True


async def translate_batch(lang: str, batch: list[str]) -> dict[str, str]:
    from services import nanogpt_route
    msgs = [{'role': 'system', 'content': _system(lang)},
            {'role': 'user', 'content': json.dumps(batch, ensure_ascii=False)}]
    tokens = min(4000, 200 + sum(len(t) for t in batch) * (3 if lang in ('zh', 'ja', 'bn') else 2))
    text, _done, _raw, _model = await nanogpt_route.complete(msgs, purpose='i18n', max_tokens=tokens,
                                                             temperature=0.2, budget=90.0)
    arr = parse_answer(text, len(batch))
    if arr is None:
        raise RuntimeError('i18n: unparsable answer')
    return {src: dst for src, dst in zip(batch, arr) if valid(src, dst, lang)}


def _save_rows(lang: str, pairs: dict[str, str]) -> None:
    try:
        from sqlalchemy import select
        from models.app_models import ContentTranslation
        from services.db import SessionLocal
        with SessionLocal() as s:
            hs = {_h(src): (src, dst) for src, dst in pairs.items()}
            have = set(s.scalars(select(ContentTranslation.h).where(ContentTranslation.lang == lang,
                                                                     ContentTranslation.h.in_(list(hs)))).all())
            for h, (src, dst) in hs.items():
                if h not in have:
                    s.add(ContentTranslation(lang=lang, h=h, src=src, dst=dst))
            s.commit()
        stats['saved'] += len(pairs)
    except Exception:
        logger.warning('content_i18n: could not save %d translations (%s)', len(pairs), lang, exc_info=True)


async def _drain(lang: str) -> None:
    loop = asyncio.get_running_loop()
    if not _sem or _sem[0][0] is not loop:
        _sem[:] = [(loop, asyncio.Semaphore(2))]
    sem = _sem[0][1]
    await asyncio.to_thread(_load_db, lang)
    pend = _pending.setdefault(lang, {})
    d = _load(lang)
    for t in list(pend):
        if t in d:
            pend.pop(t, None)
    while pend:
        if not _budget_ok():
            logger.info('content_i18n: hourly budget used, %d texts wait (%s)', len(pend), lang)
            await asyncio.sleep(300)
            continue
        batch, size = [], 0
        for t in list(pend):
            if batch and (len(batch) >= BATCH or size + len(t) > BATCH_CHARS):
                break
            batch.append(t)
            size += len(t)
            pend.pop(t, None)
        async with sem:
            _calls.append(time.time())
            try:
                got = await translate_batch(lang, batch)
                stats['llm_ok'] += 1
            except Exception as exc:
                stats['llm_fail'] += 1
                logger.info('content_i18n: batch of %d failed for %s (%s)', len(batch), lang, type(exc).__name__)
                got = {}
        until = time.time() + FAIL_PAUSE
        for t in batch:
            if t not in got:
                _failed[(lang, t)] = until
        if len(_failed) > PENDING_CAP * 4:
            _failed.clear()
        if got:
            for src, dst in got.items():
                remember(lang, src, dst)
            await asyncio.to_thread(_save_rows, lang, got)


async def translate_response_body(body: bytes, lang: str) -> bytes | None:
    """The middleware's step: a new JSON body for ``lang`` (None when nothing changed)."""
    lang = norm(lang)
    if not lang or lang == 'ru' or not body:
        return None
    if lang not in _db_loaded:
        await asyncio.to_thread(_load_db, lang)
    data = json.loads(body)
    new, misses = translate_payload(data, lang)
    if misses:
        schedule(lang, misses)
    if new == data:
        return None
    return json.dumps(new, ensure_ascii=False).encode('utf-8')

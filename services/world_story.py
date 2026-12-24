"""V3.116.46 (owner ТЗ, release ①): the story memory of a world run — «📖 Память».

Five layers of memory: the chat window, his long memory (long_memory), the world digest (my_world.world_memory)
and the three new ones kept here per (user, girl, world, run):

* world_event_log  (``WorldEvent``)     — places, outfits, chapters, chat promises / secrets, photo moments;
* npc_memory_state (``NpcMemory``)      — what each side character knows: status, suspicion, bribes, a quote;
* chapter_summaries (``ChapterSummary``) — a 2-sentence retelling written when a chapter ends.

A run (забег) is one pass of a world: ``my_world.set_world`` opens run N+1 and its memory starts clean. Pinned
events (choice / bribe / crisis / chapter / start) are never deleted — the endings of release ③ stand on them.
The chat prompt gets ``prompt_lines`` — the retellings, the key moments and the people — so she keeps the plot.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime

from sqlalchemy import delete, func, select

from models.app_models import ChapterSummary, Message, NpcMemory, User, WorldEvent
from services.db import SessionLocal

_log = logging.getLogger(__name__)

# kind → (icon, ru label, en label, pinned)
KINDS = {
    'start':   ('🌍', 'Начало', 'Start', True),
    'chapter': ('📜', 'Глава', 'Chapter', True),
    'choice':  ('🎯', 'Выбор', 'Choice', True),
    'bribe':   ('🪙', 'Подкуп', 'Bribe', True),
    'crisis':  ('🚨', 'Разоблачение', 'Close call', True),
    'place':   ('📍', 'Новое место', 'New place', False),
    'outfit':  ('👗', 'Наряд', 'Outfit', False),
    'moment':  ('📸', 'Момент', 'Moment', False),
    'promise': ('❤️', 'Обещание', 'Promise', False),
    'secret':  ('🤫', 'Тайна', 'Secret', False),
    'gift':    ('🎁', 'Подарок', 'Gift', False),
    'event':   ('✨', 'Событие', 'Event', False),
    'meet':    ('👤', 'Знакомство', 'New face', False),
    'ending':  ('🏆', 'Концовка', 'Ending', True),   # V3.116.48: the run's ending («🏆 Концовки»)
    'emission': ('☢️', 'Выброс', 'Emission', True),  # V3.116.52: «Сталкер» — where they waited out the emission
}
CHAT_KINDS = ('promise', 'secret', 'gift', 'event')
STATUS = {'no': ('Не знает', 'Unaware'), 'sus': ('Подозревает', 'Suspects'), 'know': ('Знает тайну', 'Knows')}
STATUS_FLOOR = {'no': 0, 'sus': 30, 'know': 70}
TONES = ('нежность', 'страсть', 'напряжение', 'бунт', 'тайна', 'приключение', 'юмор', 'драма')
MAX_EVENTS = 80          # per run; the oldest unpinned ones go first
MAX_NPCS = 12            # per run
TEXT_MAX = 200
_BAD = re.compile(r'(?i)\b(?:школ|школьн|несовершеннолет|малолет|ребён|ребен|подрост|детск)\w*|\b1[0-7]\s*(?:лет|год)')
_GENERIC_NPC = re.compile(r'(?i)^(?:персонаж|npc|нпс|голос|кто-?то|незнакомец|someone|voice)$')
_JSON = re.compile(r'\{.*\}', re.S)
ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII']


def _tg(telegram_id) -> str:
    return str(int(telegram_id))


def her_name(character_id: str) -> str:
    """Her name for the chronicle prompts («Жанна»), «Она» when unknown."""
    try:
        from services.character_card_service import DEFAULT_CARDS
        return str((DEFAULT_CARDS.get(character_id) or {}).get('display_name') or 'Она')
    except Exception:
        return 'Она'


def _clean(text: str, n: int = TEXT_MAX) -> str:
    t = ' '.join(str(text or '').replace('\n', ' ').split()).strip(' -•*"')
    if t.startswith('«') and t.endswith('»') and t.count('«') == 1:   # a quoted whole line; an inner «…» stays whole
        t = t[1:-1].strip()
    return t[:n].rstrip()


_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]')


def _clip(text: str, n: int) -> str:
    t = ' '.join(_EMOJI.sub('', str(text or '')).split())
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0].rstrip(',;:—- ') + '…'


def _norm(text: str) -> str:
    return re.sub(r'[^0-9a-zа-яё]+', '', (text or '').lower())[:48]


def npc_key(name: str) -> str:
    return re.sub(r'[^0-9a-zа-яё]+', '_', (name or '').lower()).strip('_')[:40]


def chapter_no(world: dict | None) -> int:
    from services import my_world
    return my_world.chapter_of(world) + 1 if world else 0


def run_of(world: dict | None) -> int:
    return max(1, int((world or {}).get('run') or 1))


def last_run(telegram_id, character_id: str, world_id: str) -> int:
    """The highest run number this pair already has in this world (0 when none)."""
    try:
        with SessionLocal() as s:
            a = s.scalar(select(func.max(WorldEvent.run)).where(
                WorldEvent.telegram_id == _tg(telegram_id), WorldEvent.character_id == character_id,
                WorldEvent.world_id == world_id)) or 0
            b = s.scalar(select(func.max(ChapterSummary.run)).where(
                ChapterSummary.telegram_id == _tg(telegram_id), ChapterSummary.character_id == character_id,
                ChapterSummary.world_id == world_id)) or 0
        return int(max(a, b))
    except Exception:
        _log.warning('world_story last_run failed', exc_info=True)
        return 0


# ───────────────────────── world_event_log ─────────────────────────

def add_event(telegram_id, character_id: str, world: dict | None, kind: str, text: str, *, photo: str = '',
              src: str = 'sys', chapter: int | None = None) -> bool:
    """One line in the run's log. Same text twice in a run → kept once. Unsafe text never lands."""
    if not world or kind not in KINDS or not character_id:
        return False
    t = _clean(text)
    if len(t) < 3 or _BAD.search(t):
        return False
    wid, run = world.get('world_id') or '', run_of(world)
    key = _norm(t)
    try:
        with SessionLocal() as s:
            q = select(WorldEvent).where(WorldEvent.telegram_id == _tg(telegram_id),
                                         WorldEvent.character_id == character_id,
                                         WorldEvent.world_id == wid, WorldEvent.run == run)
            rows = s.scalars(q.order_by(WorldEvent.id)).all()
            if any(_norm(r.text) == key for r in rows) or (photo and any(r.photo == photo for r in rows)):
                return False
            s.add(WorldEvent(telegram_id=_tg(telegram_id), character_id=character_id, world_id=wid, run=run,
                             chapter=chapter_no(world) if chapter is None else int(chapter), kind=kind, text=t,
                             photo=(photo or '')[:255], src='chat' if src == 'chat' else 'sys',
                             pinned=KINDS[kind][3]))
            extra = len(rows) + 1 - MAX_EVENTS
            if extra > 0:
                for r in [r for r in rows if not r.pinned][:extra]:
                    s.delete(r)
            s.commit()
        return True
    except Exception:
        _log.warning('world_story add_event failed', exc_info=True)
        return False


def events(telegram_id, character_id: str, world: dict | None) -> list[WorldEvent]:
    if not world:
        return []
    with SessionLocal() as s:
        return list(s.scalars(select(WorldEvent).where(
            WorldEvent.telegram_id == _tg(telegram_id), WorldEvent.character_id == character_id,
            WorldEvent.world_id == (world.get('world_id') or ''), WorldEvent.run == run_of(world)
        ).order_by(WorldEvent.id)).all())


def delete_event(telegram_id, character_id: str, event_id) -> bool:
    """His ✕ on a line: only unpinned ones go (choices, crises, bribes and chapters stay)."""
    try:
        eid = int(event_id)
    except (TypeError, ValueError):
        return False
    with SessionLocal() as s:
        n = s.execute(delete(WorldEvent).where(
            WorldEvent.id == eid, WorldEvent.telegram_id == _tg(telegram_id),
            WorldEvent.character_id == character_id, WorldEvent.pinned.is_(False))).rowcount or 0
        s.commit()
    return bool(n)


# ───────────────────────── npc_memory_state ─────────────────────────

def touch_npc(telegram_id, character_id: str, world: dict | None, name: str, *, role: str = '', status: str = '',
              suspicion: int | None = None, quote: str = '', seen: int = 0, bribe: int = 0) -> bool:
    """Create or update one side character of the run. ``seen`` counts his [NPC] lines in the chat."""
    if not world or not character_id:
        return False
    name = _clean(name, 32)
    key = npc_key(name)
    if not key or _GENERIC_NPC.match(name) or _BAD.search(name + ' ' + (role or '') + ' ' + (quote or '')):
        return False
    wid, run = world.get('world_id') or '', run_of(world)
    created = False
    try:
        with SessionLocal() as s:
            q = select(NpcMemory).where(NpcMemory.telegram_id == _tg(telegram_id),
                                        NpcMemory.character_id == character_id,
                                        NpcMemory.world_id == wid, NpcMemory.run == run)
            row = s.scalar(q.where(NpcMemory.npc_key == key))
            if row is None:
                if (s.scalar(select(func.count()).select_from(q.subquery())) or 0) >= MAX_NPCS:
                    return False
                row = NpcMemory(telegram_id=_tg(telegram_id), character_id=character_id, world_id=wid, run=run,
                                npc_key=key, name=name, emoji='', role='', status='no', suspicion=0, bribes=0,
                                seen=0, quote='')
                s.add(row)
                created = True
            if role:
                row.role = _clean(role, 80)
            if status in STATUS:
                row.status = status
                row.suspicion = max(int(row.suspicion or 0), STATUS_FLOOR[status])
            if suspicion is not None:
                row.suspicion = max(0, min(100, int(suspicion)))
                if row.status == 'no' and row.suspicion >= 30:
                    row.status = 'sus'
            if quote:
                row.quote = _clean(quote, 200)
            row.seen = int(row.seen or 0) + int(seen or 0)
            row.bribes = int(row.bribes or 0) + int(bribe or 0)
            row.updated_at = datetime.utcnow()
            s.commit()
    except Exception:
        _log.warning('world_story touch_npc failed', exc_info=True)
        return False
    if created:
        add_event(telegram_id, character_id, world, 'meet', name + (f' — {_clean(role, 60)}' if role else ''))
    return True


def npcs(telegram_id, character_id: str, world: dict | None) -> list[NpcMemory]:
    if not world:
        return []
    with SessionLocal() as s:
        return list(s.scalars(select(NpcMemory).where(
            NpcMemory.telegram_id == _tg(telegram_id), NpcMemory.character_id == character_id,
            NpcMemory.world_id == (world.get('world_id') or ''), NpcMemory.run == run_of(world)
        ).order_by(NpcMemory.suspicion.desc(), NpcMemory.id)).all())


def note_npc_lines(telegram_id, character_id: str, world: dict | None, lines: list[dict]) -> None:
    """Her answer carried [NPC: Имя] blocks — each named side character is in the run's cast now."""
    for ln in (lines or [])[:3]:
        touch_npc(telegram_id, character_id, world, str(ln.get('name') or ''), seen=1)


# ───────────────────────── chapter_summaries ─────────────────────────

def chapters(telegram_id, character_id: str, world: dict | None) -> list[ChapterSummary]:
    if not world:
        return []
    with SessionLocal() as s:
        return list(s.scalars(select(ChapterSummary).where(
            ChapterSummary.telegram_id == _tg(telegram_id), ChapterSummary.character_id == character_id,
            ChapterSummary.world_id == (world.get('world_id') or ''), ChapterSummary.run == run_of(world)
        ).order_by(ChapterSummary.n)).all())


def save_chapter(telegram_id, character_id: str, world: dict, n: int, title: str, tone: str, summary: str) -> bool:
    summary = _clean(summary, 600)
    if not summary or _BAD.search(summary):
        return False
    tone = _clean(tone, 24).lower()
    try:
        with SessionLocal() as s:
            q = select(ChapterSummary).where(
                ChapterSummary.telegram_id == _tg(telegram_id), ChapterSummary.character_id == character_id,
                ChapterSummary.world_id == (world.get('world_id') or ''), ChapterSummary.run == run_of(world),
                ChapterSummary.n == int(n))
            row = s.scalar(q)
            if row is None:
                row = ChapterSummary(telegram_id=_tg(telegram_id), character_id=character_id,
                                     world_id=world.get('world_id') or '', run=run_of(world), n=int(n))
                s.add(row)
            row.title, row.tone, row.summary = _clean(title, 80), tone if tone in TONES else '', summary
            s.commit()
        return True
    except Exception:
        _log.warning('world_story save_chapter failed', exc_info=True)
        return False


def _chapter_title(world: dict, n: int, lang: str = 'ru') -> str:
    from services import my_world
    ch = my_world.CHAPTERS.get(world.get('world_id') or '') or []
    if 1 <= n <= len(ch):
        return ch[n - 1][2 if lang == 'en' else 1]
    return ''


def _parse(raw: str) -> dict:
    m = _JSON.search(raw or '')
    if not m:
        return {}
    try:
        d = json.loads(m.group(0))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _convo(history: list[dict], heroine: str) -> str:
    out = []
    for m in history[-30:]:
        c = str(m.get('content') or '').strip()
        if not c:
            continue
        who = heroine if m.get('role') == 'assistant' else 'Он'
        out.append(f'{who}: {c[:300]}')
    return '\n'.join(out)


async def close_chapter(telegram_id, character_id: str, world: dict, n: int, history: list[dict],
                        heroine: str = 'Она') -> bool:
    """Chapter ``n`` just ended: a 2-sentence retelling + its tone (one LLM call, never raises)."""
    if not world or n < 1 or not history:
        return False
    from services.llm_provider_service import generate_text
    title = _chapter_title(world, n)
    evs = [e.text for e in events(telegram_id, character_id, world) if e.chapter == n][-8:]
    sys = ('Ты ведёшь летопись ролевой истории двух взрослых. Перескажи главу'
           + (f' «{title}»' if title else '') + ' по переписке ниже. Верни ТОЛЬКО JSON: '
           '{"tone": "одно слово из: ' + ', '.join(TONES) + '", "summary": "2 коротких предложения, до 260 символов"}. '
           'Пересказ — по-русски, в прошедшем времени, во множественном числе без имён («Встретились…, едва не '
           'попались…, ушли…»), только то, что было в тексте; без откровенных подробностей.')
    user = _convo(history, heroine) + (('\nСобытия главы: ' + '; '.join(evs)) if evs else '')
    try:
        r = await generate_text([{'role': 'system', 'content': sys}, {'role': 'user', 'content': user}],
                                max_tokens=260, temperature=0.4, purpose='world_story_chapter')
        d = _parse(getattr(r, 'text', '') or '')
    except Exception:
        _log.warning('world_story chapter summary failed', exc_info=True)
        return False
    ok = save_chapter(telegram_id, character_id, world, n, title, str(d.get('tone') or ''), str(d.get('summary') or ''))
    _log.info('[WORLD_STORY] chapter user=%s char=%s world=%s run=%s n=%s ok=%s', telegram_id, character_id,
              world.get('world_id'), run_of(world), n, ok)
    return ok


def chapter_started(telegram_id, character_id: str, world: dict, n: int) -> None:
    title = _chapter_title(world, n)
    add_event(telegram_id, character_id, world, 'chapter',
              f'Глава {ROMAN[n - 1] if 1 <= n <= len(ROMAN) else n}' + (f' · «{title}»' if title else ''), chapter=n)


def run_started(telegram_id, character_id: str, world: dict | None) -> None:
    """set_world opened run N: «🌍 Начало» + the first chapter line."""
    if not world:
        return
    from services import my_world
    add_event(telegram_id, character_id, world, 'start',
              f'Забег #{run_of(world)} · {my_world.world_name(world.get("world_id") or "", "ru")}', chapter=1)
    if my_world.CHAPTERS.get(world.get('world_id') or '') and not my_world.is_free(world):   # V3.116.74
        chapter_started(telegram_id, character_id, world, 1)


def place_visited(telegram_id, character_id: str, world: dict | None, key: str) -> bool:
    """He took her to a place of the world: «📍 Новое место» (the same place twice in a run is kept once)."""
    from services import my_world
    places = (my_world.PLACE_WORLDS.get((world or {}).get('world_id') or '') or ({}, ''))[0]
    if not world or key not in places:
        return False
    return add_event(telegram_id, character_id, world, 'place', 'Новое место: ' + str(places[key][0]))


async def chapter_turn(telegram_id, character_id: str, history: list[dict], heroine: str = 'Она') -> bool:
    """The message count just crossed into a new chapter: its line now, the retelling of the one that ended."""
    from services import my_world
    world = my_world.get_world(telegram_id, character_id)
    n = chapter_no(world)
    if not world or n < 1:
        return False
    try:
        chapter_started(telegram_id, character_id, world, n)
    except Exception:
        _log.warning('world_story chapter line failed', exc_info=True)
    if n > 1:
        return await close_chapter(telegram_id, character_id, world, n - 1, history, heroine)
    return True


# ───────────────────────── the chat digest (every my_world.MEMORY_EVERY messages) ─────────────────────────

def _latest_photo(telegram_id, character_id: str, world: dict) -> tuple[str, str]:
    """Her newest photo in this run (url, caption) — a «📸 Момент» with the frame."""
    started = world.get('started_at')
    with SessionLocal() as s:
        uid = s.scalar(select(User.id).where(User.telegram_id == _tg(telegram_id)))
        if not uid:
            return '', ''
        q = select(Message).where(Message.user_id == uid, Message.character_id == character_id,
                                  Message.role == 'assistant', Message.media_kind == 'photo',
                                  Message.media_url.like('/webapp/media/%'))
        if started:
            q = q.where(Message.created_at >= started)
        m = s.scalar(q.order_by(Message.id.desc()).limit(1))
        return (str(m.media_url), str(m.content or '')) if m else ('', '')


async def digest(telegram_id, character_id: str, history: list[dict], heroine: str = 'Она') -> int:
    """Read the last messages of the run: new promises / secrets / gifts / turns of the plot («из чата») and what
    the side characters know. Returns how many events landed. One LLM call, never raises."""
    from services import my_world
    world = my_world.get_world(telegram_id, character_id)
    if not world or not history:
        return 0
    added = 0
    try:   # her newest photo of the run is a moment with its frame
        url, cap = _latest_photo(telegram_id, character_id, world)
        if url and add_event(telegram_id, character_id, world, 'moment', _clean(cap, 140) or 'Её фото', photo=url):
            added += 1
    except Exception:
        _log.warning('world_story photo moment failed', exc_info=True)
    from services.llm_provider_service import generate_text
    known = [n.name for n in npcs(telegram_id, character_id, world)]
    old = [e.text for e in events(telegram_id, character_id, world)][-12:]
    sys = ('Ты ведёшь журнал ролевой истории двух взрослых (героиня ' + heroine + ' и он). По переписке верни ТОЛЬКО '
           'JSON: {"events": [{"kind": "promise|secret|gift|event", "text": "…"}], "npcs": [{"name": "…", '
           '"role": "…", "status": "no|sus|know", "suspicion": 0, "quote": "…"}]}.\n'
           'events — 0–3 НОВЫХ важных факта: обещание (promise), общая тайна (secret), подарок (gift), поворот '
           'сюжета (event). Одна фраза до 120 символов, по-русски, к нему на «ты» («Ты обещал купить ей серьги в '
           'порту»). Не повторяй уже записанное. Без откровенных подробностей.\n'
           'npcs — только второстепенные люди этого мира (не ' + heroine + ' и не он), которые были в тексте: роль '
           '(«муж · комендант Гаваны»), что они знают о вас двоих: no — не знает, sus — подозревает, know — знает; '
           'suspicion 0–100; quote — одна фраза, что он видел или думает. Ничего не выдумывай.'
           + (('\nУже записано: ' + '; '.join(old)) if old else '')
           + (('\nИзвестные люди: ' + ', '.join(known)) if known else ''))
    try:
        r = await generate_text([{'role': 'system', 'content': sys},
                                 {'role': 'user', 'content': _convo(history, heroine)}],
                                max_tokens=500, temperature=0.3, purpose='world_story_digest')
        d = _parse(getattr(r, 'text', '') or '')
    except Exception:
        _log.warning('world_story digest failed', exc_info=True)
        return added
    for ev in (d.get('events') or [])[:3]:
        if not isinstance(ev, dict):
            continue
        kind = str(ev.get('kind') or '').strip().lower()
        if kind in CHAT_KINDS and add_event(telegram_id, character_id, world, kind, str(ev.get('text') or ''),
                                            src='chat'):
            added += 1
    for p in (d.get('npcs') or [])[:6]:
        if not isinstance(p, dict) or not p.get('name'):
            continue
        try:
            sus = int(p.get('suspicion')) if p.get('suspicion') is not None else None
        except (TypeError, ValueError):
            sus = None
        touch_npc(telegram_id, character_id, world, str(p.get('name')), role=str(p.get('role') or ''),
                  status=str(p.get('status') or '').strip().lower(), suspicion=sus, quote=str(p.get('quote') or ''))
    _log.info('[WORLD_STORY] digest user=%s char=%s world=%s run=%s events=%s npcs=%s', telegram_id, character_id,
              world.get('world_id'), run_of(world), added, len(d.get('npcs') or []))
    return added


# ───────────────────────── what she reads every turn ─────────────────────────

def prompt_lines(world: dict | None, limit: int = 900) -> str:
    """STORY MEMORY for the chat prompt: retellings of the last closed chapters, the people, and the key moments
    filling the room that is left — every part fits whole, nothing is cut mid-word at the tail."""
    if not world or not world.get('uid') or not world.get('character_id'):
        return ''
    tid, cid = world['uid'], world['character_id']
    try:
        chs = chapters(tid, cid, world)
        evs = events(tid, cid, world)
        ppl = npcs(tid, cid, world)
    except Exception:
        _log.warning('world_story prompt failed', exc_info=True)
        return ''
    if not (chs or evs or ppl):
        return ''
    head = (f'STORY MEMORY of this run (#{run_of(world)}) — it really happened, keep it consistent and refer to it '
            'naturally, never retell it as a list:')
    ch_lines = []
    for c in [c for c in chs if c.summary][-2:]:
        title = _clip(c.title or _chapter_title(world, c.n), 40)
        ch_lines.append(f'Chapter {c.n}' + (f' «{title}»' if title else '') + (f' ({c.tone})' if c.tone else '')
                        + f': {_clip(c.summary, 170)}')
    ppl_line = ''
    if ppl:
        ppl_line = 'People: ' + '; '.join(
            _clip(p.name, 30) + (f' ({_clip(p.role, 40)})' if p.role else '')
            + f' — {STATUS.get(p.status, STATUS["no"])[1].lower()}' + (f' {p.suspicion}%' if p.suspicion else '')
            + (f': «{_clip(p.quote, 60)}»' if p.quote else '') for p in ppl[:3]) + '.'
    room = limit - len('\n'.join([head] + ch_lines + ([ppl_line] if ppl_line else []))) - len('\nKey moments: .')
    moments = []
    for e in reversed([e for e in evs if e.kind not in ('start', 'chapter', 'meet', 'outfit')][-6:]):
        t = _clip(e.text, 80).rstrip('.')
        if not t or len(t) + 2 > room:
            break
        moments.insert(0, t)
        room -= len(t) + 2
    parts = [head] + ch_lines + (['Key moments: ' + '; '.join(moments) + '.'] if moments else []) \
        + ([ppl_line] if ppl_line else [])
    out = '\n'.join(parts)
    return out if len(out) <= limit else out[:limit].rsplit(' ', 1)[0] + '…'


# ───────────────────────── the 📖 sheet ─────────────────────────

def view(telegram_id, character_id: str, lang: str = 'ru') -> dict:
    from services import my_world
    world = my_world.get_world(telegram_id, character_id)
    if not world:
        return {'ok': True, 'world': None}
    en = lang == 'en'
    ch = my_world.chapter_info(world, lang)
    evs = events(telegram_id, character_id, world)
    ev_out = []
    for e in reversed(evs):
        icon, ru_l, en_l, _ = KINDS.get(e.kind, KINDS['event'])
        ev_out.append({'id': e.id, 'kind': e.kind, 'icon': icon, 'label': en_l if en else ru_l, 'chapter': e.chapter,
                       'text': e.text, 'photo': e.photo or '', 'chat': e.src == 'chat', 'pinned': bool(e.pinned)})
    npc_out = [{'name': p.name, 'emoji': p.emoji or '👤', 'role': p.role, 'status': p.status,
                'status_label': STATUS.get(p.status, STATUS['no'])[1 if en else 0], 'suspicion': int(p.suspicion or 0),
                'bribes': int(p.bribes or 0), 'quote': p.quote} for p in npcs(telegram_id, character_id, world)]
    done = {c.n: c for c in chapters(telegram_id, character_id, world)}
    ch_out = []
    cur = ch['n'] if ch else 0
    top = cur or (max(done) if done else 0)
    for n in range(1, top + 1):
        c = done.get(n)
        ch_out.append({'n': n, 'roman': ROMAN[n - 1] if n <= len(ROMAN) else str(n),
                       'title': (c.title if c and c.title else _chapter_title(world, n, lang)),
                       'tone': c.tone if c else '', 'summary': c.summary if c else '', 'now': n == cur})
    return {'ok': True, 'world': {'id': world['world_id'], 'name': my_world.world_name(world['world_id'], lang)},
            'run': run_of(world), 'chapter': ch, 'events': ev_out, 'pinned': sum(1 for e in evs if e.pinned),
            'npcs': npc_out, 'chapters': list(reversed(ch_out))}

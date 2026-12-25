"""V3.116.77: her own life, written fresh for this man and this heroine, day by day.

Owner (24.12): «в какое время ни напиши — в примерочной, а я продаю… изо дня в день одинаково — безмозглый
заскриптованный NPC». Her day came from fixed lists (12 lines per girl, 12 canned stories, 12 «live» scenes), so
she repeated herself within a week. Now the model writes her day once per calendar day for each (user, heroine)
from her own card, job and nation, the weekday, what she lived through the days before (threads go on: what was
coming happens, people keep their names), what he told her and what his other girls are busy with (no two live the
same evening). The reply only reads the entry; it is built in the background, never inside the reply.

Storage: one product event ``her_life`` per pair and day (no new table).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import os
import random
import re
import time
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

ENABLED = os.getenv('HER_LIFE_ENABLED', 'true').strip().lower() not in ('0', 'false', 'no', 'off')
EVENT = 'her_life'
HEAD = 'ТВОЯ ЖИЗНЬ СЕГОДНЯ'
PURPOSE = 'her_life'
_DEFAULT_TZ = 'Europe/Moscow'
DAY_STARTS = 5            # 01:00 is still «this evening» of the day before
FAIL_PAUSE = 600.0        # seconds before a failed day is tried again
PARTS = ('утро', 'день', 'вечер', 'ночь')
FIELDS = PARTS + ('на_уме', 'спросить', 'завтра')
_WEEKDAYS = ('понедельник', 'вторник', 'среда', 'четверг', 'пятница', 'суббота', 'воскресенье')
_MONTHS = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября',
           'ноября', 'декабря')

# What a day can turn around. Two are drawn for each new day so that days (and girls) differ.
SPHERES = (
    'случай на работе с конкретным коллегой или клиентом', 'разговор с мамой, папой, сестрой или братом (взрослыми)',
    'подруга и её история', 'деньги: покупка, долг, премия, трата не по плану', 'тело и здоровье, спорт, врач',
    'дом: поломка, ремонт, перестановка, соседи по подъезду', 'своё увлечение: получилось или не получилось',
    'дорога или поездка по городу', 'неожиданная встреча с человеком из прошлого', 'спор или обида, где она не уступила',
    'маленькая победа, которой хочется похвастаться', 'странный или смешной случай с незнакомцем',
    'фильм, сериал, книга или музыка, которые зацепили', 'решение, которое она откладывала',
    'план на выходные или отпуск', 'животное: своё, чужое или уличное', 'еда: что-то новое, вышло или провалилось',
    'внешность: стрижка, вещь, которую увидела и захотела',
)
MOODS = ('довольная', 'раздражённая', 'воодушевлённая', 'уставшая, но в хорошем настроении', 'ей смешно',
         'чуть тревожная', 'вредная и колючая', 'нежная', 'задумчивая', 'азартная')

_MINOR = re.compile(r'школ|ребён|ребен|\bдет(и|ей|ям|ьми|ки|ишк\w*)\b|детсад|детск\w+ сад|подрост|ученик|ученица|'
                    r'несовершеннолет|племянни|малолет|\bдочк|\bсынок', re.I)

_building: set[tuple] = set()
_failed: dict[tuple, float] = {}


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def local_now(telegram_id: int) -> dt.datetime:
    tz = _DEFAULT_TZ
    try:
        from services.user_service import get_user
        user = get_user(int(telegram_id))
        if user and getattr(user, 'timezone', None):
            tz = user.timezone
    except Exception:
        pass
    try:
        return dt.datetime.now(ZoneInfo(tz))
    except Exception:
        return dt.datetime.now(ZoneInfo(_DEFAULT_TZ))


def part(hour: int) -> str:
    h = int(hour) % 24
    if 5 <= h < 11:
        return 'утро'
    if 11 <= h < 17:
        return 'день'
    if 17 <= h < 23:
        return 'вечер'
    return 'ночь'


def day_of(now: dt.datetime) -> str:
    return (now - dt.timedelta(hours=DAY_STARTS)).date().isoformat()


# ── storage ──────────────────────────────────────────────────────────────────

def _meta(raw: str) -> dict:
    try:
        data = json.loads(raw or '{}')
    except Exception:
        return {}
    return data if isinstance(data, dict) and data.get('day') else {}


def entries(user_id: int, character_id: str, limit: int = 4) -> list[dict]:
    """Her last days with him, newest first, one per day."""
    from sqlalchemy import select
    from models.app_models import ProductEvent
    from services.db import SessionLocal
    with SessionLocal() as s:
        rows = s.scalars(select(ProductEvent.metadata_json).where(
            ProductEvent.user_id == user_id, ProductEvent.character_id == character_id,
            ProductEvent.event_name == EVENT)
            .order_by(ProductEvent.id.desc()).limit(limit * 3)).all()
    out, seen = [], set()
    for raw in rows:
        data = _meta(raw)
        if data and data['day'] not in seen:
            seen.add(data['day'])
            out.append(data)
    return out[:limit]


def _others(user_id: int, character_id: str) -> list[str]:
    """What his other girls are busy with these days, so no two live the same story."""
    from sqlalchemy import select
    from models.app_models import ProductEvent
    from services.db import SessionLocal
    with SessionLocal() as s:
        rows = s.scalars(select(ProductEvent.metadata_json).where(
            ProductEvent.user_id == user_id, ProductEvent.character_id != character_id,
            ProductEvent.event_name == EVENT, ProductEvent.created_at >= _utcnow() - dt.timedelta(days=3))
            .order_by(ProductEvent.id.desc()).limit(6)).all()
    return [str(_meta(r).get('на_уме') or '')[:160] for r in rows if _meta(r).get('на_уме')]


def _save(user_id: int, character_id: str, data: dict) -> None:
    from models.app_models import ProductEvent
    from services.db import SessionLocal
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=user_id, character_id=character_id, event_name=EVENT,
                           metadata_json=json.dumps(data, ensure_ascii=False), created_at=_utcnow()))
        s.commit()


def forget(user_id: int, character_id: str) -> None:
    """A wiped dialog wipes the days she lived in it."""
    from sqlalchemy import delete
    from models.app_models import ProductEvent
    from services.db import SessionLocal
    with SessionLocal() as s:
        s.execute(delete(ProductEvent).where(ProductEvent.user_id == user_id,
                                             ProductEvent.character_id == character_id,
                                             ProductEvent.event_name == EVENT))
        s.commit()


# ── writing the day ──────────────────────────────────────────────────────────

def _card_lines(character_id: str) -> str:
    data = None
    try:
        from services.custom_character_service import custom_base_character
        data = custom_base_character(character_id)
    except Exception:
        data = None
    if not data:
        from services.character_service import get_character
        data = get_character(character_id) or {}
    pers = data.get('personality') or {}
    male = False
    try:
        from services.character_card_service import get_card
        card = get_card(character_id)
        male = bool(card and card.gender == 'male')
    except Exception:
        pass
    who = 'Герой (взрослый мужчина; пиши от его лица)' if male else 'Героиня (взрослая женщина)'
    lines = [f'{who}: {data.get("name") or "она"}, {data.get("age") or 26} лет.']
    core = ', '.join(str(x) for x in (pers.get('core') or [])[:8])
    if core:
        lines.append(f'Характер: {core}.')
    tastes = '; '.join(str(x) for x in (pers.get('stable_tastes') or [])[:6])
    if tastes:
        lines.append(f'Любит: {tastes}.')
    tone = str(((pers.get('communication') or {}).get('tone')) or '')[:300]
    if tone:
        lines.append(f'Как говорит: {tone}.')
    try:
        from data import nationalities
        info = nationalities.nation(character_id)
        if info:
            lines.append(f'Она {info["one"]}. Работа: {nationalities.job(character_id)}.')
    except Exception:
        pass
    return '\n'.join(lines)


def _prompt(user_id: int, telegram_id: int, character_id: str, now: dt.datetime,
            rng: random.Random | None = None) -> list[dict]:
    r = rng or random
    day = dt.date.fromisoformat(day_of(now))
    blocks = [_card_lines(character_id),
              f'Сегодня {_WEEKDAYS[day.weekday()]}, {day.day} {_MONTHS[day.month - 1]}.']
    prev = entries(user_id, character_id, 3)
    if prev:
        blocks.append('Предыдущие дни (жизнь продолжается: то, что намечалось, происходит или переносится, люди и '
                      'имена остаются, старое не пересказывай):\n' + '\n'.join(
                          f'{p["day"]}: {p.get("на_уме", "")} Вечером: {p.get("вечер", "")} Дальше: {p.get("завтра", "")}'
                          for p in reversed(prev)))
    try:
        from services import long_memory
        known = [f.fact_text for f in long_memory.facts(user_id, character_id)[:6]]
    except Exception:
        known = []
    if known:
        blocks.append('Что она знает о нём: ' + '; '.join(known) + '.')
    try:
        from services.memory_service import get_recent_messages
        talk = [('он: ' if m.role == 'user' else 'она: ') + ' '.join(str(m.content or '').split())[:140]
                for m in get_recent_messages(user_id, character_id, 8) if (m.content or '').strip()]
    except Exception:
        talk = []
    if talk:
        blocks.append('О чём они недавно переписывались:\n' + '\n'.join(talk))
    others = _others(user_id, character_id)
    if others:
        blocks.append('У других его знакомых сейчас вот это — такие же сюжеты, занятия и имена не бери: '
                      + ' | '.join(others))
    spheres = r.sample(SPHERES, 2)
    blocks.append(f'Сегодня в её дне главное из этих областей: {spheres[0]}; {spheres[1]}. '
                  f'Настроение: {r.choice(MOODS)}.')
    system = (
        'Ты придумываешь один сегодняшний день из жизни персонажа для переписки с близким человеком. Это не сценарий '
        'и не реклама, а обычная настоящая жизнь конкретного человека: люди по именам, мелкие неприятности и радости, '
        'своё мнение, незаконченные дела.\n'
        'Правила:\n'
        '- Конкретика: имена, названия, предметы, цифры, чьи-то слова. Не «было много работы», а кто именно и что сказал.\n'
        '- Без заезженного: не ванна с пеной, не примерочная, не вино под пледом, не пролитый кофе, не сломанный '
        'каблук, не сосед с дрелью, не продажа на Авито, не стоматолог, не пироги. Придумай своё — из ЕЁ профессии, '
        'семьи, друзей и увлечений.\n'
        '- «утро», «день», «вечер», «ночь»: по одному короткому предложению от первого лица — где она, чем занята и '
        'что чувствует.\n'
        '- «на_уме»: одна живая история, которая тянется, и что она сама о ней думает (своё мнение, не нейтральное).\n'
        '- «спросить»: что ей правда хочется спросить у него или с чем посоветоваться.\n'
        '- «завтра»: чем это может продолжиться.\n'
        '- Того, с кем идёт переписка, в этом дне нет: вы сегодня не виделись. Не придумывай встреч, объятий, звонков '
        'и совместных планов с ним — он только в переписке, и только к нему «спросить».\n'
        '- Национальность — часть характера, а не тема дня: без национальных блюд, обрядов и словечек.\n'
        '- Только взрослые люди; никаких детей, школ и подростков, никакого насилия и принуждения.\n'
        'Ответ — только JSON на русском: {"утро":"…","день":"…","вечер":"…","ночь":"…","на_уме":"…",'
        '"спросить":"…","завтра":"…"}'
    )
    return [{'role': 'system', 'content': system}, {'role': 'user', 'content': '\n\n'.join(blocks)}]


def _clip(value: str, limit: int = 360) -> str:
    """A long field ends at its last whole sentence, not in the middle of a word."""
    if len(value) <= limit:
        return value
    cut = value[:limit]
    end = max(cut.rfind(mark) for mark in ('. ', '! ', '? ', '… '))
    return cut[:end + 1] if end > limit // 3 else cut.rsplit(' ', 1)[0] + '…'


def parse(raw: str) -> dict | None:
    """The JSON of the day; a field with a child or school in it is dropped. None when unusable."""
    text = str(raw or '')
    a, b = text.find('{'), text.rfind('}')
    if a < 0 or b <= a:
        return None
    try:
        data = json.loads(text[a:b + 1])
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    out = {}
    for key in FIELDS:
        value = _clip(' '.join(str(data.get(key) or '').split()))
        if value and not _MINOR.search(value):
            out[key] = value
    if not out.get('на_уме') or sum(1 for p in PARTS if out.get(p)) < 2:
        return None
    return out


def today(user_id: int, telegram_id: int, character_id: str) -> dict | None:
    day = day_of(local_now(telegram_id))
    return next((e for e in entries(user_id, character_id, 2) if e['day'] == day), None)


async def ensure(user_id: int, telegram_id: int, character_id: str) -> dict | None:
    """Today's entry, written now if there is none yet. None while another task writes it or after a failure."""
    if not ENABLED:
        return None
    now = await asyncio.to_thread(local_now, telegram_id)
    day = day_of(now)
    key = (user_id, character_id, day)
    try:
        got = next((e for e in await asyncio.to_thread(entries, user_id, character_id, 2) if e['day'] == day), None)
        if got:
            return got
        if key in _building or time.monotonic() - _failed.get(key, -FAIL_PAUSE) < FAIL_PAUSE:
            return None
        _building.add(key)
        try:
            messages = await asyncio.to_thread(_prompt, user_id, telegram_id, character_id, now)
            from services.llm_provider_service import generate_text
            data = None
            for _ in range(2):   # a broken JSON is asked once more; nobody waits for this task
                result = await generate_text(messages, max_tokens=900, temperature=1.0, purpose=PURPOSE)
                data = parse(getattr(result, 'text', ''))
                if data:
                    break
            if not data:
                _failed[key] = time.monotonic()
                return None
            data['day'] = day
            await asyncio.to_thread(_save, user_id, character_id, data)
            return data
        finally:
            _building.discard(key)
    except Exception:
        _failed[key] = time.monotonic()
        if len(_failed) > 20000:
            _failed.clear()
        logger.warning('her life failed user=%s character=%s', telegram_id, character_id, exc_info=True)
        return None


async def prepare(user_id: int, telegram_id: int, character_id: str) -> None:
    """Chat open: write today's entry ahead of his first message (not for scripted girls or inside a world)."""
    try:
        if not await asyncio.to_thread(_scripted, telegram_id, character_id):
            await ensure(user_id, telegram_id, character_id)
    except Exception:
        logger.warning('her life prepare failed user=%s', telegram_id, exc_info=True)


# ── what the reply sees ──────────────────────────────────────────────────────

_COMMON = frozenset('меня тебя себя если было даже пока надо этот этого есть сама весь свой свою свои очень будет такой такая '
                    'сегод сейча тольк когда тепер прост думаю вообщ почем котор чтобы может всегд потом снова опять '
                    'вечер утром завтр чувст настр знаеш кажет хочет хотя'.split())


def _stems(text: str) -> set[str]:
    return {w[:5] for w in re.findall(r'[а-яё]{4,}', str(text or '').lower())} - _COMMON


def told(text: str, replies) -> bool:
    """Has she already brought this up in her last replies?"""
    want = _stems(text)
    if not want:
        return False
    need = max(2, min(3, len(want) // 4))   # a passing mention counts: she came back to it three times otherwise
    return any(len(want & _stems(x)) >= need for x in replies or [])


def _her_last(user_id: int, character_id: str, limit: int = 8) -> list[str]:
    from services.memory_service import get_recent_messages
    return [m.content for m in get_recent_messages(user_id, character_id, limit * 2)
            if m.role == 'assistant' and m.content][-limit:]


def directive(user_id: int, telegram_id: int, character_id: str, *, opening: bool = False) -> str:
    """The system note about her own day, for a reply in an ordinary talk or (``opening``) a line she writes
    first. Reads only."""
    if not ENABLED:
        return ''
    try:
        now = local_now(telegram_id)
        head = f'{HEAD} (у тебя {_WEEKDAYS[now.weekday()]}, {now:%H:%M}).'
        days = entries(user_id, character_id, 2)
        day = day_of(now)
        entry = days[0] if days and days[0]['day'] == day else None
        lines = [head]
        if entry:
            replies = _her_last(user_id, character_id)
            current = entry.get(part(now.hour)) or entry.get('вечер') or ''
            if current and told(current, replies):
                lines.append(f'Это ты уже говорила, заново не описывай (спросит о тебе — скажи, что изменилось, или '
                             f'другую мелочь этого часа): {current}')
            elif current:
                lines.append(f'Сейчас: {current}')
            mind = entry.get('на_уме', '')
            if mind and not told(mind, replies):
                lines.append(f'На уме: {mind}')
            elif mind:
                lines.append(f'Про это ты уже рассказывала, сама заново не заводи, а если спросит — что было дальше: {mind}')
            ask = entry.get('спросить', '')
            if ask and not told(ask, replies):
                lines.append(f'Хочется у него спросить: {ask}')
        else:
            last = days[0] if days else None
            if last:
                lines.append(f'В прошлый раз у тебя было: {last.get("на_уме", "")} Намечалось: {last.get("завтра", "")}')
            lines.append('Чем ты занята прямо сейчас — придумай сама по времени суток, из своей работы и увлечений: '
                         'конкретно и не то, что уже говорила.')
        if opening:
            lines.append('Это твоя настоящая жизнь. Возьми из неё одну живую деталь своими словами, не списком и не '
                         'то, что уже рассказывала.')
        else:
            lines.append('Это твоя настоящая жизнь, она идёт, пока вы переписываетесь. Сначала ответь на то, что '
                         'сказал и спросил ОН. Своё вплетай, когда он спросил, когда к месту или когда разговор '
                         'провисает: по одной детали, своими словами, не пересказывая это списком. Уже рассказанное '
                         'не повторяй.')
        return '\n'.join(lines)
    except Exception:
        logger.warning('her life directive failed user=%s', telegram_id, exc_info=True)
        return ''


def _scripted(telegram_id: int, character_id: str) -> bool:
    """A scenario girl or an active «Мой мир» has its own story, no modern day of hers."""
    from services import my_world
    from services.scenario_cards import SCENARIO_GIRLS
    return character_id in SCENARIO_GIRLS or bool(my_world.get_world(telegram_id, character_id))


async def situation(user_id: int, telegram_id: int, character_id: str, when: str) -> dict | None:
    """Her real moment for something she writes first (a «live» teaser, «her day»)."""
    if await asyncio.to_thread(_scripted, telegram_id, character_id):
        return None
    entry = await ensure(user_id, telegram_id, character_id)
    if not entry:
        return None
    slot = {'morning': 'утро', 'day': 'день', 'evening': 'вечер', 'night': 'ночь'}.get(when, 'день')
    text = entry.get(slot) or entry.get('на_уме') or ''
    if not text:
        return None
    return {'key': 'life_' + when, 'place': 'там, где ты сейчас', 'seed': text,
            'intro': f'Вот что у тебя прямо сейчас: «{text}» Напиши ему об этом сама, одним сообщением из этого момента.',
            'image': 'candid photo of her, caught in the middle of her own day, natural light of the hour, '
                     'soft smile, looking toward the camera'}

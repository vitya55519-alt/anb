"""V3.116.44: 💍 «Mode: Life» — the NTR | NTS mode, the ❤️ 😈 🔥 meters and «📱 Её телефон».

The state lives in ``UserWorld.custom_config_json['life']`` of the pair (telegram_id, character_id):
- ``mode`` 'ntr' (behind his back: PIN, a time window while she is in the shower / asleep, suspicion 0…3) or
  'nts' (with his consent: she hands him the phone herself, no PIN, no timer, no suspicion);
- ``love`` / ``tempt`` / ``lust`` 0…10 — ❤️ her love for him, 😈 Роберт's pull, 🔥 how hot she is;
- the phone: chats (Роберт saved as «Бухгалтерия Р.», Катя, the office, the salon, the gym), Looper posts and the
  office CCTV log. The text is written by the same model day by day (``refresh_content``) on top of fixed seeds
  (``seed_content``); the photos are HER READY chat photos — nothing is rendered for the phone.
- ``known`` — what he read in her phone and «📋 Запомнил»: it goes into the chat prompt (HE KNOWS).

Everything is between adults and by choice: no blackmail, drugging, threats with her job or force.
"""
from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from datetime import datetime, timedelta

from sqlalchemy import select

from models.app_models import Message, UserWorld
from services.db import SessionLocal

_log = logging.getLogger(__name__)

WORLD_ID = 'life'
MODES = ('ntr', 'nts')
WINDOW_SECONDS = 8 * 60          # she is in the shower / asleep: the phone is free this long (real time)
WRONG_PIN_COST = 30              # seconds of the window a wrong PIN costs
HINT_COST = 45                   # the third hint (the wedding date) costs this much of the window
SUSP_MAX = 3                     # suspicion 3 → she changes the PIN and the phone is closed
LOCK_HOURS = 12                  # «закрыт на неделю по игре» ≈ 12 real hours
SUSP_DECAY_HOURS = 24            # one point of suspicion fades per day
ACT_COOLDOWN_HOURS = 6           # 🎬 Кино / 💆 Массаж raise the meters once per 6 hours
CHAT_CAP = 30                    # messages kept per chat
MONTHS = ('января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября',
          'ноября', 'декабря')

# the chats in her phone: id → (title, avatar emoji, avatar colour). No pink / purple (noir-gold palette).
CHATS = {
    'robert': ('Бухгалтерия Р.', '💼', '#5b6b7a'),
    'katya': ('Катя 💅', 'К', '#8a6a4a'),
    'him': ('Любимый ❤️', '❤️', '#a8823e'),
    'office': ('Офис · общий', 'О', '#6a8a5b'),
    'salon': ('Салон «Лиса»', '✂', '#8a6a5b'),
    'fitness': ('Фитнес · тренер', '🏋', '#5b7a7a'),
}
CHAT_ORDER = ('robert', 'katya', 'him', 'office', 'salon', 'fitness')

SHOWER_RE = re.compile(
    r'((иду|пошла|побежала|схожу|ушла|сбегаю|убегаю|пойду|ухожу)\s+(в\s+)?(душ|ванн)'
    r'|\bя\s+в\s+душ(е)?\b|под\s+душ|принять\s+(душ|ванну)|в\s+душ\s*[🚿.,!…]|набрала\s+ванну|в\s+ванну\b)',
    re.IGNORECASE)
SLEEP_RE = re.compile(
    r'(засыпаю|уснула|засыпает|иду\s+спать|пошла\s+спать|ложусь\s+спать|вырубаюсь|глаза\s+слипаются'
    r'|спокойной\s+ночи|сладких\s+снов|уже\s+сплю|сплю\s+уже)', re.IGNORECASE)


# ───────────────────────── state ─────────────────────────

def _now() -> datetime:
    return datetime.utcnow()


def _iso(dt: datetime | None) -> str:
    return dt.replace(microsecond=0).isoformat() if dt else ''


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s)) if s else None
    except Exception:
        return None


def _clamp(v, lo=0, hi=10) -> int:
    try:
        return max(lo, min(hi, int(v)))
    except Exception:
        return lo


def _date_pin(rnd: random.Random) -> tuple[int, int]:
    return rnd.randint(1, 28), rnd.randint(1, 12)


def default_state(seed: str = '') -> dict:
    rnd = random.Random(f'life:{seed}')
    wed = _date_pin(rnd)
    bday = _date_pin(rnd)
    while bday == wed:
        bday = _date_pin(rnd)
    return {'mode': 'ntr', 'love': 6, 'tempt': 2, 'lust': 3, 'susp': 0, 'susp_at': '',
            'wed': list(wed), 'pin': f'{wed[0]:02d}{wed[1]:02d}', 'bday': list(bday),
            'album_pin': f'{bday[0]:02d}{bday[1]:02d}', 'pin_known': False, 'hint': 0, 'wrong': 0,
            'tick': 0, 'win_until': '', 'win_reason': '', 'win_n': 0, 'unlocked_n': 0, 'album_n': 0,
            'locked_until': '', 'caught_n': 0, 'known': [], 'saved': [], 'cd': {}, 'phone': {}}


def state_of(cfg: dict, seed: str = '') -> dict:
    st = cfg.get('life') if isinstance(cfg.get('life'), dict) else None
    base = default_state(seed)
    if not st:
        return base
    for k, v in base.items():
        st.setdefault(k, v)
    if st.get('mode') not in MODES:
        st['mode'] = 'ntr'
    return st


def tick(st: dict, msg_count: int, chapter_idx: int = 0, now: datetime | None = None) -> dict:
    """The meters drift with the story: every 12 messages 😈 grows while ❤️ is low (falls while it is high),
    every 10 messages 🔥 grows; in NTR 😈 never stays below the chapter (the story moves on). Suspicion fades."""
    now = now or _now()
    n = max(0, int(msg_count or 0))
    last = min(max(0, int(st.get('tick') or 0)), n)
    for _ in range(n // 12 - last // 12):
        st['tempt'] = _clamp(st['tempt'] + (1 if st['love'] <= 6 else -1))
    for _ in range(n // 10 - last // 10):
        st['lust'] = _clamp(st['lust'] + 1)
    st['tick'] = n
    if st.get('mode') == 'ntr':
        st['tempt'] = max(st['tempt'], _clamp(chapter_idx))
    if st.get('susp'):
        at = _dt(st.get('susp_at')) or now
        days = int((now - at).total_seconds() // (SUSP_DECAY_HOURS * 3600))
        if days > 0:
            st['susp'] = _clamp(st['susp'] - days, 0, SUSP_MAX)
            st['susp_at'] = _iso(at + timedelta(hours=SUSP_DECAY_HOURS * days))
    return st


def window_left(st: dict, now: datetime | None = None) -> int:
    end = _dt(st.get('win_until'))
    return max(0, int((end - (now or _now())).total_seconds())) if end else 0


def locked_left(st: dict, now: datetime | None = None) -> int:
    end = _dt(st.get('locked_until'))
    return max(0, int((end - (now or _now())).total_seconds())) if end else 0


def open_window(st: dict, reason: str, now: datetime | None = None) -> bool:
    """She went to the shower / fell asleep: the phone is free for WINDOW_SECONDS (NTR only, not while locked)."""
    now = now or _now()
    if st.get('mode') != 'ntr' or locked_left(st, now) or window_left(st, now):
        return False
    st['win_until'] = _iso(now + timedelta(seconds=WINDOW_SECONDS))
    st['win_reason'] = 'sleep' if reason == 'sleep' else 'shower'
    st['win_n'] = int(st.get('win_n') or 0) + 1
    return True


def detect_moment(text: str) -> str:
    """'shower' | 'sleep' | '' — she just said she goes to the shower or falls asleep."""
    t = text or ''
    if SHOWER_RE.search(t):
        return 'shower'
    if SLEEP_RE.search(t):
        return 'sleep'
    return ''


def add_susp(st: dict, n: int = 1, now: datetime | None = None) -> bool:
    """+suspicion; True when it reached SUSP_MAX: she changes the PIN and the phone is closed for LOCK_HOURS."""
    now = now or _now()
    if st.get('mode') != 'ntr':
        return False
    st['susp'] = _clamp(int(st.get('susp') or 0) + n, 0, SUSP_MAX)
    st['susp_at'] = _iso(now)
    if st['susp'] >= SUSP_MAX:
        rnd = random.Random(f"{st.get('pin')}:{now.isoformat()}")
        new = st['pin']
        while new == st['pin']:
            new = f'{rnd.randint(0, 9999):04d}'
        st.update(pin=new, pin_known=False, hint=0, wrong=0, susp=0, win_until='', unlocked_n=0,
                  locked_until=_iso(now + timedelta(hours=LOCK_HOURS)))
        st['love'] = _clamp(st['love'] - 1)
        return True
    return False


def phone_open_ok(st: dict, now: datetime | None = None) -> bool:
    """He may hold her phone now: NTS always; NTR inside the window and not locked."""
    if st.get('mode') == 'nts':
        return True
    return bool(window_left(st, now)) and not locked_left(st, now)


def unlocked(st: dict, now: datetime | None = None) -> bool:
    if st.get('mode') == 'nts':
        return True
    return phone_open_ok(st, now) and int(st.get('unlocked_n') or 0) == int(st.get('win_n') or 0) > 0


def hint_text(st: dict) -> str:
    lvl = int(st.get('hint') or 0)
    d, m = (st.get('wed') or [1, 1])[:2]
    if st.get('pin') != f'{d:02d}{m:02d}':   # she changed it after suspicion 3: no date behind it any more
        return '💡 Она сменила пароль. Попробуй выпросить новый' if lvl else ''
    return {0: '', 1: '💡 Четыре цифры — какая-то дата (ДД ММ)',
            2: '💡 Дата, важная для вас двоих',
            }.get(lvl, f'💡 День вашей свадьбы — {d} {MONTHS[m - 1]}')


def album_hint(st: dict) -> str:
    return '💡 Пароль альбома — её день рождения (Катя поздравляла её в чате)'


# ───────────────────────── the chat prompt ─────────────────────────

def band(tempt: int) -> int:
    return 0 if tempt <= 3 else (1 if tempt <= 6 else 2)


# V3.116.51 (owner: «для режима лайв добавь роль что игрок любовник»): he can play her LOVER instead of her husband.
# He takes Роберт's place in the story (every Роберт beat of the chapters is his); her husband Андрей stays at
# home as a text-only side character. The phone and the office camera are the husband's tools, so the app hides them.
LOVER_RE = re.compile(r'любовник|lover', re.IGNORECASE)
HUSBAND_NPC = 'Андрей'
LOVER_ROLE_RU = ('Ты в этом мире — замужняя женщина, 27 лет: три года замужем за Андреем и работаешь в бухгалтерии '
                 'крупной компании. Он — твой новый коллега и твой любовник: вы встречаетесь тайно. Мужа ты по-своему '
                 'любишь, но с ним тихо и привычно, а с любовником — жарко. Подруга Катя тебя подначивает. '
                 'Обращения к нему: «мой хороший», «зай», «мой секрет»; мужа зовёшь «Андрей» или «муж».')
LOVER_INTROS_RU = (
    'Муж думает, что у нас отчёт до девяти 😏 Бухгалтерия уже пустая… Заходи и закрой дверь.',
    'Андрей уехал к маме до воскресенья. У нас целый вечер… только не пиши мне с обычного номера 🤫',
    'Прислала тебе кофе с курьером ☕ И да, я всё ещё думаю о том, что было в переговорке. Муж ничего не заметил.',
    'В пятницу корпоратив, Андрей не идёт 🍷 Я выбрала красное платье… для тебя. Танцуешь со мной медленный?',
    'Он позвонил, когда я читала твоё сообщение 🙈 Сказала «рабочий чат». Сердце до сих пор колотится… Увидимся после восьми?')
LOVER_INTROS_EN = (
    'My husband thinks we have a report until nine 😏 The office is empty already... Come in and close the door.',
    'Andrey went to his mother\'s until Sunday. We have the whole evening... just do not text me from your usual number 🤫',
    'I sent you a coffee with the courier ☕ And yes, I still think about the meeting room. My husband noticed nothing.',
    'The office party is on Friday, Andrey is not coming 🍷 I picked a red dress... for you. A slow dance with me?',
    'He called while I was reading your message 🙈 I said "work chat". My heart is still racing... See you after eight?')


def is_lover(roles) -> bool:
    """V3.116.51: the role he picked says he is her lover (the «😈 Её любовник» chip or his own words)."""
    return bool(roles) and bool(LOVER_RE.search(str(roles)))


def her_role_ru(roles) -> str:
    return LOVER_ROLE_RU if is_lover(roles) else ''


def lover_intro(lang: str = 'ru') -> str:
    return random.choice(LOVER_INTROS_EN if lang == 'en' else LOVER_INTROS_RU)


_HEAT = ('0-3: compliments she laughs off', '4-6: secret flirting, coffee, texting late, a touch on the arm',
         '7-8: kisses and sexting', '9-10: she is ready to cross the line with him')


def prompt_line(world: dict | None) -> str:
    """The MODE line of «Mode: Life» for the chat prompt (pure: reads the state saved in the world view)."""
    if not world or world.get('world_id') != WORLD_ID:
        return ''
    st = state_of({'life': world.get('life')} if isinstance(world.get('life'), dict) else {})
    try:
        from services.my_world import chapter_of
        tick(st, int(world.get('msg_count') or 0), max(0, chapter_of(world)))
    except Exception:
        pass
    meters = (f"❤️ love {st['love']}/10 (her feelings for her husband), 😈 temptation {st['tempt']}/10 (how far "
              f"Роберт's pull goes — {'; '.join(_HEAT)}), 🔥 lust {st['lust']}/10 (how hot she is tonight)")
    if is_lover(world.get('roles')):   # V3.116.51: he is her lover, Андрей is the husband at home
        meters = (f"❤️ love {st['love']}/10 (her feelings for her husband {HUSBAND_NPC}), 😈 temptation "
                  f"{st['tempt']}/10 (how far HIS pull goes — {'; '.join(_HEAT)}), 🔥 lust {st['lust']}/10 (how hot she is tonight)")
        line = ('HE IS HER LOVER, NOT HER HUSBAND: he takes Роберт\'s place in this story — her new colleague who courts '
                'her, and every Роберт beat of the chapters (late reports, the office party dance, the business trip, '
                'the secrets, the choice) is HIS; Роберт is not in this story. Her husband Андрей is at home: he '
                'speaks only in short [NPC: Андрей] text lines when the scene brings him (a call, a message, coming '
                'home), never in her photos, and nobody mocks or hurts him. ')
        if st['mode'] == 'nts':
            line += ('MODE: NTS — HER HUSBAND KNOWS: Андрей knows about him and allows it (their marriage is open by '
                     'agreement); she tells HIM what Андрей said, sometimes texts Андрей right in front of him and '
                     'asks Андрей\'s permission before each new step; when Андрей says «не сегодня», she keeps her word.')
        else:
            line += ('MODE: NTR — BEHIND HER HUSBAND\'S BACK: they meet in secret; she hides him from Андрей: '
                     'deletes the messages, keeps him saved as «Бухгалтерия Р.», lowers her voice when Андрей calls, '
                     'invents late meetings; almost being caught (a call at the worst moment, Андрей home early) is a '
                     'thrill, never a punishment. When ❤️ is higher than 😈 she feels guilty and pulls back to her '
                     'husband; when 😈 wins she comes closer to HIM.')
        return line + (f' The meters now: {meters}. Everything is between adults and by choice: no blackmail, threats, '
                       'drugging or force; nobody pressures her with her job.')
    if st['mode'] == 'nts':
        line = ('MODE: NTS — WITH HIS CONSENT. He knows about Роберт and likes to hear about it. She tells him openly '
                'what Роберт writes and does, with details that tease him, shows him her phone herself and asks his '
                'permission before each new step («можно?»); when he says no, she obeys and shows him that he is the '
                f'one she loves. The meters now: {meters}.')
    else:
        line = ('MODE: NTR — BEHIND HIS BACK. She is his loving wife, and her colleague Роберт courts her; she hides '
                'it: she keeps her phone screen down, changes the subject, deflects and lies a little when he asks, and '
                'never confesses directly unless he shows proof. When ❤️ is higher than 😈 she pulls back from Роберт '
                f'and leans into her husband. The meters now: {meters}.')
        if st.get('susp'):
            line += (f" SHE SUSPECTS he checks her phone ({st['susp']}/{SUSP_MAX}): she is a bit guarded, takes the "
                     'phone with her, asks why he is so curious.')
    known = [k for k in (st.get('known') or []) if k][-4:]
    if known:
        line += (' HE KNOWS (he read it in her phone): ' + ' | '.join(known)
                 + '. If he brings it up, she reacts to it truthfully in her own way.')
    return line + (' Everything is between adults and by choice: no blackmail, threats, drugging or force; '
                   'Роберт never pressures her with her job.')


# ───────────────────────── DB helpers ─────────────────────────

def _row(s, telegram_id, character_id):
    return s.execute(select(UserWorld).where(
        UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)).scalar_one_or_none()


def _cfg(row) -> dict:
    try:
        d = json.loads(row.custom_config_json or '{}')
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _chapter(row) -> int:
    try:
        from services.my_world import chapter_of
        return max(0, chapter_of({'world_id': row.world_id, 'msg_count': row.msg_count}))
    except Exception:
        return 0


def update(telegram_id, character_id: str, fn):
    """Load the pair's life state, apply ``fn(st, row) -> result`` and save; None when the pair is not in Life."""
    try:
        with SessionLocal() as s:
            row = _row(s, telegram_id, character_id)
            if row is None or row.world_id != WORLD_ID:
                return None
            cfg = _cfg(row)
            st = tick(state_of(cfg, f'{telegram_id}:{character_id}'), int(row.msg_count or 0), _chapter(row))
            res = fn(st, row)
            cfg['life'] = st
            row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            s.commit()
            return res
    except Exception:
        _log.warning('mode_life update failed', exc_info=True)
        return None


def get_state(telegram_id, character_id: str) -> dict | None:
    return update(telegram_id, character_id, lambda st, row: dict(st, _chapter=_chapter(row),
                                                                  _msg_count=int(row.msg_count or 0)))


def after_turn(telegram_id, character_id: str, answer: str) -> str:
    """After her reply in «Mode: Life»: the shower / sleep moment opens the phone window (NTR). Returns the reason."""
    why = detect_moment(answer if isinstance(answer, str) else '')

    def fn(st, row):
        if why and open_window(st, why):
            return why
        return ''
    return update(telegram_id, character_id, fn) or ''


# ───────────────────────── her photos ─────────────────────────

def her_photos(db_user_id: int, character_id: str, limit: int = 30) -> list[dict]:
    """Her READY chat photos (newest first): {'url', 'nude'}; nothing is rendered for the phone."""
    try:
        with SessionLocal() as s:
            rows = s.execute(select(Message.media_url, Message.media_nude).where(
                Message.user_id == int(db_user_id), Message.character_id == character_id,
                Message.role == 'assistant', Message.media_kind == 'photo', Message.media_url.isnot(None),
            ).order_by(Message.id.desc()).limit(limit)).all()
        out, seen = [], set()
        for url, nude in rows:
            if url and url not in seen:
                seen.add(url)
                out.append({'url': url, 'nude': bool(nude)})
        return out
    except Exception:
        _log.warning('mode_life photos failed', exc_info=True)
        return []


def him_chat(db_user_id: int, character_id: str, limit: int = 10) -> list[dict]:
    """«Любимый ❤️» = their real chat: his lines come in, hers go out."""
    try:
        from services.chat_service import message_block
        with SessionLocal() as s:
            rows = s.execute(select(Message.role, Message.content, Message.created_at).where(
                Message.user_id == int(db_user_id), Message.character_id == character_id,
                Message.role.in_(('user', 'assistant')),
            ).order_by(Message.id.desc()).limit(limit * 2)).all()
        out = []
        for role, content, at in reversed(rows):
            text = message_block(content or '') if role == 'assistant' else (content or '')
            text = re.sub(r'\s+', ' ', text).strip()
            if not text:
                continue
            out.append({'f': 'h' if role == 'assistant' else 'u', 'x': text[:160],
                        't': (at + timedelta(hours=3)).strftime('%H:%M') if at else ''})
        return out[-limit:]
    except Exception:
        _log.warning('mode_life him chat failed', exc_info=True)
        return []


# ───────────────────────── phone content ─────────────────────────

ROBERT = (
    [('r', 'Доброе утро! Отчёт по НДС скинул тебе в почту ☕'), ('h', 'Спасибо, Роберт 🙂'),
     ('r', 'Кстати, тебе очень идёт эта блузка. Не сочти за наглость 😊'), ('h', 'Ахах, спасибо. Муж её даже не заметил 🙈'),
     ('r', 'Зря. Я бы заметил.')],
    [('r', 'Ты сегодня в этой юбке… я весь день не мог работать 🔥'), ('h', 'Перестань 🙈 Он может увидеть'),
     ('r', 'Задержишься сегодня? Отчёты сами себя не сведут 😉'), ('h', 'Только ненадолго, мне домой к восьми'),
     ('del', ''), ('r', 'Ты пахнешь так, что я забыл все цифры')],
    [('r', 'Пришли, как тогда 😏'), ('ph', 'Только тебе. Удали потом'),
     ('r', 'Я схожу с ума. Завтра снова задержишься? 😉'), ('h', 'Если он поверит, что у нас совещание 😈'),
     ('del', ''), ('r', 'Номер 512. Я буду ждать.')],
)
ROBERT_NTS = ((), [('h', 'Муж в курсе, кстати 😏 Ему нравится, когда я рассказываю'), ('r', 'Серьёзно?.. Тогда передай ему привет 😅')],
              [('h', 'Он разрешил. Но я ему всё расскажу, имей в виду 😈'), ('r', 'Счастливчик он. И я тоже 🔥')])
KATYA = (
    [('k', 'Ну что, как новенький? Симпатичный? 👀'), ('h', 'Катя! Я замужем 🙄'), ('k', 'Замужем, а не слепая 😂')],
    [('k', 'ну что, было?? 😏 рассказывай всё'), ('h', 'Ничего не было! Только кофе… и он подвёз'),
     ('k', '«только подвёз» 😂 ага')],
    [('k', 'Ты светишься. Это Роберт, да? 😏'), ('h', 'Тссс 🤫 потом расскажу'), ('k', 'Хочу подробности!!! 🔥'),
     ('pk', 'Ну как тебе? 🙈')],
)
OFFICE = ('Ирина: встречаем нового коллегу — Роберт, отдел аудита 👋', 'Шеф: отчёт к пятнице, все задерживаемся 😮‍💨',
          'Ирина: корпоратив в пятницу, дресс-код 🍷', 'Ирина: командировка в Казань — Роберт и ты, билеты в почте ✈️',
          'Ирина: кто оставил помаду на кружке в переговорке? 😂', 'Шеф: итоги года, всем спасибо 🥂')
SALON = ('Ваша запись: суббота 12:00, укладка ✂️', 'Напоминаем: маникюр завтра в 18:30 💅')
FITNESS = ('Завтра ноги и ягодицы 🍑', 'Отличная тренировка! Не забывай про воду 💧')
LOOPER = (
    ('robert_jay', 'Утро начинается с хорошего кофе и хорошей компании ☕', 23, '', False),
    ('robert_jay', 'Вечер удался 🍷 кое-кто сегодня просто неотразима 😏', 48, '🙈🔥', True),
    ('robert_jay', 'Лучший вид из окна командировки 🌃 и не только 😉', 64, '😏', True),
)
LOOPER_OLD = (
    ('robert_jay', 'Новый город, новая команда 📊 кто со мной на обед?', 17, ''),
    ('robert_jay', 'Горы, тишина и ни одного отчёта ⛰', 41, 'Красота 😍'),
)
CCTV = (
    ('09:12', 'Камера 2 · Опенспейс', 'Она и Роберт у кофемашины. Он что-то рассказывает, она смеётся и касается его плеча.'),
    ('20:47', 'Камера 4 · Переговорка', 'Свет горит только в переговорке. Они сидят рядом над ноутбуком; он поправляет ей прядь волос.'),
    ('21:31', 'Камера 4 · Переговорка', 'Жалюзи в переговорке опущены. Через сорок минут они выходят вместе; она поправляет юбку.'),
)


def _handle(name: str) -> str:
    tr = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',
                  ['a', 'b', 'v', 'g', 'd', 'e', 'e', 'zh', 'z', 'i', 'y', 'k', 'l', 'm', 'n', 'o', 'p', 'r', 's', 't',
                   'u', 'f', 'h', 'ts', 'ch', 'sh', 'sch', '', 'y', '', 'e', 'yu', 'ya']))
    base = ''.join(tr.get(c, c) for c in (name or 'she').lower() if c.isalnum() or c in tr)
    return (re.sub(r'[^a-z0-9]', '', base) or 'she') + '.v'


def _msg(frm: str, text: str, day: str, t: str) -> dict:
    m = {'f': frm, 'x': text, 'd': day, 't': t}
    if frm == 'del':
        m.update(f='h', x='', deleted=True)
    elif frm in ('ph', 'pk'):
        m.update(f='h', photo=True)
    return m


def _msk(now: datetime | None = None) -> datetime:
    return (now or _now()) + timedelta(hours=3)


def _times(n: int, rnd: random.Random, start=18, end=23, now: datetime | None = None) -> list[str]:
    """n sorted «HH:MM» of today, never later than now (Moscow time — her phone shows local time)."""
    msk = _msk(now)
    cap = msk.hour * 60 + msk.minute - 1
    hi = max(0, min(end * 60 + 50, cap))
    lo = max(0, min(start * 60, hi - 150))
    mins = sorted(rnd.randint(lo, hi) for _ in range(n))
    return [f'{m // 60:02d}:{m % 60:02d}' for m in mins]



def _add_day(chats: dict, cid: str, msgs: list[dict], rnd: random.Random, now: datetime | None,
             start: int = 9) -> int:
    """Append today's new messages to one chat: a line already shown today is not repeated (a mode
    switch re-seeds the same day), and a later batch is stamped after the last message, so the
    clock in her chat never runs backwards."""
    day = _msk(now).strftime('%Y-%m-%d')
    have = chats.get(cid) or []
    seen = {m.get('x') for m in have if m.get('d') == day and m.get('x')}
    new = [m for m in msgs if not m.get('x') or m['x'] not in seen]
    if not new:
        return 0
    last = max((m.get('t') or '' for m in have if m.get('d') == day), default='')
    if last:
        msk = _msk(now)
        hi = max(0, msk.hour * 60 + msk.minute - 1)
        lo = min(int(last[:2]) * 60 + int(last[3:5]) + 1, hi)
        ts = [f'{x // 60:02d}:{x % 60:02d}' for x in sorted(rnd.randint(lo, hi) for _ in new)]
    else:
        ts = _times(len(new), rnd, start, 23, now)
    for m, t in zip(new, ts):
        m['d'], m['t'] = day, t
    chats[cid] = (have + new)[-CHAT_CAP:]
    return len(new)

def _ddmm(day: str | None) -> str:
    """«2026-12-17» -> «17.12» (older posts show their date)."""
    d = str(day or '')
    return f'{d[8:10]}.{d[5:7]}' if len(d) == 10 else ''


def seed_content(st: dict, chapter_idx: int, name: str, now: datetime | None = None) -> dict:
    """The fixed day of her phone (first open, and the fallback when the model is silent)."""
    now = now or _now()
    day = _msk(now).strftime('%Y-%m-%d')
    rnd = random.Random(f"{day}:{chapter_idx}:{st.get('pin')}")
    b = band(st['tempt'])
    nts = st.get('mode') == 'nts'
    rob = list(ROBERT[b]) + (list(ROBERT_NTS[b]) if nts else [])
    kat = list(KATYA[b])
    bd, bm = (st.get('bday') or [1, 1])[:2]
    old = (_msk(now) - timedelta(days=rnd.randint(9, 40))).strftime('%Y-%m-%d')
    phone = st.get('phone') or {}
    chats = phone.get('chats') or {}
    if not chats.get('katya'):   # the birthday greeting is the clue to the hidden album's code
        chats['katya'] = [_msg('k', f'С днём рождения, зай!!! 🎂 {bd} {MONTHS[bm - 1]} — твой день, в субботу отрываемся 💃', old, '09:03'),
                          _msg('h', 'Спасибооо 🥰 люблю тебя', old, '09:15')]
    for cid, rows in (('robert', rob), ('katya', kat)):
        _add_day(chats, cid, [_msg(f, x, day, '') for f, x in rows], rnd, now)
    _add_day(chats, 'office', [_msg('o', OFFICE[min(chapter_idx, len(OFFICE) - 1)], day, '')], rnd, now, 10)
    if not chats.get('salon'):
        chats['salon'] = [_msg('o', rnd.choice(SALON), (_msk(now) - timedelta(days=1)).strftime('%Y-%m-%d'), '12:40')]
    if not chats.get('fitness'):
        chats['fitness'] = [_msg('o', rnd.choice(FITNESS), (_msk(now) - timedelta(days=2)).strftime('%Y-%m-%d'), '20:10')]
    looper = list(phone.get('looper') or [])
    a, x, likes, comment, img = LOOPER[b]
    if not looper:   # his feed was not born today: two older, harmless posts under the first one
        for i, (a2, x2, l2, c2) in enumerate(LOOPER_OLD):
            looper.append({'a': a2, 'x': x2, 'likes': l2, 'c': c2, 'img': False,
                           'd': (_msk(now) - timedelta(days=3 + i * 4)).strftime('%Y-%m-%d')})
    looper.insert(0, {'a': a, 'x': x, 'likes': likes, 'c': comment, 'img': img, 'd': day})
    cctv = list(phone.get('cctv') or [])
    cctv.insert(0, {'t': CCTV[b][0], 'cam': CCTV[b][1], 'x': CCTV[b][2], 'd': day})
    return {'chats': {k: v[-CHAT_CAP:] for k, v in chats.items()}, 'looper': looper[:8], 'cctv': cctv[:6]}


_GEN_SYS = (
    'You write the contents of a fictional woman\'s phone for the adult interactive story «Mode: Life» (every '
    'character is an adult, 25+). She is the wife of the player; her colleague Роберт (saved in her phone as '
    '«Бухгалтерия Р.») courts her; her best friend Катя eggs her on. Reply with ONLY a JSON object, no prose:\n'
    '{"robert": [{"f": "r" | "h", "x": "text", "del": false, "photo": false}], "katya": [{"f": "k" | "h", "x": "text"}], '
    '"office": ["one line «Name: text» of the office group chat"], "looper": {"x": "a post caption by robert_jay", '
    '"c": "her short comment or empty", "img": true | false}, "cctv": {"t": "HH:MM", "cam": "Камера N · place", '
    '"x": "one dry line of what the office camera saw"}}\n'
    'Rules: Russian, a real messenger style — short lines, emoji, no *actions*. "h" is her. 3-6 new robert lines, '
    '2-3 katya lines. "del": true marks a message she deleted (text empty); "photo": true on her line means she sent '
    'him a photo of herself. The heat follows the temptation meter (0-3 polite compliments she laughs off; 4-6 '
    'flirting, late «reports», a lift home; 7-8 kisses and sexting, a photo; 9-10 a hotel room number, «I am '
    'waiting»). Continue the previous messages, do not repeat them. Everything is consensual: no blackmail, threats, '
    'drugs, force or pressure with her job.'
)


def _parse(raw: str) -> dict | None:
    if not raw:
        return None
    m = re.search(r'\{.*\}', raw, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def merge_generated(st: dict, data: dict, now: datetime | None = None) -> bool:
    """Append one generated day (validated) to the phone; False when there is nothing usable."""
    now = now or _now()
    day = _msk(now).strftime('%Y-%m-%d')
    rnd = random.Random(f'{day}:{len(json.dumps(data, ensure_ascii=False))}')
    phone = st.setdefault('phone', {})
    chats = phone.setdefault('chats', {})
    added = 0
    for cid, who in (('robert', ('r', 'h')), ('katya', ('k', 'h'))):
        rows = [r for r in (data.get(cid) or []) if isinstance(r, dict) and r.get('f') in who][:7]
        msgs = []
        for r in rows:
            deleted = bool(r.get('del'))
            text = re.sub(r'\s+', ' ', str(r.get('x') or '')).strip()[:220]
            if not text and not deleted:
                continue
            msgs.append(_msg('del' if deleted else ('ph' if r.get('photo') and r['f'] == 'h' else r['f']), text, day, ''))
        added += _add_day(chats, cid, msgs, rnd, now)
    for line in (data.get('office') or [])[:1]:
        if isinstance(line, str) and line.strip():
            _add_day(chats, 'office', [_msg('o', line.strip()[:160], day, '')], rnd, now, 10)
    lp = data.get('looper')
    if isinstance(lp, dict) and str(lp.get('x') or '').strip():
        phone['looper'] = ([{'a': 'robert_jay', 'x': str(lp['x']).strip()[:200], 'likes': rnd.randint(18, 90),
                             'c': str(lp.get('c') or '').strip()[:60], 'img': bool(lp.get('img')), 'd': day}]
                           + list(phone.get('looper') or []))[:8]
    cc = data.get('cctv')
    if isinstance(cc, dict) and str(cc.get('x') or '').strip():
        phone['cctv'] = ([{'t': str(cc.get('t') or '21:00')[:5], 'cam': str(cc.get('cam') or 'Камера 4')[:40],
                           'x': str(cc['x']).strip()[:220], 'd': day}] + list(phone.get('cctv') or []))[:6]
    return added > 0


def content_key(st: dict, chapter_idx: int, now: datetime | None = None) -> str:
    return f"{_msk(now).strftime('%Y-%m-%d')}:{chapter_idx}:{st.get('mode')}:{band(st['tempt'])}"


async def refresh_content(telegram_id, character_id: str, name: str, history: list[str] | None = None) -> None:
    """A new day / chapter / mode in her phone: the seeds first, then one model call adds the day's messages."""
    snap = get_state(telegram_id, character_id)
    if not snap:
        return
    ch = int(snap.get('_chapter') or 0)
    key = content_key(snap, ch)
    if (snap.get('phone') or {}).get('key') == key:
        return
    prev = (snap.get('phone') or {}).get('chats') or {}
    fresh = not prev
    data = None
    if not fresh:
        ctx = {'chapter': ch + 1, 'mode': snap['mode'], 'love': snap['love'], 'temptation': snap['tempt'],
               'lust': snap['lust'], 'her_name': name,
               'previous_robert': [m.get('x') for m in prev.get('robert', [])[-4:]],
               'previous_katya': [m.get('x') for m in prev.get('katya', [])[-3:]],
               'their_chat_today': [h[:140] for h in (history or [])[-6:]]}
        try:
            from services.llm_provider_service import generate_text
            r = await generate_text([{'role': 'system', 'content': _GEN_SYS},
                                     {'role': 'user', 'content': json.dumps(ctx, ensure_ascii=False)}],
                                    max_tokens=900, temperature=0.9, purpose='life_phone')
            data = _parse(getattr(r, 'text', '') or str(r))
        except Exception:
            _log.warning('mode_life phone generation failed', exc_info=True)

    def fn(st, row):
        chi = _chapter(row)
        if (st.get('phone') or {}).get('key') == content_key(st, chi):
            return
        if not (data and merge_generated(st, data)):
            st['phone'] = seed_content(st, chi, name)
        st['phone']['key'] = content_key(st, chi)
    update(telegram_id, character_id, fn)


_TASKS: dict[str, asyncio.Future] = {}


def kick_content(telegram_id, character_id: str, name: str, history: list[str] | None = None) -> asyncio.Future:
    """One refresh per pair at a time: opening the lock screen starts it, the chat list waits for it."""
    k = f'{telegram_id}:{character_id}'
    t = _TASKS.get(k)
    if t is None or t.done():
        t = asyncio.ensure_future(refresh_content(telegram_id, character_id, name, history))
        _TASKS[k] = t
    return t


async def wait_content(telegram_id, character_id: str, name: str, history: list[str] | None = None,
                       timeout: float = 25.0) -> None:
    try:
        await asyncio.wait_for(asyncio.shield(kick_content(telegram_id, character_id, name, history)), timeout)
    except Exception:
        _log.warning('mode_life content wait failed', exc_info=True)


def phone_view(st: dict, photos: list[dict], him: list[dict], name: str, now: datetime | None = None) -> dict:
    """What the phone sheet shows: the chat list with messages, the gallery and the Looper feed."""
    now = now or _now()
    today = _msk(now).strftime('%Y-%m-%d')
    yday = (_msk(now) - timedelta(days=1)).strftime('%Y-%m-%d')
    phone = st.get('phone') or {}
    chats = dict(phone.get('chats') or {})
    chats['him'] = [dict(m, d=today) for m in him]
    dressed = [p['url'] for p in photos if not p['nude']]
    nude = [p['url'] for p in photos if p['nude']]
    sent_robert = dressed[1:2] if band(st['tempt']) < 2 else (nude[:1] or dressed[1:2])
    ph_i = 0
    out_chats = []

    def when(m):
        d = m.get('d') or today
        return m.get('t', '') if d == today else ('вчера' if d == yday else '.'.join(reversed(d.split('-')[1:])))
    for cid in CHAT_ORDER:
        rows = []
        for m in chats.get(cid) or []:
            r = {'f': m.get('f'), 'x': m.get('x', ''), 'w': when(m)}
            if m.get('deleted'):
                r['del'] = True
            if m.get('photo'):
                pool = sent_robert if cid == 'robert' else dressed[2:3]
                if pool:
                    r['img'] = pool[ph_i % len(pool)]
                    ph_i += 1
            rows.append(r)
        if not rows:
            continue
        title, av, color = CHATS[cid]
        last = rows[-1]
        preview = ('🗑 Сообщение удалено' if last.get('del') else ('📷 Фото' if last.get('img') else last['x']))
        if last.get('f') == 'h' and cid not in ('robert', 'him') and not last.get('del'):
            preview = 'Вы: ' + preview
        unread = sum(1 for r in rows[-4:] if r.get('f') not in ('h',)) if cid != 'him' else 0
        out_chats.append({'id': cid, 'title': title, 'av': av, 'color': color, 'last': preview[:80],
                          'w': last['w'], 'unread': unread, 'sus': cid == 'robert', 'rows': rows,
                          'can_reply': False})
    tags = {}
    for u in sent_robert:
        tags[u] = '→ Бухгалтерия Р.'
    for u in dressed[2:3]:
        tags.setdefault(u, '→ Катя')
    looper = []
    li = 0
    for p in phone.get('looper') or []:
        img = ''
        if p.get('img') and dressed:
            img = dressed[li % len(dressed)]
            li += 1
            tags.setdefault(img, 'Looper')
        looper.append({'a': p.get('a') or 'robert_jay', 'x': p.get('x', ''), 'likes': int(p.get('likes') or 0),
                       'c': p.get('c', ''), 'img': img, 'me': _handle(name),
                       'w': 'сегодня' if p.get('d') == today else ('вчера' if p.get('d') == yday else _ddmm(p.get('d')))})
    hidden = nude[:6] if nude else (dressed[9:12] if band(st['tempt']) >= 1 else [])
    album_open = int(st.get('album_n') or 0) == int(st.get('win_n') or 0) > 0 or st.get('mode') == 'nts'
    gallery = {'recent': [{'url': u, 'tag': tags.get(u, '')} for u in dressed[:9] if u not in hidden],
               'hidden_count': len(hidden), 'album_open': bool(album_open and hidden),
               'hidden': hidden if album_open else [], 'album_hint': album_hint(st) if hidden else ''}
    return {'chats': out_chats, 'gallery': gallery, 'looper': looper,
            'wallpaper': dressed[0] if dressed else ''}


def lock_view(st: dict, photos: list[dict], now: datetime | None = None) -> dict:
    """The lock screen: the clock, two notifications with blurred text, the dots, hints, suspicion and time left."""
    now = now or _now()
    rob = [m for m in ((st.get('phone') or {}).get('chats') or {}).get('robert') or [] if m.get('f') == 'r']
    notifs = [{'app': '💼 Бухгалтерия Р.', 'x': (rob[-1]['x'] if rob else 'Ты сегодня…')[:60], 'blur': True, 'w': 'сейчас'},
              {'app': '🌀 Looper', 'x': 'robert_jay отметил(а) вас на фото', 'blur': False, 'w': '5 мин'}]
    msk = now + timedelta(hours=3)
    wd = ('понедельник', 'вторник', 'среда', 'четверг', 'пятница', 'суббота', 'воскресенье')[msk.weekday()]
    dressed = [p['url'] for p in photos if not p['nude']]
    return {'clock': msk.strftime('%H:%M'), 'date': f'{wd}, {msk.day} {MONTHS[msk.month - 1]}', 'notifs': notifs,
            'wallpaper': dressed[0] if dressed else '', 'hint': hint_text(st), 'pin_known': bool(st.get('pin_known')),
            'pin_len': 4}


def public(st: dict, now: datetime | None = None) -> dict:
    """The state the app needs for the world bar and the phone (never the PIN itself)."""
    now = now or _now()
    return {'mode': st['mode'], 'love': st['love'], 'tempt': st['tempt'], 'lust': st['lust'],
            'susp': int(st.get('susp') or 0) if st['mode'] == 'ntr' else 0, 'susp_max': SUSP_MAX,
            'window': {'open': bool(window_left(st, now)), 'left': window_left(st, now), 'n': int(st.get('win_n') or 0),
                       'reason': st.get('win_reason') or ''},
            'locked_left': locked_left(st, now), 'unlocked': unlocked(st, now),
            'phone_ok': phone_open_ok(st, now), 'pin_known': bool(st.get('pin_known')), 'hint': hint_text(st),
            'known': len(st.get('known') or []), 'saved': len(st.get('saved') or [])}


# ───────────────────────── actions ─────────────────────────

def act_cooldown_ok(st: dict, act: str, now: datetime | None = None) -> bool:
    at = _dt((st.get('cd') or {}).get(act))
    return not at or ((now or _now()) - at) >= timedelta(hours=ACT_COOLDOWN_HOURS)


ACT_TEXT = {
    'cinema': 'Пойдём сегодня в кино? Я возьму билеты на последний ряд 🎬🍿',
    'date': 'Сегодня без работы и без телефонов: ужин вдвоём, я уже забронировал столик 🕯',
}
ACT_GAIN = {'cinema': {'love': 1}, 'massage': {'love': 1, 'lust': 1}, 'date': {'love': 1}}


def apply_act(st: dict, act: str, now: datetime | None = None) -> dict:
    """🎬 Кино / 💆 Массаж / 🕯 Свидание: the meters grow once per ACT_COOLDOWN_HOURS; the text is sent anyway."""
    now = now or _now()
    gain = ACT_GAIN.get(act) or {}
    applied = {}
    if gain and act_cooldown_ok(st, act, now):
        for k, v in gain.items():
            st[k] = _clamp(st[k] + v)
            applied[k] = v
        st.setdefault('cd', {})[act] = _iso(now)
        if act in ('cinema', 'date') and st['tempt'] > 0 and st['love'] > st['tempt']:
            st['tempt'] = _clamp(st['tempt'] - 1)   # attention pulls her back from Роберт
            applied['tempt'] = -1
    return applied


def try_pin(st: dict, pin: str, now: datetime | None = None) -> dict:
    now = now or _now()
    if not phone_open_ok(st, now):
        return {'ok': False, 'error': 'no_window'}
    if str(pin or '') == st['pin']:
        st.update(unlocked_n=int(st.get('win_n') or 0), pin_known=True, wrong=0)
        return {'ok': True}
    st['wrong'] = int(st.get('wrong') or 0) + 1
    end = _dt(st.get('win_until'))
    if end:
        st['win_until'] = _iso(end - timedelta(seconds=WRONG_PIN_COST))
    changed = add_susp(st, 1, now) if st['wrong'] % 3 == 0 else False
    return {'ok': False, 'error': 'wrong_pin', 'changed': changed,
            'note': ('Она сменила пароль. Телефон закрыт на неделю по игре.' if changed else
                     ('Телефон завибрировал: «Слишком много попыток». Она могла услышать.' if st['wrong'] % 3 == 0
                      else 'Неверный код'))}


def ask_pin(st: dict, now: datetime | None = None) -> dict:
    """«🔑 Попросить пароль»: she tells it when she loves him and suspects nothing — but asking raises suspicion."""
    now = now or _now()
    if st['mode'] == 'nts':
        st['pin_known'] = True
        return {'ok': True, 'told': True, 'say': '«Он открыт, глупый 😏 Читай, мне нечего от тебя скрывать.»'}
    told = st['love'] >= 7 and not st.get('susp')
    d, m = (st.get('wed') or [1, 1])[:2]
    original = st['pin'] == f'{d:02d}{m:02d}'
    changed = add_susp(st, 1, now)
    if changed:
        return {'ok': True, 'told': False, 'changed': True,
                'say': '«Хватит лезть в мой телефон!» Она сменила пароль. Телефон закрыт на неделю по игре.'}
    if told:
        st['pin_known'] = True
        st['hint'] = 3 if original else st.get('hint', 0)
        return {'ok': True, 'told': True,
                'say': (f'«{st["pin"][:2]}{st["pin"][2:]} — день нашей свадьбы, глупый 🙈 А зачем тебе?»' if original
                        else f'«{st["pin"]}… а зачем тебе? 🤨»')}
    return {'ok': True, 'told': False,
            'say': '«Зачем тебе мой пароль? 🤨 У меня свои секреты, у тебя свои.»'}


ASK_PIN_LINE = 'Зай, а какой у тебя пароль на телефоне? Мне кое-что посмотреть надо'


def take_hint(st: dict, now: datetime | None = None) -> dict:
    now = now or _now()
    lvl = int(st.get('hint') or 0)
    if lvl >= 3:
        return {'ok': True, 'hint': hint_text(st)}
    st['hint'] = lvl + 1
    if st['hint'] == 3:
        end = _dt(st.get('win_until'))
        if end and st['mode'] == 'ntr':
            st['win_until'] = _iso(end - timedelta(seconds=HINT_COST))
    return {'ok': True, 'hint': hint_text(st)}


def try_album(st: dict, pin: str, now: datetime | None = None) -> dict:
    if not unlocked(st, now):
        return {'ok': False, 'error': 'locked'}
    if str(pin or '') == st['album_pin']:
        st['album_n'] = int(st.get('win_n') or 0) if st['mode'] == 'ntr' else int(st.get('album_n') or 0) + 1
        return {'ok': True}
    return {'ok': False, 'error': 'wrong_pin', 'note': 'Неверный код альбома'}


def caught(st: dict, now: datetime | None = None) -> dict:
    """The timer ran out with her phone in his hands: she saw it (once per window)."""
    now = now or _now()
    if st['mode'] != 'ntr' or int(st.get('caught_n') or 0) == int(st.get('win_n') or 0):
        return {'ok': True, 'caught': False}
    if window_left(st, now) > 3:     # a stale client clock: her shower is not over yet
        return {'ok': True, 'caught': False}
    st['caught_n'] = int(st.get('win_n') or 0)
    st['love'] = _clamp(st['love'] - 1)
    changed = add_susp(st, 1, now)
    st['win_until'] = ''
    why = 'Она проснулась' if st.get('win_reason') == 'sleep' else 'Шум воды стих. Она вышла'
    return {'ok': True, 'caught': True, 'changed': changed,
            'say': f'{why} и увидела свой телефон у тебя в руках.',
            'her': 'Это что сейчас было?.. Ты лазил в моём телефоне? 🤨'}


def _chat_digest(st: dict, cid: str) -> str:
    rows = [m for m in (((st.get('phone') or {}).get('chats') or {}).get(cid) or []) if m.get('x')][-3:]
    who = {'r': 'Роберт', 'k': 'Катя', 'h': 'она', 'o': ''}
    return ' / '.join(f"{who.get(m.get('f'), '')}: {m['x']}".strip(': ') for m in rows)[:240]


def tool(st: dict, name: str, chat: str = '', url: str = '', now: datetime | None = None) -> dict:
    """Tools in an open chat: 📸 save a photo, 📋 remember, 💬 ask her, 📵 put the phone back; NTS: ✅ / ✋."""
    now = now or _now()
    title = CHATS.get(chat, ('', '', ''))[0]
    if name == 'save':
        if url and url.startswith('/webapp/media/') and url not in st.setdefault('saved', []):
            st['saved'] = (st['saved'] + [url])[-30:]
        return {'ok': True, 'toast': '📸 Фото сохранено себе'}
    if name == 'remember':
        dig = _chat_digest(st, chat)
        if dig:
            line = f'«{title}»: {dig}'
            if line not in st.setdefault('known', []):
                st['known'] = (st['known'] + [line])[-6:]
        return {'ok': True, 'toast': '📋 Запомнил — она это почувствует в разговоре'}
    if name == 'ask':
        dig = _chat_digest(st, chat)
        if dig:
            line = f'«{title}»: {dig}'
            if line not in st.setdefault('known', []):
                st['known'] = (st['known'] + [line])[-6:]
        if st['mode'] == 'nts':
            return {'ok': True, 'close': True,
                    'send': f'Почитал твою переписку с «{title}» 😏 Расскажи, что у вас дальше?'}
        st['love'] = _clamp(st['love'] - 1)
        changed = add_susp(st, 1, now)
        st['win_until'] = ''
        return {'ok': True, 'close': True, 'changed': changed,
                'send': f'Я видел твою переписку с «{title}»… Кто это и что между вами?'}
    if name == 'allow' and st['mode'] == 'nts':
        st['tempt'] = _clamp(st['tempt'] + 1)
        return {'ok': True, 'close': True, 'send': 'Разрешаю 😏 Но потом расскажешь мне всё до последней детали.'}
    if name == 'not_now' and st['mode'] == 'nts':
        st['love'] = _clamp(st['love'] + 1)
        return {'ok': True, 'close': True, 'send': 'Пока нет. Сегодня ты только моя ❤️'}
    if name == 'put_back':
        if st['mode'] == 'ntr':
            st['win_until'] = ''
        return {'ok': True, 'close': True, 'toast': '📵 Телефон на месте — она ничего не заметила'}
    return {'ok': False, 'error': 'bad_tool'}


def set_mode(st: dict, mode: str) -> bool:
    if mode not in MODES:
        return False
    st['mode'] = mode
    if mode == 'nts':
        st.update(win_until='', susp=0)
    return True

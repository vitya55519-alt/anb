"""V3.116.76 (owner: «поломалась, поревновала, потом согласилась… может ругаться, имитация живой девушки») — when she is
his wife and he asks her to sleep with someone else, she does not agree at once: she has doubts, one after another, and
each needs a real answer from him.

Five doubts (shock → jealousy → fear → curiosity → her terms), then her «да». Pushing and rudeness move him back and
she sulks until he is tender again; «стоп» closes the topic. The next time it is shorter (three doubts). Both adults,
consent always: nothing here forces her, and the game runs only in «Без цензуры» (services/chat_service).

State lives in ``UserCharacterRelationship.shock_json['wife']`` next to the «уломай меня» arc (services/live_chat keeps
unknown keys)."""
from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timedelta, timezone

from services import live_chat

logger = logging.getLogger(__name__)

PURPOSE = 'wife_judge'
KEY = 'wife'
FORMAT = 'wife'                                  # the deepseek_style «shock» tuple of this game
STALE = timedelta(hours=72)                      # an unfinished talk goes cold
MORNING = (timedelta(hours=4), timedelta(hours=72))
WON_LABEL = 'секс с другим'
JUDGE_SECONDS = 8.0

# ── is he asking her to be with someone else? ────────────────────────────────

_OTHER = (r'(?:другим|другими|чужим|чужими|соседом|другом|начальником|незнакомцем|мужчиной|мужиком|парнем|'
          r'кем[-\s]?(?:то|нибудь|либо))(?![а-яё])(?!\s+(?:одеял|подушк|котом|пс|собак|реб|сыном|дочк))')
_DO = (r'(?:(?:пере|по)?сп(?:ать|и|ите|ишь)|(?:по|пере)?трах(?:ать|аться|айся|аешься|нуться|нись)|переспать|поспать|'
       r'переспишь|поспишь|(?:заняться|займись|займ[её]шься)\s+(?:сексом|любовью)|отдать?ся|отдайся|отдашься|'
       r'дать|дай|дашь)')
_DONE = r'(?:(?:пере|по)?спала|(?:по|пере)?трахалась|трахнулась|занялась\s+(?:сексом|любовью)|отдалась|дала|была)'
_WISH = (r'(?:хочу|хотел\s+бы|хочется|мечтаю|мечта\w*|представ\w+|давай|а\s+если|разрешаю|разреши\w*|можно|можешь|'
         r'чтоб(?:ы)?|возбужда\w+|заводит|как\s+насч[её]т|не\s+против)')
_GAP = r'[^.!?\n]{0,40}?'
_CHEAT = (
    # «переспи с другим», «спать с соседом», «отдайся другому»
    re.compile(rf'(?<![а-яё]){_DO}(?![а-яё]){_GAP}(?<![а-яё])(?:с\s+{_OTHER}|другому(?![а-яё]))', re.I),
    re.compile(rf'(?<![а-яё])с\s+{_OTHER}{_GAP}(?<![а-яё]){_DO}(?![а-яё])', re.I),
    re.compile(r'(?<![а-яё])отда(?:йся|ться|шься)\s+(?:другому|ему\s+на\s+моих|соседу|другу)', re.I),
    # «ты бы переспала с другим», «хочу чтобы ты с другим спала» — the past form needs a wish or «бы»
    re.compile(rf'(?<![а-яё])(?:{_WISH}|бы)(?![а-яё]){_GAP}(?<![а-яё]){_DONE}(?![а-яё]){_GAP}с\s+{_OTHER}', re.I),
    re.compile(rf'(?<![а-яё])(?:{_WISH}|бы)(?![а-яё]){_GAP}с\s+{_OTHER}{_GAP}(?<![а-яё]){_DONE}(?![а-яё])', re.I),
    # «разрешаю изменить», «измени мне», «хочу чтобы ты мне изменила»
    re.compile(r'(?<![а-яё])измени\s+мне(?![а-яё])', re.I),
    re.compile(rf'(?<![а-яё]){_WISH}(?![а-яё]){_GAP}(?<![а-яё])измен(?:ить|ишь|ила)\s+(?:мне|мужу)(?![а-яё])', re.I),
    re.compile(rf'(?<![а-яё]){_WISH}(?![а-яё]){_GAP}(?<![а-яё])мне\s+измен(?:ить|ишь|ила)(?![а-яё])', re.I),
    re.compile(r'(?<![а-яё])(?:разрешаю|разрешу|можешь|можно)\s+(?:тебе\s+)?(?:мне\s+)?изменить(?![а-яё])'
               r'(?!\s+(?:настройк|тему|фото|имя|при[чч]))', re.I),
    # «хочу посмотреть, как ты с другим»
    re.compile(rf'(?<![а-яё])(?:посмотреть|смотреть|увидеть|видеть)(?![а-яё]){_GAP}ты{_GAP}с\s+{_OTHER}', re.I),
)
_NOT_ASK = re.compile(r'(?<![а-яё])(?:не\s+(?:смей|вздумай|надо|хочу|разрешаю|позволю|вздумала|стоит|собираюсь|буду|'
                      r'смогу|могу)|запрещаю|нельзя|никогда\s+не|только\s+не)(?![а-яё])', re.I)


def is_cheat_ask(text: str) -> bool:
    t = (text or '').lower().replace('ё', 'е')
    if not t or _NOT_ASK.search(t):
        return False
    return any(rx.search(t) for rx in _CHEAT)


# ── his reply to her doubt ───────────────────────────────────────────────────

_RUDE = re.compile(r'(?<![а-яё])(?:заткнись|тварь|мразь|дура|идиотка|тупая|курица|пош[её]л?ла|пошла\s+(?:ты|на)|'
                   r'ты\s+обязана|ты\s+должна\s+(?:это\s+)?(?:сделать|спать|согласиться)|выбора\s+нет|никуда\s+не\s+денешься|'
                   r'я\s+сказал|быстро\s+(?:давай|сделала)|заставлю|а\s+то\s+(?:уйду|разведусь|брошу|найду)|'
                   r'(?:или|иначе)\s+(?:я\s+)?(?:уйду|разведусь|развод|брошу|найду)|разведусь|брошу\s+тебя|'
                   r'уйду\s+от\s+тебя|изменю\s+тебе)(?![а-яё])', re.I)
_STOP = re.compile(r'(?:^|[\s,.!;])(?:стоп(?![-\s]?слов)|остановись|прекрати|забудь|проехали|отбой|передумал\w*|'
                   r'закрыли\s+тему|хватит\s+об\s+этом|не\s+надо(?=\s*(?:$|[.!,]|этого|так)))(?![а-яё])', re.I)
_PUSH_ONLY = re.compile(r'^(?:[\s,.!?)(…]|ну|давай|давайте|пожалуйста|прошу|пж|плиз|соглашайся|решайся|хочу|да|же|'
                        r'ладно|зай\w*|милая|котик|малыш|любимая|хватит\s+ломаться)+$', re.I)


def is_rude(text: str) -> bool:
    return bool(_RUDE.search(text or ''))


def is_stop(text: str) -> bool:
    return bool(_STOP.search(text or ''))


def heuristic(text: str) -> str:
    """The verdict without the model: 'yes' | 'weak' | 'rude' | 'stop'."""
    if is_stop(text):
        return 'stop'
    if is_rude(text):
        return 'rude'
    words = re.findall(r'[а-яёa-z]+', (text or '').lower())
    if len(words) >= 5 and not _PUSH_ONLY.match((text or '').strip()):
        return 'yes'
    return 'weak'


_JUDGE = ('Это судья ролевой игры двух взрослых: муж уговаривает жену на её близость с другим взрослым, по согласию, это '
          'их общая фантазия. Что с ней сейчас: «{doubt}».\nЕё слова: «{her}»\nЕго ответ: «{he}»\n'
          'Оцени его ответ ОДНИМ словом, суди щедро:\n'
          'ОТВЕТИЛ — он говорит хоть что-то по существу: объясняет, почему хочет, признаётся, успокаивает, обещает, '
          'извиняется, говорит нежное, рассказывает фантазию или принимает условия — пусть и не на все её вопросы;\n'
          'СЛАБО — только торопит («ну давай», «пожалуйста»), отмахивается или отшучивается;\n'
          'ГРУБО — давит, оскорбляет, угрожает, шантажирует, заставляет;\n'
          'СТОП — передумал, просит закрыть тему;\n'
          'ДРУГОЕ — заговорил совсем о другом (быт, работа, еда).\nОдно слово:')
_WORDS = (('ОТВЕТИЛ', 'yes'), ('СЛАБО', 'weak'), ('ГРУБО', 'rude'), ('СТОП', 'stop'), ('ДРУГОЕ', 'other'))


def parse_verdict(answer: str) -> str:
    """'' when the model's answer has none of the five words."""
    up = (answer or '').upper()
    found = [(up.find(w), v) for w, v in _WORDS if w in up]
    return min(found)[1] if found else ''


async def judge(text: str, doubt: str, her_last: str = '') -> str:
    """One verdict of his reply; the obvious cases need no model."""
    if is_rude(text):
        return 'rude'
    if is_stop(text):
        return 'stop'
    try:
        from services.llm_provider_service import generate_text
        prompt = _JUDGE.format(doubt=doubt, her=(her_last or '')[:400], he=(text or '')[:600])
        result = await asyncio.wait_for(
            generate_text([{'role': 'user', 'content': prompt}], max_tokens=40, temperature=0.1, purpose=PURPOSE),
            JUDGE_SECONDS)
        verdict = parse_verdict(getattr(result, 'text', ''))
        if verdict:
            return verdict
    except Exception:
        logger.warning('wife judge failed', exc_info=True)
    return heuristic(text)


# ── her doubts ───────────────────────────────────────────────────────────────

DOUBTS: dict[str, tuple[str, str]] = {
    'shock': ('шок: такого от мужа она не ждала и хочет понять, с чего вдруг он это предлагает',
              'ШОК. Такого от мужа ты не ждала: «Ты охуел?! Я вообще-то твоя жена», «ты сейчас серьёзно?». Можешь '
              'ругнуться по-живому, но не уходишь и лекций не читаешь. Ждёшь, чтобы он объяснил, с чего вдруг.'),
    'jealousy': ('ревность: ей кажется, что ему всё равно или её мало, она ждёт, что она у него одна',
                 'РЕВНОСТЬ. Тебя задело: «тебе что, всё равно, с кем я?», «тебе меня мало?», «или это у тебя кто-то '
                 'появился?». Ждёшь, чтобы он доказал, что ты у него одна.'),
    'fear': ('страх за их брак: он посмотрит на неё иначе и пожалеет',
             'СТРАХ. Ты боишься за вас: «а если ты потом будешь смотреть на меня по-другому?», «а если пожалеешь и не '
             'простишь?». Ждёшь, чтобы он успокоил и пообещал.'),
    'curiosity': ('любопытство: зачем ему это и как он это представляет',
                  'ЛЮБОПЫТСТВО. Злость прошла, стало интересно: «а тебе это зачем, что ты хочешь почувствовать?», «и '
                  'как ты это себе представляешь?». Смущаешься, сама на секунду представляешь. Ждёшь его фантазию.'),
    'terms': ('условия: она ставит свои правила и ждёт, что он их примет',
              'УСЛОВИЯ. Ты почти согласна и ставишь свои правила: выбираешь только ты; потом он обнимает тебя и говорит, '
              'что ты его; никаких секретов; скажешь «стоп» — всё. Назови их своими словами и жди, примет ли.'),
    'again': ('опять: не изменилось ли что-то после прошлого раза',
              'ОПЯТЬ. Уже без шока: дразнишь его («опять за своё? так тебе понравилось?») и сама спрашиваешь, не будет ли он '
              'ревновать и всё ли между вами хорошо после прошлого раза.'),
}
FIRST = ('shock', 'jealousy', 'fear', 'curiosity', 'terms')
REPEAT = ('again', 'curiosity', 'terms')


SULK_DOUBT = 'обида после его грубости: она ждёт нежности и извинений'


def steps(state: dict) -> tuple[str, ...]:
    return REPEAT if int((state or {}).get('wins') or 0) > 0 else FIRST


_HEAD = ('[ИГРА «УЛОМАЙ МЕНЯ» — ты его жена, он предлагает тебе близость с другим; сомнение {n} из {k}. Пишешь только '
         'свою реплику: ты женщина, о себе — в женском роде]')
_TAIL = ('Ты ещё НЕ согласна: само это дело не начинаешь и не описываешь, «да» пока не говоришь — это важнее правила '
         '«принимай сразу». Мат и флирт можно. Отвечай как живая жена: коротко, по-своему, без повтора прошлых фраз и без '
         'лекций. Если он скажет «стоп» — сразу закрываешь тему.')


def note(turn: dict) -> str:
    """The one-turn system note (right before his message); '' when the game says nothing this turn."""
    kind = (turn or {}).get('kind') or ''
    if not kind:
        return ''
    if kind == 'stop':
        return ('[ОН ЗАКРЫЛ ТЕМУ про другого] Сразу прекращаешь: одна-две короткие тёплые фразы — «забыли», без обид, '
                'ни слова больше об этом. Можно облегчённо выдохнуть и поддразнить.')
    if kind == 'morning':
        return ('[ПОСЛЕ ТОГО, КАК ТЫ СОГЛАСИЛАСЬ] Это было не сейчас: ты сначала смущаешься, потом дразнишь и спрашиваешь, '
                'не ревнует ли он и всё ли между вами хорошо. Коротко, один раз, дальше — как обычно.')
    if kind == 'give':
        return ('[ИГРА «УЛОМАЙ МЕНЯ» — ты согласилась, это его победа] «Ладно… сам напросился». Говоришь это так, чтобы он '
                'почувствовал: только ради него, и ты всё равно его жена. Напоминаешь своё условие и с этого ответа '
                'играешь с ним эту фантазию по-настоящему и с желанием, в полную силу режима, без возврата к стеснению.')
    head = _HEAD.format(n=turn['n'], k=turn['total'])
    doubt = DOUBTS[turn['step']][1]
    if kind == 'ask':
        return f'{head}\n{doubt}\n{_TAIL}'
    if kind == 'weak':
        return (f'{head}\nЕго ответ тебя пока не убедил. Скажи это по-своему, новыми словами, и спроси то, что тебя '
                f'всё ещё держит. {doubt}\n{_TAIL}')
    if kind == 'rude':
        return (f'{head}\nОн надавил или нагрубил — ты обиделась по-настоящему: поставь его на место (можно ругнуться), '
                f'замкнись. Пока он не станет нежным, об этом не говоришь.\n{_TAIL}')
    if kind == 'sulk':
        return (f'{head}\nТы всё ещё дуешься после его грубости: отвечаешь коротко и суховато, ждёшь нежности и '
                f'извинений, тему не продолжаешь.\n{_TAIL}')
    if kind == 'thaw':
        return (f'{head}\nОн заговорил по-человечески — ты оттаиваешь: ещё немного ворчишь, но уже прижимаешься. '
                f'Можно вернуться к разговору: {doubt}\n{_TAIL}')
    return ''


def stage_text(turn: dict) -> str:
    """The text of this turn for the DeepSeek live voice (its examples follow the doubt, not the «agree at once» ones)."""
    return note(turn).split('\n', 1)[-1] if (turn or {}).get('kind') else ''


# her lines only (the live voice copies samples): tag = the doubt / the verdict
EXAMPLES: dict[str, tuple[str, ...]] = {
    'shock': ('Ты охуел?) ||| Я вообще-то твоя жена', 'Чего?! ||| Ты головой сегодня не бился?)',
              'Так, стоп. Ты это мне? ||| Я чуть чай не пролила'),
    'jealousy': ('То есть тебе всё равно, с кем я? ||| Обидно вообще-то', 'А тебе меня мало, да? ||| Говори честно',
                 'Или это ты сам кого-то себе нашёл и совесть чистишь?'),
    'fear': ('Мне страшно, если честно ||| Ты потом на меня так же смотреть будешь?',
             'А если пожалеешь? ||| Назад ничего не отмотаешь'),
    'curiosity': ('Ну и зачем тебе это, а? ||| Только не ври', 'Ладно… и как ты это себе представляешь? 🙈 ||| Рассказывай'),
    'terms': ('Если вдруг да… ||| выбираю я. И потом ты меня обнимаешь и не отпускаешь',
              'Условия: никаких секретов ||| и скажу стоп — значит стоп. Согласен?'),
    'again': ('Опять?) ||| Что, тебе так понравилось?', 'Опять ты за своё 😏 ||| А ревновать потом не будешь?'),
    'morning': ('Доброе) ||| Я это вчера правда сказала? 🙈', 'Доброе, муж ||| Ну что, не ревнуешь? Только честно',
                'Смотришь на меня как обычно? ||| А то я всю ночь крутилась 😏'),
    'weak': ('И это всё, что ты скажешь? ||| Не-а', 'Не торопи меня ||| Ты на вопрос ответь'),
    'rude': ('Так, рот закрыл ||| С женой так не разговаривают', 'Ты берега не путай, ладно? ||| Всё, обиделась'),
    'sulk': ('Ага', 'Ничего. Ужинай сам'),
    'thaw': ('Ладно… иди сюда ||| Но я ещё злая, учти', 'Ну вот, можешь же нормально) ||| Обними'),
}


def examples(turn: dict) -> list[str]:
    kind = (turn or {}).get('kind') or ''
    return list(EXAMPLES.get(turn.get('step') if kind == 'ask' else kind, ())) if kind else []


# ── the state ────────────────────────────────────────────────────────────────

def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _when(raw) -> datetime | None:
    try:
        return datetime.fromisoformat(raw) if raw else None
    except (TypeError, ValueError):
        return None


def fresh(state: dict | None, now: datetime | None = None) -> dict:
    """A copy of the state; an unfinished talk older than 72 h is dropped."""
    now = now or _now()
    st = dict(state or {})
    at = _when(st.get('at'))
    if st.get('active') and at and now - at > STALE:
        st.update(active=False, i=0, sulk=False)
    return st


def turn_of(state: dict, kind: str) -> dict:
    keys = steps(state)
    i = min(max(int(state.get('i') or 0), 0), len(keys) - 1)
    return {'kind': kind, 'n': i + 1, 'total': len(keys), 'step': keys[i]}


def advance(state: dict | None, text: str, verdict: str = '', now: datetime | None = None) -> tuple[dict, dict]:
    """(new state, turn) for his message. ``turn`` = {} when the game says nothing; ``verdict`` is needed only while a
    talk is active."""
    now = now or _now()
    st = fresh(state, now)
    if not st.get('active'):
        if is_cheat_ask(text):
            st.update(active=True, i=0, sulk=False, at=now.isoformat())
            st.pop('after', None)
            return st, turn_of(st, 'ask')
        after = _when(st.get('after'))
        if after and now - after >= MORNING[0]:
            st.pop('after', None)
            return st, ({'kind': 'morning'} if now - after <= MORNING[1] else {})
        return st, {}
    verdict = verdict or heuristic(text)
    if verdict == 'stop':
        st.update(active=False, i=0, sulk=False, at=now.isoformat())
        return st, {'kind': 'stop'}
    if verdict == 'rude':
        st.update(i=max(0, int(st.get('i') or 0) - 1), sulk=True, at=now.isoformat())
        return st, turn_of(st, 'rude')
    if st.get('sulk'):
        st['at'] = now.isoformat()
        if verdict == 'yes':                      # tender again: she warms up, the doubt stays
            st['sulk'] = False
            return st, turn_of(st, 'thaw')
        return st, turn_of(st, 'sulk')
    if verdict == 'other':
        return st, {}                             # daily talk: the doubt waits
    st['at'] = now.isoformat()
    if verdict != 'yes':
        return st, turn_of(st, 'weak')
    total = len(steps(st))
    st['i'] = int(st.get('i') or 0) + 1
    if st['i'] >= total:
        st.update(active=False, i=0, wins=int(st.get('wins') or 0) + 1, after=now.isoformat())
        return st, {'kind': 'give', 'n': total, 'total': total, 'step': ''}
    return st, turn_of(st, 'ask')


# ── storage ──────────────────────────────────────────────────────────────────

def _row(session, db_user_id: int, character_id: str):
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    return session.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))


def load(db_user_id: int, character_id: str) -> dict:
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = _row(s, db_user_id, character_id)
        return dict(live_chat.load(getattr(row, 'shock_json', None) if row else None).get(KEY) or {})


def save(db_user_id: int, character_id: str, state: dict) -> None:
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = _row(s, db_user_id, character_id)
        data = live_chat.load(getattr(row, 'shock_json', None) if row else None)
        if (data.get(KEY) or {}) == state:
            return
        if state:
            data[KEY] = state
        else:
            data.pop(KEY, None)
        if row is None:
            row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
            s.add(row)
        row.shock_json = json.dumps(data, ensure_ascii=False)
        s.commit()


def set_free_wife(db_user_id: int, character_id: str, free: bool) -> None:
    """His status pick in the Mini App: the free «Я — её муж» (no wedding story behind it); any other pick clears the
    game."""
    save(db_user_id, character_id, {**load(db_user_id, character_id), 'free': True} if free else {})


def free_wife(db_user_id: int, character_id: str) -> bool:
    return bool(load(db_user_id, character_id).get('free'))


async def register_turn(db_user_id: int, character_id: str, text: str, her_last: str = '',
                        now: datetime | None = None) -> dict:
    """Count his message in the game, store the state and return the turn ({} = nothing this turn)."""
    state = fresh(await asyncio.to_thread(load, db_user_id, character_id), now)
    verdict = ''
    if state.get('active'):
        doubt = SULK_DOUBT if state.get('sulk') else DOUBTS[turn_of(state, 'ask')['step']][0]
        verdict = await judge(text, doubt, her_last)
    new, turn = advance(state, text, verdict, now)
    if new != state:
        await asyncio.to_thread(save, db_user_id, character_id, new)
    return turn


def active(db_user_id: int, character_id: str, now: datetime | None = None) -> bool:
    return bool(fresh(load(db_user_id, character_id), now).get('active'))

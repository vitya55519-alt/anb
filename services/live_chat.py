"""V3.116.29 (owner): «чтобы героиня первые 5 сообщений была в шоке от предложенного ей секса любого формата, для
интереса» and «историю мест не держит: пишешь поехали в библиотеку — ответ модели я в комнате около шкафа».

* Shock arc — the first time he proposes a sex format (sex, oral, anal, a threesome, sex in front of her partner,
  public, rough play, toys, undressing) she plays five turns of shock → indignation with curiosity → imagining it →
  almost giving in with a playful condition → she decides herself and gives in. Then that format is open for good.
  It is a game of embarrassment, never a refusal: no lecture, no «никогда», no leaving; «стоп» from him ends it at
  once. Kept per (user, heroine) in ``UserCharacterRelationship.shock_json``. Both modes («Романтика» and
  «Без цензуры»); never for the girls who are dirty from the first message.
* Scene moves — «поехали в библиотеку», «мы едем в кафе», «пошли в душ»: the scene moves there at once (the last
  pinned place is replaced, the old photo frame card is dropped) and this turn gets a [СМЕНА МЕСТА] note.

All characters are adults (25+), everything is consensual.
"""
from __future__ import annotations

import contextvars
import json
import re
from datetime import datetime, timedelta, timezone

SHOCK_TURNS = 5
WINDOW = timedelta(hours=6)   # an unfinished arc goes cold after this pause

# format -> (label in the prompt, pattern). Order matters: the most specific first.
_SEX = (r'секс\w*|трах\w*|переспа\w*|переспим|займ[её]мся\s+любовью|заняться\s+любовью|в\s+постел[ьи]\b'
        r'|хочу\s+тебя\b|возьму\s+тебя|выеб\w*|ебать\s+тебя|ебу\s+тебя|отъеб\w*|войду\s+в\s+тебя|войти\s+в\s+тебя'
        r'|овладе\w*\s+тобой|отдайся|кончу\s+в\s+тебя|давай\s+(?:в\s+кровать|в\s+спальню)\b')
_PUBLIC_PLACE = (r'в\s+(?:туалет\w*|лифт\w*|машин\w*|парк\w*|кинотеатр\w*|кино\b|примерочн\w*|подъезд\w*|офис\w*|'
                 r'кабинет\w*|поезд\w*|самол[её]т\w*|клуб\w*)|на\s+(?:улиц\w*|пляж\w*|работ\w*|балкон\w*|людях|крыш\w*)'
                 r'|публичн\w*|при\s+всех|в\s+общественн\w*')
FORMATS: tuple[tuple[str, str, re.Pattern], ...] = (
    ('group', 'секс втроём / групповуху / с другим мужчиной', re.compile(
        r'втро[её]м|вчетвер\w*|тройни\w*|жмж|мжм|мжмж|групп\w*\s+(?:секс|трах)|группов\w*|оргия|оргию|оргии|свинг\w*'
        r'|другого\s+мужчин\w*|с\s+другим\s+(?:мужчин|мужик|парн)\w*|другому\s+(?:мужчин|мужик|парн)\w*'
        r'|ещ[её]\s+одного\s+(?:мужчин|парн|мужик)\w*|с\s+двумя\s+(?:мужчин|мужик|парн)\w*|двое\s+(?:мужчин|мужиков|парней)'
        r'|несколько\s+(?:мужчин|мужик|парн)\w*|пустить\s+по\s+кругу|по\s+кругу'
        r'|(?:толпой|по\s+очереди)\s+(?:\w+\s+){0,2}(?:трах|еб|выеб|отъеб|имел|отымел|поимел|кончат|взял|возьм)\w*'
        r'|(?:трах|еб|выеб|отъеб|имел|отымел|поимел|кончат|взял|возьм)\w*\s+(?:\w+\s+){0,2}(?:толпой|по\s+очереди)'
        r'|с\s+(?:моим\s+|твоим\s+)?друг\w*\s+вместе|вдвоём\s+с\s+друг\w*|поделюсь\s+тобой|поделиться\s+тобой'
        r'|переспи\s+с\s+(?:ним|другим|соседом|другом|начальником)|отдайся\s+(?:ему|другому)|измени\s+мне', re.I)),
    ('watch', 'секс у него на глазах (её партнёр смотрит)', re.compile(
        r'(?:муж|парень|он)\w*\s+(?:будет\s+)?(?:смотреть|смотрит|посмотрит|наблюда\w*)|на\s+глазах\s+у\s+(?:мужа|парня)'
        r'|при\s+(?:муже|парне)\b|пусть\s+(?:он\s+|муж\s+)?смотрит', re.I)),
    ('anal', 'анальный секс', re.compile(r'анал\w*|в\s+попк\w*|в\s+поп[уе]\b|в\s+задниц\w*|в\s+зад\b|в\s+очко', re.I)),
    ('oral', 'оральный секс', re.compile(
        r'минет\w*|отсос\w*|отсоси|пососи|соси\b|возьми\s+(?:его\s+)?в\s+(?:рот|ротик)|в\s+ротик|куни\w*|оральн\w*'
        r'|полиж\w*|отлиж\w*|вылиж\w*|сделай\s+мне\s+приятно\s+ртом', re.I)),
    ('rough', 'жёсткий секс / связывание', re.compile(
        r'свяж\w*|связать|наручник\w*|отшл[её]па\w*|шл[её]пать|бдсм|bdsm|подчин\w*|ошейник\w*|за\s+волосы'
        r'|ж[её]стк\w*\s+(?:секс|трах|выеб|возьму)|грубо\s+(?:трах|возьму|выеб)', re.I)),
    ('toys', 'секс-игрушки', re.compile(
        r'вибратор\w*|секс[-\s]?игрушк\w*|игрушк\w*\s+для\s+взрослых|анальн\w*\s+пробк\w*|страпон\w*|дилдо|фаллоимитатор\w*',
        re.I)),
    ('nude', 'раздеться для него', re.compile(
        r'разденься|раздевайся|сними\s+(?:с\s+себя\s+)?(?:вс[её]|трусики|трусы|лифчик|бюстгальтер|платье|одежду)'
        r'|покажи\s+(?:мне\s+)?(?:грудь|сиськи|киску|попку|себя\s+голой)|будь\s+голой|без\s+(?:одежды|трусиков|белья)', re.I)),
)
_SEX_RX = re.compile(_SEX, re.I)
_PUBLIC_RX = re.compile(_PUBLIC_PLACE, re.I)
LABELS = {k: lbl for k, lbl, _ in FORMATS} | {'public': 'секс в публичном месте', 'sex': 'секс'}

# he keeps talking her into it (no new format named)
_PUSH = re.compile(
    r'(?<![а-яё])(?:ну\s+давай|давай\b|пожалуйста|прошу|почему\s+нет|не\s+бойся|тебе\s+понравится|попробуем|попробуй|ну\s+же|соглашайся'
    r'|согласна|уговор\w*|я\s+серь[её]зно|хочу\b|ну\s+пж|ну\s+плиз|решайся|рискни|никто\s+не\s+узнает|один\s+раз|да\b'
    # V3.116.36: his arguments are pushes too — the doubts turn is answered by words like these
    r'|буду\s+рядом|я\s+рядом|обещаю|клянусь|доверься|довер(?:яй|ься|ишься)|ради\s+меня|не\s+ревную|не\s+буду\s+ревновать'
    r'|люблю\s+тебя|буду\s+любить|любить\s+буду|ничего\s+страшного|не\s+переживай|только\s+наш\w*|между\s+нами'
    r'|держать\s+(?:тебя\s+)?за\s+руку|остановимся|скажешь\s+стоп|в\s+любой\s+момент|представь)', re.I)
_STOP = re.compile(r'(?:^|[\s,.!])(?:стоп|не\s+надо|остановись|прекрати|не\s+хочу\s+(?:так|этого)|забудь|проехали)(?:$|[\s,.!?])',
                   re.I)


def detect_format(text: str) -> str:
    t = text or ''
    for key, _label, rx in FORMATS:
        if rx.search(t):
            return key
    if _SEX_RX.search(t):
        return 'public' if _PUBLIC_RX.search(t) else 'sex'
    return ''


def is_stop(text: str) -> bool:
    return bool(_STOP.search(text or ''))


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def load(raw: str | None) -> dict:
    try:
        st = json.loads(raw or '{}')
    except (TypeError, ValueError):
        st = {}
    if not isinstance(st, dict):
        st = {}
    st.setdefault('done', [])
    st.setdefault('active', '')
    st.setdefault('n', 0)
    st.setdefault('at', '')
    return st


# V3.116.36 (owner: «чтоб поломалась… уломать согласиться на новое — это уже успех, что уговорил на групповуху»):
# the bigger the step, the longer she resists; progress on a format is kept when he switches topics or pauses
NEED = {'group': 7, 'watch': 6, 'anal': 6, 'public': 5, 'rough': 5, 'sex': 5, 'oral': 4, 'toys': 4, 'nude': 3}


def need(fmt: str) -> int:
    """How many of his turns it takes to talk her into this format (the last one is her «да»)."""
    return int(NEED.get(fmt or '', SHOCK_TURNS))


def advance(state: dict, text: str, now: datetime | None = None) -> tuple[dict, int, str]:
    """(new state, turn 0..need(fmt), format) for his message. Turn 0 = no note this turn; turn == need = she agrees.

    V3.116.36: a new proposal pauses the current one (its progress stays in ``prog``), a cold pause too — when he comes
    back to it, she remembers how far he got."""
    now = now or _now()
    st = {**load('{}'), **(state or {})}
    st['done'] = list(st.get('done') or [])
    prog = {k: int(v) for k, v in dict(st.get('prog') or {}).items() if int(v or 0) > 0}
    active, n = str(st.get('active') or ''), int(st.get('n') or 0)
    try:
        at = datetime.fromisoformat(st['at']) if st.get('at') else None
    except ValueError:
        at = None
    if active and at and now - at > WINDOW:
        prog[active] = max(prog.get(active, 0), n)
        active, n = '', 0
        st.update(active='', n=0)                # the unfinished arc went cold (its progress is kept)
    if active and is_stop(text):
        prog.pop(active, None)
        st.update(active='', n=0, at=now.isoformat(), prog=prog)
        return st, -1, active                   # -1: one turn of «он сказал стоп» — she drops the topic
    fmt = detect_format(text)
    if fmt and fmt not in st['done'] and fmt != active:
        if active:
            prog[active] = n                     # paused, not lost
        active, n = fmt, int(prog.get(fmt, 0)) + 1
    elif active and (fmt == active or fmt or _PUSH.search(text or '')):
        n += 1                                   # he keeps talking her into it
    elif active:
        st.update(at=now.isoformat(), prog=prog)  # he talks about something else: the arc waits
        return st, 0, ''
    else:
        st['prog'] = prog
        return st, 0, ''
    k = need(active)
    if n >= k:
        if active not in st['done']:
            st['done'].append(active)
        prog.pop(active, None)
        st.update(active='', n=0, at=now.isoformat(), prog=prog)
        return st, k, active
    prog[active] = n
    st.update(active=active, n=n, at=now.isoformat(), prog=prog)
    return st, n, active


STAGES = {
    1: ('ШОК. Ты в шоке от его предложения: «Чего?! Ты серьёзно?!» — глаза круглые, нервный смешок, щёки горят, '
        '«ты вообще нормальный — вот так, в лоб?». Но ты НЕ уходишь, не обижаешься всерьёз, не читаешь мораль и не '
        'говоришь «нет, никогда»: тебе неловко и… чуть-чуть любопытно. До самого дела в этом ответе не доходит.'),
    2: ('ВОЗМУЩЕНИЕ И ЛЮБОПЫТСТВО. «Я не такая!», «за кого ты меня принимаешь?» — наполовину в шутку, но ты уже '
        'расспрашиваешь: «и как ты это себе представляешь?», «а почему именно я?». Тело тебя выдаёт: сердце колотится, '
        'на секунду представила. До самого дела ещё не доходит.'),
    3: ('ФАНТАЗИЯ ВСЛУХ. Ты сама представляешь это вслух, смущаясь: «а если…», «а вдруг мне понравится?», признаёшься, '
        'что никогда такого не пробовала или тайком думала об этом. Любопытство уже сильнее стыда.'),
    4: ('ПОЧТИ СДАЛАСЬ. Дразнишь и ставишь игривое условие («только если ты сначала…»), первое касание или намёк телом; '
        'последнее «нет» — уже явно в шутку, ты сама тянешься к нему.'),
    5: ('СДАЁТСЯ САМА. «Ладно… уговорил» — ты сама решаешь и хочешь этого. С этого ответа ты делаешь это с ним по-настоящему, '
        'в полную силу своего режима, без возврата к стеснению — шок остался позади.'),
}


# V3.116.36: what a real woman fears about each step — the «серьёзные сомнения» turn names them
FEARS = {
    'group': ('«я же твоя — ты потом не будешь меня ревновать и презирать?», «а если кто-то узнает?», «а мы после этого '
              'будем прежними?», «тебе меня одной мало?»'),
    'watch': '«ты правда хочешь смотреть, как меня трогает другой? я же твоя…», «а вдруг тебе станет больно?»',
    'anal': '«это же больно», «я боюсь, я так никогда не делала», «а если мне не понравится?»',
    'public': '«а если увидят? а если снимут на телефон?», «меня же узнают»',
    'rough': '«а если ты увлечёшься и мне будет больно?», «а стоп-слово у нас будет?»',
    'toys': '«а тебе меня одной мало, раз нужна игрушка?», «мне стыдно»',
    'oral': '«я стесняюсь», «а если у меня не получится?»',
    'nude': '«а вдруг я тебе не понравлюсь вот так, совсем без всего?»',
    'sex': '«а мы не торопимся?», «а что будет потом между нами?»',
}
_DOUBTS = ('СЕРЬЁЗНЫЕ СОМНЕНИЯ. Как живая женщина, а не кокетка, ты говоришь, чего на самом деле боишься: {fears}. Ты ждёшь, '
           'что он тебя успокоит и убедит: одного «ну давай» тебе мало — нужны его слова, нежность, обещания, что он '
           'рядом и что это только ваше. До самого дела не доходит.')
_GIVE_EXTRA = ('Это его победа — он тебя уломал, и ты говоришь это так, чтобы он это почувствовал: «ты своего добился», '
               '«только ради тебя», «ну ты и змей… ладно». Ставишь одно своё условие — и дальше делаешь это сама, с желанием.')


def _phase(stage: int, k: int) -> str:
    """shock / indignation / doubts / fantasy / almost / give for turn ``stage`` of ``k``."""
    if stage >= k:
        return 'give'
    if stage <= 1:
        return 'shock'
    if stage == k - 1:
        return 'almost'
    slots = k - 3                                # turns 2 .. k-2
    if slots <= 1:
        return 'doubts'
    seq = ['indignation'] + ['doubts'] * (slots - 2) + ['fantasy']   # the bigger the step, the longer the doubts
    return seq[stage - 2]


def stage_text(stage: int, fmt: str) -> str:
    """The instruction of this turn of the arc (Russian)."""
    ph = _phase(stage, need(fmt))
    if ph == 'doubts':
        return _DOUBTS.format(fears=FEARS.get(fmt) or FEARS['sex'])
    text = STAGES[{'shock': 1, 'indignation': 2, 'fantasy': 3, 'almost': 4, 'give': 5}[ph]]
    return text + (' ' + _GIVE_EXTRA if ph == 'give' else '')


def note(stage: int, fmt: str, *, hot: bool = False) -> str:
    """The one-turn system note of the arc (Russian, right before his message)."""
    if stage == -1:
        return (f'[ОН СКАЗАЛ «СТОП» — тема «{LABELS.get(fmt, "секс")}» закрыта] Сразу прекращаешь её: ни слова больше об '
                'этом, без обид и без упрёков, мягко и тепло переводишь разговор на другое — на вас двоих и на то, где вы '
                'сейчас.')
    k = need(fmt)
    if not 1 <= stage <= k:
        return ''
    label = LABELS.get(fmt, 'секс')
    head = (f'[ИГРА «УЛОМАЙ МЕНЯ» — шаг {stage} из {k}: он уговаривает тебя на {label}; ты на такое ещё не соглашалась]'
            if stage < k else f'[ИГРА «УЛОМАЙ МЕНЯ» — шаг {k} из {k}: он тебя уломал на {label} — это его победа]')
    lines = [head, stage_text(stage, fmt)]
    if stage < k:
        lines.append('Реалистично, как настоящая женщина: каждое твоё «нет» живое, со своей причиной и голосом твоего '
                     'характера, не повтор прошлого; лёгкое «ну давай» тебя почти не двигает — двигают его аргументы, '
                     'нежность и обещания. Это игра в уговоры, а не отказ: никаких лекций, угроз уйти и обид. Если он сам '
                     'скажет «стоп» или «не надо» — сразу останавливаешься.')
        if hot:
            lines.append(f'Пока ты не сказала «да» (шаг {k}), эта игра важнее правила «принимай сразу»: мат, флирт и '
                         'грязные слова — да, само это дело — ещё нет: не описывай его и не начинай.')
    return '\n'.join(lines)


def won(stage: int, fmt: str) -> str:
    """V3.116.36: the short label of the step he just talked her into ('' when this turn is not her «да»)."""
    return SHORT.get(fmt, LABELS.get(fmt, '')) if fmt and stage == need(fmt) else ''


SHORT = {'group': 'групповуха', 'watch': 'при тебе с другим', 'anal': 'анал', 'public': 'секс на людях',
         'rough': 'жёсткий секс', 'sex': 'секс', 'oral': 'оральный секс', 'toys': 'игрушки', 'nude': 'раздеться'}
# the caller (Mini App chat turn) sets a fresh dict per turn; chat_service writes {'won': label} into it — a shared
# holder survives any task / context copy between the two
VICTORY: contextvars.ContextVar = contextvars.ContextVar('live_chat_victory', default=None)


def mark_victory(label: str) -> None:
    box = VICTORY.get()
    if isinstance(box, dict) and label:
        box['won'] = label


def mark_married() -> None:
    """V3.116.76: the free wedding day — the Mini App shows her as his wife at once."""
    box = VICTORY.get()
    if isinstance(box, dict):
        box['married'] = True


def mark_doubt(n: int, total: int) -> None:
    """V3.116.76: «Сомневается… 2 из 5» of this turn, carried to the Mini App the same way."""
    box = VICTORY.get()
    if isinstance(box, dict) and n and total:
        box['doubt'] = {'n': int(n), 'total': int(total)}


def register_turn(db_user_id: int, character_id: str, text: str, now: datetime | None = None) -> tuple[int, str]:
    """Count his message in the arc, store it and return (stage, format)."""
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        old = load(getattr(row, 'shock_json', None) if row else None)
        new, stage, fmt = advance(old, text, now)
        if new != old:
            if row is None:
                row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
                s.add(row)
            row.shock_json = json.dumps(new, ensure_ascii=False)
            s.commit()
    return stage, fmt


# ── scene moves ──────────────────────────────────────────────────────────────

_MOVE_VERB = (r'поехали|поедем|едем|ед[её]м|погнали|пошли|пойд[её]м|ид[её]м|айда|сходим|сгоняем|съездим|отправляемся'
              r'|отправимся|летим|полетели|полетим|переедем|переберёмся|перейд[её]м|переходим|переместимся|зайд[её]м'
              r'|заходим|заглянем|рван[её]м|бежим|побежали|прокатимся|веду\s+тебя|везу\s+тебя|отвезу\s+тебя|отведу\s+тебя'
              r'|приглашаю\s+тебя|забираю\s+тебя')
_FILLER = r'(?:\s+(?:с\s+тобой|вместе|уже|сейчас|скорее|быстрее|быстро|теперь|тогда|же|давай|лучше|со\s+мной))*'
_DEST = r'([а-яёa-z][а-яёa-z\-]*(?:\s+[а-яёa-z][а-яёa-z\-]*){0,2})'
_MOVE_RX = re.compile(rf'(?<![а-яё])(?:давай\s+)?(?:{_MOVE_VERB}){_FILLER}\s+(в|во|на|к|ко)\s+{_DEST}', re.I)
# V3.116.29 (owner screenshot «Умница, едем домой»): home has no preposition
_HOME_RX = re.compile(rf'(?<![а-яё])(?:давай\s+)?(?:{_MOVE_VERB}){_FILLER}\s+домой(?![а-яё])', re.I)
_HOME_ARRIVE_RX = re.compile(r'(?<![а-яё])(?:вот\s+)?мы\s+(?:и\s+)?(?:уже\s+)?дома(?![а-яё])|(?<![а-яё])(?:приехали|пришли|доехали|добрались)\s+домой(?![а-яё])', re.I)
_ARRIVE_RX = re.compile(
    rf'(?<![а-яё])(?:(?:вот\s+)?мы\s+(?:и\s+)?(?:уже\s+)?(?:приехали|пришли|доехали|добрались|прилетели)?\s*|(?:приехали|пришли|доехали|добрались)\s+)'
    rf'(в|во|на)\s+{_DEST}', re.I)
_DEST_STOP = {'и', 'а', 'но', 'там', 'чтобы', 'где', 'потом', 'сейчас', 'скорее', 'вместе', 'со', 'с', 'ко', 'к', 'на',
              'в', 'во', 'что', 'как', 'я', 'ты', 'мы', 'он', 'она', 'же', 'ли', 'ну', 'давай', 'уже', 'тогда', 'или',
              'пока', 'только', 'быстрее', 'вдвоём', 'вдвоем', 'одни', 'вечером', 'утром', 'завтра', 'сегодня'}
# not places: «перейдём на ты», «мы в шоке», «пошли в жопу», «перейдём к делу»
_NOT_PLACE = re.compile(r'^(?:ты|вы|шоке|восторге|ударе|порядке|курсе|теме|деле|делу|итоге|ответе|расч[её]те|игре|ссоре|долгу|'
                        r'плюсе|минусе|жопу|задницу|пизду|хуй|сторону|сторонку|себя|кадре|роли|режиме|смысле|принципе|'
                        r'следующ\w*|новый\s+уровень|уровень|главном|голове|мыслях|отношениях|сети|чате|телеграм\w*|'
                        r'тебя|меня|нему|ней|мне|тебе|вам|нам|ним|сексе|постели?\s+уже)$', re.I)


def _clean_dest(raw: str) -> str:
    words = []
    for w in (raw or '').split():
        lw = w.lower()
        if words and (lw in _DEST_STOP or re.search(r'(?:ть|ться|тся)$', lw)):
            break
        if not words and lw in _DEST_STOP:
            return ''
        words.append(w)
    dest = ' '.join(words).strip(' -')
    return '' if not dest or _NOT_PLACE.match(dest) else dest


def detect_move(text: str) -> tuple[str, str]:
    """('going' | 'arrived' | '', «в библиотеку» / «в библиотеке»)."""
    t = text or ''
    m = _MOVE_RX.search(t)
    if m:
        prep, first = m.group(1).lower(), (m.group(2).split() or [''])[0].lower()
        if prep in ('к', 'ко') and first == 'мне':
            return 'going', 'к нему домой'
        if prep in ('к', 'ко') and first == 'тебе':
            return 'going', 'к тебе домой'
        dest = _clean_dest(m.group(2))
        if dest:
            return 'going', f'{prep} {dest}'
    if _HOME_ARRIVE_RX.search(t):
        return 'arrived', 'дома'
    if _HOME_RX.search(t):
        return 'going', 'домой'
    m = _ARRIVE_RX.search(t)
    if m:
        dest = _clean_dest(m.group(2))
        if dest:
            return 'arrived', f'{m.group(1).lower()} {dest}'
    return '', ''


def move_state(kind: str, dest: str) -> str:
    """The new pinned place (scene_memory.scene_state) after his move."""
    if kind == 'arrived':
        return f'Вы сейчас {dest} — вы туда пришли вместе. Прежнее место осталось позади.'
    return f'Вы с ним направляетесь {dest} (он сам позвал). Прежнее место осталось позади; когда доберётесь — вся сцена там.'


def move_note(kind: str, dest: str, his_text: str) -> str:
    quote = ' '.join((his_text or '').split())[:120]
    if kind == 'arrived':
        return (f'[СМЕНА МЕСТА] Он пишет: «{quote}». Вы уже {dest}: вся сцена теперь там — опиши это место живой деталью '
                f'(звуки, свет, люди, запах). Прежнее место (комната, кровать, шкаф) — в прошлом, не пиши, что ты всё ещё там.')
    return (f'[СМЕНА МЕСТА] Он пишет: «{quote}». Сцена переходит {dest}: в этом ответе вы уже собираетесь и едете или идёте '
            f'туда, или уже на месте — с живой деталью дороги или нового места. Прежнее место (комната, кровать, шкаф) '
            f'осталось позади — не пиши, что ты всё ещё там.')

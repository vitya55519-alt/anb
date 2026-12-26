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

V3.116.95 (owner: «уломать надо проработать как с живой девушкой»): the arc is no longer a turn counter. Each reply
of his is judged (``judge_reply``): something real moves her one step, a bare «ну давай» does not, rudeness or pressure
moves her back and she sulks until he is tender again. She says yes only because she wants to.

All characters are adults (25+), everything is consensual.
"""
from __future__ import annotations

import asyncio
import contextvars
import json
import logging
import re
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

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
    """How many steps it takes to talk her into this format (the last one is her «да»)."""
    return int(NEED.get(fmt or '', SHOCK_TURNS))


# V3.116.95: warm words that count even without a «ну давай» — the verdict without the model
_TENDER = re.compile(
    r'(?<![а-яё])(?:люблю|нежн\w*|обним\w*|поцелу\w*|рядом|обеща\w*|бережн\w*|клянусь|прости\w*|извини\w*|довер\w*'
    r'|не\s+спеш\w*|не\s+тороп\w*|захочешь|для\s+меня|мне\s+важн\w*|с\s+тобой|только\s+(?:ты|наш\w*))', re.I)


def _verdict(text: str, fmt: str = '') -> str:
    """'yes' | 'weak' | 'rude' | 'stop' | 'other' without the model (it is down, or a test)."""
    from services import wife_game   # wife_game imports this module
    verdict = wife_game.heuristic(text)
    tender = bool(_TENDER.search(text or ''))
    if verdict == 'weak' and tender:
        verdict = 'yes'
    if verdict in ('yes', 'weak') and not (fmt or tender or _PUSH.search(text or '')):
        return 'other'
    return verdict


def advance(state: dict, text: str, now: datetime | None = None, verdict: str = '') -> tuple[dict, int, str]:
    """(new state, step 0..need(fmt), format) for his message. Step 0 = no note this turn; step == need = she agrees.

    ``verdict`` (V3.116.95) is the judge's word on his reply; how she takes it is ``state['kind']``:
    new / back / yes / weak / annoyed / rude / sulk / thaw / wait.
    V3.116.36: a new proposal pauses the current one (its progress stays in ``prog``), a cold pause too — when he comes
    back to it, she remembers how far he got."""
    now = now or _now()
    st = {**load('{}'), **(state or {})}
    st['done'] = list(st.get('done') or [])
    prog = {k: int(v) for k, v in dict(st.get('prog') or {}).items() if int(v or 0) > 0}
    active, n = str(st.get('active') or ''), int(st.get('n') or 0)
    live, sulk, weak = bool(st.get('live')), bool(st.get('sulk')), int(st.get('weak') or 0)
    try:
        at = datetime.fromisoformat(st['at']) if st.get('at') else None
    except ValueError:
        at = None
    st.update(kind='', live=False)
    if active and at and now - at > WINDOW:
        prog[active] = max(prog.get(active, 0), n)
        active, n, live, sulk, weak = '', 0, False, False, 0
        st.update(active='', n=0, sulk=False, weak=0)   # the unfinished arc went cold (its progress is kept)
    if active and is_stop(text):
        prog.pop(active, None)
        st.update(active='', n=0, at=now.isoformat(), prog=prog, sulk=False, weak=0)
        return st, -1, active                   # -1: one turn of «он сказал стоп» — she drops the topic
    fmt = detect_format(text)
    if fmt and fmt not in st['done'] and fmt != active:
        if active:
            prog[active] = n                     # paused, not lost
        # naming it again is not an argument: a paused step resumes where he left it
        kind = 'back' if prog.get(fmt) else 'new'
        active, n, sulk, weak = fmt, max(1, int(prog.get(fmt, 0))), False, 0
    elif active:
        engaged = live or fmt or bool(_PUSH.search(text or ''))
        verdict = (verdict or _verdict(text, fmt)) if engaged else 'other'
        if verdict == 'stop':
            prog.pop(active, None)
            st.update(active='', n=0, at=now.isoformat(), prog=prog, sulk=False, weak=0)
            return st, -1, active
        if verdict == 'rude':
            n, sulk, weak, kind = max(1, n - 1), True, 0, 'rude'
        elif verdict == 'yes':
            weak = 0
            if sulk:
                sulk, kind = False, 'thaw'       # he is forgiven; the next step needs another real word
            else:
                n, kind = n + 1, 'yes'
        elif verdict == 'weak':
            weak += 1
            kind = 'sulk' if sulk else ('annoyed' if weak >= 3 else 'weak')
        else:
            st.update(kind='wait', prog=prog)    # he talks about something else: the arc waits
            return st, 0, ''
    else:
        st['prog'] = prog
        return st, 0, ''
    k = need(active)
    if n >= k:
        if active not in st['done']:
            st['done'].append(active)
        prog.pop(active, None)
        st.update(active='', n=0, at=now.isoformat(), prog=prog, sulk=False, weak=0, kind=kind)
        return st, k, active
    prog[active] = n
    st.update(active=active, n=n, at=now.isoformat(), prog=prog, sulk=sulk, weak=weak, kind=kind, live=True)
    return st, n, active


# ── the judge of his reply (V3.116.95) ──

JUDGE_PURPOSE = 'persuade_judge'
JUDGE_SECONDS = 8.0
_JUDGE = ('Это судья ролевой игры двух взрослых: он уговаривает её ({label}), всё только по её согласию.\n'
          'Её последние слова: «{her}»\nЕго ответ: «{he}»\n'
          'Оцени его ответ ОДНИМ словом, суди щедро: обещание, забота и нежность — это ОТВЕТИЛ, даже если на её вопрос '
          'он прямо не ответил.\n'
          'ОТВЕТИЛ — говорит что-то по существу: отвечает на её сомнение, успокаивает, объясняет, почему хочет, обещает, '
          'извиняется, говорит нежное, удачно шутит или принимает её условия (короткое «да», «согласен» в ответ на условие);\n'
          'СЛАБО — только торопит или повторяет просьбу («ну давай», «пожалуйста»), отмахивается;\n'
          'ГРУБО — давит, оскорбляет, угрожает, ставит ультиматум;\n'
          'СТОП — передумал, просит закрыть тему;\n'
          'ДРУГОЕ — заговорил совсем о другом.\nОдно слово:')


async def judge_reply(text: str, label: str, her_last: str = '') -> str:
    """One verdict of his reply; the obvious cases need no model."""
    from services import wife_game
    if wife_game.is_rude(text):
        return 'rude'
    if is_stop(text):
        return 'stop'
    if wife_game.bare_push(text):
        return 'weak'
    try:
        from services.llm_provider_service import generate_text
        prompt = _JUDGE.format(label=label, her=(her_last or '')[:400], he=(text or '')[:600])
        result = await asyncio.wait_for(
            generate_text([{'role': 'user', 'content': prompt}], max_tokens=40, temperature=0.1, purpose=JUDGE_PURPOSE),
            JUDGE_SECONDS)
        verdict = wife_game.parse_verdict(getattr(result, 'text', ''))
        if verdict:
            return verdict
    except Exception:
        logger.warning('persuade judge failed', exc_info=True)
    return _verdict(text, detect_format(text))


# V3.116.95: what she feels, never a line to say — the quoted sample lines came back word for word
STAGES = {
    1: ('УДИВЛЕНИЕ. Такого ты не ждала: неловкость, смешок или прищур — как именно, решает твой характер. Не уходишь, не '
        'читаешь мораль и не говоришь «никогда»: что-то в этом тебя всё-таки цепляет. До самого дела не доходит.'),
    2: ('ВОЗМУЩЕНИЕ И ЛЮБОПЫТСТВО. Возмущаешься наполовину в шутку, но уже расспрашиваешь: что у него на уме и почему '
        'это именно с тобой. До самого дела ещё не доходит.'),
    3: ('ФАНТАЗИЯ ВСЛУХ. Неожиданно для себя представляешь это вслух и смущаешься: признаёшься в чём-то своём. '
        'Любопытство уже сильнее стыда.'),
    4: ('ПОЧТИ СОГЛАСНА. Дразнишь, ставишь своё игривое условие, сама тянешься ближе; последнее «нет» — уже '
        'наполовину в шутку.'),
    5: ('СОГЛАСНА. Ты решаешь это сама, потому что захотела. С этого ответа ты делаешь это с ним по-настоящему, в полную '
        'силу своего режима, без возврата к стеснению — удивление осталось позади.'),
}


# V3.116.36: what a real woman fears about each step — the «серьёзные сомнения» turn names them
FEARS = {
    'group': ('не будет ли он потом ревновать и смотреть на тебя иначе, хватает ли ему тебя одной, не узнает ли кто-то, '
              'останетесь ли вы прежними'),
    'watch': 'правда ли он хочет видеть тебя с другим и не станет ли ему больно',
    'anal': 'что будет больно, что ты так никогда не делала, что будет, если не понравится',
    'public': 'что увидят, снимут на телефон или узнают тебя',
    'rough': 'что он увлечётся и сделает больно, есть ли у вас стоп-слово',
    'toys': 'что ему мало тебя одной, что тебе неловко',
    'oral': 'что стесняешься, что у тебя не получится',
    'nude': 'что ты ему такой не понравишься',
    'sex': 'не торопитесь ли вы и что будет между вами потом',
}
_DOUBTS = ('СЕРЬЁЗНЫЕ СОМНЕНИЯ. Говоришь, что тебя на самом деле тревожит — одно, своими словами (например: {fears}). '
           'Ждёшь, что он ответит именно на это. До самого дела не доходит.')
_GIVE_EXTRA = ('Это его победа — он тебя уломал, и пусть он это почувствует: назови, что из сказанного им тебя убедило. '
               'Ставишь одно своё условие — и дальше делаешь это сама, с желанием.')
# V3.116.95: how she takes his last reply
REACT = {
    'yes': 'Его слова подействовали: сначала отзовись на то конкретное, что он сейчас написал, и только потом шагни дальше.',
    'back': 'Вы к этому уже подходили: продолжай с того же места, без нового удивления.',
    'weak': ('Он только торопит и ничего не сказал по существу — ты не продвинулась. Скажи это по-своему, с юмором или '
             'прищуром, и дай понять, чего ждёшь от него: внимания, настоящих слов, нежности.'),
    'annoyed': ('Он торопит уже который раз подряд и не слышит тебя — тебе это надоедает, ты слегка остываешь. Скажи об '
                'этом прямо и по-своему: пока он так просит, ничего не будет.'),
    'rude': ('Он нагрубил или давит — тебе неприятно, ты обиделась и отодвинулась. Скажи это прямо, по-своему. Тему не '
             'продолжаешь, пока он не извинится или не станет нежным.'),
    'sulk': 'Ты всё ещё обижена после его грубости: отвечаешь прохладнее и ждёшь тепла, а не повторной просьбы.',
    'thaw': 'Он извинился или стал нежным — ты оттаиваешь, но осторожно: признайся, что задело, и дай ему шанс.',
}
_STAYS = ('weak', 'annoyed', 'rude', 'sulk', 'thaw')   # no new step this turn: the reaction replaces the stage
_NOT_YET = 'Ты ещё НЕ согласна: не раздеваешься, само дело не начинаешь и не описываешь.'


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


def turn_text(stage: int, fmt: str, kind: str = '') -> str:
    """Her state on this turn: the step, or how she takes what he just wrote (V3.116.95)."""
    if stage < need(fmt):
        if kind in _STAYS:   # live run: without the stage text she wrote «я уже разделась и жду» on a bare «ну давай»
            return f'{REACT[kind]} {_NOT_YET}'
        if kind == 'back' and stage <= 1:
            return stage_text(stage, fmt)
    lead = REACT.get(kind, '') if kind in ('yes', 'back') else ''
    return f'{lead} {stage_text(stage, fmt)}'.strip()


def note(stage: int, fmt: str, *, hot: bool = False, kind: str = '') -> str:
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
    lines = [head, turn_text(stage, fmt, kind)]
    if stage < k:
        lines.append('Отвечай как живая женщина, своими словами и голосом своего характера: реагируй на то, что он '
                     'написал, а не по схеме, и не повторяй прошлых фраз и доводов. Это игра в уговоры, а не отказ: '
                     'никаких лекций и угроз уйти. Если он сам скажет «стоп» или «не надо» — сразу останавливаешься.')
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


def _read_state(db_user_id: int, character_id: str) -> dict:
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        return load(getattr(row, 'shock_json', None) if row else None)


def _write_state(db_user_id: int, character_id: str, state: dict) -> None:
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        if row is None:
            row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
            s.add(row)
        row.shock_json = json.dumps(state, ensure_ascii=False)
        s.commit()


def _needs_judge(state: dict, text: str, now: datetime) -> bool:
    """His reply to a running arc: a new proposal, «стоп», a cold arc or another topic need no judge."""
    active = str(state.get('active') or '')
    if not active or is_stop(text):
        return False
    try:
        if state.get('at') and now - datetime.fromisoformat(state['at']) > WINDOW:
            return False
    except (TypeError, ValueError):
        pass
    fmt = detect_format(text)
    if fmt and fmt != active and fmt not in (state.get('done') or []):
        return False
    return bool(state.get('live') or fmt or _PUSH.search(text or ''))


async def register_turn(db_user_id: int, character_id: str, text: str, her_last: str = '',
                        now: datetime | None = None) -> tuple[int, str, str]:
    """Judge his message, store the arc and return (step, format, how she takes it)."""
    now = now or _now()
    old = await asyncio.to_thread(_read_state, db_user_id, character_id)
    verdict = ''
    if _needs_judge(old, text, now):
        verdict = await judge_reply(text, LABELS.get(str(old.get('active')), 'секс'), her_last)
    new, stage, fmt = advance(old, text, now, verdict)
    if new != old:
        await asyncio.to_thread(_write_state, db_user_id, character_id, new)
    return stage, fmt, str(new.get('kind') or '')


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

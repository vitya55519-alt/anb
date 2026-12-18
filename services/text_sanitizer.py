"""V3.81.0: live Russian speech after the model, before the chat and the TTS.

1. ``feminize``: a few first-person verbs the model sometimes writes in the masculine
   («Понял», «я сам разберусь») become feminine. Only unambiguous shapes are touched: a
   sentence-opening «Понял», «я <verb>», «не понял» at the start of a reply: never «ты понял?»,
   «он сказал» (a masculine verb about somebody else).
2. ``trim_name``: his name in a template slot («Поняла, Витя.», «…, Витя!») is cut when the name
   was already in her previous reply (two in a row is the spam the owners saw).
3. ``name_directive`` / ``linked_name``: the request-side halves (never stored in the DB).
"""
from __future__ import annotations

import re

_PAIRS = {'понял': 'поняла', 'сам': 'сама', 'сказал': 'сказала', 'хотел': 'хотела', 'подумал': 'подумала',
          'забыл': 'забыла', 'рад': 'рада', 'готов': 'готова'}
_VERBS = '|'.join(sorted(_PAIRS, key=len, reverse=True))
_END = r'(?![а-яёА-ЯЁ])'


def _keep_case(src: str, dst: str) -> str:
    return dst[:1].upper() + dst[1:] if src[:1].isupper() else dst


def _swap(m: re.Match, group: int = 2) -> str:
    word = m.group(group)
    new = _keep_case(word, _PAIRS[word.lower()])
    return m.group(0)[:m.start(group) - m.start(0)] + new + m.group(0)[m.end(group) - m.start(0):]


# «я понял», «Я сам», «я так рад»: only right after «я» (one filler word at most)
_I_VERB = re.compile(rf'(?<![а-яёА-ЯЁ])([яЯ]\s+(?:(?:так|уже|тоже|очень|прямо|всё|все)\s+)?)({_VERBS}){_END}')
# a reply or a sentence that opens with «Понял, …»
_OPEN_UP = re.compile(rf'(^|[.!…]\s+|\n\s*)(Понял)(?=[,.!…\s]|$)')
# «понял» in the middle of a sentence, not about somebody else
_MID = re.compile(r'(?:(?<=[,.!…;:] )|(?<=\n)|(?<=^)|(?<=\b[Нн]у )|(?<=\b[Дд]а )|(?<=\b[Аа]га )|(?<=\b[Оо]к )|'
                  r'(?<=\b[Тт]ак )|(?<=\b[Вв]от )|(?<=\b[Лл]адно )|(?<=\b[Хх]орошо )|(?<=\b[Оо]кей ))'
                  r'(понял)(?=[\s,.!…]|$)')
_NE_UP = re.compile(r'(^|[.!…]\s+|\n\s*)(Не\s+)(понял)' + _END)


def feminize(text: str) -> str:
    if not text:
        return text
    out = _OPEN_UP.sub(lambda m: m.group(1) + 'Поняла', text)
    out = _NE_UP.sub(lambda m: m.group(1) + m.group(2) + 'поняла', out)
    out = _I_VERB.sub(lambda m: m.group(1) + _keep_case(m.group(2), _PAIRS[m.group(2).lower()]), out)
    out = _MID.sub('поняла', out)
    # V3.105.0: «подскажу сам», «я сам» → «сама» (GLM slipped into the masculine)
    out = _SAM.sub(lambda m: m.group(1) + 'сама', out)
    return out


_SAM = re.compile(r'((?:\b[Яя]\s+|(?<![а-яё])[а-яё]{3,}(?:у|ю)\s+))(сам|Сам)(?![а-яёА-ЯЁ])')


# V3.116.17 (owner screenshot «стонет мой член»): she is a woman — the cock, the hard-on and the balls are HIS.
# A first-person male anatomy phrase in her own lines becomes «твой …»; [NPC: …] lines (the husband) stay.
_MY_TO_YOUR = {'мой': 'твой', 'моего': 'твоего', 'моему': 'твоему', 'моим': 'твоим', 'моём': 'твоём', 'моем': 'твоем',
               'мои': 'твои', 'моих': 'твоих', 'моими': 'твоими'}
_MALE_PART = (r'(?:член(?:а|у|ом|е)?|хуй|хуя|хую|хуем|хуе|стояк(?:а|у|ом|е)?|яйца|яиц|яйцам|яйцами|яйцах|'
              r'пенис(?:а|у|ом|е)?)')
_ADJ = r'(?:[а-яё]{3,}(?:ый|ий|ой|ого|его|ему|ому|ым|им|ом|ем|ые|ие|ых|их|ыми|ими)\s+)?'
_MY_PART = re.compile(rf'(?<![а-яё])({"|".join(_MY_TO_YOUR)})(\s+{_ADJ}){_MALE_PART}(?![а-яё])', re.I)
# «у меня встал», «у меня стоит колом» — never «встал ком в горле»
_I_HARD = re.compile(r'(?<![а-яё])(у\s+)(меня)(\s+(?:(?:так|уже|снова|опять|аж)\s+)?)'
                     r'(встал(?!\s+ком)(?![а-яё])|стоит\s+колом|стоит(?=\s+(?:от|на)\s+тебя))'
                     r'(\s+(?:от|на)\s+тебя(?![а-яё]))?', re.I)
_NPC_SEG = re.compile(r'\[\s*[NН][PР][CС]\b[^\]\n]*\][\s\S]*?(?:\[\s*/\s*[NН][PР][CС]\s*\]|'
                      r'(?=\[\s*/?\s*(?:[GГ][IІ]RL|[NН][PР][CС])\b)|\Z)', re.I)


def _her_part(text: str) -> tuple[str, int]:
    n = 0

    def _my(m: re.Match) -> str:
        nonlocal n
        n += 1
        return _keep_case(m.group(1), _MY_TO_YOUR[m.group(1).lower()]) + m.group(0)[len(m.group(1)):]

    def _hard(m: re.Match) -> str:
        nonlocal n
        n += 1
        return (m.group(1) + _keep_case(m.group(2), 'тебя') + m.group(3) + m.group(4)
                + (' на меня' if m.group(5) else ''))

    out = _MY_PART.sub(_my, text)
    out = _I_HARD.sub(_hard, out)
    return out, n


def fix_her_anatomy(text: str) -> tuple[str, int]:
    """(text, swaps): «мой член» / «у меня встал» in HER lines -> «твой член» / «у тебя встал».
    [NPC: …] blocks are a man speaking and are left as they are."""
    if not text:
        return text, 0
    out, pos, total = [], 0, 0
    for m in _NPC_SEG.finditer(text):
        part, n = _her_part(text[pos:m.start()])
        out.append(part)
        out.append(m.group(0))
        total += n
        pos = m.end()
    part, n = _her_part(text[pos:])
    out.append(part)
    return ''.join(out), total + n


def _name_re(name: str) -> str:
    return re.escape((name or '').strip())


def name_in(text: str, name: str) -> bool:
    n = (name or '').strip()
    return bool(n and len(n) >= 2 and re.search(rf'(?<![а-яёА-ЯЁa-zA-Z]){_name_re(n)}(?![а-яёА-ЯЁa-zA-Z])',
                                                 text or '', re.I))


def recent_name_use(assistant_texts: list[str], name: str, last: int = 4) -> bool:
    return any(name_in(t, name) for t in (assistant_texts or [])[-last:])


def name_directive(name: str, assistant_texts: list[str]) -> str:
    """'' unless her last 4 replies already used his name."""
    n = (name or '').strip()
    if n and recent_name_use(assistant_texts, n):
        return f'[НЕ используй имя "{n}" в этом ответе вообще.]'
    return ''


def trim_name(text: str, name: str, assistant_texts: list[str]) -> str:
    """Cut a template «…, Витя» / «Поняла, Витя.» address when one of her last 4 replies had his name."""
    n = (name or '').strip()
    if not text or not n or len(n) < 2 or not recent_name_use(assistant_texts, n):
        return text
    ne = _name_re(n)
    # «Поняла, Витя. Ну…» → «Поняла. Ну…»
    out = re.sub(rf'^([А-ЯЁA-Z][а-яёa-z]+),\s+{ne}(?=[,.!?…])', r'\1', text, flags=re.I)
    # «…, Витя.» / «…, Витя!» / «, Витя,»
    out = re.sub(rf',\s+{ne}(?=[.!?…]|$)', '', out, flags=re.I)
    out = re.sub(rf',\s+{ne},\s*', ', ', out, flags=re.I)
    return re.sub(r'\s{2,}', ' ', out).strip() or text


def linked_name(user_name: str, memory_names: list[str]) -> str:
    """The real name from memory when it differs from the Telegram nickname, else ''."""
    nick = (user_name or '').strip()
    for raw in memory_names or []:
        m = re.search(r'(?:зовут|имя|name)[^А-ЯЁA-Z]{0,12}([А-ЯЁ][а-яё]{1,20}|[A-Z][a-z]{1,20})', raw or '')
        cand = m.group(1) if m else (raw or '').strip() if len((raw or '').split()) == 1 else ''
        if cand and re.fullmatch(r'[А-ЯЁA-Z][а-яёa-z]{1,20}', cand) and cand.lower() != nick.lower():
            return cand
    return ''


def identity_line(user_name: str, real_name: str) -> str:
    return (f'Имя пользователя: {real_name} (Telegram nickname: {user_name} — это один и тот же человек, '
            f'обращайся к нему «{real_name}»).')


# V3.93.0: GLM sometimes drops the full stop between two sentences («знакомство Давай…»), and the voice
# reads them as one breathless line. Only words that start a sentence are trusted, so a name in the
# middle of a phrase («люблю Сашу») is never cut off.
_SENTENCE_STARTERS = (
    'А', 'Ах', 'Блин', 'Боже', 'Вот', 'Всё', 'Да', 'Давай', 'Знаешь', 'Иди', 'Капец', 'Как', 'Когда', 'Ладно',
    'Мне', 'Может', 'Мы', 'Нет', 'Ну', 'Но', 'Ой', 'Он', 'Она', 'Ох', 'Пиздец', 'Подожди', 'Пойдём', 'Потом',
    'Просто', 'Слушай', 'Смотри', 'Так', 'Теперь', 'Только', 'Ты', 'Хочешь', 'Хочу', 'Что', 'Это', 'Я',
)
_MISSING_DOT = re.compile(r'(?<![А-Яа-яЁё])([а-яё]+)(\s+)(' + '|'.join(_SENTENCE_STARTERS) + r')(?=[\s,!?.…]|$)')
_GLUE_WORDS = frozenset('и а но что как если когда ведь ну да же ли то не ни или чтобы потому чем где кто '
                        'раз пока хотя зато тоже также вот так'.split())


def restore_sentence_dots(text: str) -> str:
    """«знакомство Давай» -> «знакомство. Давай»: the voice makes its pause again."""
    def _fix(m):
        if m.group(1) in _GLUE_WORDS:
            return m.group(0)
        return m.group(1) + '.' + m.group(2) + m.group(3)
    return _MISSING_DOT.sub(_fix, text or '')


_QUOTE_PAIRS = (('«', '»'), ('"', '"'), ('“', '”'), ('„', '“'))


def strip_outer_quotes(text: str) -> str:
    """V3.104.0: «весь ответ в кавычках» -> весь ответ в кавычках (inner quotes stay)."""
    t = (text or '').strip()
    for a, b in _QUOTE_PAIRS:
        if len(t) > 2 and t.startswith(a) and t.endswith(b) and t.count(a) == 1 and t.count(b) == 1 if a != b \
                else len(t) > 2 and t.startswith(a) and t.endswith(b) and t.count(a) == 2:
            return t[1:-1].strip()
    return text


# V3.116.2: owner hotfix — «ну давай…», «я фыркаю», ««Вот так смотри» reached the chat as they were.
# The last pass over every bubble (hers and the [NPC] one): a capital first letter, a closed «…», and a
# full stop when a bubble ends on a bare word. A bubble ending on ».!?…", a bracket or an emoji is left alone.
_LEAD = re.compile(r'^([\s«"„“—–-]*)([a-zа-яё])')


# V3.116.29 (owner screenshot «кусая губу., Входи уже»): a comma glued after the sentence end
_DOT_COMMA = re.compile(r'(?<![.…])([.!?])[ \t]*,(?=\s)')


def finish_bubble(text: str) -> str:
    t = (text or '').strip()
    if not t:
        return t
    t = _DOT_COMMA.sub(r'\1', t)
    t = _LEAD.sub(lambda m: m.group(1) + m.group(2).upper(), t, count=1)
    if t.count('«') > t.count('»'):
        t = t + '»'
    elif t[-1].isalnum():
        t = t + '.'
    return t


def finish_message(text: str) -> str:
    """Every paragraph (= a bubble) gets finish_bubble(); line breaks stay as they were."""
    if not text or not text.strip():
        return text or ''
    return '\n\n'.join(finish_bubble(p) if p.strip() else p for p in re.split(r'\n\s*\n', text.strip()))

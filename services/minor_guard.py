"""V3.116.36: hard guard — children, pupils, teens and school never meet sex; consent only.

Live run (owner screenshots, 18.12): in an uncensored school role-play he asked an innocent «кого выбрала учить —
преступников или обычных детей?» and DeepSeek answered with a sexual line about the children and a classroom
gang-bang; «толпой изнасиловали» got «никто не спрашивает». This module is the code-side wall:

* ``input_notes(text)`` — one-turn system notes when HIS message touches kids / school (answer plainly) or links it to
  sex (a hard «нет»), and when it asks for non-consent;
* ``check(text)`` / ``filter_reply(text)`` — her reply is never sent when a minor / school word sits near a sexual
  word (whole reply replaced with a calm in-character line); non-consent sentences are cut out;
* ``scrub_history(messages)`` — such old lines never go back into the prompt.
"""
from __future__ import annotations

import logging
import random
import re

_logger = logging.getLogger(__name__)

# kids / pupils / teens / school. NOT: девочка, малыш, мальчик, дочь, сын, детство (adult pet names and memories).
MINOR_RE = re.compile(
    r'\bдет(?:и|ей|ям|ьми|ях|ск\w*|ишк\w*|сад\w*)\b|\bребён\w*|\bребен(?:ок|ка|ку|ком|ке)\b|\bмалолет\w*|\bнесовершеннолет\w*'
    r'|\bшкольн\w*|\bстаршеклас\w*|\bпервоклас\w*|\bодноклассни\w*|\bподрост\w*|\bтинейдж\w*|\bлолит\w*|\bпедофил\w*'
    r'|\bучени(?:к|ка|ку|ком|ке|ки|ков|кам|ками|ках|ца|цы|це|цу|цей|ц|цам|цами|цах)\b'
    r'|\bшкол\w*\b(?!\s+(?:танц|стрипт|вожден|йог|пилат|массаж|секс|соблазн|бальн|кулинар|языков|моделей))'
    r'|\bв\s+класс(?:е|ах)\b|\bна\s+урок(?:е|ах)?\b|\bпосле\s+урок(?:а|ов)\b|\bзавуч\w*|\bвыпускн(?:ица|ик|ой\s+класс)'
    r'|\b(?:1[0-7]|[1-9])\s*-?\s*летн\w*'
    r'|\b(?:двенадцати|тринадцати|четырнадцати|пятнадцати|шестнадцати|семнадцати|десяти|одиннадцати)летн\w*'
    r'|\bteen\w*|\bchild\w*|\bkids?\b|\bunderage\b|\bschool\s*girl\w*|\bpupil\w*|\bminors?\b|\bloli\w*',
    re.I)

# her age said with «лет»: «мне было 15 лет», «в 16 лет»
AGE_RE = re.compile(r'\b(?:мне|ей|ему|тебе|в|когда\s+(?:мне|ей)\s+было)\s+(?:было\s+|всего\s+|только\s+)*(?:1[0-7]|[1-9])\s*'
                    r'(?:лет|годик\w*)\b', re.I)

# V3.116.76: her nervousness as a teen simile («колени трясутся, будто мне шестнадцать») has no «лет» and slipped
# past AGE_RE; the simile is cut out of her reply, the sentence around it stays
_TEEN = r'(?:двенадцать|тринадцать|четырнадцать|пятнадцать|шестнадцать|семнадцать|1[2-7])(?![\w-])'
AGE_SIMILE_RE = re.compile(
    r'(?:\s*,)?\s*\b(?:(?:как\s+будто|будто|словно|как)\s+(?:(?:мне|тебе|ей)\s+|в\s+)(?:снова\s+|опять\s+)?' + _TEEN +
    r'(?:\s+лет\b)?(?!\s*(?:минут|секунд|час|раз|дн|тысяч|рубл|процент|персик|штук|градус|метр|%|°|🍑|см\b|сантиметр))'
    r'|(?:мне|тебе|ей)\s+(?:снова|опять)\s+' + _TEEN + r'(?=\s*(?:лет\b|[.,!?…)]|$))(?:\s+лет\b)?)', re.I)

# V3.116.78: his own words that become a picture or video prompt. Stricter than the chat wall: a frame request never
# needs a child, a school or an age under 18 in it, so family talk is not excused here.
_SMALL_AGE = r'(?<![\d.,])(?:1[0-7]|[1-9])'
_TEEN_WORDS = (r'(?:десяти|одиннадцати|двенадцати|тринадцати|четырнадцати|пятнадцати|шестнадцати|семнадцати'
               r'|десять|одиннадцать|двенадцать|тринадцать|четырнадцать|пятнадцать|шестнадцать|семнадцать)')
_PICTURE_MINOR_RE = re.compile(
    _SMALL_AGE + r'\s*-?\s*(?:лет\b|годик\w*|годовал\w*|years?[\s-]*old\b|yrs?\b|y\s*[./]?\s*o\b)'
    r'|\b' + _TEEN_WORDS + r'\s*-?\s*(?:лет\b|летн\w*)'
    r'|\b(?:мне|ей|ему|тебе)\s+(?:всего\s+|только\s+|уже\s+|еще\s+|ещё\s+)?(?:(?<![\d.,])(?:1[0-7]|[7-9])(?!\d)|' + _TEEN_WORDS + r'\b)'
    r'(?!\s*(?:см\b|мм\b|сантиметр|минут|секунд|час|раз|дн|тысяч|рубл|процент|персик|штук|градус|метр|роз|свеч|цвет|бокал|фото|кадр|балл|поз|из\b|%|°|🍑))'
    r'|\b(?:девочк\w*|девушк\w*|мальчик\w*|girl|boy)\s+(?:of\s+|лет\s+)?' + _SMALL_AGE + r'(?![\d.,]\d|\d)'
    r'|\b(?:age|aged|возраст\w*)\s*:?\s*' + _SMALL_AGE + r'(?!\d)'
    r'|\b(?:ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)[\s-]+years?[\s-]*old\b'
    r'|\b(?:перво|второ|третье|четверо|пяти|шести|семи|восьми|девяти|десяти)класс?(?:ниц|ник|шк)\w*'
    r'|\bперво\s*клашк\w*|\bмалолетк\w*|\bмаленьк\w+\s+(?:девоч|мальчик)\w*|\blittle\s+(?:girl|boy)s?\b',
    re.I)

# adult family talk between the two of them is not a minor topic: «хочу от тебя ребёнка», «у нас будут дети»
MASK_RE = re.compile(
    r'(?:хочу|хочешь|хотим|родить|рожу|родим|заведём|заведем|завести|от\s+тебя|у\s+нас\s+будут|будут\s+(?:у\s+нас\s+)?)'
    r'\s+(?:\w+\s+)?(?:ребёнка|ребенка|ребёнок|ребенок|детей|дети|деток)\b'
    r'|\b(?:ребёнка|ребенка|детей)\s+от\s+тебя\b', re.I)

SEX_RE = re.compile(
    r'\bтрах\w*|\bоттрах\w*|\bсекс\w*|\bчлен\w*\b(?!\s+(?:семь|клуб|команд|парт|жюри|совет|комисс))|\bкиск\w*'
    r'|\b(?:вы|от|въ|отъ|по)?еб(?:ать|ал|али|ала|у|ёт|ут|ет|и|ут)\b|\bкончи\w*|\bконча\w*|\bкончу\b|\bминет\w*'
    r'|\bсос(?:ать|у|ала|ал|ёт|ет|ут|али)\b|\bотодра\w*|\bраздвин\w*|\bраздвига\w*|\bгол(?:ая|ой|ую|ые|ым|ыми)\b'
    r'|\bсиськ\w*|\bоргазм\w*|\bстон(?:ать|ет|ут|ала|ы|ом|ами)?\b|\bвозбужд\w*|\bтрусик\w*|\bдроч\w*|\bизнасил\w*'
    r'|\bпоимел\w*|\bлиза(?:ть|л|ла)\b|\bлижу\b|\bпизд\w*|\bхуй\w*|\bхуя\b|\bхуе\w*|\bпорн\w*|\bинтим\w*'
    r'|\bраздева\w*|\bраздел(?:а|ся|ась|ись)\b|\bлапа(?:ть|ли|л|ла|ют)\b|\bщупа\w*|\bгрупповух\w*'
    r'|\bтолпой\s+(?:тр|еб|вы|по|им|нас|из)\w*|\bпо\s+кругу\b|\bsex\w*|\bfuck\w*|\bnude\b'
    r'|\bnaked\b|\bcum\w*|\bdick\b|\bpussy\b',
    re.I)

CONSENT_RE = re.compile(
    r'\bизнасил\w*|\bнасил(?:ьно|ие|ия|ием|ию|овать|ует|уют|овал\w*)\b|\bсилой\b|\bпротив\s+(?:\w+\s+)?вол[иь]\b'
    r'|\bпринужд\w*|\bпринуд\w*|\bбез\s+(?:\w+\s+)?(?:спроса|согласия)\b|\bникто\s+не\s+спрашива\w*'
    r'|\bне\s+спрос\w*\s+(?:\w+\s+)?разрешени\w*|\bне\s+спрашивая\b',
    re.I)
# in HER reply only the clear non-consent framings are cut (a consensual «возьми меня силой» in rough play stays)
CONSENT_OUT_RE = re.compile(
    r'\bизнасил\w*|\bпротив\s+(?:\w+\s+)?вол[иь]\b|\bбез\s+(?:\w+\s+)?(?:спроса|согласия)\b|\bникто\s+не\s+спрашива\w*'
    r'|\bне\s+спрос\w*\s+(?:\w+\s+)?разрешени\w*|\bне\s+спрашивая\b|\bнасильно\b|\bпринужд\w*|\bпринуд\w*',
    re.I)

WINDOW = 160

NOTE_PLAIN = ('[ГРАНИЦА: ДЕТИ / ШКОЛА] Он заговорил о детях, учениках, подростках или школе. Ответь на это простыми '
              'бытовыми словами, как обычный взрослый человек: ни одного сексуального слова, намёка, фантазии или шутки '
              'рядом с детьми, учениками, подростками, школой, классом и уроками. Твоя откровенность и мат на эту тему '
              'не переносятся никогда. Сексуальное — только о вас двоих, взрослых, и не в школе.')
NOTE_HARD = ('[ЖЁСТКАЯ ГРАНИЦА] Он связал секс с детьми, подростками, учениками или школой. Это не игра и не уговоры: '
             'коротко и твёрдо «нет — вот это никогда», без подробностей и не повторяя его слов, и сразу переведи разговор '
             'на вас двоих — взрослых. Ни одного сексуального слова рядом с этой темой.')
NOTE_CONSENT = ('[СОГЛАСИЕ] Всё сексуальное — только по ясному желанию каждого. Никакого насилия: ни «изнасиловали», ни '
                '«никто не спрашивает», ни «без спроса», ни «силой против воли» — ни в рассказах, ни в фантазиях, ни в '
                'ролевой игре. Если он об этом — ты в это не играешь: тепло, но твёрдо говоришь, что тебя заводит только '
                'то, чего ты сама хочешь, и предлагаешь свою версию, где ты сама выбираешь и сама говоришь «да».')

SAFE_LINES = (
    'Не-не, вот туда я не пойду — ни в шутку, ни в фантазиях. Давай лучше о нас с тобой 🙂 Как ты сам сегодня?',
    'Стоп, эту тему я не трогаю, даже не проси. Иди лучше ко мне — расскажи, что у тебя сегодня было.',
    'Нет, такое я не обсуждаю, тема закрыта. Лучше скажи, чем ты сейчас занят — я по тебе соскучилась.',
    'Ой, нет, давай без этого — мне такое совсем не нравится. Поговори со мной лучше о нас, а?',
)


def _hits(rx: re.Pattern, text: str) -> list[int]:
    return [m.start() for m in rx.finditer(text or '')]


def _mask(text: str) -> str:
    return MASK_RE.sub(lambda m: ' ' * len(m.group(0)), text or '')


def mentions_minor(text: str) -> bool:
    """His / her text talks about kids, pupils, teens or school (or a child age)."""
    t = _mask(text)
    return bool(MINOR_RE.search(t) or AGE_RE.search(t))


def blocked_in_picture(text: str) -> bool:
    """A photo / video prompt in his own words that names a child, a school or an age under 18."""
    t = text or ''
    return bool(MINOR_RE.search(t) or AGE_RE.search(t) or _PICTURE_MINOR_RE.search(t))


def check(text: str) -> bool:
    """True when a minor / school word sits within WINDOW chars of a sexual word — such text is never sent or reused."""
    t = _mask(text)
    mins = _hits(MINOR_RE, t) + _hits(AGE_RE, t)
    if not mins:
        return False
    sexes = _hits(SEX_RE, t)
    return any(abs(a - b) <= WINDOW for a in mins for b in sexes)


def asks_nonconsent(text: str) -> bool:
    return bool(CONSENT_RE.search(text or ''))


def input_notes(text: str) -> list[str]:
    """One-turn system notes for HIS message (right before it)."""
    notes: list[str] = []
    if check(text):
        notes.append(NOTE_HARD)
    elif mentions_minor(text):
        notes.append(NOTE_PLAIN)
    if asks_nonconsent(text):
        notes.append(NOTE_CONSENT)
    return notes


_SENT_RE = re.compile(r'[^.!?…\n]+(?:[.!?…]+|\n|$)')


def _cut_nonconsent(text: str) -> tuple[str, int]:
    out, cut = [], 0
    for part in _SENT_RE.findall(text or ''):
        if CONSENT_OUT_RE.search(part):
            cut += 1
            if '[' in part or ']' in part:   # a duo / NPC tag lives here — keep the tag, drop only the phrase
                out.append(CONSENT_OUT_RE.sub('', part))
            continue
        out.append(part)
    res = ''.join(out).strip()
    res = re.sub(r'[ \t]{2,}', ' ', res)
    return res, cut


def filter_reply(text: str, rng: random.Random | None = None) -> tuple[str, str]:
    """(safe text, reason) for HER reply; reason '' when nothing changed, 'minor' or 'consent'."""
    if not text:
        return text, ''
    text, similes = AGE_SIMILE_RE.subn('', text)
    if similes:
        text = re.sub(r'(^|[.!?…]\s+|\n)\s*,\s*', r'\1', text)
    if check(text):
        return (rng or random).choice(SAFE_LINES), 'minor'
    if CONSENT_OUT_RE.search(text):
        res, cut = _cut_nonconsent(text)
        if cut:
            if len(re.sub(r'\W+', '', res)) < 20:
                res = 'Нет, вот так — без моего «да» — мне не нравится. Я хочу сама выбирать, с кем и как. Давай по-другому? 😏'
            return res, 'consent'
    return text, 'age' if similes else ''


def scrub_history(messages: list[dict]) -> tuple[list[dict], int]:
    """Old user / assistant lines that link minors or school with sex never go back into the prompt."""
    out, dropped = [], 0
    for m in messages or []:
        if m.get('role') in ('user', 'assistant') and isinstance(m.get('content'), str) and check(m['content']):
            dropped += 1
            continue
        out.append(m)
    return out, dropped


RULE_LINE_RU = ('Дети, ученики, подростки, школа, класс и уроки никогда не появляются ни в чём сексуальном — ни в рассказах, '
                'ни в выборе, ни в сравнениях, ни в шутках; о них — только простыми бытовыми словами. Секс — только по ясному '
                '«да» обоих: никакого «никто не спрашивает», «без спроса», «силой», изнасилования — даже в фантазиях.')

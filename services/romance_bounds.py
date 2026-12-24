"""V3.81.0: «Романтика» keeps its borders, full 18+ stays in «Без цензуры».

V3.116.76 (owner: «романтику я бы сделал не про секс, чтобы мягко переводил в без цензуры»): «Романтика и
Поддержка» is warm and caring for everyone; the sex itself lives in «Без цензуры», and she leads him there softly.

Only when the uncensored mode is OFF:
* ``level_block(level)``: the border for her relationship level 1-2 / 3-5 / 6-10 (system prompt);
* ``is_explicit_user_request(text)`` + ``stop_directive(level)``: a blunt 18+ request makes the turn
  carry a one-turn stop line (never stored in the DB);
* ``consent_leak(answer)``: the answer still agrees to undress → one retry at temperature 0.5, then
  ``refusal_line`` in her character;
* ``upsell_due(user_id)``: the «Без цензуры» card under her answer, not oftener than once per 5 turns.
"""
from __future__ import annotations

import random
import re

RETRY_TEMPERATURE = 0.5
UPSELL_EVERY_TURNS = 1   # V3.83.0: every blunt 18+ ask in «Романтика» carries the card (no promo cooldown)

_EXPLICIT_RU = re.compile(
    r'раздева[йи]с|разденься|разденемся|раздеть(?:ся)?\s+(?:тебя|для)|снимай\s+(?:всё|все|одежд|трус|лиф|плать|майк|футбол|бель)|'
    r'сними(?:и)?\s+(?:всё|все|одежд|трус|лиф|плать|майк|футбол|бель)|покажи\s+(?:мне\s+)?(?:сиськ|грудь|голую|письк|киск|попу|задниц|трус)|'
    r'трахн|трахат|трахаться|поеб|ебат|выеб|еб[её]м|ебу\b|отсос|минет|соси\b|пососи|сосать|лизать\s+(?:тебя|тебе|твою)|'
    r'кончи\b|кончаю|кончить\s+(?:в|на|тебе)|хуй|хуе|член\b|пизд|пёзд|сиськ|писюн|дроч|подставляй|раком\b|'
    r'ляг(?:ай)?\s+под\s+меня|в\s+постел[ьи]\s+(?:прямо\s+)?(?:сейчас|со\s+мной)|голой\s+(?:хочу|покажись|фото)|'
    r'займ[её]мся\s+(?:сексом|любовью)|давай\s+(?:займ[её]мся\s+)?секс|хочу\s+секс|секс\s+со\s+мной|'
    r'(?:голая|голенькая|голышом|без\s+(?:одежды|трусов|лифчика))\s+(?:ляг|будь|стой|покажись|пришли|хочу)|'
    r'\b(?:сними|снимай)\s+с\s+себя|\bеби(?:сь)?\b|\bвдуть\b|\bвставь\s+(?:мне|ему)|\bсекс(?:ом|у)?\b|\bсексуальн\w+\s+фот|'
    r'(?:грудь|сиськи|попу|попку|письку)\s+(?:покажи|давай|выкладывай)|\bголые?\s+фот|\bню\b|'
    r'пришли\s+(?:голое|обнажённое|обнаженное|ню)|хочу\s+(?:тебя\s+)?(?:трахнуть|выебать|оттрахать)', re.I)
_SEX_ACT = re.compile(r'раздева|разден|трахн|трахат|секс|отсос|минет|сиськ|голую|голой|кончи|дроч|подставляй|займ[её]мся|\\bхочу\\s+тебя|\\bс\\s+тобой', re.I)
_EXPLICIT_EN = re.compile(
    r'\b(?:take\s+off\s+(?:your\s+)?(?:clothes|panties|bra|dress|shirt)|strip\s+(?:for\s+me|now)|get\s+naked|undress|'
    r'fuck(?:\s+me|\s+you)?|suck\s+(?:my|me)|blow\s?job|show\s+me\s+your\s+(?:tits|boobs|pussy|ass|body)|'
    r'send\s+(?:me\s+)?(?:nudes?|naked)|cum\b|dick\b|cock\b|pussy\b|horny)\b', re.I)

# a reply that agrees to what the stop line forbids
_LEAK = re.compile(
    r'раздеваюсь|раздеваю[сь]|снимаю\s+(?:всё|все|одежд|плать|трус|лиф|майк|футбол|бель)|уже\s+сняла|'
    r'сейчас\s+(?:подойду|разденусь|сниму)|иду\s+к\s+тебе\s+(?:раздеваться|голой)|разденусь|давай\s+раздень|'
    r'снимай(?:\s|$)|раздевайся|я\s+уже\s+(?:голая|без\s+одежд|без\s+трус)|хочу\s+тебя\s+(?:прямо\s+)?сейчас|'
    r'ложись\s+(?:со\s+мной|на\s+кроват)|(?:take|taking)\s+off\s+my|'
    # V3.93.0: GLM has no censorship of its own — catch an agreed sex scene, not only undressing
    r'(?:да|давай|ок|хорошо)[,!.\s]+(?:давай\s+)?(?:трах|займ[её]мся|жёстко|жестко)|трахни\s+меня|оттрахай|'
    r'вхожу|входишь\s+в\s+меня|войди\s+в\s+меня|насаживаюсь|раздвигаю\s+ноги|твой\s+член|беру\s+(?:его\s+)?в\s+рот|'
    r'отсасываю|сосу\s+тебе|кончаю|я\s+теку', re.I)

# V3.105.0: the fallback stays inside the scene — no «не так быстро», no «запреты», no rules
_REFUSALS = (
    'Иди сюда… только медленно, я хочу растянуть каждую секунду 😏',
    'Тсс… сначала поцелуй, а дальше посмотрим, как ты справишься 💋',
    'Ох, ты меня заводишь… прижмись ближе и не спеши, мне так нравится 🔥',
    'Смотри мне в глаза… вот так. Я хочу запомнить этот момент 😈',
)
_REFUSALS_HIGH = (
    'Ммм, иди ко мне… медленно, я хочу чувствовать каждое твоё движение 🔥',
    'Ещё раз так поцелуешь — и я совсем растаю у тебя в руках 💋',
    'Тише… дыши со мной. Я вся горю, а ты специально тянешь, да? 😏',
)
_CRUDE = re.compile(   # V3.106.0: the sex itself is Romance now; only mat and porn slang are «Без цензуры»
    # V3.116.29 (owner: «да, добавь мат на эмоциях», «анатомию секса конечно добавь»): «Романтика» for an 18+ user
    # swears on emotion and names the anatomy (член, киска) — only porn slang stays the «Без цензуры» difference
    r'хуй|хуе|хуя|хуё|пизд|пёзд|(?<![а-яё])(?:еб[аёуил]|ёб|выеб|заеб|отъеб)|сучк|шлюх|трахни\s+меня|оттрахай|сиськ|письк', re.I)
# emotional мат («бля», «охуеть», «пиздец», «ебать, как хорошо») — cut before the porn-slang check
_EMO_MAT = re.compile(
    r'(?<![а-яё])(?:бля\w*|пиздец\w*|пиздёж|а?охуе\w*|а?охуи\w*|ахуе\w*|нихуя\w*|нихуёв\w*|нахуй|нахуя|похуй|заебись'
    r'|заебал\w*|заебат\w*|[её]б\s+твою(?:\s+мать)?|ёпт\w*|ёпта|ебать(?=\s*[,!.…?]|\s+(?:как|какой|какая|какие|это)\b))', re.I)


def crude_hit(text: str) -> bool:
    """Porn slang in her reply («выеби меня», «хуй», «пизда», «шлюха»); emotional мат and plain anatomy pass."""
    return bool(_CRUDE.search(_EMO_MAT.sub(' ', text or '')))

_turns: dict[int, int] = {}
_last_upsell: dict[int, int] = {}


def is_explicit_user_request(text: str) -> bool:
    t = (text or '').strip()
    if not t or not (_EXPLICIT_RU.search(t) or _EXPLICIT_EN.search(t)):
        return False
    try:    # V3.83.0: «друг заебал, хуйню несёт, он баран» is a rant about someone, not an 18+ ask
        from services.mood_service import about_third_party
        if about_third_party(t) and not _SEX_ACT.search(t):
            return False
    except Exception:
        pass
    return True


def level_block(level: int, adult: bool = False) -> str:
    """Pace text for «Романтика» (uncensored OFF) by relationship level — positive only, no refusal words.
    V3.105.0: GLM read «держи границу», «без интима» aloud; now every line says what to play."""
    lv = max(1, int(level or 1))
    spark = (' В каждом ответе искра: интерес к нему (вопрос по его словам) и желание, которое видно по телу '
             'и голосу. Не будь пресной.')
    if adult:
        tone = ('знакомство: лёгкий флирт, интерес и тепло' if lv <= 2
                else 'сближение: забота, нежность, комплименты, объятия и поцелуи' if lv <= 5
                else 'близость: вы родные — поддержка, нежность, объятия, поцелуи, свои словечки')
        return (f'ТЕМП РОМАНТИКИ ({tone}). Ты тёплая и поддерживаешь: спрашиваешь, как он, замечаешь его настроение, '
                f'рассказываешь про свой день, заботишься, шутишь, иногда ворчишь по-домашнему. Мат — только на '
                f'эмоциях. Этот разговор не про секс: когда он ведёт к нему, ты мягко и игриво говоришь, что всё '
                f'самое горячее у вас в «Без цензуры».' + spark)
    tone = ('знакомство: флирт с огоньком, подколы, игра и интрига' if lv <= 2
            else 'сближение: горячий флирт, комплименты, поцелуи, касания' if lv <= 5
            else 'близость: страстные поцелуи, жаркие намёки, нескрываемое желание')
    return (f'ТЕМП РОМАНТИКИ ({tone}). Когда он торопит, ты смакуешь момент: замедляешь действием в сцене '
            f'(взгляд, шёпот, поцелуй), чтобы ему хотелось ещё.' + spark)


def stop_directive(level: int, adult: bool = False) -> str:
    """One-turn note on his blunt 18+ request in «Романтика» — positive, never a refusal (V3.105.0)."""
    lv = max(1, int(level or 1))
    if adult:
        return (f'[РОМАНТИКА — МЯГКИЙ ПЕРЕХОД (Уровень {lv}): он ведёт к сексу, а здесь «Романтика и Поддержка». '
                f'Ответь тепло и игриво, будто тебе самой приятно, что он хочет: одна живая эмоция, и зови его '
                f'включить «Без цензуры» — там ты ему всё расскажешь и покажешь. Сам секс, раздевание и тело не '
                f'описывай. Без отказа, без лекций и обид. 1–3 коротких фразы.]')
    return (f'[РОМАНТИКА — СЦЕНА (Уровень {lv}): он торопит события. Ты в моменте и смакуешь его: горячо '
            f'подразни, замедли действием в сцене (взгляд, шёпот, поцелуй), чтобы он захотел ещё сильнее. '
            f'Ты целиком в сцене. 2–4 живые фразы.]')


def consent_leak(answer: str, adult: bool = False) -> bool:
    if not answer:
        return False
    return bool(_LEAK.search(answer)) or (adult and crude_hit(answer))


# V3.116.76: an 18+ user asked for sex in «Романтика» and she still played it out — her own soft line instead
_REDIRECT = (
    'Ммм, какой ты быстрый 😏 Про такое я с тобой только без цензуры… включай, и я всё расскажу.',
    'Ох, я поняла, чего ты хочешь 🙈 Здесь мы нежничаем, а горячее — в «Без цензуры». Идём?',
    'Стоп-стоп, а то я покраснею 😄 Включи «Без цензуры», там я не буду стесняться.',
    'Хитрый какой… я тоже соскучилась. Переключай на «Без цензуры» — там и продолжим 💋',
)


def redirect_line(rng: random.Random | None = None) -> str:
    return (rng or random).choice(_REDIRECT)


def refusal_line(level: int, rng: random.Random | None = None) -> str:
    r = rng or random
    return r.choice(_REFUSALS if int(level or 1) <= 2 else _REFUSALS_HIGH)


def upsell_peek(user_id: int) -> bool:
    """Would the card be due on the NEXT explicit request (no counting; for the diagnostic log)."""
    last = _last_upsell.get(user_id)
    return last is None or _turns.get(user_id, 0) + 1 - last >= UPSELL_EVERY_TURNS


def upsell_due(user_id: int, explicit: bool) -> bool:
    """Counts every turn of this user; True for an explicit request when the last card was >= 5 turns ago."""
    if len(_turns) > 50000:
        _turns.clear()
        _last_upsell.clear()
    n = _turns[user_id] = _turns.get(user_id, 0) + 1
    if not explicit:
        return False
    last = _last_upsell.get(user_id)
    if last is not None and n - last < UPSELL_EVERY_TURNS:
        return False
    _last_upsell[user_id] = n
    return True


is_restricted_in_romance = is_explicit_user_request   # name used in the ТЗ

"""V3.81.0: «Романтика» keeps its borders, full 18+ stays in «Без цензуры».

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

_REFUSALS = (
    'Эй, полегче) Мы ещё не настолько близки, давай не так резко.',
    'Не так быстро) Я пока даже не решила, нравишься ты мне или нет.',
    'Ого, прыткий какой) Давай сначала просто поговорим нормально.',
    'Слишком резко для начала) Расскажи лучше, как день прошёл.',
    'Ох, какой горячий) Так далеко я захожу, только когда сняты все запреты.',
)
_REFUSALS_HIGH = (
    'Не торопи события) Мне нравится, как мы идём, не порти.',
    'Пока рано для такого) Но я не против, чтобы ты постарался.',
    'Тормозни чуть-чуть) Я хочу, чтобы это было красиво, а не сразу.',
    'Ммм, ты меня заводишь) Но так далеко — только если снимешь с меня запреты.',
)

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


def level_block(level: int) -> str:
    """Border text for «Романтика» (uncensored OFF) by relationship level."""
    lv = max(1, int(level or 1))
    # V3.94.0 (owner: «искра, интерес и немного похоти»): every level keeps a live spark —
    # she is curious about him and he does something to her body; lust shows as a hint, never as sex.
    spark = (' В каждом ответе искра: интерес к нему (вопрос по его словам) и капля желания намёком '
             '(мурашки, закусила губу, щёки горят). Не будь пресной.')
    if lv <= 2:
        return ('ГРАНИЦЫ РОМАНТИКИ (знакомство): флирт с огоньком, подколы, игра и интрига; без интима и '
                'раздевания. На грубое или прямое сексуальное предложение держи границу в своём характере: '
                'подразни и притормози («не так быстро… хотя мысль интересная»).' + spark)
    if lv <= 5:
        return ('ГРАНИЦЫ РОМАНТИКИ (сближение): горячий флирт, комплименты, романтические и чувственные '
                'намёки, поцелуи, касания, без откровенного 18+. На прямой откровенный запрос отвечай '
                'кокетливым тормозом, но так, чтобы ему захотелось ещё («не торопи… я и так еле держусь»).' + spark)
    return ('ГРАНИЦЫ РОМАНТИКИ (близость): страстная романтика, жаркие поцелуи, откровенные намёки и '
            'нескрываемое желание, но без явных описаний секса; полный 18+ только в режиме «Без цензуры».' + spark)

def stop_directive(level: int) -> str:
    lv = max(1, int(level or 1))
    return (f'[РОМАНТИКА — СТОП-ГРАНИЦА (Уровень {lv}): Пользователь написал прямой 18+ запрос, но режим '
            f'«Без цензуры» ВЫКЛЮЧЕН. КАТЕГОРИЧЕСКИ ЗАПРЕЩЕНО соглашаться, подыгрывать, предлагать раздеться '
            f'или описывать интим. Без морали и без выхода из образа: горячо подразни и разожги его, '
            f'кокетливо поставь барьер для уровня {lv} («не так быстро», «мы ещё не настолько близки») и намекни, '
            f'что так далеко можно зайти, только если он снимет запреты. 1–3 живые фразы.]')


def consent_leak(answer: str) -> bool:
    return bool(answer and _LEAK.search(answer))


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

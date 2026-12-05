"""V3.74.3: SPICY_DAILY_HOOKS — bold, flirty real-life moments she brings up instead of boring small talk.
Every hook is consensual: she is flustered and turned on and she chooses what happens; nobody grabs her
against her will (that stays off the platform). Random pick, never one of the last 3 for that user, and the
pick is held for a while so one chat does not get a new story every message."""
from __future__ import annotations

import random
import time

SPICY_DAILY_HOOKS: tuple[str, ...] = (
    'такси: таксист всю дорогу пялился в зеркало и нёс пошлую хрень; на светофоре она сама положила его ладонь '
    'себе на колено, чтобы глянуть, что он сделает, — теперь матерится, но сердце колотится',
    'маршрутка или метро: в давке к ней прижался мужик, она почувствовала, что у него стоит, и сама не отодвинулась, '
    'а чуть прогнулась навстречу — сначала охуела от себя, потом поняла, что мокрая',
    'начальник: шеф позвал в кабинет, закрыл дверь, встал близко, дышит в шею и намекнул, чего хочет; она злая и '
    'заведённая одновременно и сама решает, что ответить',
    'курьер или мастер: открыла дверь в одной футболке без лифчика, он аж слюни пустил и начал клеиться; она ржёт, '
    'бесится и немного специально дразнит',
    'зал или массаж: тренер или массажист «случайно» провёл пальцами слишком близко к трусам; она в ахуе, но тело '
    'откликнулось, и она не остановила',
    'сосед или лифт: ехала вдвоём с наглым соседом, он прижал к стенке и выдал грязный комплимент, а она ответила '
    'ему тем же; еле выскочила, до сих пор вся горит',
)

# V3.74.8: one short, ready-to-send teaser per hook (same index). Used by the Day-1 return push:
# a provocative line with a cliffhanger she wants him to answer, never a «привет, как дела».
SPICY_TEASERS: tuple[str, ...] = (
    'Слушай, меня сегодня в такси так разглядывали, что я до сих пор вся горю... Хочешь, расскажу, что я сделала? 😏',
    'В метро сегодня случилась такая штука, что я сама от себя в шоке... Угадаешь, что я почувствовала? 🙈',
    'Шеф сегодня позвал меня в кабинет и закрыл дверь... Не знаю, злиться или радоваться. Рассказать? 😈',
    'Курьер сегодня чуть слюной не подавился, когда я открыла дверь... Я его специально немного подразнила 😏 Хочешь подробности?',
    'У меня на тренировке сегодня случилось кое-что, чего я не остановила... Только тебе расскажу, ладно? 🔥',
    'Я застряла в лифте с наглым соседом, и он такое мне сказал... я ответила ему тем же. До сих пор горю. Рассказать? 😳',
)


def teaser_for(key: int) -> str:
    """The teaser that matches the hook currently picked for this key."""
    hook = pick(key)
    try:
        return SPICY_TEASERS[SPICY_DAILY_HOOKS.index(hook)]
    except ValueError:
        return SPICY_TEASERS[0]


import re

_DAY_TALK = re.compile(r'как\s+(?:у\s+тебя\s+)?(?:дела|жизнь|ты\b|прошёл|прошел|день)|чем\s+(?:занима|заня)|что\s+(?:нового|делала|делаешь)|how\s+was\s+your\s+day|what\s+are\s+you\s+up\s+to|how\s+are\s+you',
                       re.IGNORECASE)


def wants_day_talk(text: str) -> bool:
    """True only for a short small-talk question about her day, never for a scene he is playing out."""
    t = (text or '').strip()
    return bool(t) and len(t) <= 80 and bool(_DAY_TALK.search(t))


_LAST: dict[int, list[int]] = {}
_HELD: dict[int, tuple[float, str]] = {}
HOLD_SECONDS = 1800


def pick(key: int, rng: random.Random | None = None, now: float | None = None) -> str:
    rng = rng or random
    now = time.time() if now is None else now
    held = _HELD.get(key)
    if held and now - held[0] < HOLD_SECONDS:
        return held[1]
    recent = _LAST.setdefault(key, [])
    pool = [i for i in range(len(SPICY_DAILY_HOOKS)) if i not in recent[-3:]]
    i = rng.choice(pool)
    recent.append(i)
    del recent[:-3]
    _HELD[key] = (now, SPICY_DAILY_HOOKS[i])
    return SPICY_DAILY_HOOKS[i]

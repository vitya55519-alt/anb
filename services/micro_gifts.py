"""V3.72.8: micro-gifts (named gifts_service in the TZ; that name is the Stars gift shop already). Five gifts, 30-150 peaches, each moves her mood.

V3.73.3: her answer is a live dialogue turn (the gift lands in the history as a
user-side event); the fixed REPLIES line per archetype is only the fallback when
the model fails. The charge is bought-peaches only; admin sends free.
"""
from __future__ import annotations

import random

from services import mood_service as mood

GIFTS = {
    'coffee':   {'emoji': '☕', 'title': 'Кофе и десерт', 'peaches': 30, 'delta': 2},
    'bouquet':  {'emoji': '💐', 'title': 'Букет цветов', 'peaches': 50, 'delta': 5, 'reconcile': True, 'min_up': 2},
    'wine':     {'emoji': '🍷', 'title': 'Бокал вина и свечи', 'peaches': 75, 'delta': 4},
    'berries':  {'emoji': '🍓', 'title': 'Клубника и игристое', 'peaches': 100, 'delta': 6, 'push_aroused': True},
    'jewelry':  {'emoji': '💎', 'title': 'Украшение', 'peaches': 150, 'delta': 10, 'set_score': 10, 'level_bonus': 6.0},
}
# V3.75.2: the same gifts, dressed for a «Мой мир» world (the modern coffee and sparkling are hidden there).
WORLD_GIFTS = {
    'w_wine':    {'emoji': '🍷', 'title': 'Кубок вина', 'peaches': 50, 'delta': 4, 'alias': 'wine'},
    'w_flowers': {'emoji': '💐', 'title': 'Полевые цветы', 'peaches': 30, 'delta': 5, 'reconcile': True, 'min_up': 2, 'alias': 'bouquet'},
    'w_jewel':   {'emoji': '💍', 'title': 'Золотое украшение', 'peaches': 150, 'delta': 10, 'set_score': 10, 'level_bonus': 6.0, 'alias': 'jewelry'},
    'w_scarf':   {'emoji': '🧣', 'title': 'Шёлковый платок', 'peaches': 75, 'delta': 5, 'alias': 'berries'},
}
GIFTS.update(WORLD_GIFTS)
RECONCILE_GIFT = 'bouquet'
RECONCILE_PEACHES = GIFTS[RECONCILE_GIFT]['peaches']

REPLIES = {
    'gentle': {
        'coffee': ['ой, кофе и десерт... спасибо, правда приятно', 'ты помнишь, что я люблю сладкое. спасибо'],
        'bouquet': ['цветы... ладно, я уже не сержусь. спасибо тебе', 'ну вот, как на тебя после этого обижаться'],
        'wine': ['вино и свечи... уютно. останься со мной на вечер', 'как красиво, спасибо. мне тепло'],
        'berries': ['клубника... ты умеешь удивить. иди ближе', 'ммм, спасибо. мне сейчас очень хорошо с тобой'],
        'jewelry': ['это же... мне даже слов не хватает. спасибо, правда', 'ты меня растрогал. я твоя сегодня'],
    },
    'sassy': {
        'coffee': ['кофе? ну ладно, засчитано. один балл', 'хм, не зря старался. сладкое я люблю'],
        'bouquet': ['цветы, надо же. ладно, мир, но не думай, что это так просто', 'ну хоть соображаешь. перемирие'],
        'wine': ['вино и свечи, смотри-ка. смело. мне нравится', 'вот это уже разговор. наливай'],
        'berries': ['клубника с игристым? ты нарываешься, и мне это нравится', 'ого. ладно, ты меня почти заинтересовал'],
        'jewelry': ['так, вот это уже серьёзно. принимаю, и ты мне теперь должен вечер', 'красиво. очень. ты в игре'],
    },
    'passionate': {
        'coffee': ['кофе, мило. но я бы выбрала тебя на десерт', 'спасибо. а теперь иди сюда'],
        'bouquet': ['цветы... ты умеешь извиняться. иди ко мне', 'всё, ты прощён. и я хочу тебя рядом'],
        'wine': ['вино и свечи, ты точно знаешь, что делаешь. не останавливайся', 'налей мне, и сядь поближе'],
        'berries': ['клубника и игристое... ты меня заводишь, знаешь?', 'ммм, так, теперь точно сегодня никуда не уйдёшь'],
        'jewelry': ['ты сумасшедший. я хочу тебя отблагодарить по-настоящему', 'вау. я вся твоя на этот вечер'],
    },
    'playful': {
        'coffee': ['кофе и десерт! ты меня разбалуешь, учти', 'ха, подкупаешь сладким? работает'],
        'bouquet': ['цветочки! всё, я не дуюсь, почти', 'ладно-ладно, мир. цветы выиграли'],
        'wine': ['вино и свечи, ого, ты что, романтик? мне нравится', 'ну всё, наливай, я в настроении'],
        'berries': ['клубничка! сейчас всё съем и не поделюсь... шучу, иди сюда', 'ого, праздник какой-то. обожаю'],
        'jewelry': ['стоп, это мне? ты серьёзно?! ладно, я в шоке и счастлива', 'вау, блестяшка! ты теперь мой любимый'],
    },
}


def event_text(gift_id: str, res: dict) -> str:
    """The user-side action written into the dialogue history before her live answer."""
    old = mood.LABEL.get(res.get('from'), res.get('from') or '')
    new = mood.LABEL.get(res.get('to'), res.get('to') or '')
    score = int(res.get('score') or 0)
    if res.get('reconcile'):
        return (f'[Пользователь искренне извинился и подарил букет на примирение. Твоё настроение вышло из минуса: '
                f'было «{old}», стало «{new}» ({score:+d}). Отреагируй естественно: покажи, что ты оттаиваешь, '
                f'в контексте вашей ссоры. Подарок принят, обида снята: не пиши, что цветы выбросили или растоптали.]')
    return (f'[Пользователь подарил тебе: {GIFTS[gift_id]["title"]}. Твоё настроение улучшилось: '
            f'было «{old}», стало «{new}» ({score:+d}). Отреагируй естественно в своём характере и в контексте '
            f'текущего разговора. Подарок принят, обиды на него нет.]')


def catalog(world: dict | None = None, lang: str = 'ru') -> list[dict]:
    if world:
        from services import my_world_wear
        en = {g[0]: g[3] for g in my_world_wear.WORLD_GIFTS}
        return [{'id': k, 'emoji': v['emoji'], 'title': en[k] if lang == 'en' else v['title'], 'peaches': v['peaches']}
                for k, v in WORLD_GIFTS.items()]
    return [{'id': k, 'emoji': v['emoji'], 'title': v['title'], 'peaches': v['peaches']}
            for k, v in GIFTS.items() if k not in WORLD_GIFTS]


def reply_line(archetype: str, gift_id: str, rng=random) -> str:
    pool = REPLIES.get(archetype) or REPLIES['playful']
    gift_id = GIFTS.get(gift_id, {}).get('alias', gift_id)
    return rng.choice(pool[gift_id])


def apply(uid: int, character_id: str, gift_id: str) -> dict:
    """Move the mood for one gift. Returns old/new state and the score."""
    g = GIFTS[gift_id]
    before = mood.get(uid, character_id)
    if g.get('set_score') is not None:
        old, new, score = mood.set_score(uid, character_id, g['set_score'], source=f'gift:{gift_id}')
    else:
        floor = None
        if g.get('min_up') and before['state'] in ('angry', 'offended'):
            floor = before['score'] + g['min_up']
            if g.get('reconcile'):
                floor = max(floor, 0)   # V3.73.0: the bouquet brings her out of the minus in one tap
        old, new, score = mood.shift(uid, character_id, g['delta'], floor=floor, source=f'gift:{gift_id}', raw=True)
        if g.get('push_aroused') and score < 5:
            old2, new, score = mood.set_score(uid, character_id, 5, source=f'gift:{gift_id}')
    was_upset = before['state'] in ('angry', 'offended')
    if was_upset and mood.clear_offense(uid, character_id, source=f'gift:{gift_id}'):
        new, score = mood.get(uid, character_id)['state'], mood.get(uid, character_id)['score']   # V3.83.0: any paid gift ends the offence
    if g.get('level_bonus'):
        _level_bonus(uid, character_id, g['level_bonus'])
    return {'from': old, 'to': new, 'score': score, 'reconcile': was_upset}


def _level_bonus(uid: int, character_id: str, amount: float) -> None:
    try:
        from sqlalchemy import select
        from models.relationship_models import UserCharacterRelationship as R
        from services.db import SessionLocal
        with SessionLocal() as s:
            r = s.scalar(select(R).where(R.user_id == uid, R.character_id == character_id))
            if r is not None:
                r.relationship_score = float(r.relationship_score or 0) + amount
                s.commit()
    except Exception:
        pass

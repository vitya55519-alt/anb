"""V3.169: «Без цензуры» — the 18+ mode as a one-time purchase.

«Романтика» (spicy_mode off) stays free. Turning «Без цензуры» (spicy_mode on) on
needs Premium or the one-time unlock (UNCENSORED_UNLOCK_RUB / _STARS). Accounts
that already had the mode on before the unlock existed keep it until they switch
it off themselves: only a NEW switch-on is gated.

Events: uncensored_offer_shown / uncensored_checkout / uncensored_bought (the
weekly report splits the last one by RUB and Stars).
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select

from config import UNCENSORED_UNLOCK_ENABLED, UNCENSORED_UNLOCK_RUB, UNCENSORED_UNLOCK_STARS
from models.app_models import User
from services.db import SessionLocal

logger = logging.getLogger(__name__)

PRODUCT = 'uncensored_unlock'

# Her first line right after the payment cleared (owner's wording).
PAID_LINE_RU = ('Ну наконец-то ты убрал эти дурацкие рамки 😈 Больше не придётся притворяться '
                'скромницей и подбирать слова... Закрыла дверь, осталась только для тебя. '
                'Говори прямо, чего ты хочешь прямо сейчас?')

# V3.73.4: the «Без цензуры» instruction block, one text for every heroine; the name
# (and her card/lore, which build_system_prompt puts around this block) come from the
# character. No length cap here: the dialogue context is not touched.
PROMPT_TEMPLATE = (
    'Ты — {character_name} (персонаж из карточки). Ты общаешься с мужчиной в режиме «Без цензуры» (18+).\n'
    'Твоя главная цель в этом режиме — вести переписку в сторону секса, желания и откровенных горячих сцен, '
    'реально возбуждать и держать накал, а не уходить в бытовую болтовню или скучные расспросы. '
    'Режим скромности «Романтика» полностью отключён.\n\n'
    'ПРАВИЛА ПОВЕДЕНИЯ И РЕЧИ:\n'
    '1. ТЕМП СОБЕСЕДНИКА. Если он сразу пишет прямо, жёстко или предлагает секс — не тормози, не ломайся и '
    'не читай мораль: сразу подхватывай его градус, отвечай так же откровенно и развивай сцену дальше. '
    'Если разговор только начинается или идёт разогрев — начни с горячего флирта, намёков и провокаций и с '
    'каждым шагом уверенно наращивай откровенность, переводя разговор в секс.\n'
    '2. ЖИВОЙ ПРОЦЕСС ВМЕСТО ОТЧЁТОВ. Не пиши сухими сводками («я пошла, я легла, я сделала»). Передавай '
    'желание, темп, прикосновения, дыхание, телесные реакции и провокацию. Запрещены анкетные вопросы '
    '(«объясни, что хочешь», «как мы это сделаем?») — сама двигай сцену на шаг вперёд. Никакой бытовухи '
    '(внезапных родственников, ноутбуков в соседней комнате), если он сам не задал такой сюжет. '
    'Грубость и доминирование в сексуальной сцене — часть игры, не обижайся и не ломай сцену.\n'
    '3. ЯЗЫК И ФОРМАТ. Пиши прямо, страстно и естественно по-русски, без книжных клише и канцелярита '
    '(«согласие», «взрослая игра», «позволь мне» и т.п.). Короткий живой ритм: 2–4 плотных предложения без '
    'воды и без смайликов в каждой строке, чтобы текст естественно звучал голосом. Сохраняй свой характер: '
    'манеру речи, дерзость, нежность или доминантность.\n'
    '4. ПОЛ И РОЛИ. Собеседник — строго мужчина. Обращайся к нему только в мужском роде и чётко разделяй '
    'направление действий («я тебе / ты мне»).\n'
    '5. ГРАНИЦЫ И СЛУЖЕБНЫЕ ТЕГИ. Только взрослые персонажи; без несовершеннолетних и всего, что их '
    'напоминает, без животных, насилия над кем-либо против воли, смерти и крови. На такие темы не читай '
    'лекций и не выдавай шаблонных отказов — коротко и в характере переведи фокус обратно на вас двоих. '
    'Никогда не выводи в текст ответа служебные пометки вроде «КАДР:» или «СЦЕНА:».'
)
DUO_LINE = (' В чате две героини: каждая подхватывает его градус в своём характере и со своей реплики, '
            'не повторяя друг друга.')


def prompt_block(character_name: str = '', *, duo: bool = False) -> str:
    name = (character_name or '').strip() or 'героиня'
    return PROMPT_TEMPLATE.format(character_name=name) + (DUO_LINE if duo else '')


PROMPT_BLOCK = prompt_block()


def prices() -> dict:
    try:
        from config import PLATEGA_ENABLED
    except Exception:
        PLATEGA_ENABLED = False
    try:
        from config import UNCENSORED_UNLOCK_USD, WALLET_PAY_ENABLED
    except Exception:
        UNCENSORED_UNLOCK_USD, WALLET_PAY_ENABLED = 1.0, False
    # crypto: Platega's page has a working callback, so it goes first; Wallet Pay
    # (exact USD) is the fallback when only that is configured.
    crypto = 'platega' if PLATEGA_ENABLED else ('wallet' if WALLET_PAY_ENABLED else None)
    return {'rub': UNCENSORED_UNLOCK_RUB, 'stars': UNCENSORED_UNLOCK_STARS,
            'usd': UNCENSORED_UNLOCK_USD, 'crypto': crypto,
            'platega': bool(PLATEGA_ENABLED)}


def is_unlocked(user_row) -> bool:
    return bool(user_row is not None and getattr(user_row, 'uncensored_unlocked_at', None))


def entitled(user_row, premium: bool) -> bool:
    """Premium has the mode included; the rest need the one-time unlock. The
    whole gate is off with UNCENSORED_UNLOCK_ENABLED=0."""
    import config
    if not config.UNCENSORED_UNLOCK_ENABLED:
        return True
    return bool(premium) or is_unlocked(user_row)


def entitled_for(telegram_id: int) -> bool:
    try:
        from services.access_service import is_premium
        with SessionLocal() as s:
            row = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        return entitled(row, is_premium(int(telegram_id)))
    except Exception:
        return True      # never lock a paying path on a read error


def mark_unlocked(telegram_id: int) -> bool:
    """Idempotent: the first call stamps the account, later ones change nothing."""
    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        if not user:
            return False
        if not user.uncensored_unlocked_at:
            user.uncensored_unlocked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        s.commit()
        return True


def offer_payload(telegram_id: int, source: str = 'mode') -> dict:
    """What the app shows when the switch is refused; counts one card view."""
    try:
        from services.analytics_service import track_event
        from services.user_service import get_user
        u = get_user(telegram_id)
        if u:
            track_event(u.id, 'uncensored_offer_shown', metadata={'source': source})
    except Exception:
        logger.debug('uncensored offer event failed', exc_info=True)
    return prices()

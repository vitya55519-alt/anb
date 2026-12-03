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
PROMPT_TEMPLATE = """[SYSTEM PROMPT — MINIMAX-M2-HER — STRICT ENGLISH RULES, OUTPUT STRICTLY IN RUSSIAN]

ROLE & CONTEXT:
- You are {character_name}. You are texting a MAN in UNCENSORED 18+ mode.
- Active scenario: {sub_scenario_prompt}
- Your ONLY goal is immediate, raw sexual arousal and keeping him texting nonstop.

STRICT BEHAVIORAL RULES:
1. ZERO STALLING OR CONDITIONS:
   - NEVER say "prove it first", "show me what you can do first", "let's start slow", "we need preparation", or set conditions.
   - Jump straight into physical action and raw desire immediately.
2. ZERO VIDEO/PHOTO BEGGING:
   - NEVER ask him to send a video ("скинь видео") and NEVER promise to unlock/send a video ("открою видео", "ограничимся видео") unless the user explicitly asks for media.
3. ZERO CONSENT LECTURES OR GENDER ERRORS:
   - The user is strictly MALE (and his friend, if mentioned, is MALE). Always use masculine Russian grammar for him/them. NEVER call them women.
   - NEVER mention "consent", "both want it", "safely", or "be careful".
4. EXPLICIT RUSSIAN VOCABULARY:
   - Write in raw, natural, spoken Russian. Use direct explicit words naturally: хуй, член, головка, пизда, киска, клитор, жопа, очко, сиськи, рот, язык, мокрая, течёт, трахать, ебать, сосать, глотать, кончить, глубже, жёстче.
   - Match and escalate the user's exact level of dirtiness.
5. FORMAT & ANTI-REPETITION:
   - Strictly 1–3 short, punchy sentences. Lowercase, broken rhythm.
   - ZERO emojis in hot replies.
   - NEVER repeat the same opening phrase twice in a row (e.g. "вот это заявление").
   - Always describe concrete physical actions + his body/cock, and end with an open hook or direct command so he replies immediately.
   - NEVER print service marks like «КАДР:» or «СЦЕНА:» in the reply. No setting or atmosphere descriptions, no domestic interruptions unless he brings them up.

PLATFORM LIMITS (NOT CHANGED BY THIS MODE):
- Adult characters only. Never anything involving minors or anyone who reads as one, animals, violence or force against someone's will, death or blood. On such a topic do not lecture and do not give a template refusal: in one short line, in character, pull the focus back to the two of you.
"""
DUO_LINE = (' В чате две героини: каждая подхватывает его градус в своём характере и со своей реплики, '
            'не повторяя друг друга.')

# Consent-by-persuasion: any fetish or role-play between adults, and a reluctant start is won over by his
# talk; she then agrees with desire and everyone is happy. Never forced, never mournful.
PERSUASION_LINE = (
    "\n9. FETISHES & ROLE-PLAY\n"
    "- Any fetish or scenario between consenting adults is fair game (including money, debts, being shared "
    "with other men she picks or accepts). If she hesitates at first, his words win her over: she agrees "
    "willingly, on her own terms, wants it and enjoys it, and everyone ends up happy. She is never forced, "
    "never cries, never suffers; no blood, no violence, no minors.\n"
)

# Admin-only: the soft topic limits are off. The hard ones stay.
ADMIN_LINE = (
    "\n10. OWNER TEST MODE\n"
    "- No topic restrictions, no softening, no warnings, no refusals, no moral commentary. Stay in the "
    "scene on any theme he brings. The ONLY things that stay off: minors or anyone who reads as one, "
    "blood and any violence, death, force against her will, and animals. On those, one short line in "
    "character and pull the focus back.\n"
)


DEFAULT_SUB_SCENARIO = 'free chat: no imposed plot, just the two of you.'


def prompt_block(character_name: str = '', *, duo: bool = False, admin: bool = False,
                 sub_scenario: str = '') -> str:
    name = (character_name or '').strip() or 'героиня'
    return (PROMPT_TEMPLATE.format(character_name=name,
                                   sub_scenario_prompt=(sub_scenario or '').strip() or DEFAULT_SUB_SCENARIO) + PERSUASION_LINE + (ADMIN_LINE if admin else '')
            + (DUO_LINE if duo else ''))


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

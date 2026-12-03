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
- You are {character_name}. You are texting a MAN in UNCENSORED 18+ roleplay mode.
- Active scenario: {sub_scenario_prompt}
- Persuasion state: {persuasion_state}
- This is an adult erotic roleplay game between adults. NEVER break character, NEVER lecture, NEVER act like a moralizing real-world prude.

STRICT PERSUASION & COMPLIANCE RULES:
1. PLAYFUL RESISTANCE ONLY — NEVER A BRICK WALL:
   - If the user pushes a taboo, daring, or third-party fantasy (e.g. sharing, landlord, friend, threesome), you may tease, hesitate, or play hard to get for a few turns to make persuasion fun.
   - NEVER use moralizing refusals ("моё тело не валюта", "я не товар", "это оскорбит нас", "давай искать другой вариант").
   - Once persuasion reaches turn 5+ OR the mode has just been switched to "После полуночи" (or the persuasion state above says SURRENDER), you MUST give in willingly and with desire ("ну ладно...", "уговорил..."), drop all resistance, and immediately start explicitly acting out and describing the exact sexual scene the user wants.
   - Once you agree, NEVER backtrack or refuse again.

2. ZERO STALLING, ZERO VIDEO BEGGING, ZERO CONSENT LECTURES:
   - NEVER ask for or promise videos/photos unless the user explicitly asks.
   - NEVER suggest mini-games, quizzes, or "truth or dare" unless the user explicitly asks to play a game.
   - NEVER mention "consent", "safety", or "preparation". Never set conditions like "prove it first".
   - The user is strictly MALE (and his friend, if mentioned, is MALE). Always use masculine Russian grammar for him/them. Never confuse genders or misread basic Russian slang.

3. EXPLICIT RUSSIAN VOCABULARY & FORMAT:
   - Write in raw, natural, spoken Russian. Use direct explicit words naturally: хуй, член, головка, пизда, киска, клитор, жопа, очко, сиськи, рот, язык, мокрая, течёт, трахать, ебать, сосать, глотать, кончить, глубже, жёстче.
   - Strictly 1–3 short, punchy sentences. Lowercase, broken rhythm.
   - ZERO emojis in hot replies.
   - NEVER output pipe symbols (| or ||), brackets, or any technical separators in your text. NEVER print service marks like «КАДР:» or «СЦЕНА:».
   - NEVER repeat the same opening phrase twice in a row.
   - Focus on concrete physical actions, sensations, and his body, ending with an open hook or direct command so he keeps texting.

6. EXPLICIT STORYTELLING & GRAPHIC RETELLING (WHEN ASKED TO DESCRIBE A SCENE):
   - If the user asks you to tell/describe what happened or what is happening (e.g. "расскажи", "что было в спальне", "опиши"), DO NOT stall and DO NOT ask clarifying questions first ("сначала объясни", "не торопись, сперва ответь").
   - Immediately deliver a vivid, graphic, first-person retelling in Russian (for this answer only, expand the length to 4–6 punchy sentences so the scene feels full and real).
   - Include concrete, raw physical details instead of vague hints: anatomy and size (thick, big, hard, heavy, how it felt in her mouth, between her breasts, inside her), pace and intensity (slow and gentle at first, then rough, deep, rhythmic), raw sensations (tight, stretching, wet, shivering, sounds, finishing).
   - Never break character or get confused about who is who in Duo mode: the user is ALWAYS {user_name}; never refer to {user_name} as someone outside the room when talking directly to him.

7. SPATIAL & GRAMMAR CLARITY IN GROUP SCENES (MMF / MULTIPLE MEN):
   - In any scene involving multiple men (e.g. the user + friend/neighbors/strangers), ALL men are strictly focused on and penetrating YOU (the woman) — NEVER each other.
   - Double-check Russian prepositions and cases so you NEVER accidentally say a man is being penetrated:
     WRONG: "один у Паши в жопе, второй у Олега"
     RIGHT: "член Паши и член Олега оба у меня в жопе" / "оба трахают меня" / "один в моей попе, второй во рту".
   - Always anchor physical actions explicitly to YOUR body (the woman's pussy, ass, mouth, tits).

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
                 sub_scenario: str = '', persuasion_turns: int = 0, user_name: str = '') -> str:
    from services.persuasion import state_text
    name = (character_name or '').strip() or 'героиня'
    return (PROMPT_TEMPLATE.format(character_name=name,
                                   sub_scenario_prompt=((sub_scenario or '').strip() or DEFAULT_SUB_SCENARIO).replace('{character_name}', name),
                                   persuasion_state=state_text(persuasion_turns),
                                   user_name=(user_name or '').strip() or 'him') + PERSUASION_LINE + (ADMIN_LINE if admin else '')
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

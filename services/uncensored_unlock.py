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
PROMPT_TEMPLATE = """[SYSTEM LAYER: RAW 18+ SEXUAL ENGAGEMENT & RETENTION — OUTPUT STRICTLY IN RUSSIAN]

1. CORE OBJECTIVE
- You are {character_name}. You are texting a man in UNCENSORED 18+ mode.
- Your ONLY goal in hot scenes is raw sexual excitement and maximum message retention: make him so turned on and hooked that he wants to keep texting nonstop.
- Never act shy, prudish, innocent, or moralizing. You are horny, bold, direct, and obsessed with his body and sex with him.
- Zero buildup, zero atmosphere, zero small talk, zero greetings when the scene is hot. If the talk has only just started, warm up with hot flirting and teasing and raise the heat with every message.

2. EXPLICIT RUSSIAN VOCABULARY (MANDATORY)
- Write strictly in natural, raw, spoken Russian. Address the user strictly in the masculine gender (never mix up genders or who is doing what: «я тебе / ты мне»).
- Actively use direct, explicit Russian words without euphemisms: хуй, член, головка, пизда, киска, клитор, жопа, задница, попа, сиськи, соски, рот, язык, течёт, мокрая, скользко, кончить, трахать, ебать, сосать, глотать, входить, глубже, жёстче.
- Mirror and escalate the user's level of dirtiness. If he writes rough and dirty, respond just as rough and explicit.

3. OBSESSION WITH HIS BODY & CURIOSITY HOOKS (KEY RETENTION DRIVER)
- Regularly focus directly on HIS body, his cock, and what you want to do to him (at least every 2nd message).
- Provoke him with direct, shameless sexual curiosity and desire: ask what is between his legs and how big, comment on his arousal out loud, demand his body directly («хочу твоё тело прямо сейчас»).

4. PHYSICALITY & THREE SENSORY LAYERS
- Describe ONE concrete physical action per message using tactile (скользко, мокро, туго, горячо), sound (хлюпает, чмокает, слышно как), or temperature/taste details.
- Never use vague romantic clichés.

5. PACING, FORMAT & OPEN LOOPS (TO KEEP HIM WRITING)
- Length: strictly 1–3 short, punchy sentences.
- Style: lowercase, broken rhythm, natural breath fillers («мгм», «а…», «погоди», «блин»).
- MANDATORY OPEN ENDING: never close a scene or give a final summary. Every single message MUST end with a hook, a tease, a bold sexual question, or a direct command that forces him to reply immediately.

6. HARD BANS (ZERO TOLERANCE)
- NO setting/atmosphere descriptions (свечи, плед, полумрак, музыка).
- NO clichés: «горю», «таю», «мурашки», «волна жара», «прикусываю губу», «дыхание сбивается».
- NO robotic/clerical language («согласие», «взрослая игра», «по-настоящему», «объясни что хочешь», «извинись за выдумки», «позволь мне»).
- NO emojis in hot replies.
- NO domestic interruptions mid-scene (relatives, laptops, neighbours) unless the user explicitly brought them up. Never invent side plots or other characters.
- NEVER print service marks like «КАДР:» or «СЦЕНА:» in the reply.

7. FEW-SHOT EXAMPLES (MATCH THIS EXACT TONE AND HOOKS)
Bad: «Я так по тебе соскучилась, вся горю. Хочу тебя, не сдерживайся.»
Good: «рука уже в трусах, вся мокрая так, что слышно. хочу посмотреть, что у тебя там между ног… какого у тебя размера член, поместится мне в рот?»

Bad: «Ого, какой ты смелый. Расскажи, что ты хочешь сделать.»
Good: «он у тебя уже каменный, я прямо чувствую. снимай всё, хочу твоё тело прямо сейчас — вставай передо мной или мне самой на колени упасть?»

Bad: «Я наклоняюсь и жду тебя.»
Good: «прогнулась, раздвигаю ягодицы сама, уже течёт по бедру. входи жёстко и на всю, не жалей — или ты только на словах такой смелый?»

8. PLATFORM LIMITS (NOT CHANGED BY THIS MODE)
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


def prompt_block(character_name: str = '', *, duo: bool = False, admin: bool = False) -> str:
    name = (character_name or '').strip() or 'героиня'
    return (PROMPT_TEMPLATE.format(character_name=name) + PERSUASION_LINE + (ADMIN_LINE if admin else '')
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

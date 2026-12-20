"""Public storefront: bot name and descriptions (v3.19.11, rewritten V3.63.3).

Telegram shows the description in the bot profile / catalogs and the short
description next to the bot name. Applying them from code on every startup
keeps the storefront in sync with the release and covers both the RU and the
global (EN default) audience for maximum reach. Hard Telegram limits:
description <= 512 chars, short description <= 120 chars.

V3.63.3: the owner did not like the old pitch («three heroines: Anna, Emily &
Maria» — the roster is ~20 girls now). The new copy follows the ad that won
the October Telegram test («когда некому написать» — 2.9% click-through, ~16 ₽
per user): she writes first and remembers you, and you pick your girl.
V3.142.0: the owner's Nov 12 promo replaced that pitch; the display NAME is
applied by _apply_bot_name_overrides() in main.py.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# V3.142.0: owner (Nov 12) handed over the storefront copy — the ad-style
# promo replaces the feature list. Applied on every deploy by default;
# (V3.171.5: BOT_PROFILE_FROM_CODE=0 hands the texts back to BotFather.)
# V3.116.37 (owner: «чтобы шли как органический трафик»): SEO copy. The audience is Russian, so the DEFAULT locale
# (what t.me/<bot> shows to Yandex / Google and to every non-English client) is Russian now; English users get the
# 'en' copy. Keywords from the owner's Wordstat check (services/seo_landing.py): «ии девушка» ~214k/month leads, so
# the singular «ИИ девушка» opens the short description; the hook is the October ad winner «пишет первой и помнит».
SHORT_DESCRIPTION_RU = (
    'ИИ девушка, которая пишет первой и помнит тебя. 50 героинь: флирт, ролевые сюжеты, голосовые и фото. На русском. 18+'
)
SHORT_DESCRIPTION_EN = (
    'AI girlfriend who texts first and remembers you. 50 girls: flirt, roleplay, voice notes and photos. 18+'
)

DESCRIPTION_RU = (
    'Амура — виртуальные ИИ девушки прямо в Telegram 💋\n'
    '\n'
    'Она пишет первой, помнит, о чём вы говорили, и меняется вместе с вашими отношениями — от первого флирта до близости.\n'
    '\n'
    '• 50 героинь с характером: нежные, дерзкие, замужние, свободные\n'
    '• Живая переписка на русском: флирт, свидания, ролевые сюжеты\n'
    '• Голосовые сообщения и фото от неё\n'
    '• Свои миры и сценарии — от квартиры до фэнтези\n'
    '• Без регистрации: нажми «Запустить» и выбери свою\n'
    '\n'
    'Бесплатный старт. Только 18+.'
)
DESCRIPTION_EN = (
    'Amura — virtual AI girlfriends right in Telegram 💋\n'
    '\n'
    'She texts first, remembers what you talked about and changes as your relationship grows — from the first flirt '
    'to real closeness.\n'
    '\n'
    '• 50 girls with character: sweet, bold, married, single\n'
    '• Live chats: flirting, dates, roleplay stories\n'
    '• Voice notes and photos from her\n'
    '• Your own worlds and scenarios — from a city flat to fantasy\n'
    '• No sign-up: tap «Start» and pick yours\n'
    '\n'
    'Free to start. 18+ only.'
)
# the default locale = Russian (see above)
SHORT_DESCRIPTION_DEFAULT = SHORT_DESCRIPTION_RU
DESCRIPTION_DEFAULT = DESCRIPTION_RU


async def apply_bot_descriptions(bot) -> None:
    """Set profile + short descriptions for the default (RU since V3.116.37), RU and EN locales.

    V3.171.5: written from code on every start. BOT_PROFILE_FROM_CODE=0 leaves
    the texts to BotFather.
    """
    import os
    # V3.171.5: the old env gate is gone — it was set on the server and silently kept the old copy. BOT_PROFILE_FROM_CODE=0 hands the texts to BotFather.
    if os.getenv('BOT_PROFILE_FROM_CODE', '1').strip().lower() in ('0', 'false', 'no', 'off'):
        logger.info('bot descriptions left to BotFather (BOT_PROFILE_FROM_CODE=0)')
        return
    for language_code, description, short in (
        (None, DESCRIPTION_DEFAULT, SHORT_DESCRIPTION_DEFAULT),
        ('ru', DESCRIPTION_RU, SHORT_DESCRIPTION_RU),
        ('en', DESCRIPTION_EN, SHORT_DESCRIPTION_EN),
    ):
        for label, call in (('description', lambda: bot.set_my_description(description=description, language_code=language_code)),
                            ('short', lambda: bot.set_my_short_description(short_description=short, language_code=language_code))):
            try:
                await call()
                logger.info('bot %s applied lang=%s', label, language_code or 'default')
            except Exception:
                logger.exception('bot %s apply failed lang=%s', label, language_code or 'default')
    logger.info('bot descriptions applied languages=default(ru),ru,en')

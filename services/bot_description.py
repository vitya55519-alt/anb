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
# V3.171.5: rebrand «Амура · ИИ девушки» — a catalog of 50 girls, no single heroine.
SHORT_DESCRIPTION_RU = (
    'Каталог из 50 девушек на любой вкус. Откровенные диалоги без стоп-слов, голосовые и фото по фантазии.'
)
SHORT_DESCRIPTION_DEFAULT = (
    'A catalog of 50 girls for every taste. Frank chats with no stop-words, voice notes and photos on demand.'
)

DESCRIPTION_RU = (
    'Амура · ИИ девушки: каталог из 50 девушек на любой вкус. Выбирай свою, переписывайся без стоп-слов, '
    'получай голосовые и фото по своей фантазии. Заходи и выбирай! 👇\n'
    '\n'
    '18+'
)
DESCRIPTION_DEFAULT = (
    'Amura · AI girls: a catalog of 50 girls for every taste. Pick yours, chat with no stop-words, '
    'get voice notes and photos made to your fantasy. Come in and choose! 👇\n'
    '\n'
    '18+'
)


async def apply_bot_descriptions(bot) -> None:
    """Set profile + short descriptions for the default (EN) and RU locales.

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
    ):
        for label, call in (('description', lambda: bot.set_my_description(description=description, language_code=language_code)),
                            ('short', lambda: bot.set_my_short_description(short_description=short, language_code=language_code))):
            try:
                await call()
                logger.info('bot %s applied lang=%s', label, language_code or 'default')
            except Exception:
                logger.exception('bot %s apply failed lang=%s', label, language_code or 'default')
    logger.info('bot descriptions applied languages=default,ru')

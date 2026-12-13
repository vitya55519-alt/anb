"""V3.110.0: owner — «/broadcast»: one admin message (photo + caption or text) to every user, with a
preview, a confirm button and a background loop that respects Telegram limits.

The engine is pure: `run()` takes a `send(telegram_id)` coroutine and the ids, so tests drive it with
fake errors. main.py owns the bot handlers.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Awaitable, Callable, Iterable

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter

logger = logging.getLogger(__name__)

CAPTION_LIMIT = 1024
TEXT_LIMIT = 4096
PAUSE = 0.05            # ~20 messages a second, under Telegram's 30/s
PROGRESS_EVERY = 100
PROGRESS_FROM = 200     # a status line only for a big base
MAX_RETRIES = 3
BUTTON_TEXT = '✨ Открыть Амуру'

_running = False


def is_running() -> bool:
    return _running


def draft_from(message) -> dict | None:
    """Photo with caption or plain text → the draft; None for anything else."""
    if getattr(message, 'photo', None):
        return {'kind': 'photo', 'file_id': message.photo[-1].file_id, 'text': message.caption or '',
                'entities': list(message.caption_entities or []), 'button': True}
    if getattr(message, 'text', None) and not message.text.startswith('/'):
        return {'kind': 'text', 'text': message.text, 'entities': list(message.entities or []), 'button': True}
    return None


def too_long(draft: dict) -> str:
    """'' when it fits; otherwise the warning for the admin."""
    n = len(draft.get('text') or '')
    limit = CAPTION_LIMIT if draft.get('kind') == 'photo' else TEXT_LIMIT
    if n > limit:
        what = 'Подпись к фото' if draft.get('kind') == 'photo' else 'Текст'
        return f'⚠️ {what}: {n} знаков, лимит Telegram — {limit}. Сократи и пришли заново.'
    return ''


def audience() -> tuple[list[int], int]:
    """Telegram ids to send to (pushes on) and how many are skipped (blocked the bot or turned pushes off)."""
    from sqlalchemy import select
    from models.app_models import User
    from services.db import SessionLocal
    ids, skipped = [], 0
    with SessionLocal() as s:
        for tid, on in s.execute(select(User.telegram_id, User.proactive_enabled)):
            try:
                t = int(str(tid))
            except (TypeError, ValueError):
                continue
            if t <= 0:
                continue
            if on is False:
                skipped += 1
            else:
                ids.append(t)
    return sorted(set(ids)), skipped


async def run(send: Callable[[int], Awaitable[object]], ids: Iterable[int], *,
              sleep: Callable[[float], Awaitable[object]] = asyncio.sleep,
              on_blocked: Callable[[int], object] | None = None,
              on_progress: Callable[[int, int], Awaitable[object]] | None = None) -> dict:
    """Send to every id; never stops on one user's error. Returns the counters."""
    global _running
    ids = list(ids)
    stats = {'total': len(ids), 'sent': 0, 'blocked': 0, 'errors': 0, 'seconds': 0}
    started = time.monotonic()
    _running = True
    try:
        for n, tid in enumerate(ids, 1):
            for attempt in range(MAX_RETRIES + 1):
                try:
                    await send(tid)
                    stats['sent'] += 1
                except TelegramRetryAfter as e:
                    if attempt < MAX_RETRIES:
                        await sleep(float(e.retry_after) + 1)
                        continue
                    stats['errors'] += 1
                except TelegramForbiddenError:
                    stats['blocked'] += 1
                    if on_blocked:
                        try:
                            await asyncio.to_thread(on_blocked, tid)
                        except Exception:
                            logger.debug('broadcast mark blocked failed tg=%s', tid, exc_info=True)
                except TelegramBadRequest as e:
                    low = str(e).lower()
                    if 'chat not found' in low or 'user is deactivated' in low or 'blocked' in low:
                        stats['blocked'] += 1
                        if on_blocked:
                            try:
                                await asyncio.to_thread(on_blocked, tid)
                            except Exception:
                                pass
                    else:
                        stats['errors'] += 1
                        logger.warning('broadcast bad request tg=%s: %s', tid, e)
                except Exception:
                    stats['errors'] += 1
                    logger.warning('broadcast send failed tg=%s', tid, exc_info=True)
                break
            if on_progress and len(ids) > PROGRESS_FROM and n % PROGRESS_EVERY == 0:
                try:
                    await on_progress(n, len(ids))
                except Exception:
                    pass
            await sleep(PAUSE)
    finally:
        _running = False
        stats['seconds'] = int(time.monotonic() - started)
    return stats


def report(stats: dict) -> str:
    return (f"📣 Рассылка завершена\n✅ Доставлено: {stats['sent']}\n🚫 Заблокировали бота: {stats['blocked']}\n"
            f"⚠️ Ошибки: {stats['errors']}\n⏱ Время: {stats['seconds']} сек")

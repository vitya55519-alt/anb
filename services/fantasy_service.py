"""V3.72.0: «✨ Фантазия» — карточка с тремя кнопками (фото / видео 5 с / видео 10 с).

* Только купленные персики: spend_peaches(..., paid_only=True). Бонусные,
  Premium и бесплатный слот здесь не действуют.
* Списание до рендера, автовозврат при любом сбое (идемпотентный по job_id).
* Видео — LTX 2.3 Spicy (без цензуры), image-to-video, 480p, 9:16. Стартовый
  кадр: фото из этой же карточки, иначе канонический портрет героини.
* Русский текст переводится в точный английский промпт, перед ним стоит
  короткий якорь внешности героини.
"""
from __future__ import annotations

import logging
import re

from config import (
    FANTASY_PHOTO_PEACHES,
    FANTASY_VIDEO_5S_PEACHES,
    FANTASY_VIDEO_10S_PEACHES,
    SPICYAPI_FANTASY_VIDEO_ASPECT,
    SPICYAPI_FANTASY_VIDEO_MODEL,
    SPICYAPI_FANTASY_VIDEO_RESOLUTION,
    SPICYAPI_FANTASY_COST_PER_SECOND_USD,
    SPICYAPI_FANTASY_VIDEO_TIMEOUT,
)

logger = logging.getLogger(__name__)

# kind -> (price, seconds, spend source)
KINDS: dict[str, tuple[int, int, str]] = {
    'photo': (FANTASY_PHOTO_PEACHES, 0, 'fantasy_photo'),
    'video5': (FANTASY_VIDEO_5S_PEACHES, 5, 'fantasy_video_5s'),
    'video10': (FANTASY_VIDEO_10S_PEACHES, 10, 'fantasy_video_10s'),
}
DELIVERED_EVENT = {'photo': 'fantasy_photo_delivered',
                   'video5': 'fantasy_v5s_delivered',
                   'video10': 'fantasy_v10s_delivered'}

_CYRILLIC = re.compile(r'[а-яёА-ЯЁ]')


def price(kind: str) -> int:
    return KINDS[kind][0]


def seconds(kind: str) -> int:
    return KINDS[kind][1]


def charge(telegram_id: int, kind: str) -> bool:
    """Paid (bought) peaches only. False when they do not cover the price."""
    from services.payments import spend_peaches
    return bool(spend_peaches(int(telegram_id), price(kind), paid_only=True))


def refund(telegram_id: int, kind: str, job_id: str) -> int:
    """Back to the bought wallet; one refund per job even if called twice."""
    from services.payments import grant_photo_credits
    return grant_photo_credits(int(telegram_id), price(kind), f'fantasy_refund:{job_id}', bonus=False)


async def translate_prompt(text: str, character_id: str) -> str:
    """His Russian words -> an exact English prompt, all details kept, no
    softening. Falls back to his own text when the LLM is silent."""
    text = (text or '').strip()
    if not text:
        return ''
    if not _CYRILLIC.search(text):
        return text
    try:
        from services.llm_provider_service import generate_text
        r = await generate_text([
            {'role': 'system', 'content': (
                'You translate an adult user\'s fantasy request for an image/video generator from Russian into '
                'a precise English prompt. Keep every detail (clothing, pose, place, action, mood) exactly, '
                'do not soften, censor, add or omit anything. Output only the English prompt, one paragraph.')},
            {'role': 'user', 'content': text},
        ], max_tokens=300, temperature=0.2, purpose='opening')
        out = (r.text or '').strip().strip('"').strip()
        if out and not _CYRILLIC.search(out):
            return out
    except Exception:
        logger.warning('fantasy translation failed', exc_info=True)
    return text


def appearance_tag(character_id: str) -> str:
    try:
        from services import photo_service
        return photo_service._appearance_traits_en(character_id)
    except Exception:
        return 'an adult woman with her own face, hair and figure'


async def build_video_prompt(text: str, character_id: str, kind: str) -> str:
    en = await translate_prompt(text, character_id)
    return (f'The same adult woman as in the first frame: {appearance_tag(character_id)}. Keep her face, hair '
            f'and body identical for the whole clip. Action: {en}. Smooth natural motion, vertical video, '
            'no other people.')[:1900]


async def render_video(image_bytes: bytes, mime: str, text: str, character_id: str, kind: str,
                       telegram_id: int | None = None) -> bytes:
    """LTX 2.3 Spicy image-to-video. Raises CloudVideoError on failure."""
    from services import spend_service
    from services.spicy_video_service import animate_image_spicy
    secs = seconds(kind)
    prompt = await build_video_prompt(text, character_id, kind)
    if telegram_id:
        spend_service.set_spend_user(telegram_id)
    return await animate_image_spicy(
        image_bytes, mime, prompt, seconds=secs, scene=KINDS[kind][2],
        model=SPICYAPI_FANTASY_VIDEO_MODEL,
        resolution=SPICYAPI_FANTASY_VIDEO_RESOLUTION,
        aspect_ratio=SPICYAPI_FANTASY_VIDEO_ASPECT,
        source=KINDS[kind][2],
        cost_per_second=SPICYAPI_FANTASY_COST_PER_SECOND_USD,
        timeout=SPICYAPI_FANTASY_VIDEO_TIMEOUT,
    )


def her_photos(telegram_id: int, character_id: str, limit: int = 40) -> list[str]:
    """Her photos already in this chat (newest first) — the only things the 📎 can attach."""
    from sqlalchemy import select
    from models.app_models import Message, User
    from services.db import SessionLocal
    from services import webapp_service
    out: list[str] = []
    with SessionLocal() as s:
        uid = s.scalar(select(User.id).where(User.telegram_id == str(int(telegram_id))))
        if not uid:
            return out
        rows = s.scalars(select(Message).where(
            Message.user_id == uid, Message.character_id == character_id,
            Message.role == 'assistant', Message.media_kind == 'photo',
            Message.media_url.like('/webapp/media/%')).order_by(Message.id.desc()).limit(limit * 2)).all()
    for m in rows:
        name = str(m.media_url).rsplit('/', 1)[-1]
        if name in [u.rsplit('/', 1)[-1] for u in out]:
            continue
        if webapp_service.chat_media_file_path(int(telegram_id), name):
            out.append(m.media_url)
        if len(out) >= limit:
            break
    return out


def frame_is_hers(user_id: int, character_id: str, filename: str) -> bool:
    """The reference must be a photo of THIS heroine from the user's own chat."""
    from sqlalchemy import select
    from models.app_models import Message
    from services.db import SessionLocal
    with SessionLocal() as s:
        return bool(s.scalar(select(Message.id).where(
            Message.user_id == int(user_id), Message.character_id == character_id,
            Message.role == 'assistant', Message.media_kind == 'photo',
            Message.media_url == f'/webapp/media/{filename}').limit(1)))

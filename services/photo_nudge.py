"""V3.112.0: owner metrics — ordinary users generated 0 photos a day (the free budget lay unused).
On his 4th and 12th message to a girl, while no photo of hers was ever delivered to him, she offers
to show herself and points at the camera under the input. One line in her own words, no pressure."""
from __future__ import annotations

from sqlalchemy import func, select

from models.app_models import Message
from models.photo_models import PhotoDelivery
from services.db import SessionLocal

AT = (4, 12)


def _counts(user_id: int, character_id: str) -> tuple[int, int]:
    with SessionLocal() as s:
        his = s.scalar(select(func.count(Message.id)).where(
            Message.user_id == user_id, Message.character_id == character_id, Message.role == 'user')) or 0
        photos = s.scalar(select(func.count(PhotoDelivery.id)).where(PhotoDelivery.user_id == user_id)) or 0
        media = s.scalar(select(func.count(Message.id)).where(
            Message.user_id == user_id, Message.media_kind.in_(('photo', 'image')))) or 0
    return int(his), int(photos) + int(media)


def note(user_id: int, character_id: str, name: str = '') -> str:
    """The system note for this reply, or ''. His current message is already saved when this runs,
    so `his` counts it."""
    try:
        his, photos = _counts(user_id, character_id)
    except Exception:
        return ''
    if photos or his not in AT:
        return ''
    who = name or 'Ты'
    return (f'[ФОТО — ИСКЛЮЧЕНИЕ ДЛЯ ЭТОЙ РЕПЛИКИ] {who} ещё ни разу не показывала ему себя. В конце ответа, '
            'к месту и в своём характере, кокетливо предложи показать, в чём ты сейчас, и подскажи нажать камеру '
            '📸 внизу (например: «хочешь покажу, в чём я сейчас? жми на камеру внизу 👀»). Одна фраза, без '
            'давления; в остальном отвечай на его сообщение как обычно.')

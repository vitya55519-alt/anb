"""V3.112.0: owner metrics — ordinary users generated 0 photos a day (the free budget lay unused).
On his 4th and 12th message to a girl, while no photo of hers was ever delivered to him, she offers
to show herself and points at the camera under the input. One line in her own words, no pressure.
V3.116.77: never while he is telling her about a trouble — then the offer waits for the next calm message.
"""
from __future__ import annotations

import re

from sqlalchemy import func, select

from models.app_models import Message
from models.photo_models import PhotoDelivery
from services.db import SessionLocal

AT = ((4, 6), (12, 14))   # the first calm message of each window
_TROUBLE = re.compile(r'увол|начальн|устал|вымот|забол|болит|больниц|умер|похорон|поругал|ссор|проблем|плохо|груст|тяжел|'
                      r'тяжёл|бесит|выбесил|злюсь|обидн|сломал|заглох|долг|деньг|страшно|развод|бросил|одиноко', re.I)


def _counts(user_id: int, character_id: str) -> tuple[int, int]:
    with SessionLocal() as s:
        his = s.scalar(select(func.count(Message.id)).where(
            Message.user_id == user_id, Message.character_id == character_id, Message.role == 'user')) or 0
        photos = s.scalar(select(func.count(PhotoDelivery.id)).where(PhotoDelivery.user_id == user_id)) or 0
        media = s.scalar(select(func.count(Message.id)).where(
            Message.user_id == user_id, Message.media_kind.in_(('photo', 'image')))) or 0
    return int(his), int(photos) + int(media)


def _his_lines(user_id: int, character_id: str, limit: int) -> list[str]:
    with SessionLocal() as s:
        rows = s.scalars(select(Message.content).where(
            Message.user_id == user_id, Message.character_id == character_id, Message.role == 'user')
            .order_by(Message.id.desc()).limit(limit)).all()
    return [str(x or '') for x in reversed(rows)]


def note(user_id: int, character_id: str, name: str = '', said: str = '') -> str:
    """The system note for this reply, or ''. `his` counts his saved messages — the one being answered (`said`)
    is stored only after the reply."""
    try:
        his, photos = _counts(user_id, character_id)
    except Exception:
        return ''
    window = next((w for w in AT if w[0] <= his <= w[1]), None)
    if photos or not window or _TROUBLE.search(said or ''):
        return ''
    if his > window[0]:   # later in the window only when every message before it in the window was a trouble
        try:
            earlier = _his_lines(user_id, character_id, his - window[0])
        except Exception:
            return ''
        if len(earlier) != his - window[0] or not all(_TROUBLE.search(x) for x in earlier):
            return ''
    who = name or 'Ты'
    # V3.116.77: no ready-made phrase — every girl said it word for word
    return (f'[ФОТО — ИСКЛЮЧЕНИЕ ДЛЯ ЭТОЙ РЕПЛИКИ] {who} ещё ни разу не показывала ему себя. В конце ответа, '
            'к месту и в своём характере, кокетливо предложи, чтобы он увидел тебя прямо там, где ты сейчас, и подскажи нажать '
            'на камеру 📸 внизу (она снимает тебя, его самого не видно — его показаться не проси). Своими словами, '
            'одна фраза, без давления; в остальном отвечай на его сообщение как обычно.')

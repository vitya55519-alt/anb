"""V3.71.6: a blurred photo from the heroine in the middle of a chat.

The preview costs $0.00: it is one of her ready reference frames, blurred with
Pillow, and its Telegram file_id is cached per heroine. Nothing is rendered
before the unlock; the paid frame is made only after 1 peach or 29 RUB.
"""
from __future__ import annotations

import io
import logging
import secrets
from datetime import datetime, timedelta

from sqlalchemy import func, select

import config
from models.app_models import ProductEvent, User
from services import dialog_store
from services.db import SessionLocal

logger = logging.getLogger(__name__)

PRODUCT = 'blur_photo_29'
CAPTION = 'Только что сделала этот кадр для тебя, пока никто не видит... Откроешь?'
CAPTIONS = (
    CAPTION,
    'Сфоткалась для тебя в спальне, в самом откровенном, что у меня есть... Лицо видно, остальное размыла 🙈 Хочешь посмотреть?',
    'Это кадр только для тебя, никому больше не отправляла 😏 Один тап, и размытие исчезнет',
)


# V3.116.84: the card for a man outside the CIS
CAPTIONS_EN = (
    'I just took this one for you while nobody was looking… Will you open it?',
    'Took it for you in the bedroom, the boldest one I have… you can see my face, the rest I blurred 🙈 Want to look?',
    'This one is only for you, nobody else has seen it 😏 One tap and the blur is gone',
)


def caption(lang: str = 'ru') -> str:
    import random
    return random.choice(CAPTIONS_EN if lang == 'en' else CAPTIONS)


OPEN_REACTIONS = (
    'ну вот, теперь видишь 😏 только не показывай никому',
    'держи 🙈 я старалась, между прочим',
    'нравится? скажи честно 😌',
)
OPEN_REACTIONS_EN = (
    'there, now you see 😏 just don’t show anyone',
    'here 🙈 I did try, you know',
    'do you like it? be honest 😌',
)


def open_reaction(lang: str = 'ru') -> str:
    import random
    return random.choice(OPEN_REACTIONS_EN if lang == 'en' else OPEN_REACTIONS)

_state = dialog_store.DialogStore('blur_tease')
_file_ids = dialog_store.DialogStore('blur_tease_fileid')
_BLUR_CACHE: dict[str, bytes] = {}


def blur_bytes(source, radius: int | None = None) -> bytes:
    """`source` is a Path or a file-like object; returns a heavily blurred JPEG."""
    from PIL import Image, ImageFilter
    img = Image.open(source).convert('RGB')
    img.thumbnail((900, 1200))
    img = img.filter(ImageFilter.GaussianBlur(radius=radius or config.BLUR_TEASE_RADIUS))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=84)
    return buf.getvalue()


def cached_blur(character_id: str) -> bytes | None:
    return _BLUR_CACHE.get(character_id)


def remember_blur(character_id: str, body: bytes) -> None:
    _BLUR_CACHE[character_id] = body


def cached_file_id(character_id: str) -> str | None:
    try:
        return (_file_ids.get(0) or {}).get(character_id) or None
    except Exception:
        return None


def remember_file_id(character_id: str, file_id: str) -> None:
    try:
        data = dict(_file_ids.get(0) or {})
        data[character_id] = file_id
        _file_ids[0] = data
    except Exception:
        logger.debug('blur file_id cache write failed', exc_info=True)


def _recent_shown(telegram_id: int) -> bool:
    since = datetime.utcnow() - timedelta(hours=config.BLUR_TEASE_COOLDOWN_HOURS)
    with SessionLocal() as s:
        uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
        if not uid:
            return False
        return bool(s.scalar(select(func.count(ProductEvent.id)).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == 'blur_tease_shown',
            ProductEvent.created_at >= since)))


def messages_with(telegram_id: int, character_id: str) -> int:
    from services.anchor_service import user_message_count
    with SessionLocal() as s:
        uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
    return user_message_count(uid, character_id) if uid else 0


def eligible(telegram_id: int, character_id: str, *, adult: bool, premium: bool,
             in_duo: bool = False) -> bool:
    """Not for Premium, not in a duo, 18+ confirmed, ≥ N messages with her, once a day."""
    if not config.BLUR_TEASE_ENABLED or premium or in_duo or not adult:
        return False
    try:
        if messages_with(telegram_id, character_id) < config.BLUR_TEASE_MIN_MESSAGES:
            return False
        return not _recent_shown(telegram_id)
    except Exception:
        logger.warning('blur tease eligibility failed user=%s', telegram_id, exc_info=True)
        return False


def create(telegram_id: int, character_id: str) -> str:
    tease_id = secrets.token_hex(4)
    _state[telegram_id] = {'id': tease_id, 'character_id': character_id, 'done': 0}
    return tease_id


def get(telegram_id: int, tease_id: str) -> dict | None:
    try:
        data = _state.get(telegram_id) or {}
    except Exception:
        return None
    if not data or data.get('id') != tease_id:
        return None
    return dict(data)


def claim(telegram_id: int, tease_id: str) -> dict | None:
    """Mark the tease as being opened; None if it is unknown or already taken."""
    data = get(telegram_id, tease_id)
    if not data or data.get('done'):
        return None
    data['done'] = 1
    try:
        _state[telegram_id] = data
    except Exception:
        return None
    return data


def release(telegram_id: int, tease_id: str) -> None:
    data = get(telegram_id, tease_id)
    if data:
        data['done'] = 0
        try:
            _state[telegram_id] = data
        except Exception:
            pass

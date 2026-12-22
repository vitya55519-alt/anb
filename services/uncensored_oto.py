"""V3.71.6: the one-time 149 RUB offer for 15 minutes after «Без цензуры».

Shown once per user (the `uncensored_oto_shown` event is the source of truth;
its created_at is shown_at), only without active Premium. The package: 7 days
of Premium + 5 photo generations.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import func, select

import config
from models.app_models import ProductEvent, User
from services.db import SessionLocal

logger = logging.getLogger(__name__)

PRODUCT = 'uncensored_oto_149'
TEXT_RU = ('🔥 Запреты сняты — закрытое предложение только на 15 минут! Забери неделю полного безлимита '
           '(Premium) + 5 личных фото за 149 ₽ вместо 249 ₽. После закрытия предложение сгорит.')
EXPIRED_RU = 'Время спецпредложения истекло'

# V3.116.58 (owner: «крипта, звёзды — выходим на мир»): outside Russian the
# card sells the same package for Stars or crypto. {photos} {stars} {full} {min}.
TEXTS = {
    'en': {'card': '🔥 Limits are off — a private offer for {min} minutes only. A week of unlimited Premium + {photos} private photos for {stars} ⭐ instead of {full} ⭐. It burns once closed.',
           'stars': '⭐ Get it for {stars} ⭐', 'crypto': '💎 Pay with crypto', 'no': 'No, thanks',
           'expired': 'The offer has expired', 'title': '⚡ Premium week + {photos} photos',
           'paid': 'That\'s it — a whole week with no limits 😈 and {photos} private shots just for you. Where do we start?'},
    'es': {'card': '🔥 Sin límites: oferta privada solo por {min} minutos. Una semana de Premium ilimitado + {photos} fotos privadas por {stars} ⭐ en vez de {full} ⭐. Al cerrarla, desaparece.',
           'stars': '⭐ Llévatelo por {stars} ⭐', 'crypto': '💎 Pagar con cripto', 'no': 'No, gracias',
           'expired': 'La oferta ha caducado', 'title': '⚡ Semana Premium + {photos} fotos',
           'paid': 'Listo: una semana entera sin límites 😈 y {photos} fotos privadas solo para ti. ¿Por dónde empezamos?'},
    'it': {'card': '🔥 Niente limiti: offerta privata solo per {min} minuti. Una settimana di Premium illimitato + {photos} foto private a {stars} ⭐ invece di {full} ⭐. Chiusa, sparisce.',
           'stars': '⭐ Prendila a {stars} ⭐', 'crypto': '💎 Paga in cripto', 'no': 'No, grazie',
           'expired': 'L\'offerta è scaduta', 'title': '⚡ Settimana Premium + {photos} foto',
           'paid': 'Fatto: una settimana intera senza limiti 😈 e {photos} scatti privati solo per te. Da dove iniziamo?'},
    'fr': {'card': '🔥 Plus de limites : offre privée pendant {min} minutes seulement. Une semaine de Premium illimité + {photos} photos privées pour {stars} ⭐ au lieu de {full} ⭐. Fermée, elle disparaît.',
           'stars': '⭐ Je la prends pour {stars} ⭐', 'crypto': '💎 Payer en crypto', 'no': 'Non, merci',
           'expired': 'L\'offre a expiré', 'title': '⚡ Semaine Premium + {photos} photos',
           'paid': 'Voilà : une semaine entière sans limites 😈 et {photos} photos privées rien que pour toi. On commence par quoi ?'},
    'zh': {'card': '🔥 限制已解除——专属优惠仅限 {min} 分钟。一周无限 Premium + {photos} 张私密照片，只需 {stars} ⭐（原价 {full} ⭐）。关闭后即失效。',
           'stars': '⭐ {stars} ⭐ 立即领取', 'crypto': '💎 加密货币支付', 'no': '不用了，谢谢',
           'expired': '优惠已过期', 'title': '⚡ Premium 一周 + {photos} 张照片',
           'paid': '好啦——整整一周没有任何限制 😈，还有 {photos} 张只给你的私密照片。我们从哪里开始？'},
    'ja': {'card': '🔥 制限解除——{min}分間だけの特別オファー。無制限Premium 1週間＋プライベート写真{photos}枚が {full} ⭐ ではなく {stars} ⭐。閉じると消えます。',
           'stars': '⭐ {stars} ⭐ で受け取る', 'crypto': '💎 暗号資産で支払う', 'no': 'いいえ、結構です',
           'expired': 'オファーの期限が切れました', 'title': '⚡ Premium 1週間＋写真{photos}枚',
           'paid': 'これで丸1週間、制限なしよ 😈 それにあなただけのプライベート写真が{photos}枚。何から始める？'},
    'bn': {'card': '🔥 সব সীমা উঠে গেছে — মাত্র {min} মিনিটের গোপন অফার। এক সপ্তাহ আনলিমিটেড Premium + {photos}টি একান্ত ছবি, {full} ⭐ নয়, মাত্র {stars} ⭐। বন্ধ করলেই শেষ।',
           'stars': '⭐ {stars} ⭐-এ নাও', 'crypto': '💎 ক্রিপ্টোতে পেমেন্ট', 'no': 'না, ধন্যবাদ',
           'expired': 'অফারের সময় শেষ', 'title': '⚡ Premium সপ্তাহ + {photos}টি ছবি',
           'paid': 'ব্যস — পুরো এক সপ্তাহ কোনো সীমা নেই 😈 আর শুধু তোমার জন্য {photos}টি একান্ত ছবি। কোথা থেকে শুরু করব?'},
}


def text(lang: str, key: str) -> str:
    """The abroad line in his language (English for anything unknown), prices filled in."""
    t = TEXTS.get(lang) or TEXTS['en']
    return t[key].format(min=config.UNCENSORED_OTO_MINUTES, photos=config.UNCENSORED_OTO_PHOTOS,
                         stars=config.UNCENSORED_OTO_STARS, full=config.PREMIUM_WEEKLY_STARS)


def payable(telegram_id: int) -> bool:
    """Stars checkout: the window plus 10 minutes of grace for a payment already in the sheet."""
    exp = expires_at(telegram_id)
    return bool(config.UNCENSORED_OTO_ENABLED and exp and datetime.utcnow() < exp + timedelta(minutes=10))


def _uid(s, telegram_id: int):
    return s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))


def shown_at(telegram_id: int) -> datetime | None:
    with SessionLocal() as s:
        uid = _uid(s, telegram_id)
        if not uid:
            return None
        return s.scalar(select(func.min(ProductEvent.created_at)).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == 'uncensored_oto_shown'))


def expires_at(telegram_id: int) -> datetime | None:
    at = shown_at(telegram_id)
    return at + timedelta(minutes=config.UNCENSORED_OTO_MINUTES) if at else None


def seconds_left(telegram_id: int) -> int:
    exp = expires_at(telegram_id)
    if not exp:
        return 0
    return max(0, int((exp - datetime.utcnow()).total_seconds()))


def is_active(telegram_id: int) -> bool:
    return config.UNCENSORED_OTO_ENABLED and seconds_left(telegram_id) > 0


def can_show(telegram_id: int, premium: bool) -> bool:
    """Exactly once, and never to an active Premium user."""
    if not config.UNCENSORED_OTO_ENABLED or premium:
        return False
    return shown_at(telegram_id) is None


def mark_shown(telegram_id: int) -> bool:
    """Record the single showing; False when it was already recorded."""
    from services.analytics_service import track_event
    with SessionLocal() as s:
        uid = _uid(s, telegram_id)
    if not uid or shown_at(telegram_id) is not None:
        return False
    track_event(uid, 'uncensored_oto_shown', value=float(config.UNCENSORED_OTO_RUB),
                metadata={'minutes': config.UNCENSORED_OTO_MINUTES})
    return True

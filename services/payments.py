from datetime import datetime, timedelta, timezone
import logging
from sqlalchemy import case, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from services.db import SessionLocal
from models.app_models import Subscription, StarTransaction, User
from config import PREMIUM_TRIAL_STARS, PREMIUM_TRIAL_DAYS, PREMIUM_MONTHLY_STARS, PREMIUM_MONTHLY_PHOTO_CREDITS, PREMIUM_WEEKLY_STARS, PREMIUM_WEEKLY_PHOTO_CREDITS, PREMIUM_QUARTERLY_STARS, PREMIUM_QUARTERLY_PHOTO_CREDITS, PHOTO_COST_STARS, CUSTOM_PHOTO_COST_STARS, VIDEO_COST_STARS, VIDEO_PREMIUM_FREE_DAILY, PREMIUM_DISCOUNT_STARS, PEACH_PACK_10_STARS, PEACH_PACK_30_STARS, PEACH_PACK_100_STARS, PEACH_PACK_CREDITS, PEACH_SCALE, PEACH_CUSTOM_UNIT, BONUS_PHOTO_ENABLED
from config import STARTER_PACK_STARS
from services.access_service import is_premium

logger = logging.getLogger(__name__)

def _credits_plus(amount):
    """V3.58.0: «balance + amount» evaluated inside the UPDATE, so a top-up
    racing a spend can never overwrite it with a stale balance."""
    return func.coalesce(User.photo_credits, 0) + int(amount)


def _bonus_plus(amount):
    """V3.123.0: same atomic «+amount» for the bonus wallet."""
    return func.coalesce(User.bonus_peaches, 0) + int(amount)

PRODUCTS={"photo":PHOTO_COST_STARS,"custom_photo":CUSTOM_PHOTO_COST_STARS,"premium_month":PREMIUM_MONTHLY_STARS,"premium_month_discount":PREMIUM_DISCOUNT_STARS,"premium_week":PREMIUM_WEEKLY_STARS,"premium_trial":PREMIUM_TRIAL_STARS,"premium_quarter":PREMIUM_QUARTERLY_STARS,"video":VIDEO_COST_STARS,"peach_pack_10":PEACH_PACK_10_STARS,"peach_pack_30":PEACH_PACK_30_STARS,"peach_pack_100":PEACH_PACK_100_STARS,"starter_pack":STARTER_PACK_STARS}

def starter_pack_eligible(telegram_id: int) -> bool:
    """V3.168.1: the 15 ⭐ starter pack is one per account, ever (Stars or Platega
    — both write a 'purchase' row with product 'starter_pack')."""
    try:
        from config import STARTER_PACK_ENABLED
        if not STARTER_PACK_ENABLED:
            return False
        with SessionLocal() as s:
            uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
            if not uid:
                return True
            return not s.scalar(select(func.count(StarTransaction.id)).where(
                StarTransaction.user_id == uid, StarTransaction.transaction_type == 'purchase',
                StarTransaction.product == 'starter_pack'))
    except Exception:
        return False


def trial_eligible(telegram_id: int) -> bool:
    """V3.88.0: the 3-day trial is for people who never bought Premium and
    are not Premium right now (one cheap first purchase per user)."""
    try:
        if is_premium(telegram_id):
            return False
        with SessionLocal() as s:
            user = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
            if not user:
                return True
            bought = s.scalar(select(func.count(StarTransaction.id)).where(
                StarTransaction.user_id == user.id,
                StarTransaction.product.like('premium%')))
            return not bought
    except Exception:
        logger.exception('trial eligibility check failed user=%s', telegram_id)
        return False


def record_payment(telegram_id:int, product:str, stars:int, charge_id:str, provider:str="stars", provider_payload:str|None=None):
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        if s.scalar(select(StarTransaction).where(StarTransaction.telegram_charge_id==charge_id)): return
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        if not user: raise ValueError("user not found")
        s.add(StarTransaction(
            user_id=user.id,
            transaction_type="purchase",
            product=product,
            stars=stars,
            telegram_charge_id=charge_id,
            provider=provider,
            provider_payload=provider_payload,
        ))
        if product in {"premium_month","premium_month_discount","premium_week","premium_quarter","premium_trial"} or product == "premium_month_vip":
            # V3.34.1: premium_week grants 7 days + the weekly credit share;
            # V3.43.0: premium_quarter grants 90 days + three credit shares;
            # the monthly plans keep 30 days + the monthly share.
            if product == "premium_week":
                days, credits = 7, PREMIUM_WEEKLY_PHOTO_CREDITS
            elif product == "premium_trial":
                # V3.88.0: the 99 ₽ first-purchase trial — Premium only, no gift.
                days, credits = PREMIUM_TRIAL_DAYS, 0
            elif product == "premium_quarter":
                days, credits = 90, PREMIUM_QUARTERLY_PHOTO_CREDITS
            else:
                days, credits = 30, PREMIUM_MONTHLY_PHOTO_CREDITS
            current=s.scalar(select(Subscription).where(Subscription.user_id==user.id,Subscription.status=="active",Subscription.expires_at>now).order_by(Subscription.expires_at.desc()))
            start=current.expires_at if current and current.expires_at and current.expires_at>now else now
            s.add(Subscription(user_id=user.id,plan="premium",status="active",stars_amount=stars,started_at=now,expires_at=start+timedelta(days=days),telegram_charge_id=charge_id))
            user.photo_credits=_credits_plus(credits)
            try:
                from services.gamification_service import unlock_achievement
                unlock_achievement(telegram_id, 'premium_member')
            except Exception:
                pass
        elif product == "undress_one":
            # V3.132.0: one «Раздеть» bought on its own (committed below with the ledger row).
            pass
        elif product == "uncensored_unlock":
            # V3.169: «Без цензуры» for good — granted in the same commit as the ledger row.
            if not user.uncensored_unlocked_at:
                user.uncensored_unlocked_at = now
        elif product == "uncensored_oto_149":
            # V3.71.6: 7 days of Premium (from the end of the current one) + 5 photos.
            from config import UNCENSORED_OTO_DAYS, UNCENSORED_OTO_PHOTOS
            current=s.scalar(select(Subscription).where(Subscription.user_id==user.id,Subscription.status=="active",Subscription.expires_at>now).order_by(Subscription.expires_at.desc()))
            start=current.expires_at if current and current.expires_at and current.expires_at>now else now
            s.add(Subscription(user_id=user.id,plan="premium",status="active",stars_amount=stars,started_at=now,expires_at=start+timedelta(days=UNCENSORED_OTO_DAYS),telegram_charge_id=charge_id))
            user.photo_credits=_credits_plus(UNCENSORED_OTO_PHOTOS * PEACH_SCALE)
        elif product == "blur_photo_29":
            # V3.71.6: ledger row only — the frame is rendered by the unlock hook.
            pass
        elif product in {"photo","custom_photo"}:
            # V3.65.0: one photo credit is PEACH_SCALE peaches now.
            user.photo_credits=_credits_plus(PEACH_SCALE)
        elif product in PEACH_PACK_CREDITS:
            # V3.43.1: the peach pack ladder grants the whole pack at once.
            user.photo_credits=_credits_plus(PEACH_PACK_CREDITS[product])
        elif product.startswith('peach_custom_'):
            # V3.44.23: the custom-peach tile — the count is encoded in the key.
            # V3.65.0: the key counts units of PEACH_CUSTOM_UNIT peaches.
            try:
                _n = max(1, int(product.split('_')[-1]))
            except (ValueError, IndexError):
                _n = 1
            user.photo_credits=_credits_plus(_n * PEACH_CUSTOM_UNIT)
        try:
            s.commit()
        except IntegrityError:
            # V3.58.0: a concurrent copy of the same payment callback won the
            # race on the unique telegram_charge_id — already credited once.
            s.rollback()
            logger.info('duplicate payment ignored charge=%s', charge_id)
            return
        payer_user_id = user.id
    if product == 'starter_pack':
        try:
            from services.analytics_service import track_event
            track_event(payer_user_id, 'starter_pack_bought', value=stars, metadata={'provider': provider})
        except Exception:
            logger.debug('starter pack event failed', exc_info=True)
    if product == "uncensored_unlock":
        try:
            from services.analytics_service import track_event
            _rub = None
            if provider == 'platega':
                import re as _re
                _m = _re.search(r'amount=([0-9.]+)', provider_payload or '')
                _rub = float(_m.group(1)) if _m else None
            track_event(payer_user_id, 'uncensored_bought',
                        value=float(stars or 0) if provider != 'platega' else float(_rub or 0),
                        metadata={'provider': provider,
                                  'currency': 'RUB' if provider == 'platega' else 'XTR'})
        except Exception:
            logger.debug('uncensored bought event failed', exc_info=True)
    # V3.116.84: a Stars unlock of the blurred frame is counted when the frame is opened, not here
    if product == "uncensored_oto_149" or (product == "blur_photo_29" and provider == 'platega'):
        try:
            from services.analytics_service import track_event
            _name = 'uncensored_oto_paid' if product == "uncensored_oto_149" else 'blur_tease_unlocked'
            _meta = {'provider': provider, 'product': product}
            if product == "blur_photo_29":
                _meta['method'] = 'rub'
            track_event(payer_user_id, _name, metadata=_meta)
        except Exception:
            logger.debug('oto/blur paid event failed', exc_info=True)
    if product == "undress_one":
        from services import undress_credits
        undress_credits.add(telegram_id, 1)
    # V3.37.0: after the purchase commits, credit the payer's referrer in the
    # partner ledger (money commission). Outside the payment transaction on
    # purpose — a ledger failure must never roll back the user's purchase.
    try:
        from services import partner_service
        partner_service.accrue_commission(
            payer_user_id, product, stars, charge_id, provider=provider, provider_payload=provider_payload,
        )
    except Exception:
        logger.exception('partner commission accrual failed user=%s charge=%s', telegram_id, charge_id)

def consume_photo_credit(telegram_id:int)->bool:
    # V3.65.0: one photo credit = PEACH_SCALE peaches.
    # V3.123.0: a photo is a paid render — bought peaches only.
    return spend_peaches(telegram_id, PEACH_SCALE, paid_only=True)


# V3.44.2: spend multiple peaches at once (e.g. for constructor)
def spend_peaches(telegram_id: int, amount: int, *, paid_only: bool = False) -> bool:
    """Deduct `amount` peaches from user balance. Returns True if successful.

    V3.58.0: one conditional UPDATE instead of read-then-write, so two taps
    landing at the same moment can never both pass the balance check and
    drive the balance negative (double spend).

    V3.123.0: owner — «баланс разделить: бонусный за задания и канал, и
    покупной». Two wallets: ``photo_credits`` holds bought peaches (packs,
    Premium gift, admin grants, refunds of paid spends) and ``bonus_peaches``
    holds the free ones (missions, channel, referrals, daily gift, promo).
    ``paid_only`` spends (every photo / video / circle render — the things
    that cost real money at SpicyAPI) take bought peaches only. Other spends
    (wardrobe, dates, constructor…) take the bonus first, then bought.
    Both columns are read before either is written inside the single UPDATE,
    so the split is exact and atomic."""
    amount = int(amount)
    if amount <= 0:
        return amount == 0
    paid = func.coalesce(User.photo_credits, 0)
    bonus = func.coalesce(User.bonus_peaches, 0)
    with SessionLocal() as s:
        if paid_only:
            stmt = (update(User)
                    .where(User.telegram_id == str(telegram_id), paid >= amount)
                    .values(photo_credits=paid - amount))
        else:
            from_bonus = case((bonus >= amount, amount), else_=bonus)
            stmt = (update(User)
                    .where(User.telegram_id == str(telegram_id), paid + bonus >= amount)
                    .values(bonus_peaches=bonus - from_bonus,
                            photo_credits=paid - (amount - from_bonus)))
        result = s.execute(stmt.execution_options(synchronize_session=False))
        s.commit()
        return result.rowcount == 1

def spend_peaches_split(telegram_id: int, amount: int) -> tuple[int, int] | None:
    """spend_peaches() for a spend that may have to be given back: bonus first,
    and it says who paid — (from_bonus, from_paid), or None when short."""
    amount = int(amount)
    if amount <= 0:
        return (0, 0) if amount == 0 else None
    paid = func.coalesce(User.photo_credits, 0)
    bonus = func.coalesce(User.bonus_peaches, 0)
    for _ in range(5):   # the UPDATE only lands on the balance it was computed from
        with SessionLocal() as s:
            row = s.execute(select(paid, bonus).where(User.telegram_id == str(telegram_id))).first()
            if not row or int(row[0]) + int(row[1]) < amount:
                return None
            have_paid, have_bonus = int(row[0]), int(row[1])
            from_bonus = max(0, min(have_bonus, amount))
            result = s.execute(update(User)
                               .where(User.telegram_id == str(telegram_id), paid == have_paid, bonus == have_bonus)
                               .values(bonus_peaches=have_bonus - from_bonus,
                                       photo_credits=have_paid - (amount - from_bonus))
                               .execution_options(synchronize_session=False))
            s.commit()
            if result.rowcount == 1:
                return from_bonus, amount - from_bonus
    return None


def split_part(split: tuple[int, int], amount: int) -> tuple[int, int]:
    """The share of a spend to give back when only part of it was not delivered
    (the photo inside a purchase): bought peaches first, never more than paid."""
    from_bonus, from_paid = split
    paid_back = min(from_paid, max(0, int(amount)))
    return min(from_bonus, max(0, int(amount)) - paid_back), paid_back


def refund_peaches(telegram_id: int, split: tuple[int, int]) -> int:
    """V3.116.95: a failed delivery returns every peach to the wallet it came
    from — a bonus peach must not come back as a bought one (bought peaches pay
    for renders). Returns how many went back."""
    from_bonus, from_paid = split
    if from_bonus + from_paid <= 0:
        return 0
    with SessionLocal() as s:
        s.execute(update(User).where(User.telegram_id == str(telegram_id))
                  .values(bonus_peaches=_bonus_plus(from_bonus), photo_credits=_credits_plus(from_paid))
                  .execution_options(synchronize_session=False))
        s.commit()
    return from_bonus + from_paid


def refund_constructor_peaches(telegram_id: int, cost: int, reason: str) -> None:
    """The constructor is refunded later, by another task or after a restart:
    its purchase row remembers how much of the price was bonus («bonus:N»).
    A row without the note (bought before V3.116.95) goes back as bought."""
    with SessionLocal() as s:
        note = s.scalar(select(StarTransaction.provider_payload)
                        .join(User, User.id == StarTransaction.user_id)
                        .where(User.telegram_id == str(telegram_id),
                               StarTransaction.product == 'constructor_peaches')
                        .order_by(StarTransaction.id.desc()).limit(1))
    head, _, tail = str(note or '').partition(':')
    from_bonus = min(int(cost), int(tail)) if head == 'bonus' and tail.isdigit() else 0
    if from_bonus:
        grant_photo_credits(telegram_id, from_bonus, f'{reason}:bonus', bonus=True)
    if int(cost) > from_bonus:
        grant_photo_credits(telegram_id, int(cost) - from_bonus, reason, bonus=False)


def get_photo_credits(telegram_id:int)->int:
    """The whole peach balance (bought + bonus) — what the user sees."""
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        return int((user.photo_credits or 0) + (user.bonus_peaches or 0)) if user else 0


def get_paid_peaches(telegram_id:int)->int:
    """V3.123.0: bought peaches only — what a render (paid_only) may spend."""
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        return int(user.photo_credits or 0) if user else 0


def get_bonus_peaches(telegram_id:int)->int:
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        return int(user.bonus_peaches or 0) if user else 0


MSK_OFFSET = timedelta(hours=3)


def _bonus_photo_day_start(now: datetime | None = None) -> datetime:
    """Полночь МСК текущих суток как наивная UTC-метка — тот же рубеж, с которого
    считает день остальные дневные счётчики бота (daily_limit.msk_today)."""
    local = (now or datetime.now(timezone.utc)).astimezone(timezone(MSK_OFFSET))
    return (local.replace(hour=0, minute=0, second=0, microsecond=0) - MSK_OFFSET).replace(tzinfo=None)


def bonus_photo_open(telegram_id: int) -> bool:
    """V3.167.1 (владелец: «на одно фото можно заработать»): свободен ли ещё
    сегодняшний кадр за заработанные персики. Это только проверка для гейта —
    списание ниже перепроверяет штамп внутри своего UPDATE."""
    if not BONUS_PHOTO_ENABLED:
        return False
    with SessionLocal() as s:
        stamp = s.scalar(select(User.bonus_photo_at).where(User.telegram_id == str(telegram_id)))
    return stamp is None or stamp < _bonus_photo_day_start()


def photo_peaches_ready(telegram_id: int, amount: int) -> bool:
    """Можно ли вообще оплатить кадр: купленными персиками — всегда, заработанными
    — один раз в сутки."""
    amount = int(amount)
    if get_paid_peaches(telegram_id) >= amount:
        return True
    return bonus_photo_open(telegram_id) and get_bonus_peaches(telegram_id) >= amount


def spend_photo_peaches(telegram_id: int, amount: int) -> str:
    """Списание одного «Раздеть»: 'paid' с купленных, 'bonus' с сегодняшнего
    бонусного слота, '' когда не хватает ни того ни другого. Обе ветки — один
    условный UPDATE (V3.58.0), поэтому два тапа в одну секунду не могут пройти
    проверку баланса вдвоём и не могут взять один и тот же бонусный слот."""
    amount = int(amount)
    if spend_peaches(telegram_id, amount, paid_only=True):
        return 'paid'
    if not BONUS_PHOTO_ENABLED:
        return ''
    bonus = func.coalesce(User.bonus_peaches, 0)
    with SessionLocal() as s:
        result = s.execute(update(User)
                           .where(User.telegram_id == str(telegram_id),
                                  bonus >= amount,
                                  or_(User.bonus_photo_at.is_(None),
                                      User.bonus_photo_at < _bonus_photo_day_start()))
                           .values(bonus_peaches=bonus - amount,
                                   bonus_photo_at=datetime.now(timezone.utc).replace(tzinfo=None))
                           .execution_options(synchronize_session=False))
        s.commit()
        return 'bonus' if result.rowcount == 1 else ''


def peach_wallet(telegram_id:int)->dict:
    """{'paid', 'bonus', 'total'} in one read for the UI."""
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        paid=int(user.photo_credits or 0) if user else 0
        bonus=int(user.bonus_peaches or 0) if user else 0
        return {'paid': paid, 'bonus': bonus, 'total': paid + bonus}


def grant_photo_credits(telegram_id:int, amount:int, reason:str="bonus", *, bonus:bool=True)->int:
    """Add bonus photo credits to a user. Idempotent per (reason, user): a second
    call with the same reason is a no-op and returns -1, so milestone/streak
    rewards can never be double-granted even if the triggering code runs twice.
    Returns the new balance, 0 if the user is unknown, or -1 if already granted.

    V3.123.0: lands in the bonus wallet by default (missions, channel, streaks,
    promo, scenario taps); ``bonus=False`` for refunds of bought peaches.
    """
    marker=f"credit_grant:{reason}:{telegram_id}"
    with SessionLocal() as s:
        if s.scalar(select(StarTransaction).where(StarTransaction.telegram_charge_id==marker)):
            return -1
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        if not user:
            return 0
        if bonus:
            user.bonus_peaches=_bonus_plus(max(0,int(amount)))
        else:
            user.photo_credits=_credits_plus(max(0,int(amount)))
        s.add(StarTransaction(user_id=user.id,transaction_type="grant",product=reason,stars=0,telegram_charge_id=marker))
        try:
            s.commit()
        except IntegrityError:
            s.rollback()
            return -1
        s.refresh(user)
        return int((user.photo_credits or 0) + (user.bonus_peaches or 0))


def has_credit_grant(telegram_id:int, reason:str)->bool:
    """V3.43.0: whether a reason-marker grant already landed — lets the UI show
    «bonus already received» without triggering the grant itself."""
    marker=f"credit_grant:{reason}:{telegram_id}"
    with SessionLocal() as s:
        return bool(s.scalar(select(StarTransaction).where(StarTransaction.telegram_charge_id==marker)))


def revoke_photo_credits(telegram_id:int, amount:int, reason:str)->int:
    """V3.43.0: mirror of grant_photo_credits for the channel bonus — «при
    отписке бонус аннулируется». Subtracts the bonus (never below zero) and
    drops the marker so re-subscribing can grant it again. Returns the new
    balance, or -1 when there was nothing to revoke."""
    marker=f"credit_grant:{reason}:{telegram_id}"
    with SessionLocal() as s:
        tx=s.scalar(select(StarTransaction).where(StarTransaction.telegram_charge_id==marker))
        if not tx: return -1
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        if not user: return -1
        s.delete(tx)
        amount=max(0, int(amount))
        # V3.123.0: the channel bonus lives in the bonus wallet — take it back
        # from there first, the remainder (if he already spent it) from bought.
        from_bonus=min(int(user.bonus_peaches or 0), amount)
        user.bonus_peaches=int(user.bonus_peaches or 0)-from_bonus
        user.photo_credits=max(0, (user.photo_credits or 0)-(amount-from_bonus))
        s.commit()
        return int((user.photo_credits or 0) + (user.bonus_peaches or 0))


def charge_recorded(charge_id: str) -> bool:
    """V3.116.84: whether this payment is already in the ledger (a redelivered Stars update)."""
    with SessionLocal() as s:
        return bool(s.scalar(select(StarTransaction.id).where(StarTransaction.telegram_charge_id == charge_id)))


def record_refund(telegram_id:int, charge_id:str, stars:int=0, product:str='refund'):
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        if not user: return False
        marker=f'refund:{charge_id}'
        if s.scalar(select(StarTransaction).where(StarTransaction.telegram_charge_id==marker)): return True
        s.add(StarTransaction(user_id=user.id,transaction_type='refund',product=product,stars=-abs(int(stars or 0)),telegram_charge_id=marker))
        s.commit(); return True


def grant_premium(telegram_id:int, days:int=30)->bool:
    """Admin tool: activate Premium for testing without a real Stars payment."""
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        if not user: return False
        if s.scalar(select(Subscription).where(Subscription.user_id==user.id,Subscription.status=="active",Subscription.expires_at>now)):
            return True
        s.add(Subscription(user_id=user.id,plan="premium",status="active",stars_amount=0,started_at=now,expires_at=now+timedelta(days=days),telegram_charge_id=f"admin_grant:{int(now.timestamp())}"))
        user.photo_credits=_credits_plus(PREMIUM_MONTHLY_PHOTO_CREDITS)
        s.commit(); return True


def revoke_premium(telegram_id:int)->bool:
    """Admin tool: turn Premium off for testing. Photo credits are kept."""
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        user=s.scalar(select(User).where(User.telegram_id==str(telegram_id)))
        if not user: return False
        active=s.scalars(select(Subscription).where(Subscription.user_id==user.id,Subscription.status=="active",Subscription.expires_at>now)).all()
        if not active: return False
        for sub in active:
            sub.status='cancelled'; sub.expires_at=now
        s.commit(); return True


def expire_stale_subscriptions() -> int:
    """V3.159.1: in the 13.11 dump every one of the 31 subscription rows said
    'active', 29 of them expired months ago. Nothing grants Premium from them
    (all readers compare expires_at), so the state was only ever lying — to the
    owner reading a dump and to any query that forgets the date. Stamp the
    truth once a day instead of filtering around it forever."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        rows = s.scalars(select(Subscription).where(
            Subscription.status == "active",
            Subscription.expires_at.is_not(None),
            Subscription.expires_at <= now,
        )).all()
        for sub in rows:
            sub.status = 'expired'
        s.commit()
        return len(rows)


def revoke_all_premium()->int:
    """V3.56.0 admin tool: cancel every currently-active Premium subscription in
    one shot (the test/admin grants). History rows are kept and photo credits
    are left untouched — only the live entitlement is pulled. Returns the number
    of subscriptions revoked."""
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    with SessionLocal() as s:
        active=s.scalars(select(Subscription).where(Subscription.status=="active",Subscription.expires_at>now)).all()
        for sub in active:
            sub.status='cancelled'; sub.expires_at=now
        s.commit()
        return len(active)


def _today_utc() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def has_monthly_premium(telegram_id: int) -> bool:
    """V3.112.0: an active Premium bought for a month or longer (month,
    discounted / VIP month, quarter, or an admin grant of 28+ days). The
    3-day trial, the week and the free demo do not count."""
    from config import VIDEO_MIN_PLAN_DAYS
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    try:
        with SessionLocal() as s:
            user = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
            if not user:
                return False
            subs = s.scalars(select(Subscription).where(
                Subscription.user_id == user.id, Subscription.status == "active",
                Subscription.expires_at > now)).all()
            for sub in subs:
                if sub.started_at and sub.expires_at and \
                        sub.expires_at - sub.started_at >= timedelta(days=VIDEO_MIN_PLAN_DAYS):
                    return True
            return False
    except Exception:
        logger.exception('monthly premium check failed user=%s', telegram_id)
        return False


def premium_video_free_left(telegram_id: int) -> int:
    """Photo-animation slots left today (monthly Premium only, V3.112.0)."""
    if not VIDEO_PREMIUM_FREE_DAILY or not has_monthly_premium(telegram_id):
        return 0
    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        if not user:
            return 0
        if (user.video_free_date or '') != _today_utc():
            return VIDEO_PREMIUM_FREE_DAILY
        return max(0, VIDEO_PREMIUM_FREE_DAILY - int(user.video_free_used or 0))


def consume_premium_video_free(telegram_id: int) -> bool:
    """Atomically consume one monthly-Premium animation slot for today."""
    if not VIDEO_PREMIUM_FREE_DAILY or not has_monthly_premium(telegram_id):
        return False
    today = _today_utc()
    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.telegram_id == str(telegram_id)))
        if not user:
            return False
        if (user.video_free_date or '') != today:
            user.video_free_date = today
            user.video_free_used = 0
        if int(user.video_free_used or 0) >= VIDEO_PREMIUM_FREE_DAILY:
            s.commit()
            return False
        # V3.124.0: the plan's animation total (month 2, quarter 4 by default).
        from services import trial_caps
        if not trial_caps.take_animation(telegram_id):
            s.commit()
            return False
        user.video_free_used = int(user.video_free_used or 0) + 1
        s.commit()
        return True

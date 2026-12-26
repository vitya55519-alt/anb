from __future__ import annotations

import asyncio
import logging
import threading
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func

from services.db import SessionLocal
from services.user_service import ensure_user, get_user
from services.analytics_service import track_event
from models.app_models import User, ProductEvent, StarTransaction
from config import (
    REFERRAL_REFERRER_CREDITS,
    REFERRAL_INVITEE_CREDITS,
    REFERRAL_REFERRER_PHOTOS,
    REFERRAL_PHOTO_MONTHLY_CAP,
    CHAT_PHOTO_PEACH_COST,
    REFERRAL_QUALIFY_MESSAGES,
    FIRST_START_BONUS_CREDITS,
    FIRST_START_PREMIUM_TRIAL_DAYS,
)

logger = logging.getLogger(__name__)

# Per-user lock guards against double-granting a bonus/referral on rapid
# concurrent /start re-entries or parallel background jobs. It is coarse
# (process-local) but sufficient for a single-worker Railway deployment.
_bonus_locks: dict[int, asyncio.Lock] = {}


def _user_lock(telegram_id: int) -> asyncio.Lock:
    lock = _bonus_locks.get(telegram_id)
    if lock is None:
        lock = asyncio.Lock()
        _bonus_locks[telegram_id] = lock
    return lock


# Public alias used by main.py handlers to guard referral/bonus application.
referral_user_lock = _user_lock


# Bridge between /start (which sees the deep-link payload) and consent_accept
# (which grants the bonus). V3.63.6: persisted in dialog_sessions — it used to
# be in-memory only, so every Railway redeploy between a friend opening the
# link and pressing «18+» silently dropped the referral (the owner's own
# invite to his wife was lost this way). Kept for 24h (stale-session sweep).
_pending_referrals: dict[int, tuple[int, float]] = {}
_PENDING_TTL_SECONDS = 24 * 60 * 60
_pending_store = None


def _store():
    global _pending_store
    if _pending_store is None:
        from services import dialog_store
        _pending_store = dialog_store.DialogStore('pending_referral')
    return _pending_store


def remember_referral(invitee_telegram_id: int, referrer_telegram_id: int) -> None:
    """Stash the referrer id from the deep-link payload until consent is accepted.

    Only people who have not accepted the 18+ terms yet (i.e. new to the bot)
    are stashed — an existing user tapping a friend's link earns nobody a bonus."""
    if invitee_telegram_id == referrer_telegram_id:
        return
    try:
        from services.consent_service import has_accepted
        if has_accepted(invitee_telegram_id):
            logger.info('referral ignored (already a user) invitee=%s referrer=%s',
                        invitee_telegram_id, referrer_telegram_id)
            return
    except Exception:
        logger.exception('referral consent check failed invitee=%s', invitee_telegram_id)
    entry = (referrer_telegram_id, _now().timestamp())
    _pending_referrals[invitee_telegram_id] = entry
    try:
        _store()[invitee_telegram_id] = {'ref': int(referrer_telegram_id), 'ts': entry[1]}
    except Exception:
        logger.exception('referral stash persist failed invitee=%s', invitee_telegram_id)
    logger.info('referral stashed invitee=%s referrer=%s', invitee_telegram_id, referrer_telegram_id)


def pending_referral(invitee_telegram_id: int) -> int | None:
    """Return a still-valid pending referrer id, or None if expired/absent."""
    entry = _pending_referrals.pop(invitee_telegram_id, None)
    try:
        stored = _store().pop(invitee_telegram_id, None)
    except Exception:
        stored = None
    # the store hands back a dict-like wrapper, not a plain dict
    if not entry and stored is not None and hasattr(stored, 'get') and stored.get('ref'):
        entry = (int(stored.get('ref')), float(stored.get('ts') or 0))
    if not entry:
        return None
    referrer_id, created_at_ts = entry
    if _now().timestamp() - created_at_ts > _PENDING_TTL_SECONDS:
        return None
    return referrer_id

# How fresh User.created_at must be for this /start to count as the user's
# very first contact with the bot. ensure_user() creates the row on first
# contact and referral/bonus processing runs synchronously right after, so a
# short window is enough and avoids re-granting bonuses to returning users.
# V3.63.6: was 5 minutes — a friend who read the welcome screen for longer
# than that before pressing «18+» was rejected as «not new». The stash above
# only accepts people who never accepted the terms, so a day is safe.
_NEW_USER_WINDOW = timedelta(hours=24)


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_referral_payload(args: str | None) -> int | None:
    """Extract a referrer telegram id from the /start deep-link payload.

    Supported formats: `ref_<id>`, `ref-<id>`, `ref<id>`, or a bare numeric id.
    Returns None when the payload is empty or not a referral link.
    """
    if not args:
        return None
    args = args.strip()
    if args.lower().startswith("ref"):
        payload = args[3:].lstrip("_-")
        if payload.isdigit():
            return int(payload)
    if args.isdigit():
        return int(args)
    return None


def parse_source_payload(args: str | None) -> tuple[str | None, int | None]:
    """V3.47.0: return (source_tag, share_referrer_id) from a deep-link payload.

    Supports ``src_<tag>`` (an ad / content / catalogue source code) and
    ``src_share_<uid>`` (a friend's shared photo — tags the installer
    ``share:<uid>`` AND lets the caller credit ``uid`` as the referrer). Any
    other payload (a plain ``ref_`` link) returns ``(None, None)`` so the
    existing referral path is left completely untouched.
    """
    if not args:
        return None, None
    a = args.strip().lower()
    if not a.startswith("src"):
        return None, None
    payload = a[3:].lstrip("_-")
    if not payload:
        return None, None
    if payload.startswith("share"):
        uid = payload[5:].lstrip("_")
        if uid.isdigit():
            return f"share:{uid}", int(uid)
        return "share", None
    return payload[:48], None


def set_source(telegram_id: int, source_tag: str) -> bool:
    """Persist the acquisition source on the user's FIRST touch only.

    Never overwrites an existing tag (first touch wins), so re-running /start or
    a later ad click can't hijack the original attribution. Returns True when a
    new tag was written. Fail-silent for a non-existent row.
    """
    if not source_tag:
        return False
    uid = ensure_user(telegram_id)
    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.id == uid))
        if not user or (user.source_tag or ""):
            return False
        user.source_tag = str(source_tag)[:48]
        s.commit()
    track_event(uid, "source_attribution", metadata={"src": str(source_tag)[:48]})
    return True


def _is_freshly_created(telegram_id: int) -> bool:
    uid = ensure_user(telegram_id)
    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.id == uid))
        if not user or not user.created_at:
            return False
        return _now() - user.created_at <= _NEW_USER_WINDOW


def _event_count(uid: int, event_name: str) -> int:
    with SessionLocal() as s:
        return int(s.scalar(
            select(func.count()).select_from(ProductEvent).where(
                ProductEvent.user_id == uid,
                ProductEvent.event_name == event_name,
            )
        ) or 0)


def apply_first_start_bonuses(telegram_id: int) -> dict:
    """Grant the welcome bonus to a brand-new user, once.

    Grants FIRST_START_BONUS_CREDITS photo credits (default 2) so the user
    can generate a photo immediately without paying, and optionally
    FIRST_START_PREMIUM_TRIAL_DAYS of Premium (default 0 = disabled).
    Idempotent: guarded by the `first_start_bonus` ProductEvent.
    """
    uid = ensure_user(telegram_id)

    if _event_count(uid, "first_start_bonus") > 0:
        return {"credits": 0, "trial_days": 0, "already_granted": True}

    if not _is_freshly_created(telegram_id):
        # Existing user re-running /start: no bonus, no event recorded so a
        # genuinely new signup later is never blocked by this check.
        return {"credits": 0, "trial_days": 0, "already_granted": False}

    granted_credits = 0
    with SessionLocal() as s:
        user = s.scalar(select(User).where(User.id == uid))
        if not user:
            return {"credits": 0, "trial_days": 0, "already_granted": False}
        if FIRST_START_BONUS_CREDITS > 0:
            user.bonus_peaches = (user.bonus_peaches or 0) + FIRST_START_BONUS_CREDITS
            granted_credits = FIRST_START_BONUS_CREDITS
        # Idempotency marker is recorded in the SAME transaction as the credit
        # grant, so a crash between credit update and analytics event can't
        # leave the user without their bonus (or with a doubled one).
        s.add(ProductEvent(
            user_id=uid,
            event_name="first_start_bonus",
            value=float(granted_credits),
            metadata_json=__import__("json").dumps({"credits": granted_credits}, ensure_ascii=False),
        ))
        s.commit()

    track_event(uid, "first_start_bonus", value=float(granted_credits), metadata={"credits": granted_credits})

    granted_trial_days = 0
    if FIRST_START_PREMIUM_TRIAL_DAYS > 0:
        from services.payments import grant_premium
        if grant_premium(telegram_id, days=FIRST_START_PREMIUM_TRIAL_DAYS):
            granted_trial_days = FIRST_START_PREMIUM_TRIAL_DAYS

    return {"credits": granted_credits, "trial_days": granted_trial_days, "already_granted": False}


def apply_referral(invitee_telegram_id: int, referrer_telegram_id: int) -> dict:
    """Record a referral once per invitee. V3.80.0: no peaches yet — both sides
    get theirs from qualify_referral once the friend has written
    REFERRAL_QUALIFY_MESSAGES real messages. The partner link (money share)
    is still made right away.

    Guards: no self-referral, no double-recording an invitee, only genuinely
    new invitees count.
    """
    if invitee_telegram_id == referrer_telegram_id:
        return {"status": "self_referral", "awarded": False}

    referrer_user = get_user(referrer_telegram_id)
    if not referrer_user:
        return {"status": "unknown_referrer", "awarded": False}

    invitee_uid = ensure_user(invitee_telegram_id)

    if _event_count(invitee_uid, "referral_invited") > 0:
        return {"status": "already_referred", "awarded": False}

    if not _is_freshly_created(invitee_telegram_id):
        return {"status": "not_new", "awarded": False}

    referrer_uid = referrer_user.id
    import json as _json
    with SessionLocal() as s:
        s.add(ProductEvent(
            user_id=invitee_uid,
            event_name="referral_invited",
            value=0.0,
            metadata_json=_json.dumps({"referrer_telegram_id": str(referrer_telegram_id), "pending": True},
                                      ensure_ascii=False),
        ))
        s.add(ProductEvent(
            user_id=referrer_uid,
            event_name="referral_pending",
            value=0.0,
            metadata_json=_json.dumps({"invitee_telegram_id": str(invitee_telegram_id)}, ensure_ascii=False),
        ))
        s.commit()
    _settled.discard(int(invitee_telegram_id))

    # V3.37.0: persist the permanent invitee→referrer link for the partner
    # program (money commission on every future purchase). Fail-silent — a
    # ledger hiccup must never break the referral itself.
    try:
        from services import partner_service
        partner_service.register_referral_link(referrer_uid, invitee_uid)
    except Exception:
        logger.exception("partner link registration failed referrer=%s invitee=%s",
                         referrer_telegram_id, invitee_telegram_id)

    logger.info("referral pending referrer=%s invitee=%s need=%s msgs",
                referrer_telegram_id, invitee_telegram_id, REFERRAL_QUALIFY_MESSAGES)
    return {"status": "pending", "awarded": False}


# Invitees with nothing left to pay out (no referral, already paid, or an old
# pre-V3.80 referral paid at signup). Process-local: after a restart the first
# message of each user re-checks once.
_settled: set[int] = set()


def _invite_record(invitee_uid: int) -> dict | None:
    import json as _json
    with SessionLocal() as s:
        ev = s.scalar(select(ProductEvent).where(
            ProductEvent.user_id == invitee_uid,
            ProductEvent.event_name == "referral_invited",
        ).order_by(ProductEvent.id).limit(1))
        if not ev:
            return None
        try:
            meta = _json.loads(ev.metadata_json or "{}")
        except Exception:
            meta = {}
    return meta if isinstance(meta, dict) else {}


_photo_lock = threading.Lock()  # two friends qualifying at once must not step over the cap


def photos_left(referrer_telegram_id: int) -> int:
    """V3.116.84: how many more invite photos he can get this calendar month."""
    if REFERRAL_REFERRER_PHOTOS <= 0:
        return 0
    month = datetime.now(timezone.utc).replace(tzinfo=None, day=1, hour=0, minute=0, second=0, microsecond=0)
    with SessionLocal() as s:
        got = int(s.scalar(select(func.count(StarTransaction.id)).join(User, User.id == StarTransaction.user_id).where(
            User.telegram_id == str(referrer_telegram_id), StarTransaction.transaction_type == "grant",
            StarTransaction.product.like("referral_photo_%"), StarTransaction.created_at >= month)) or 0)
    return max(0, REFERRAL_PHOTO_MONTHLY_CAP - got * REFERRAL_REFERRER_PHOTOS)


def qualify_referral(invitee_telegram_id: int, extra_text: str | None = None) -> dict | None:
    """V3.80.0: pay both sides once the invited friend has written enough real
    messages. Called on every chat turn (bot and app); cheap for everyone else
    thanks to the _settled cache. Returns the payout for the notifications, or
    None. Idempotent: the referral_qualified marker is written in the SAME
    transaction as both credit grants."""
    tid = int(invitee_telegram_id)
    if tid in _settled:
        return None
    invitee = get_user(tid)
    if not invitee:
        return None
    meta = _invite_record(invitee.id)
    if not meta or not meta.get("pending") or _event_count(invitee.id, "referral_qualified") > 0:
        _settled.add(tid)
        return None
    try:
        referrer_tid = int(meta.get("referrer_telegram_id") or 0)
    except (TypeError, ValueError):
        referrer_tid = 0
    referrer = get_user(referrer_tid) if referrer_tid else None
    if not referrer:
        _settled.add(tid)
        return None
    from services.gamification_service import real_message_count
    count = real_message_count(invitee.id, extra_text=extra_text)
    if count < REFERRAL_QUALIFY_MESSAGES:
        return None
    import json as _json
    with SessionLocal() as s:
        if s.scalar(select(func.count()).select_from(ProductEvent).where(
                ProductEvent.user_id == invitee.id,
                ProductEvent.event_name == "referral_qualified")):
            _settled.add(tid)
            return None
        inv = s.scalar(select(User).where(User.id == invitee.id))
        ref = s.scalar(select(User).where(User.id == referrer.id))
        if not inv or not ref:
            return None
        if REFERRAL_INVITEE_CREDITS > 0:
            inv.bonus_peaches = (inv.bonus_peaches or 0) + REFERRAL_INVITEE_CREDITS
        if REFERRAL_REFERRER_CREDITS > 0:
            ref.bonus_peaches = (ref.bonus_peaches or 0) + REFERRAL_REFERRER_CREDITS
        s.add(ProductEvent(
            user_id=invitee.id,
            event_name="referral_qualified",
            value=float(REFERRAL_INVITEE_CREDITS),
            metadata_json=_json.dumps({"referrer_telegram_id": str(referrer_tid), "messages": count},
                                      ensure_ascii=False),
        ))
        s.commit()
    _settled.add(tid)

    # V3.116.84: one photo for the inviter — bought wallet, or it would not pay a render; once per friend
    photos = 0
    if REFERRAL_REFERRER_PHOTOS > 0:
        try:
            from services.payments import grant_photo_credits
            with _photo_lock:
                n = min(REFERRAL_REFERRER_PHOTOS, photos_left(referrer_tid))
                if n > 0 and grant_photo_credits(referrer_tid, n * CHAT_PHOTO_PEACH_COST,
                                                 f"referral_photo_{tid}", bonus=False) > 0:
                    photos = n
        except Exception:
            logger.exception("referral photo grant failed referrer=%s invitee=%s", referrer_tid, tid)

    # the leaderboard, tiers and /stats count converted (= qualified) friends
    track_event(referrer.id, "referral_converted", value=float(REFERRAL_REFERRER_CREDITS),
                metadata={"invitee_telegram_id": str(tid), "qualified": True})
    tiers: list[dict] = []
    referrer_telegram_id = referrer_tid
    try:
        tiers = maybe_grant_referral_tiers(referrer_telegram_id)
    except Exception:
        logger.exception("referral tier grant failed referrer=%s", referrer_tid)
    logger.info("referral qualified referrer=%s invitee=%s msgs=%s credits=%s/%s",
                referrer_tid, tid, count, REFERRAL_REFERRER_CREDITS, REFERRAL_INVITEE_CREDITS)
    return {
        "referrer_telegram_id": referrer_tid,
        "invitee_telegram_id": tid,
        "referrer_credits": REFERRAL_REFERRER_CREDITS,
        "invitee_credits": REFERRAL_INVITEE_CREDITS,
        "referrer_photos": photos,
        "tiers": tiers,
    }


def invite_progress(telegram_id: int) -> dict:
    """V3.80.0: the «Пригласи друга» card — what a friend brings, how many
    friends were paid for, how many are still writing their first messages."""
    uid = ensure_user(telegram_id)
    with SessionLocal() as s:
        pending_total = int(s.scalar(select(func.count()).select_from(ProductEvent).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == "referral_pending")) or 0)
        qualified = int(s.scalar(select(func.count()).select_from(ProductEvent).where(
            ProductEvent.user_id == uid, ProductEvent.event_name == "referral_converted",
            ProductEvent.metadata_json.like('%"qualified": true%'))) or 0)
    tiers = referral_tier_progress(telegram_id)
    return {
        "peaches": REFERRAL_REFERRER_CREDITS,
        "friend_peaches": REFERRAL_INVITEE_CREDITS,
        "photos": REFERRAL_REFERRER_PHOTOS,
        "photos_month": REFERRAL_PHOTO_MONTHLY_CAP,
        "messages": REFERRAL_QUALIFY_MESSAGES,
        "invited": tiers["count"],
        "waiting": max(0, pending_total - qualified),
        "next": tiers["next"],
    }


def referral_count(telegram_id: int) -> int:
    uid = ensure_user(telegram_id)
    return _event_count(uid, "referral_converted")


def referral_leaderboard(limit: int = 10, period_days: int | None = 30):
    """Top inviters by converted referrals within the period (default: last 30 days).
    period_days=None means all-time. Returns list of dicts: rank, telegram_id,
    name, count. Used by the /contest command for the monthly referral race.
    """
    cutoff = None
    if period_days is not None:
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=period_days)
    with SessionLocal() as s:
        q = (
            select(
                ProductEvent.user_id,
                func.count().label("cnt"),
            )
            .where(ProductEvent.event_name == "referral_converted")
            .group_by(ProductEvent.user_id)
            .order_by(func.count().desc())
        )
        if cutoff is not None:
            q = q.where(ProductEvent.created_at >= cutoff)
        rows = s.execute(q.limit(limit)).all()
        # Resolve names in one pass.
        uids = [r[0] for r in rows]
        names: dict[int, str] = {}
        tgids: dict[int, str] = {}
        if uids:
            for u in s.scalars(select(User).where(User.id.in_(uids))).all():
                names[u.id] = u.name or "ты"
                tgids[u.id] = u.telegram_id
        return [
            {
                "rank": idx + 1,
                "telegram_id": int(tgids.get(r[0], "0")) if r[0] in tgids else 0,
                "name": names.get(r[0], "ты"),
                "count": int(r[1]),
            }
            for idx, r in enumerate(rows)
        ]


def referral_rank(telegram_id: int, period_days: int | None = 30) -> tuple[int, int]:
    """Return (rank, total_inviters) for the given user in the period. rank=0 if none."""
    board = referral_leaderboard(limit=100000, period_days=period_days)
    total = len(board)
    uid = ensure_user(telegram_id)
    for i, row in enumerate(board, 1):
        if row["telegram_id"] == int(telegram_id):
            return i, total
    return 0, total


def referral_link(bot_username: str, telegram_id: int) -> str:
    return f"https://t.me/{bot_username}?start=ref_{telegram_id}"


def share_link(bot_username: str, telegram_id: int) -> str:
    """V3.47.0: the viral/share deep link. It tags the installer's source as
    'share:<uid>' AND credits <uid> as the referrer (handled in /start), so a
    shared photo both measures the channel and pays the sharer."""
    return f"https://t.me/{bot_username}?start=src_share_{telegram_id}"


def _tier_marker_event(idx: int) -> str:
    return f"referral_tier_{idx}"


def _tier_already_granted(uid: int, idx: int, invites: int | None = None) -> bool:
    """V3.84.0: a tier is matched by its invite count (stored in the marker's
    metadata), not only by its index — inserting a new tier into the ladder
    (5 friends → 1 day Premium) shifts the indices, and an index-only check
    would re-grant the old 10-friend tier or skip the new one."""
    if invites is None:
        return _event_count(uid, _tier_marker_event(idx)) > 0
    with SessionLocal() as s:
        return bool(s.scalar(select(func.count()).select_from(ProductEvent).where(
            ProductEvent.user_id == uid,
            ProductEvent.event_name.like("referral_tier_%"),
            ProductEvent.metadata_json.like(f'%"invites": {int(invites)},%'),
        )))


def maybe_grant_referral_tiers(telegram_id: int) -> list[dict]:
    """V3.47.0: grant every bonus tier the user has newly crossed, once each.

    Idempotent via a per-tier referral_tier_<idx> marker event written in the
    SAME transaction as the credit bump, so a crash can neither double-grant nor
    grant the reward without recording the marker. Returns the tiers granted this
    call (empty when nothing new). Premium is applied after the commit.
    """
    from config import REFERRAL_BONUS_TIERS
    if not REFERRAL_BONUS_TIERS:
        return []
    import json as _json
    uid = ensure_user(telegram_id)
    count = referral_count(telegram_id)
    granted: list[dict] = []
    for idx, (need, credits, premium_days) in enumerate(REFERRAL_BONUS_TIERS):
        if count < need:
            break  # tiers are sorted ascending; nothing further is reachable
        if _tier_already_granted(uid, idx, need):
            continue
        with SessionLocal() as s:
            user = s.scalar(select(User).where(User.id == uid))
            if not user:
                break
            if credits > 0:
                user.bonus_peaches = (user.bonus_peaches or 0) + credits
            s.add(ProductEvent(
                user_id=uid,
                event_name=_tier_marker_event(idx),
                value=float(credits),
                metadata_json=_json.dumps(
                    {"invites": need, "credits": credits, "premium_days": premium_days},
                    ensure_ascii=False),
            ))
            s.commit()
        if premium_days > 0:
            from services.payments import grant_premium
            try:
                grant_premium(telegram_id, days=premium_days)
            except Exception:
                logger.exception("tier premium grant failed user=%s tier=%s", telegram_id, idx)
        track_event(uid, "referral_tier_granted",
                    metadata={"tier": idx, "invites": need, "credits": credits, "premium_days": premium_days})
        granted.append({"tier": idx, "invites": need, "credits": credits, "premium_days": premium_days})
    return granted


def referral_tier_progress(telegram_id: int) -> dict:
    """V3.47.0: the invite count + tier ladder with reached/granted flags, plus
    the next milestone to chase — for the partner screen and /contest."""
    from config import REFERRAL_BONUS_TIERS
    uid = ensure_user(telegram_id)
    count = referral_count(telegram_id)
    tiers = []
    for idx, (need, credits, premium_days) in enumerate(REFERRAL_BONUS_TIERS):
        tiers.append({
            "invites": need, "credits": credits, "premium_days": premium_days,
            "reached": count >= need, "granted": _tier_already_granted(uid, idx, need),
        })
    nxt = next((t for t in tiers if not t["reached"]), None)
    return {"count": count, "tiers": tiers, "next": nxt}


def _converted_in_window(start: datetime, end: datetime) -> list[tuple[int, int]]:
    """Return (telegram_id, converted_count) for referral_converted events in [start, end), best first."""
    with SessionLocal() as s:
        rows = s.execute(
            select(ProductEvent.user_id, func.count().label("cnt"))
            .where(
                ProductEvent.event_name == "referral_converted",
                ProductEvent.created_at >= start,
                ProductEvent.created_at < end,
            )
            .group_by(ProductEvent.user_id)
            .order_by(func.count().desc())
        ).all()
        uids = [r[0] for r in rows if r[0] is not None]
        tgids: dict[int, str] = {}
        if uids:
            for u in s.scalars(select(User).where(User.id.in_(uids))).all():
                tgids[u.id] = u.telegram_id
    return [
        (int(tgids[r[0]]), int(r[1]))
        for r in rows
        if r[0] in tgids and int(r[1] or 0) > 0
    ]


def settle_monthly_contest(top_n: int = 3, premium_days: int = 30) -> dict:
    """Grant Premium to the top inviters of the previous calendar month, once.

    Idempotent via a `contest_settled` marker event carrying the month key, so
    repeated /contest calls or worker restarts never double-grant. Called from
    /contest; the grant itself is the existing grant_premium() admin path.
    """
    import json as _json
    now = _now()
    first_of_this_month = now.date().replace(day=1)
    end = datetime.combine(first_of_this_month, datetime.min.time())
    start = (end - timedelta(days=1)).replace(day=1)
    month_key = start.strftime("%Y-%m")

    with SessionLocal() as s:
        already = int(s.scalar(
            select(func.count()).select_from(ProductEvent).where(
                ProductEvent.event_name == "contest_settled",
                ProductEvent.metadata_json.like(f'%"month": "{month_key}"%'),
            )
        ) or 0)
        if already:
            return {"month": month_key, "already_settled": True, "winners": []}

    winners = _converted_in_window(start, end)[:top_n]
    granted: list[dict] = []
    if winners:
        from services.payments import grant_premium
    for telegram_id, count in winners:
        try:
            if grant_premium(telegram_id, days=premium_days):
                granted.append({"telegram_id": str(telegram_id), "count": count})
        except Exception:
            logger.exception("contest premium grant failed user=%s month=%s", telegram_id, month_key)

    with SessionLocal() as s:
        s.add(ProductEvent(
            user_id=None,
            event_name="contest_settled",
            value=float(len(granted)),
            metadata_json=_json.dumps({"month": month_key, "winners": granted}, ensure_ascii=False),
        ))
        s.commit()

    logger.info("contest settled month=%s winners=%s", month_key, granted)
    return {"month": month_key, "already_settled": False, "winners": granted}

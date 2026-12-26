import asyncio, datetime as dt, logging, random
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from config import (
    PROACTIVE_MIN_HOURS, RETENTION_REMINDER_HOURS, CHARACTER_ID, DAILY_GIFT_JACKPOT_AMOUNT,
    RITUALS_ENABLED, RITUAL_MORNING_START_HOUR, RITUAL_MORNING_END_HOUR,
    RITUAL_EVENING_START_HOUR, RITUAL_EVENING_END_HOUR, RITUAL_MAX_INACTIVE_DAYS,
    DONATION_LINK, DONATION_REMINDER_ENABLED,
    RETENTION_NUDGE_INTERVAL_HOURS, RETENTION_MAX_NUDGES,
    PROACTIVE_MAX_INACTIVE_DAYS, NEW_USER_PRIORITY_HOURS,
    DAY1_HOOK_MAX_ACCOUNT_HOURS, DAY1_HOOK_MIN_INACTIVE_HOURS, PUBLIC_BASE_URL,
    LIFE_EVENTS_ENABLED, LIFE_EVENTS_MAX_PER_DAY, LIFE_EVENTS_SCAN_MINUTES,
    LIFE_EVENTS_ACTIVE_WINDOW_DAYS, LIFE_EVENTS_QUIET_START_HOUR, LIFE_EVENTS_QUIET_END_HOUR,
    LIFE_EVENTS_SILENCE_HOURS,
    LIFE_EVENTS_YOUNG_ACCOUNT_HOURS, LIFE_EVENTS_YOUNG_SILENCE_HOURS,
    LIFE_EVENTS_YOUNG_MAX_PER_DAY,
    MARKETING_PUSH_ENABLED, push_rail_on,
)
from services.db import SessionLocal
from models.app_models import User, CharacterState
from services.reminder_service import due_reminders, mark_after_send
from services.chat_service import proactive_reply
from services.analytics_service import track_event
from services import retention_service
from services import new_user_first_event
from services import donation_service
from services import partner_service
from services import retention_features_service
from services import dialog_store
from services import push_governor
from services import push_dedupe
from services import silence_ladder
from services import life_backlog
from services.ui_lang import app_lang, flow_text
from services.heroine_label import stamp as _her
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

logger=logging.getLogger(__name__); scheduler=AsyncIOScheduler()

# V3.167.5 §9: чей ход лежит в messages.origin — чтобы кап накопления и «он
# ответил на её день» видели её собственный пуш, а не весь хвост диалога.
PUSH_ORIGIN = life_backlog.PUSH_ORIGIN
LIFE_ORIGIN = life_backlog.LIFE_ORIGIN


def _push_ok(uid: int, tz_name, rail: str) -> bool:
    """V3.159.0: one gate for every rail that writes first (services/push_governor)."""
    try:
        if tz_name is None:
            with SessionLocal() as s:
                tz_name = s.scalar(select(User.timezone).where(User.id == uid))
        ok, _reason = push_governor.allow_push(uid, tz_name, rail)
        return ok
    except Exception:
        logger.exception('push gate failed user=%s', uid)
        return True


def _mark_blocked(uid: int) -> None:
    """V3.55.9: Telegram answered 403 (bot blocked / account deleted) — switch
    the user's proactive rail off so no scheduler job wastes LLM calls or API
    hits on someone who can never read them. The in-chat settings toggle can
    bring it back; we never auto-re-enable (that would trample a real opt-out)."""
    try:
        with SessionLocal() as s:
            u = s.get(User, uid)
            if u:
                u.proactive_enabled = False
                s.commit()
    except Exception:
        logger.exception('mark blocked failed user=%s', uid)


def _mark_blocked_tg(telegram_id: int) -> None:
    """V3.63.1: same as _mark_blocked, keyed by Telegram id. The daily gift
    loop passed a Telegram id to _mark_blocked (users.id is INTEGER, so ids
    above 2^31 crashed Postgres with «integer out of range»)."""
    try:
        with SessionLocal() as s:
            uid = s.scalar(select(User.id).where(User.telegram_id == str(telegram_id)))
        if uid:
            _mark_blocked(uid)
    except Exception:
        logger.exception('mark blocked failed tg=%s', telegram_id)

# V3.52.0: «Жизнь без тебя» dedup lives in dialog_sessions (DictStore), NOT an
# in-memory set. Railway redeploys are frequent here and wiped _ritual_sent, so a
# push could double-fire the same day; a persisted slot log keyed by telegram_id
# ({'date': iso, 'slots': [daypart, ...]}) survives restarts with zero new schema.
_life_events_store = dialog_store.DialogStore('life_events')

# V3.20.0: in-memory guard so each ritual fires at most once per user/day/kind.
# A Railway redeploy can theoretically duplicate one ritual message that day —
# an acceptable trade-off for zero extra DB schema.
_ritual_sent: set[tuple[int, str, str]] = set()

async def _reminders(bot):
    rows=await asyncio.to_thread(due_reminders)
    if rows:
        logger.info('scheduler checking reminders count=%s ids=%s', len(rows), [r.id for r in rows])
    for r in rows:
        try:
            with SessionLocal() as s: user=s.get(User,r.user_id)
            if not user:
                logger.warning('reminder user missing id=%s', r.id)
                await asyncio.to_thread(mark_after_send,r.id,True); continue
            telegram_id=int(user.telegram_id)
            logger.info('sending reminder id=%s type=%s user=%s attempts=%s/%s due=%s tz=%s',
                        r.id, r.reminder_type, telegram_id, r.attempts, r.max_attempts, r.due_at_utc, r.timezone)
            if r.reminder_type=='wake':
                # V3.63.2: she wakes him herself — a line in her character,
                # as a voice note, with a stop button.
                from services import wake_service
                from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup
                idx=min(r.attempts,wake_service.WAKE_ATTEMPTS-1)
                char_id=user.selected_character or CHARACTER_ID
                line=await wake_service.wake_line(telegram_id,char_id,idx,name=user.name or '',lang=user.ui_lang or 'ru')
                kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='☀️ я проснулся',callback_data='wake:up')]])
                audio=await wake_service.wake_voice(line,char_id,user.voice_style)
                if audio:
                    await bot.send_voice(telegram_id,BufferedInputFile(audio,filename=f'{char_id}.ogg'),caption=_her(line,char_id),reply_markup=kb)
                else:
                    await bot.send_message(telegram_id,_her(line,char_id),reply_markup=kb)
                await asyncio.to_thread(mark_after_send,r.id,idx==wake_service.WAKE_ATTEMPTS-1,wake_service.WAKE_DELAYS[idx])
            else:
                await bot.send_message(telegram_id,f"напоминаю: {r.text}"); await asyncio.to_thread(mark_after_send,r.id,True)
        except TelegramForbiddenError:
            # V3.55.9: blocked user — drop the reminder instead of retrying it
            # every 30 seconds forever, and take the proactive rail off too.
            await asyncio.to_thread(mark_after_send,r.id,True)
            _mark_blocked(r.user_id)
            logger.info('reminder dropped (user blocked bot) id=%s', r.id)
        except Exception: logger.exception('reminder failed id=%s', r.id if r else None)

def _to_app_chat(uid, tg_id, char_id, text, shot=None, origin=PUSH_ORIGIN, actions=None, *, life_context=None) -> int | None:
    """Persist the app message before notifying; a failed save never counts as delivery."""
    try:
        from services.memory_service import save_message
        media_kind = media_url = None
        if shot:
            from services import webapp_service
            data, ctype, pkind = shot
            moving = pkind in ('gif', 'video')
            ext = 'mp4' if moving else {'image/png': 'png', 'image/webp': 'webp'}.get(ctype, 'jpg')
            filename = webapp_service.save_chat_media(int(tg_id), data, ext, ctype)
            media_kind, media_url = ('video' if moving else 'photo'), f'/webapp/media/{filename}'
        return save_message(uid, char_id, 'assistant', text, media_kind=media_kind, media_url=media_url,
                            origin=origin, actions=actions, life_context=life_context)
    except Exception:
        logger.exception('proactive app-chat persist failed user=%s', uid)
        return None


def _app_delivery(bot, uid, tg_id, char_id, text, shot=None, origin=PUSH_ORIGIN, actions=None, *, life_context=None) -> int | None:
    # V3.82.0: the same text twice in a row while the first one is unanswered is a duplicate
    # (a restart or a parallel scheduler tick): nothing is saved, no ping goes out.
    from services import push_dedupe
    mid = push_dedupe.claim(uid, char_id, text,
                            lambda: _to_app_chat(uid, tg_id, char_id, text, shot, origin, actions, life_context=life_context))
    if mid is None:
        logger.info('duplicate push skipped user=%s char=%s', uid, char_id)
    if mid:
        try:
            from services import app_ping
            app_ping.note(bot, tg_id, char_id, '',
                          channel='life' if origin == LIFE_ORIGIN else 'default', generic=True)
        except Exception:
            logger.warning('app notification failed user=%s', uid, exc_info=True)
    return mid


def _life_actions(options, char_id) -> list[dict]:
    from services.life_event_service import tap_reply_text
    actions = []
    for label, callback in options or []:
        parts = str(callback).split(':')
        if len(parts) == 3 and parts[0] in ('life', 'life_reply') and parts[1] == char_id:
            actions.append({'type': 'reply', 'label': label, 'text': tap_reply_text(parts[2])})
    return actions


def _marital_push(telegram_id, char_id, lang):
    """V3.134.0: a status-coloured push text, or '' (services/marital_arcs.py)."""
    try:
        from services.chat_guest_service import guest_marital
        from services.marital_arcs import push_text
        return push_text(guest_marital(telegram_id,char_id),char_id,lang)
    except Exception:
        logger.warning('marital push failed user=%s', telegram_id, exc_info=True)
        return ''


async def _proactive(bot):
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None); cutoff=now-dt.timedelta(hours=RETENTION_REMINDER_HOURS)
    # V3.55.9: ghost window — users silent longer than PROACTIVE_MAX_INACTIVE_DAYS
    # are treated as churned; chasing them with a 6th «скучаю» never worked and
    # only burns budget. A real return (last_active_at moves) re-arms the ladder.
    ghost_cutoff=now-dt.timedelta(days=PROACTIVE_MAX_INACTIVE_DAYS)
    with SessionLocal() as s:
        users=s.scalars(select(User).where(User.proactive_enabled==True,User.last_active_at<=cutoff,User.last_active_at>=ghost_cutoff)).all()
        ids=[u.id for u in users]
    for uid in ids:
        try:
            with SessionLocal() as s:
                u=s.get(User,uid)
                if not u: continue
                # V3.159.0: this rail ran on a UTC cron and wrote to sleeping
                # men — 24% of its messages landed at night, and another pile
                # arrived in the same two hours as a ritual. The gate runs
                # before any state is spent, so a skipped night keeps the
                # nudge ladder for the morning instead of burning a slot.
                if not await asyncio.to_thread(_push_ok, uid, getattr(u, 'timezone', None), 'silence'):
                    continue
                # V3.82.0: her last line is already an unanswered push of hers: no second
                # one — checked before the LLM call, any TTS and the slot stamp.
                _dchar=(getattr(u,'selected_character','') or '').strip() or CHARACTER_ID
                if await asyncio.to_thread(push_dedupe.is_duplicate, uid, _dchar):
                    logger.info('proactive skipped: unanswered push user=%s char=%s', uid, _dchar)
                    continue
                # V3.59.0: the push comes from the girl this user actually talks
                # to — it used to always be the default heroine, so someone
                # chatting with Alena got «скучаю» from a stranger.
                char_id=(getattr(u,'selected_character','') or '').strip() or CHARACTER_ID
                state=s.scalar(select(CharacterState).where(CharacterState.user_id==uid,CharacterState.character_id==char_id))
                user_lang='ru' if (getattr(u,'chat_lang','') or getattr(u,'ui_lang','') or 'ru').lower().startswith('ru') else 'en'
                telegram_id=int(u.telegram_id); name=u.name or 'ты'; hours=max(RETENTION_REMINDER_HOURS,int((now-u.last_active_at).total_seconds()/3600))
                streak=int(u.streak_count or 0)
                hook=bool(state and state.pending_hook)
                last_nudge=state.last_nudge_at if state else None
                nudge_count=int(state.nudge_count or 0) if state else 0
                # V3.44.16: the old guard (last_nudge_at >= last_active_at → skip
                # forever) allowed exactly ONE push per user lifetime — after it,
                # a silent user never heard from the bot again and D7 fell to 1%.
                # Now nudges repeat (spaced, capped) while the user stays away,
                # and a fresh silence cycle after a return resets the ladder.
                returned=bool(last_nudge and u.last_active_at and u.last_active_at>last_nudge)
                if last_nudge and not returned:
                    if (now-last_nudge).total_seconds() < RETENTION_NUDGE_INTERVAL_HOURS*3600: continue
                    if nudge_count >= RETENTION_MAX_NUDGES: continue
                # V3.167.4 #173: лестница замолкания 1/2/3/7 суток — у каждого
                # срока свой разговор. Ступень считается по тому, сколько ОН молчит,
                # а не по тому, сколько раз написали мы: «рано» слот не сжигает и
                # провайдера не зовёт.
                step=silence_ladder.next_step(hours,returned,nudge_count)
                if step is None: continue
                # V3.55.9: consume the slot BEFORE spending money. The stamp used
                # to be written only after a successful send, so every failed send
                # (user blocked the bot, flood-wait, Telegram 4xx) left the user
                # eligible again an hour later — the hourly scan re-burned the
                # whole proactive LLM budget on unreachable users.
                st=state
                if st is None:
                    # V3.44.16: a user without an Anna state row used to be re-nudged
                    # EVERY hour (the write phase silently skipped). Persist the stamp.
                    st=CharacterState(user_id=uid,character_id=char_id)
                    s.add(st)
                st.last_nudge_at=now
                st.nudge_count=1 if (returned or not last_nudge) else nudge_count+1
                # A pending hook is consumed by one proactive follow-up so Anna does not repeat it forever.
                st.pending_hook=None
                s.commit()
            if step in silence_ladder.NEW_STEPS:
                # V3.167.4 #173: двое суток — «сцена остывает» и под ней его же
                # строки: придумывать первую сам он не собирается. Седьмые сутки —
                # кадр из её пула и одна её память про него. Не собралось ни того,
                # ни другого — говорит прежняя рельса, а не молчит.
                pack=await silence_ladder.compose(step,telegram_id,char_id,user_lang)
                if pack and pack.get('text'):
                    chips=[str(c) for c in (pack.get('chips') or []) if str(c).strip()]
                    shot=pack.get('photo')  # compose already reserved this pool frame
                    actions=[{'type': 'reply', 'label': chip, 'text': chip} for chip in chips]
                    if not _app_delivery(bot,uid,telegram_id,char_id,pack['text'],shot,actions=actions):
                        continue
                    track_event(uid,'retention_push_sent',metadata={'hours_inactive':hours,
                                                                   'kind':f'ladder_{step}','nudge':nudge_count+1})
                    continue
            if hours < PROACTIVE_MIN_HOURS:
                # V3.20.0 first tier (24-48h): cheap static emotional push —
                # unfinished-conversation cliffhanger first, then jealousy for
                # established streaks, otherwise a plain "I miss you".
                if hook:
                    kind='cliffhanger'
                elif streak >= 3 and random.random() < 0.5:
                    kind='jealousy'
                else:
                    kind='miss'
                # V3.134.0: «он уснул, пишу тихо» / «бывший опять написал…» —
                # a push in the colour of her status (services/marital_arcs.py).
                if kind in ('miss','jealousy'):
                    mtxt=_marital_push(telegram_id,char_id,user_lang)
                    if mtxt:
                        if not _app_delivery(bot,uid,telegram_id,char_id,mtxt):
                            continue
                        track_event(uid, 'retention_push_sent', metadata={'hours_inactive': hours, 'kind': 'marital', 'nudge': nudge_count + 1})
                        continue
                # V3.63.2: the plain «скучаю» became a story hook while the
                # user still has unused stories; cliffhanger/jealousy stay.
                if kind=='miss' and await _send_story(bot,uid,telegram_id,char_id):
                    track_event(uid, 'retention_push_sent', metadata={'hours_inactive': hours, 'kind': 'story', 'nudge': nudge_count + 1})
                    continue
                # V3.44.2: per-character retention texts
                msg=''
                if kind in ('cliffhanger','miss'):
                    # V3.101.0: the push picks up THE topic of his last talk (0 of
                    # 136 proactive pushes got a reply in 3 h) — the static line
                    # stays as the fallback when there is no talk to pick up.
                    try:
                        msg=await proactive_reply(telegram_id,name,hours,character_id=char_id,topic=True,persist=False)
                    except Exception as topic_exc:
                        logger.warning('topic push failed user=%s: %s',uid,topic_exc)
                        msg=''
                    if msg:
                        kind=kind+'_topic'
                if not msg:
                    msg=retention_features_service.get_retention_text(kind, char_id)
                if not _app_delivery(bot,uid,telegram_id,char_id,msg):
                    continue
                track_event(uid, 'retention_push_sent', metadata={'hours_inactive': hours, 'kind': kind, 'nudge': nudge_count + 1})
            else:
                msg=await proactive_reply(telegram_id,name,hours,character_id=char_id,topic=True,persist=False)
                if not msg:
                    # Provider hiccup: the slot is already spent — do not send
                    # an empty message (that used to raise and re-arm the retry).
                    logger.warning('proactive empty reply user=%s', telegram_id)
                    continue
                if not _app_delivery(bot,uid,telegram_id,char_id,msg):
                    continue
                track_event(uid, 'proactive_sent', metadata={'hours_inactive': hours, 'nudge': nudge_count + 1})
        except TelegramForbiddenError:
            # V3.55.9: 403 = the user blocked or deleted the bot — switch the
            # whole proactive rail off for them instead of retrying every hour.
            _mark_blocked(uid)
            logger.info('proactive disabled for blocked user=%s', uid)
        except Exception: logger.exception('proactive failed user=%s',uid)


async def _day1_hook(bot):
    """V3.44.16: the day-1 hook — young accounts that already went silent get
    ONE "your bonus wheel is waiting" push with an app button. D1 was 5%: the
    generic nudge arrives only after 24h of silence and (before the guard fix)
    fired once per lifetime, so most fresh users simply evaporated on day 1-2."""
    if not PUBLIC_BASE_URL:
        return
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    young=now-dt.timedelta(hours=DAY1_HOOK_MAX_ACCOUNT_HOURS)
    silent=now-dt.timedelta(hours=DAY1_HOOK_MIN_INACTIVE_HOURS)
    with SessionLocal() as s:
        users=s.scalars(select(User).where(
            User.day1_hook_at.is_(None),
            User.proactive_enabled==True,
            User.created_at>=young,
            User.last_active_at<=silent,
        )).all()
        snapshot=[(u.id,int(u.telegram_id),u.last_active_at,u.name or '',u.chat_lang or u.ui_lang or 'ru') for u in users]
    if snapshot:
        logger.info('day1 hook due count=%s', len(snapshot))
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.consent_service import has_accepted
    for uid,telegram_id,last_active,name,lang in snapshot:
        try:
            lang = app_lang(lang)
            if not has_accepted(telegram_id):
                continue
            # V3.159.0: the gate runs before the LLM call — a hook that would
            # land at 04:00 stays unspent and goes out on the next day scan.
            if not await asyncio.to_thread(_push_ok, uid, None, 'marketing'):
                continue
            with SessionLocal() as s:
                _u=s.get(User,uid)
                _char=((getattr(_u,'selected_character','') or '').strip() if _u else '') or CHARACTER_ID
            from services.chat_service import morning_callback
            try:
                continuation = await morning_callback(telegram_id, name, lang, _char)
            except Exception:
                logger.exception('day1 personal continuation failed user=%s', uid)
                continuation = ''
            if continuation:
                if not _app_delivery(bot,uid,telegram_id,_char,continuation):
                    continue
                with SessionLocal() as s:
                    u=s.get(User,uid)
                    if u:
                        u.day1_hook_at=now
                        s.commit()
                track_event(uid, 'day1_hook_sent', metadata={
                    'hours_inactive': int((now-last_active).total_seconds()/3600) if last_active else 0,
                    'personalized': True,
                })
                continue
            # V3.63.2: a story hook first (Come Closer benchmark); the gift
            # text below stays as the fallback once every story was used.
            # Story templates exist only in RU/EN; other languages get the translated gift.
            if lang in ('ru', 'en') and await _send_story(bot,uid,telegram_id,_char):
                with SessionLocal() as s:
                    u=s.get(User,uid)
                    if u:
                        u.day1_hook_at=now
                        s.commit()
                track_event(uid, 'day1_hook_sent', metadata={'hours_inactive': int((now-last_active).total_seconds()/3600) if last_active else 0, 'story': True})
                continue
            text=flow_text(lang, 'gift_text', amount=DAILY_GIFT_JACKPOT_AMOUNT)
            if not _app_delivery(bot,uid,telegram_id,_char,text):
                continue
            with SessionLocal() as s:
                u=s.get(User,uid)
                if u:
                    u.day1_hook_at=now
                    s.commit()
            track_event(uid, 'day1_hook_sent', metadata={'hours_inactive': int((now-last_active).total_seconds()/3600) if last_active else 0})
        except TelegramForbiddenError:
            # V3.55.9: blocked — burn the hook slot so the 15-min scan stops
            # re-pinging an address that can never receive it.
            _mark_blocked(uid)
            with SessionLocal() as s:
                u=s.get(User,uid)
                if u:
                    u.day1_hook_at=now
                    s.commit()
        except Exception: logger.exception('day1 hook failed user=%s',uid)

_MEDIA_DIR = __import__('pathlib').Path(__file__).resolve().parents[1] / 'data' / 'media'


async def send_scenario_card(bot, uid: int | None, telegram_id: int, scenario, *, bonus: int | None = None):
    """V3.75.0: one scenario card (services/scenario_cards.py) — her looping
    cover, the setup, her quote and ONE button that opens the Mini App chat
    straight into the scene. Her opening line also lands in her dialog, so
    the app shows it and the model knows how the scene started."""
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from config import SCENARIO_TAP_PEACHES
    from services import scenario_cards as sc
    cov=sc.cover(scenario.key)
    if not cov or not PUBLIC_BASE_URL:
        return None
    markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text=scenario.button,
        web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat&scene={scenario.key}'),
    )]])
    cap=sc.caption(scenario, SCENARIO_TAP_PEACHES if bonus is None else bonus)
    kind=cov.get('kind') or 'animation'
    method={'photo':'send_photo','video':'send_video'}.get(kind,'send_animation')
    msg=await getattr(bot,method)(telegram_id,cov['file_id'],caption=cap,parse_mode='HTML',reply_markup=markup)
    if uid:
        _to_app_chat(uid,telegram_id,scenario.character_id,sc.opening_line(scenario))
    return msg


def _scenario_local_hour(tz_name) -> int:
    """The audience is Russian and most rows still carry the default «UTC»,
    so an unset zone counts as Moscow for the evening window."""
    from zoneinfo import ZoneInfo
    name=(tz_name or '').strip()
    if name in ('','UTC','Etc/UTC'):
        name='Europe/Moscow'
    try:
        return dt.datetime.now(ZoneInfo(name)).hour
    except Exception:
        return dt.datetime.now(ZoneInfo('Europe/Moscow')).hour


async def _scenario_cards(bot):
    """V3.75.0: at most one scenario card a day per user, in his evening,
    while he is around (active in the last SCENARIO_ACTIVE_DAYS) but not
    chatting right now; never the same scene twice. Only scenes whose cover
    is already rendered go out, so nothing is sent before the admin makes
    covers in «/scenes»."""
    from config import (SCENARIO_CARDS_ENABLED, SCENARIO_INTERVAL_HOURS, SCENARIO_MIN_SILENT_HOURS,
                        SCENARIO_ACTIVE_DAYS, SCENARIO_LOCAL_START_HOUR, SCENARIO_LOCAL_END_HOUR)
    from services import scenario_cards as sc
    if not SCENARIO_CARDS_ENABLED or not PUBLIC_BASE_URL or not sc.covers():
        return
    from services.character_card_service import list_cards
    from services.consent_service import has_accepted
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    try:
        available={c.character_id for c in list_cards(visible_only=True) if c.status=='active'}
    except Exception:
        logger.exception('scenario cards: cards load failed'); return
    with SessionLocal() as s:
        rows=s.execute(select(User.id,User.telegram_id,User.timezone,User.selected_character).where(
            User.proactive_enabled==True,
            User.adult_confirmed==True,
            User.last_active_at>=now-dt.timedelta(days=SCENARIO_ACTIVE_DAYS),
            User.last_active_at<=now-dt.timedelta(hours=SCENARIO_MIN_SILENT_HOURS),
        )).all()
    sent=0
    for uid,tg,tz,selected in rows:
        try:
            if not (SCENARIO_LOCAL_START_HOUR <= _scenario_local_hour(tz) < SCENARIO_LOCAL_END_HOUR):
                continue
            telegram_id=int(tg)
            last=sc.last_sent_at(telegram_id)
            if last and now-last < dt.timedelta(hours=SCENARIO_INTERVAL_HOURS):
                continue
            if not has_accepted(telegram_id):
                continue
            scenario=sc.pick_next(telegram_id,available,current=(selected or '').strip() or CHARACTER_ID)
            if not scenario:
                continue
            # consume the slot first — a failed send must not re-fire every scan
            sc.mark_sent(telegram_id,scenario.key)
            if await send_scenario_card(bot,uid,telegram_id,scenario):
                sent+=1
                track_event(uid,'scenario_card_sent',character_id=scenario.character_id,metadata={'key':scenario.key})
                await asyncio.sleep(0.05)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception: logger.exception('scenario card failed user=%s',uid)
    if sent:
        logger.info('scenario cards sent=%s',sent)


def _media_pick(folder: str, prefer: str = '', exact: bool = False):
    """A photo from data/media/<folder>/ (owner-supplied, default heroine
    only): <prefer>.jpg when present, otherwise a random one (or None with
    ``exact``, so a story never gets a picture from another story)."""
    d = _MEDIA_DIR / folder
    try:
        files = sorted(p for p in d.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'))
    except Exception:
        return None
    if not files:
        return None
    for f in files:
        if prefer and f.stem == prefer:
            return f
    return None if exact else random.choice(files)


def _offer_reference(char_id: str):
    """Photo of the girl for the locked offer card: the owner's own picks in
    data/media/offer/ for the default heroine, else her reference photo
    (default heroine as the fallback, e.g. for constructor personas)."""
    from pathlib import Path
    if (char_id or CHARACTER_ID) == CHARACTER_ID:
        picked = _media_pick('offer')
        if picked:
            return picked
    return _reference_photo(char_id)


def _reference_photo(char_id: str):
    """Her canonical everyday reference (Anna: the café shot)."""
    from pathlib import Path
    try:
        from services.character_registry import get_character
        from services.photo_service import _seedream_reference_path
        return _seedream_reference_path(get_character(char_id or CHARACTER_ID))
    except Exception:
        return Path(__file__).resolve().parents[1] / 'data' / 'references' / 'anna' / '01_anna_canonical_look_v3.png'


async def _send_story(bot, uid: int, telegram_id: int, char_id: str) -> bool:
    """V3.63.2: a story hook (services/story_hooks.py) — her photo, a tiny
    story and two choice buttons. False when this user has used them all."""
    from services import story_hooks
    from services.ui_lang import user_lang, EN
    story=story_hooks.pick_unused(telegram_id)
    if story is None:
        return False
    char_id = char_id or CHARACTER_ID
    lang='en' if user_lang(telegram_id)==EN else 'ru'
    actions=[{'type': 'story_hook', 'label': story_hooks.label(choice,lang),
              'story_key': story.key, 'choice': side}
             for side, choice in (('a', story.a), ('b', story.b))]
    body=story_hooks.text(story,lang)
    photo=None
    ctype='image/jpeg'
    from services import push_photos, chat_photo_allowance
    if story.photo_ok:
        file_id=push_photos.pick(char_id)
        if file_id:
            try:
                source = await bot.download(file_id)
                photo = source.getvalue() if hasattr(source, 'getvalue') else source.read()
            except Exception:
                logger.warning('story photo download failed user=%s', uid)
        elif char_id == CHARACTER_ID:
            try:
                import mimetypes
                src=_media_pick('stories',story.key,exact=True) or _reference_photo(char_id)
                photo=await asyncio.to_thread(src.read_bytes)
                ctype=mimetypes.guess_type(str(src))[0] or 'image/jpeg'
            except Exception:
                logger.warning('story photo unavailable user=%s', uid)
    # Only an available frame spends the atomic allowance. Transfer original
    # owner bytes without resizing or rendering a replacement for missing media.
    if photo and not chat_photo_allowance.use_push_frame(uid, char_id):
        life_backlog.note_denial(uid, 'story', 'photo_cap')
        photo=None
    shot = (photo, ctype, 'photo') if photo else None
    if not _app_delivery(bot,uid,telegram_id,char_id,body,shot,actions=actions):
        return False
    story_hooks.mark_used(telegram_id, story.key)
    track_event(uid,'story_hook_sent',metadata={'story':story.key,'has_photo':bool(photo)})
    return True


async def _first_offer(bot):
    """V3.63.2: the first-evening offer (services/first_offer_service.py) —
    one locked-photo card per fresh, interested user, so the paid offer is
    actually seen instead of waiting for a daily limit nobody reaches."""
    from services import first_offer_service as fos
    if not fos.FIRST_OFFER_ENABLED:
        return
    from aiogram.types import BufferedInputFile, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.access_service import is_premium
    from services.consent_service import has_accepted
    from services.ui_lang import user_lang, EN
    from config import ADMIN_TELEGRAM_IDS
    try:
        rows=await asyncio.to_thread(fos.candidates)
    except Exception:
        logger.exception('first offer scan failed'); return
    for uid,telegram_id,char_id,created_at in rows:
        try:
            if telegram_id in ADMIN_TELEGRAM_IDS or fos.already_offered(telegram_id):
                continue
            if not has_accepted(telegram_id) or is_premium(telegram_id):
                continue
            # V3.167.12: карточка с замком — тоже «она написала первой», и
            # раньше она шла мимо диеты (её очередь была просто темна). Теперь
            # сначала ворота: ночью и когда его два пуша на сегодня уже вышли,
            # слот не сжигается — скан через 10 минут попробует снова.
            if not await asyncio.to_thread(_push_ok, uid, None, 'marketing'): continue
            # consume the slot first — a failed send must not re-fire every scan
            fos.mark_offered(telegram_id)
            lang=user_lang(telegram_id)
            en=lang==EN
            label='just for you' if en else 'только для тебя'
            # V3.63.2: her own photo (owner upload) blurred into the cover when
            # there is one; otherwise the repo's pre-blurred cover / reference.
            from services import push_photos
            source=_offer_reference(char_id)
            fid=push_photos.pick(char_id or CHARACTER_ID)
            ref_path=str(source) if source else ''
            if fid:
                try:
                    source=await bot.download(fid)
                except Exception:
                    logger.warning('first offer photo download failed user=%s',uid)
                    fid=None
            card=await asyncio.to_thread(fos.locked_card,source,label)
            # V3.111.0: «витрина первого часа» — her voice first, then the card
            # with the trial price on it and one-tap pay rows in his language.
            from services.payments import trial_eligible
            from services import offer_buttons
            showcase=fos.is_showcase(created_at)
            trial=trial_eligible(telegram_id)
            if showcase:
                await _showcase_voice(bot,telegram_id,char_id or CHARACTER_ID,'en' if en else 'ru')
                buttons=[[InlineKeyboardButton(text=t,callback_data=c)] for t,c in offer_buttons.plan_rows(trial,en)]
                t,c=offer_buttons.all_plans_row(en)
                buttons.append([InlineKeyboardButton(text=t,callback_data=c)])
                from config import PREMIUM_TRIAL_DAYS,PREMIUM_TRIAL_STARS,PLATEGA_PREMIUM_TRIAL_PRICE_RUB
                price=f'{PLATEGA_PREMIUM_TRIAL_PRICE_RUB} ₽' if (not en and offer_buttons._platega_on()) else f'{PREMIUM_TRIAL_STARS} Stars'
                cap=fos.showcase_caption('en' if en else 'ru',price,PREMIUM_TRIAL_DAYS) if trial else fos.caption('en' if en else 'ru')
            else:
                buttons=[[InlineKeyboardButton(text='🔓 open' if en else '🔓 открыть',callback_data='first_offer:open')]]
                cap=fos.caption('en' if en else 'ru')
            if PUBLIC_BASE_URL:
                buttons.append([InlineKeyboardButton(text='💬 reply to her' if en else '💬 ответить ей',
                                                     web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))])
            await bot.send_photo(telegram_id,BufferedInputFile(card,filename='for_you.jpg'),
                                 caption=_her(cap,char_id or CHARACTER_ID),reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
            fos.remember_photo(telegram_id,char_id or CHARACTER_ID,fid,None if fid else ref_path)
            track_event(uid,'first_offer_sent',character_id=char_id or CHARACTER_ID,
                        metadata={'showcase':int(showcase),'trial':int(trial)})
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception: logger.exception('first offer failed user=%s',uid)


async def _showcase_voice(bot,telegram_id:int,char_id:str,lang:str)->None:
    """V3.111.0: her short voice note before the showcase card. Fail-silent:
    no voice (TTS down, language mismatch) and the card still goes."""
    from aiogram.types import BufferedInputFile
    from services import first_offer_service as fos
    try:
        from services.voice_service import synthesize_bytes
        # V3.158.0: этот голос — её подарок именно ему, и платить за него должен
        # его кошелёк в отчёте, а не общая свалка telegram_id=0.
        from services import spend_service
        spend_service.set_spend_user(int(telegram_id))
        line=fos.voice_line(lang)
        audio=await synthesize_bytes(line,None,character_id=char_id)
        if audio:
            await bot.send_voice(telegram_id,BufferedInputFile(audio,filename=f'{char_id}.ogg'))
            await asyncio.sleep(2)
    except TelegramForbiddenError:
        raise
    except Exception:
        logger.warning('showcase voice failed user=%s',telegram_id,exc_info=True)


def _user_local_hour(user) -> int | None:
    """Best-effort local hour for rituals; None when the timezone is unusable."""
    try:
        from zoneinfo import ZoneInfo
        # V3.110.0: owner — «9 утра и 8 вечера по МСК». Most users never set a
        # timezone (DB default 'UTC'); they get Moscow time, the rest their own.
        name=(user.timezone or '').strip()
        tz=ZoneInfo('Europe/Moscow' if name in ('','UTC','Etc/UTC','GMT') else name)
        return dt.datetime.now(tz).hour
    except Exception:
        return dt.datetime.now(dt.timezone.utc).hour

# V3.59.2: (user_id, date) pairs whose morning ritual keeps last night's promise.
_ritual_promised: set = set()
# V3.64.8: the morning that keeps the promise says so once, in her words.
_PROMISE_KEPT = (
    'как обещала 😌 доброе утро',
    'доброе утро ☀️ обещала же, держи',
    'проснулся? это тебе, как и обещала 💋',
    'утро ☀️ вчера обещала, сегодня показываю',
)


# ── V3.110.0: test mode — the owner approves each ritual before it goes out ──
# Owner: «перед тем, как это отправлять, сначала мне отправляешь, я нажимаю.
# Мы так тестим 2-3 дня, а потом на автомат переключимся». While
# RITUAL_APPROVAL_MODE is on (default), at the start of each window (Moscow
# time) the admins get the ritual exactly as a user would (photo + voice) and
# a «✅ Отправить всем» button; users get that ritual only after the press.
# RITUAL_APPROVAL_MODE=false on Railway = fully automatic, nothing else changes.
import os as _os
RITUAL_APPROVAL_MODE=_os.getenv('RITUAL_APPROVAL_MODE','true').strip().lower() not in ('0','false','no','off')
# V3.162.0: owner chose the plain text line for real users («сделай текст»).
# true sends them the photo + voice note version again, approval included.
RITUAL_MEDIA_TO_USERS=_os.getenv('RITUAL_MEDIA_TO_USERS','false').strip().lower() in ('1','true','yes','on')
RITUAL_APPROVAL_GRACE_HOURS=max(0,int(_os.getenv('RITUAL_APPROVAL_GRACE_HOURS','3')))
_ritual_approved: set = set()
_ritual_previewed: set = set()


def _msk_now() -> dt.datetime:
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo('Europe/Moscow'))


def ritual_day() -> str:
    """V3.150.0: the Moscow day a ritual — and the owner's pinned photo — lives in."""
    return _msk_now().date().isoformat()


def ritual_kind_at(hour: int, grace: int = 0) -> str | None:
    if RITUAL_MORNING_START_HOUR <= hour < RITUAL_MORNING_END_HOUR + grace:
        return 'morning'
    if RITUAL_EVENING_START_HOUR <= hour < RITUAL_EVENING_END_HOUR + grace:
        return 'evening'
    return None


def ritual_is_approved(kind: str, day: str) -> bool:
    if (kind, day) in _ritual_approved:
        return True
    try:
        import json
        from models.app_models import ProductEvent
        with SessionLocal() as s:
            for (meta,) in s.execute(select(ProductEvent.metadata_json).where(
                    ProductEvent.event_name=='ritual_approved')
                    .order_by(ProductEvent.id.desc()).limit(20)).all():
                d=json.loads(meta or '{}')
                if d.get('kind')==kind and d.get('day')==day:
                    _ritual_approved.add((kind, day))
                    return True
    except Exception:
        logger.exception('ritual approval read failed')
    return False


def approve_ritual(kind: str, day: str, admin_tg: int) -> None:
    import json
    from models.app_models import ProductEvent
    _ritual_approved.add((kind, day))
    with SessionLocal() as s:
        s.add(ProductEvent(user_id=None, character_id='', event_name='ritual_approved', value=float(admin_tg),
                           metadata_json=json.dumps({'kind': kind, 'day': day})))
        s.commit()


async def _ritual_preview(bot, kind: str, day: str) -> None:
    """Admins get the ritual as a user would, then the approve button."""
    from config import ADMIN_TELEGRAM_IDS
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    await _rituals(bot, only_tg=set(ADMIN_TELEGRAM_IDS), force_kind=kind)
    label='утреннее' if kind=='morning' else 'вечернее'
    # V3.150.0: «дай мне возможность выбирать фото под голосовое» — before he
    # releases the ritual he can flip through her ready frames and pin one.
    kb=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='✅ Отправить всем', callback_data=f'ritual_ok:{kind}:{day}')],
        [InlineKeyboardButton(text='🖼 Фото под голосовое', callback_data=f'ritual_ph:open:{kind}')]])
    for admin in ADMIN_TELEGRAM_IDS:
        try:
            await bot.send_message(int(admin), f'🧪 Тест: выше {label} голосовое с фото, как его получит пользователь '
                                   f'(у каждого своя героиня и своё фото). Отправить всем?', reply_markup=kb)
        except Exception:
            logger.exception('ritual preview prompt failed admin=%s', admin)


# V3.113.0: «а завтра утром пришлю тебе кое-что, не прос… 😏» went out 224
# times in one week, word for word — a template tail gives her away as a bot.
_EVENING_PROMISE_RU = (
    'а утром у меня для тебя кое-что будет 🙂',
    'завтра утром покажу тебе одну вещь, напомни мне, если забуду',
    'кстати, утром кое-что пришлю. спокойной ночи',
    'утром жди от меня маленький сюрприз 🌙',
    'я тут кое-что приготовила, но это до утра',
)
_EVENING_PROMISE_EN = (
    'I\'ll have something for you in the morning 🙂',
    'tomorrow morning I\'ll show you one thing, remind me if I forget',
    'by the way, there\'s a little surprise coming in the morning 🌙',
)
# A streak is a game counter, not something she would say every evening, and
# «не прерывай …» was pressure. Now only on round numbers, warmly.
_STREAK_MARKS = (3, 7, 14, 30, 60, 100)


def _streak_line(streak, lang: str = 'ru') -> str:
    if streak not in _STREAK_MARKS:
        return ''
    if lang == 'en':
        return f'\n\nby the way, we\'ve talked {streak} days in a row now. I like that 🙂'
    return f'\n\nкстати, мы уже {streak} дней подряд болтаем. мне это правда нравится 🙂'


# ── V3.121.0: one ritual per girl, language and day (owner's budget rule) ──
RITUAL_SHARED=_os.getenv('RITUAL_SHARED','true').strip().lower() not in ('0','false','no','off')
_shared_bundles: dict = {}
_shared_locks: dict = {}


async def _shared_ritual(kind: str, day: str, char_id: str, lang: str):
    """(text, voice bytes|None, photo|None) shared by every user of this girl
    in this language today: one TTS call and one photo pick, not one per user.
    The admin preview builds it first, so users get exactly what was approved."""
    key=(kind, day, char_id, lang)
    if key in _shared_bundles:
        return _shared_bundles[key]
    for k in [k for k in _shared_bundles if k[1]!=day]:
        _shared_bundles.pop(k, None); _shared_locks.pop(k, None)
    lock=_shared_locks.setdefault(key, asyncio.Lock())
    async with lock:
        if key in _shared_bundles:
            return _shared_bundles[key]
        from services import evening_voice as _ev
        if lang=='en':
            text=_ev.en_evening_line() if kind=='evening' else _ev.en_morning_line()
        else:
            text=retention_features_service.get_retention_text(kind, char_id)
        voice=None
        try:
            voice=await _ev.voice_bytes(text, char_id, lang, mood=kind)
        except Exception:
            logger.exception('shared ritual voice failed char=%s lang=%s', char_id, lang)
        shot=None
        try:
            # V3.150.0: a frame the owner pinned for today wins; otherwise the
            # clean photo for everyone (no lingerie): the same picture reaches free users
            shot=await _ev.chosen_photo(kind, day, char_id) or await _ev.evening_photo(char_id, None, False)
        except Exception:
            logger.exception('shared ritual photo failed char=%s', char_id)
        _shared_bundles[key]=(text, voice, shot)
        logger.info('shared ritual built kind=%s char=%s lang=%s voice=%s photo=%s',
                    kind, char_id, lang, bool(voice), bool(shot))
        return _shared_bundles[key]


def invalidate_ritual_bundles(kind: str, day: str, char_id: str) -> None:
    """V3.150.0: the preview already built today's bundle, so a photo the owner
    pins afterwards would stay hidden behind that cache. Drop this girl's bundle
    for today — both languages — and the next send rebuilds it with his frame."""
    for k in [k for k in _shared_bundles
              if k[0] == kind and k[1] == day and k[2] == char_id]:
        _shared_bundles.pop(k, None)
        _shared_locks.pop(k, None)


# V3.121.1: a redeploy wiped _ritual_sent mid-window, and with the approval
# grace window still open everyone would get tonight's ritual twice. The
# ritual_<kind>_sent events are the persisted truth; load today's once per boot/day.
_ritual_hydrated: set = set()


def _hydrate_ritual_sent(now) -> None:
    day=now.date().isoformat()
    if day in _ritual_hydrated:
        return
    try:
        from models.app_models import ProductEvent
        start=dt.datetime(now.year, now.month, now.day)
        with SessionLocal() as s:
            rows=s.execute(select(ProductEvent.user_id, ProductEvent.event_name).where(
                ProductEvent.event_name.in_(('ritual_morning_sent','ritual_evening_sent','morning_callback_sent')),
                ProductEvent.created_at>=start)).all()
        for uid, name in rows:
            if uid:
                _ritual_sent.add((uid, 'morning' if name.startswith('morning') else name.split('_')[1], day))
        _ritual_hydrated.add(day)
        logger.info('ritual sent-guard restored day=%s rows=%s', day, len(rows))
    except Exception:
        logger.exception('ritual sent-guard restore failed')


# ── V3.145.0: owner ТЗ — a daily push must read as her, not as a broadcast ──
# Photo (with her words under it) and the voice note used to land in the same
# second as three bubbles. Now the voice follows the photo a few seconds later
# and, while it is being "recorded", he sees «Анна записывает голосовое…».
# The hold is a plain sleep — 0 ₽, no video network. It runs as a background
# task, otherwise a 4 s pause per user would stretch the whole scan.
RITUAL_VOICE_HOLD_SECONDS=max(0.0, float(_os.getenv('RITUAL_VOICE_HOLD_SECONDS', '4')))
_pending_voices: set = set()


def _send_later(coro) -> None:
    # asyncio keeps only a weak reference to a bare task, so a fire-and-forget
    # voice note could be collected before it is sent.
    task=asyncio.create_task(coro)
    _pending_voices.add(task)
    task.add_done_callback(_pending_voices.discard)


async def _ritual_voice(bot, tg_id, char_id, ritual_voice, *, caption=None, markup=None) -> None:
    """Her voice note, a beat after the photo: record_voice status → hold → send."""
    from aiogram.types import BufferedInputFile
    try:
        await bot.send_chat_action(int(tg_id), action='record_voice')
        await asyncio.sleep(RITUAL_VOICE_HOLD_SECONDS)
    except Exception:
        # the status is only theatre — without it the note must still arrive
        logger.warning('ritual record_voice status failed user=%s', tg_id)
    try:
        await bot.send_voice(int(tg_id), BufferedInputFile(ritual_voice, filename=f'{char_id}.ogg'),
                             caption=caption, reply_markup=markup)
    except Exception:
        logger.exception('ritual voice failed user=%s', tg_id)


def _chat_open_markup(char_id: str, lang: str):
    """V3.162.0: owner — «человек нажимает эту кнопку, и он переходит в диалог
    со своим персонажем». One button, straight into THIS girl's dialog."""
    if not PUBLIC_BASE_URL:
        return None
    from urllib.parse import quote
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    url = f'{PUBLIC_BASE_URL}/webapp?open=chat&char={quote(char_id)}'
    button = InlineKeyboardButton(text=flow_text(lang, 'open_chat'), web_app=WebAppInfo(url=url))
    return InlineKeyboardMarkup(inline_keyboard=[[button]])


MORNING_CALLBACK_ENABLED = _os.getenv('MORNING_CALLBACK_ENABLED', 'true').strip().lower() not in ('0', 'false', 'no', 'off')


async def _ritual_line_push(bot, uid: int, tg_id: int, char_id: str, kind: str, tz) -> bool:
    """V3.162.0: the two pushes a day the owner asked for — her plain morning /
    evening line in his own language and the button into her dialog. False =
    the gate held it back (night, burst, or his two are already out), and no
    slot is burned: the next scan retries inside the window."""
    from services.push_governor import allow_push
    if kind == 'evening' and MARKETING_PUSH_ENABLED and push_rail_on('d1_return'):
        # V3.116.83: the first evening has its own line (_first_evening) — no template on top of it.
        from services import d1_return
        if d1_return.ENABLED and await asyncio.to_thread(d1_return.first_day, uid, tz):
            return False
    # V3.167.0: her two lines pay for themselves — the ritual rail spends its
    # own budget and never the marketing one, and the burst window skips it
    # because morning and evening are anchored to the clock, not to each other.
    ok, reason = await asyncio.to_thread(allow_push, uid, tz, 'ritual')
    if ok and NEW_USER_PRIORITY_HOURS > 0:
        # V3.168 (ТЗ 5.3): in the first 24 hours her day and her ritual do not
        # double up — if the life rail already wrote today the ritual waits.
        try:
            with SessionLocal() as s:
                _born = s.scalar(select(User.created_at).where(User.id == uid))
            if _born and (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - _born).total_seconds() < NEW_USER_PRIORITY_HOURS * 3600 \
                    and await asyncio.to_thread(new_user_first_event.life_event_today, uid, tz):
                logger.info('ritual line skipped (life event today, first day) user=%s kind=%s', tg_id, kind)
                return False
        except Exception:
            logger.debug('ritual first-day check failed user=%s', uid, exc_info=True)
    if not ok:
        logger.info('ritual line held user=%s kind=%s reason=%s', tg_id, kind, reason)
        return False
    from services.ui_lang import full_user_lang, ritual_line
    lang = await asyncio.to_thread(full_user_lang, tg_id)
    text = ritual_line(kind, lang)
    # V3.168.0: the morning picks up yesterday's talk. The live path used to
    # return before the callback code ever ran (weekly report: 0 vs 12 recalls).
    # One line replaces the template; it is counted as morning_callback_sent
    # INSTEAD of ritual_morning_sent so the day budget is spent once.
    used_cb = False
    if kind == 'morning' and MORNING_CALLBACK_ENABLED:
        try:
            from services.chat_service import morning_callback
            with SessionLocal() as s:
                _u = s.get(User, uid)
                _nm = (getattr(_u, 'name', '') or '') if _u else ''
            cb = await morning_callback(int(tg_id), _nm, 'en' if lang == 'en' else 'ru', char_id)
            if cb:
                text, used_cb = cb, True
        except Exception:
            logger.exception('morning callback failed user=%s', uid)
    sent = bool(_app_delivery(bot, uid, tg_id, char_id, text))
    if sent and used_cb:
        track_event(uid, 'morning_callback_sent', character_id=char_id)
        return 'callback'
    return sent


async def _rituals(bot, only_tg=None, force_kind=None):
    """V3.20.0: morning/evening rituals — she writes first in the user's local
    time window. Only recent (RITUAL_MAX_INACTIVE_DAYS) opt-in users get them.
    V3.110.0: only_tg + force_kind = the owner's preview (test mode).
    V3.162.0: a real user now gets her TEXT line (two a day, no media); the
    photo + voice ritual is what the owner previews in his own chat."""
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    fresh_cutoff=now-dt.timedelta(days=RITUAL_MAX_INACTIVE_DAYS)
    preview=bool(only_tg)
    msk_day=_msk_now().date().isoformat()
    if RITUAL_APPROVAL_MODE and not preview:
        msk_kind=ritual_kind_at(_msk_now().hour)
        if msk_kind and (msk_kind,msk_day) not in _ritual_previewed and not ritual_is_approved(msk_kind,msk_day):
            _ritual_previewed.add((msk_kind,msk_day))
            try:
                await _ritual_preview(bot, msk_kind, msk_day)
            except Exception:
                logger.exception('ritual preview failed kind=%s', msk_kind)
    with SessionLocal() as s:
        if preview:
            users=s.scalars(select(User).where(User.telegram_id.in_([str(t) for t in only_tg]))).all()
        else:
            # V3.21.0: notify_rituals is the per-user opt-out (NULL = legacy on).
            users=s.scalars(select(User).where(User.proactive_enabled==True,User.notify_rituals!=False,User.last_active_at>=fresh_cutoff)).all()
        snapshot=[(u.id,u.telegram_id,u.name or 'ты',u.streak_count or 0,u.timezone,u.selected_character or '') for u in users]
    today_key=now.date().isoformat()
    if not preview:
        _hydrate_ritual_sent(now)
    for uid,tg_id,name,streak,tz,sel_char in snapshot:
        try:
            with SessionLocal() as s:
                u=s.get(User,uid)
                if not u: continue
                local_hour=_user_local_hour(u)
            if not preview and not RITUAL_MEDIA_TO_USERS:
                # V3.162.0: owner — «два пуша всего в день, не надо вот эти
                # остальные херачить» и «короче, сделай текст, как я тебе вначале
                # сказал». A live man gets one of her human lines in his own
                # language plus the way into her dialog, on her own schedule:
                # no approval press, no photo, no voice note — nothing that
                # costs money. The paid media ritual stays in his kitchen, and
                # comes back for users with RITUAL_MEDIA_TO_USERS=true.
                text_kind = ritual_kind_at(local_hour)
                if not text_kind:
                    continue
                if (uid, text_kind, today_key) in _ritual_sent:
                    continue
                _res = await _ritual_line_push(bot, uid, int(tg_id),
                                               sel_char or CHARACTER_ID or 'anna_01', text_kind, tz)
                if _res:
                    _ritual_sent.add((uid, text_kind, today_key))
                    if _res != 'callback':
                        track_event(uid, f'ritual_{text_kind}_sent', metadata={'streak': streak, 'tz': tz})
                continue
            if preview:
                kind=force_kind
            elif RITUAL_APPROVAL_MODE:
                # test mode: the window stays open a few hours for a late press
                kind=ritual_kind_at(local_hour, RITUAL_APPROVAL_GRACE_HOURS)
                if kind and not ritual_is_approved(kind, msk_day):
                    continue
            else:
                kind=ritual_kind_at(local_hour)
            if not kind: continue
            guard=(uid,kind,today_key)
            if guard in _ritual_sent and not preview: continue
            # V3.44.2: per-character ritual messages
            # V3.56.7: the ritual belongs to the character the USER chats with,
            # and so does the attached pool photo — the global CHARACTER_ID
            # used to dress every girl's morning ping in Anna's media.
            char_id = sel_char or CHARACTER_ID or 'anna_01'
            if not preview:
                # V3.162.0: owner — «два пуша всего в день, не надо вот эти
                # остальные херачить» и «короче, сделай текст». A live man gets
                # one of her human lines plus the way into her dialog; the paid
                # media ritual (photo + voice + gift button) stays in his
                # kitchen. Text costs nothing, so it does not wait for the
                # daily approval either.
                _res = await _ritual_line_push(bot, uid, int(tg_id), char_id, kind, tz)
                if _res:
                    _ritual_sent.add(guard)
                    if _res != 'callback':
                        track_event(uid, f'ritual_{kind}_sent', metadata={'streak': streak, 'tz': tz})
                continue
            text=retention_features_service.get_retention_text(kind, char_id)
            # V3.64.8: her words and the service promo no longer share one
            # caption («...составишь компанию?\n🎁 забирай дневной подарок»):
            # the caption is only her line, the gift is a button under it.
            gift_label=None
            if kind=='morning':
                # V3.55.5: the morning ritual now carries a CONCRETE reason to
                # open the app — today's unclaimed streak gift (the wheel died
                # with it: one daily bonus per rail, integer peaches only).
                try:
                    from services import gift_service
                    gs=gift_service.gift_status(int(tg_id))
                    if gs.get('enabled') and gs.get('available'):
                        gift_label=f"🎁 Забрать подарок +{gs.get('amount',1)} 🍑"
                except Exception:
                    logger.exception('ritual gift check failed user=%s',uid)
            # V3.47.2: if the owner loaded a media pool, the ritual arrives as a
            # real photo from her (clean, no watermark); else plain text.
            # V3.47.3: the pool also holds GIFs and videos — send by kind.
            # the evening only checks the pool (its photo waits for the morning),
            # so only a shot that is really sent counts in his rotation
            if RITUAL_SHARED:
                # V3.121.0: owner — «всем одно голосовое, русским русское, англ
                # английское, фото тоже всем одинаковое, либо я разорюсь».
                # One line + one voice + one photo per girl, language and day,
                # reused for every user of that girl (no per-user LLM/TTS).
                from services.ui_lang import user_lang, EN
                _el='en' if user_lang(int(tg_id))==EN else 'ru'
                text, shared_voice, shot = await _shared_ritual(kind, msk_day, char_id, _el)
                evening_shot=shot
                evening_voice=shared_voice if kind=='evening' else None
                morning_voice=shared_voice if kind=='morning' else None
            else:
                shot = retention_features_service.random_proactive_photo(char_id, user_id=uid if kind=='morning' else None)
                evening_voice=None
                morning_voice=None
                if kind=='evening':
                    # V3.101.0: «как прошёл день» tied to what she knows about him
                    # (the template evening got replies from 10%).
                    _el='ru'
                    try:
                        from services.chat_service import morning_callback
                        from services.ui_lang import user_lang, EN
                        _el='en' if user_lang(int(tg_id))==EN else 'ru'
                        evening_text=await morning_callback(int(tg_id), name, _el, char_id, evening=True)
                        if evening_text:
                            text=evening_text
                            track_event(uid,'evening_callback_sent',character_id=char_id)
                        elif _el=='en':
                            # V3.107.0: the template pool is Russian-only — English
                            # users get an English evening (and hear it in English).
                            from services import evening_voice as _ev
                            text=_ev.en_evening_line()
                    except Exception:
                        logger.exception('evening callback failed user=%s',uid)
                    # V3.107.0: owner — the evening comes as her voice note, for
                    # everyone, in his language. Only her own line is spoken.
                    try:
                        from services import evening_voice as _ev
                        evening_voice=await _ev.voice_bytes(text, char_id, _el)
                    except Exception:
                        logger.exception('evening voice failed user=%s',uid)
                # V3.110.0: owner — a photo of her comes with the evening voice
                # every evening. Only a ready photo (no new render), rotated per user.
                # V3.110.0: owner — «утреннее голосовое тоже с фото»: the same pick
                # (user generations → her pool) for the morning as well.
                evening_shot=None
                if kind in ('evening','morning'):
                    try:
                        from services import evening_voice as _ev
                        from services.user_service import is_adult_confirmed as _adult
                        # V3.150.0: the owner's pinned frame first, then the rotation
                        evening_shot=await _ev.chosen_photo(kind, msk_day, char_id) or await _ev.evening_photo(
                            char_id, uid, await asyncio.to_thread(_adult, int(tg_id)))
                    except Exception:
                        logger.exception('evening photo failed user=%s',uid)
                        evening_shot=None
                # V3.59.2: the evening plants a reason to come back — a promise the
                # morning ritual keeps with a photo. Only promised when her media
                # pool can actually deliver one.
                # V3.110.0: with the evening photo there, the promise is dropped —
                # the photo is already in his hands tonight.
                if evening_shot:
                    shot=evening_shot
                elif kind=='evening' and shot:
                    text+='\n\n'+random.choice(_EVENING_PROMISE_EN if _el=='en' else _EVENING_PROMISE_RU)
                    _ritual_promised.add((uid,(now+dt.timedelta(days=1)).date().isoformat()))
                    shot=None  # the promise IS the hook; the photo waits for the morning
                if kind=='morning' and shot and (uid,today_key) in _ritual_promised:
                    # one greeting, not «доброе утро» glued onto another «утро»
                    text=random.choice(_PROMISE_KEPT)
                    _ritual_promised.discard((uid,today_key))
                if kind=='morning':
                    # V3.97.0: when he talked to her yesterday, the morning picks
                    # up THAT talk (his plans, their joke) instead of a template.
                    try:
                        from services.chat_service import morning_callback
                        from services.ui_lang import user_lang, EN
                        _ml='en' if user_lang(int(tg_id))==EN else 'ru'
                        callback=await morning_callback(int(tg_id), name, _ml, char_id)
                        if callback:
                            text=callback if not text.startswith(tuple(_PROMISE_KEPT)) else text+'\n\n'+callback
                            track_event(uid,'morning_callback_sent',character_id=char_id)
                    except Exception:
                        logger.exception('morning callback failed user=%s',uid)
                    # V3.110.0: owner — «один голос утром»: the morning line is her
                    # voice note too (the pool photo, if any, goes right before it).
                    try:
                        from services import evening_voice as _ev
                        from services.ui_lang import user_lang, EN
                        morning_voice=await _ev.voice_bytes(text, char_id, 'en' if user_lang(int(tg_id))==EN else 'ru', mood='morning')
                    except Exception:
                        logger.exception('morning voice failed user=%s',uid)
            if streak and streak >= 3 and (not shot or evening_shot):
                try:
                    from services.ui_lang import user_lang, EN
                    _sl='en' if user_lang(int(tg_id))==EN else 'ru'
                except Exception:
                    _sl='ru'
                text+=_streak_line(streak,_sl)
            markup=None
            if gift_label:
                if PUBLIC_BASE_URL:
                    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
                    markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                        text=gift_label, web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp'))]])
                else:
                    text+='\n\n'+gift_label.replace('Забрать подарок','дневной подарок ждёт в приложении,')
            ritual_voice=evening_voice if kind=='evening' else morning_voice
            if ritual_voice:
                # V3.110.0: her photo first, then her voice — evening (photo from
                # user generations) and morning (pool photo) alike.
                # V3.145.0: owner ТЗ — her words are the caption UNDER the photo
                # (one bubble, not two), and the voice note follows a few seconds
                # later, with «записывает голосовое…» on screen while it is made.
                # Only when there is no photo at all do the words ride the voice.
                from aiogram.types import BufferedInputFile
                from services import evening_voice as _ev
                voice_caption=voice_markup=None
                if shot:
                    data, ctype, media_kind = shot
                    if media_kind == 'gif':
                        await bot.send_animation(int(tg_id), BufferedInputFile(data, filename='ritual.mp4'), caption=_her(_ev.caption(text), char_id), reply_markup=markup)
                    elif media_kind == 'video':
                        await bot.send_video(int(tg_id), BufferedInputFile(data, filename='ritual.mp4'), caption=_her(_ev.caption(text), char_id), reply_markup=markup)
                    else:
                        await bot.send_photo(int(tg_id), BufferedInputFile(data, filename='ritual.jpg'), caption=_her(_ev.caption(text), char_id), reply_markup=markup)
                else:
                    voice_caption, voice_markup = _her(_ev.caption(text), char_id), markup
                _send_later(_ritual_voice(bot, tg_id, char_id, ritual_voice,
                                          caption=voice_caption, markup=voice_markup))
                track_event(uid, f'{kind}_voice_sent', character_id=char_id)
                if evening_shot:
                    track_event(uid, f'{kind}_photo_sent', character_id=char_id)
            elif shot:
                from aiogram.types import BufferedInputFile
                data, ctype, media_kind = shot
                if media_kind == 'gif':
                    await bot.send_animation(int(tg_id), BufferedInputFile(data, filename='ritual.mp4'), caption=_her(text, char_id), reply_markup=markup)
                elif media_kind == 'video':
                    await bot.send_video(int(tg_id), BufferedInputFile(data, filename='ritual.mp4'), caption=_her(text, char_id), reply_markup=markup)
                else:
                    await bot.send_photo(int(tg_id), BufferedInputFile(data, filename='ritual.jpg'), caption=_her(text, char_id), reply_markup=markup)
                if evening_shot:
                    track_event(uid, f'{kind}_photo_sent', character_id=char_id)
            else:
                await bot.send_message(int(tg_id),_her(text,char_id),reply_markup=markup)
            if preview:
                continue
            _to_app_chat(uid,tg_id,char_id,text,shot)
            _ritual_sent.add(guard)
            track_event(uid, f'ritual_{kind}_sent', metadata={'streak': streak, 'tz': tz})
        except TelegramForbiddenError:
            # V3.55.9: blocked — consume today's ritual slot and switch the
            # proactive rail off (the 30-min scan used to retry all day).
            _ritual_sent.add((uid,'blocked',today_key))
            _mark_blocked(uid)
        except TelegramBadRequest as e:
            # V3.63.1: «chat not found» = the user never opened the bot or the
            # account is gone; it failed every 30-min scan all day. Same as blocked.
            if 'chat not found' in str(e).lower():
                _ritual_sent.add((uid,'blocked',today_key))
                _mark_blocked(uid)
            else:
                logger.exception('ritual failed user=%s',uid)
        except Exception: logger.exception('ritual failed user=%s',uid)

async def _donation_reminder(bot):
    """V3.31.3: weekly «support the project» ping to active, opted-in users.
    The job runs often, but each user is gated by last_donation_ping_at in the
    DB (once per DONATION_REMINDER_INTERVAL_DAYS), so a Railway redeploy can
    never double-send within the week."""
    if not DONATION_REMINDER_ENABLED or not DONATION_LINK:
        return
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    rows=await asyncio.to_thread(donation_service.due_donation_pings, now)
    if rows:
        logger.info('donation reminder due count=%s', len(rows))
    for uid,tg_id,lang in rows:
        try:
            # V3.159.0: 40% of the donation pings arrived at night. The ping is
            # only stamped after a real send, so a skipped night moves it into
            # the next daytime scan instead of losing it.
            if not await asyncio.to_thread(_push_ok, uid, None, 'marketing'): continue
            await bot.send_message(int(tg_id), donation_service.donation_appeal(lang), reply_markup=donation_service.donation_keyboard(lang))
            await asyncio.to_thread(donation_service.mark_donation_ping_sent, uid, now)
            track_event(uid, 'donation_reminder_sent', metadata={'lang': lang})
        except Exception: logger.exception('donation reminder failed user=%s', uid)

async def _partner_nudge(bot):
    """V3.62.13: remind active users that the partner link pays real money
    (owner's ask). Daytime only (Moscow 11:00–21:59); gating lives in
    partner_service.due_partner_nudges (max 3, every 10 days)."""
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    if not 8 <= now.hour < 19:
        return
    rows=await asyncio.to_thread(partner_service.due_partner_nudges, now)
    if not rows:
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    from services.referral_service import referral_link
    try:
        me=await bot.get_me()
    except Exception:
        logger.exception('partner nudge: get_me failed'); return
    for uid,tg_id,lang in rows[:200]:
        try:
            # V3.159.0: the coarse 8–19 UTC window is a Moscow window; for a man
            # in Manila it is the middle of the night. His own clock decides.
            if not await asyncio.to_thread(_push_ok, uid, None, 'marketing'): continue
            link=referral_link(me.username or 'bot', tg_id)
            kb=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text='📤 Share the link' if lang=='en' else '📤 Поделиться ссылкой', url=partner_service.partner_share_url(lang, link))],
                [InlineKeyboardButton(text='💰 My partner screen' if lang=='en' else '💰 Моя партнёрка', callback_data='partner:open')],
            ])
            await bot.send_message(int(tg_id), partner_service.partner_nudge_text(lang, link), reply_markup=kb, disable_web_page_preview=True)
            track_event(uid, 'partner_nudge_sent', metadata={'lang': lang})
        except TelegramForbiddenError:
            track_event(uid, 'partner_nudge_sent', metadata={'lang': lang, 'blocked': True})
            _mark_blocked(uid)
        except Exception: logger.exception('partner nudge failed user=%s', uid)
        await asyncio.sleep(0.05)

async def _random_gifts(bot):
    """V3.44.2: random photo gifts from character - sends 1-2 times per day."""
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    fresh_cutoff=now-dt.timedelta(days=RITUAL_MAX_INACTIVE_DAYS)
    with SessionLocal() as s:
        users=s.scalars(select(User).where(User.proactive_enabled==True,User.notify_rituals!=False,User.last_active_at>=fresh_cutoff)).all()
        snapshot=[(u.id,u.telegram_id,u.selected_character or CHARACTER_ID,u.timezone) for u in users]
    # Random 10% of users get a gift each run
    for uid,tg_id,char_id,tz in snapshot:
        if random.random() > 0.1: continue  # 10% chance
        if not await asyncio.to_thread(_push_ok, uid, tz, 'marketing'): continue
        try:
            msg=retention_features_service.get_character_gift(char_id)
            await bot.send_message(int(tg_id), msg)
            _to_app_chat(uid,tg_id,char_id,msg)
            track_event(uid, 'random_gift_sent', metadata={'character_id': char_id})
        except Exception: logger.exception('random gift failed user=%s',uid)

async def _daily_compatibility(bot):
    """V3.44.2: daily compatibility forecast - once per day in morning window."""
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    fresh_cutoff=now-dt.timedelta(days=RITUAL_MAX_INACTIVE_DAYS)
    with SessionLocal() as s:
        users=s.scalars(select(User).where(User.proactive_enabled==True,User.notify_rituals!=False,User.last_active_at>=fresh_cutoff)).all()
        snapshot=[(u.id,u.telegram_id,u.selected_character or CHARACTER_ID,u.timezone) for u in users]
    today_key=now.date().isoformat()
    for uid,tg_id,char_id,tz in snapshot:
        try:
            guard=(uid,'compatibility',today_key)
            if guard in _ritual_sent: continue
            # V3.159.0: 42% of the forecasts used to wake men up. The docstring
            # always promised a morning window; now the clock actually checks it.
            if not await asyncio.to_thread(_push_ok, uid, tz, 'marketing'): continue
            forecast=retention_features_service.get_daily_compatibility()
            await bot.send_message(int(tg_id), forecast)
            _ritual_sent.add(guard)
            track_event(uid, 'compatibility_forecast_sent', metadata={'character_id': char_id})
        except Exception: logger.exception('compatibility forecast failed user=%s',uid)

async def _mood_update(bot):
    """V3.44.2: update character mood based on user activity."""
    now=dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    cutoff=now-dt.timedelta(hours=24)
    with SessionLocal() as s:
        users=s.scalars(select(User).where(User.last_active_at>=cutoff)).all()
        snapshot=[(u.id,u.selected_character or CHARACTER_ID) for u in users]
    for uid,char_id in snapshot:
        try:
            with SessionLocal() as s:
                state=s.scalar(select(CharacterState).where(CharacterState.user_id==uid,CharacterState.character_id==char_id))
                if not state: continue
                # Update mood based on activity
                hours_since=now - state.updated_at
                if hours_since.total_seconds() < 3600:  # Active in last hour
                    state.mood='happy'
                    state.energy=min(1.0, state.energy + 0.1)
                elif hours_since.total_seconds() < 86400:  # Active today
                    state.mood='neutral'
                else:  # Inactive
                    state.mood='sad'
                    state.energy=max(0.0, state.energy - 0.1)
                s.commit()
        except Exception: logger.exception('mood update failed user=%s',uid)

# V3.45.0: ежедневный подарок «Подарок от неё» — бесплатное фото раз в день
async def _daily_gift(bot):
    try:
        today = dt.date.today()
        # V3.56.0: the gift photo now comes from the free pool (see
        # send_daily_gift), but we still only push to users who opted in and
        # were recently active — a dead account gets nothing, and the cap is
        # trimmed from 50 to 15 so even pool sends stay a courtesy, not spam.
        fresh_cutoff = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - dt.timedelta(days=RITUAL_MAX_INACTIVE_DAYS)
        with SessionLocal() as s:
            users = s.execute(select(User).where(
                ((User.last_daily_gift_date != today) | (User.last_daily_gift_date.is_(None))),
                User.proactive_enabled == True,
                User.last_active_at >= fresh_cutoff,
            )).scalars().all()
            user_ids = [u.telegram_id for u in users if u.telegram_id]
        if not user_ids:
            return
        # Отправляем подарок случайным активным пользователям (макс 15 в день)
        import random
        targets = random.sample(user_ids, min(15, len(user_ids)))
        from services.private_photo_service import send_daily_gift
        sent = 0
        for tid in targets:
            try:
                if await send_daily_gift(tid, bot):
                    sent += 1
                await asyncio.sleep(1)  # Не перегружать API
            except TelegramForbiddenError:
                _mark_blocked_tg(tid)
            except TelegramBadRequest as e:
                if 'chat not found' in str(e).lower():
                    _mark_blocked_tg(tid)
                else:
                    logger.exception('daily gift failed user=%s', tid)
            except Exception:
                logger.exception('daily gift failed user=%s', tid)
        logger.info('daily gifts sent count=%s/%s', sent, len(targets))
    except Exception:
        logger.exception('daily gift job failed')

def _user_local_hour_simple(tz_name) -> int | None:
    """Same as _user_local_hour but takes a raw timezone string (the session that
    loaded the User row is already closed when the life-events loop runs)."""
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.now(ZoneInfo(push_governor.resolve_tz(tz_name))).hour
    except Exception:
        return dt.datetime.now(dt.timezone.utc).hour


def _daypart(hour: int | None) -> str:
    if hour is None:
        return 'day'
    if 5 <= hour < 11:
        return 'morning'
    if 11 <= hour < 17:
        return 'day'
    if 17 <= hour < 22:
        return 'evening'
    return 'night'


def _in_quiet_hours(hour: int | None) -> bool:
    """Wrap-aware quiet window [start, end). 23→7 blocks 23,0..6 but allows 8..22."""
    if hour is None:
        return False
    start, end = LIFE_EVENTS_QUIET_START_HOUR, LIFE_EVENTS_QUIET_END_HOUR
    if start == end:
        return False
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


async def _life_events(bot):
    """V3.52.0: «Жизнь без тебя» — she occasionally writes first about something
    from her own day (grounded in HER personality + shared memory), never as a
    guilt/«why don't you text» nudge. Only for recently-active opted-in users;
    photos come from the existing media pool only (no provider render). The
    message is persisted into the shared dialog so it lights up the Mini App
    «Чаты» tab as new, and carries one-tap reply buttons to move reply-rate."""
    if not LIFE_EVENTS_ENABLED or LIFE_EVENTS_MAX_PER_DAY <= 0:
        return
    from services.consent_service import has_accepted
    from services.life_event_service import build_life_moment, silence_hours
    from services import app_ping
    now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
    fresh_cutoff = now - dt.timedelta(days=LIFE_EVENTS_ACTIVE_WINDOW_DAYS)
    with SessionLocal() as s:
        users = s.scalars(select(User).where(
            User.proactive_enabled == True,
            User.notify_rituals != False,
            User.last_active_at >= fresh_cutoff,
        )).all()
        snapshot = [(u.id, int(u.telegram_id), u.name or 'ты',
                     (u.selected_character or CHARACTER_ID), u.timezone,
                     getattr(u, 'language_code', None),
                     (now - u.created_at).total_seconds() / 3600.0 if u.created_at else 1e9)
                    for u in users]
    for uid, tg_id, _name, char_id, tz, lang, account_hours in snapshot:
        try:
            if not has_accepted(tg_id):
                continue
            today_key = life_backlog.local_day(tz, now)[0]
            local_hour = _user_local_hour_simple(tz)
            # V3.168 (ТЗ блоки 1-2): one governor for the life rail too — night on
            # HIS clock (Moscow when unset), a one-time night pass under 72 h,
            # the 90-minute spacing (young accounts exempt) and the rail budget.
            # V3.168 (ТЗ 5.2): an account still waiting for its first event is
            # guaranteed one inside NEW_USER_FIRST_EVENT_HOURS of consent.
            first_state = await asyncio.to_thread(new_user_first_event.state, uid, account_hours)
            gov_ok, _gov_why = await asyncio.to_thread(
                push_governor.allow_push, uid, tz, 'life', account_hours=account_hours, hour=local_hour)
            if not gov_ok:
                # V3.112.0: a first event the night held is queued for 12:00–14:00 MSK, not burned
                if _gov_why == 'night' and first_state:
                    await asyncio.to_thread(new_user_first_event.defer_night, uid)
                continue
            night_flag = 1 if _in_quiet_hours(local_hour) else 0
            noon_first = False
            if first_state and await asyncio.to_thread(new_user_first_event.night_deferred, uid):
                if not new_user_first_event.in_noon_window():
                    continue
                first_state, noon_first = 'force', True
            # V3.167.4 #173 (владелец ТЗ §6): он вернулся, а за его спиной
            # накопились её дни. Догонять их по одной смс уже поздно — вместо
            # этого приходит одна сводка, что у неё было. Слот суток она не
            # тратит: это ответ на возврат, а не ещё один пуш дня.
            if await life_backlog.maybe_digest(bot, uid, tg_id, char_id, lang or 'ru'):
                continue
            # V3.167.0 (owner): the first three days are the whole funnel — for
            # a man younger than 72 hours the rail runs hotter, an older one
            # keeps the calm profile.
            young = account_hours < LIFE_EVENTS_YOUNG_ACCOUNT_HOURS
            per_day = max(LIFE_EVENTS_YOUNG_MAX_PER_DAY, push_governor.rail_budget('life')) if young else min(LIFE_EVENTS_MAX_PER_DAY, push_governor.rail_budget('life'))
            part = _daypart(local_hour)
            prior = _life_events_store.get(tg_id) or {}
            slots = list(prior.get('slots') or []) if prior.get('date') == today_key else []
            if part in slots or len(slots) >= per_day:
                if len(slots) >= per_day:
                    life_backlog.note_denial(uid, 'life', 'daily', tz)
                continue
            # V3.151.0: owner ТЗ (Часть 1, п.1) — «подмес» is banned. Her day is
            # a return push, not a third voice in a live dialog: while he is
            # still writing, nothing from scheduler_service enters the chat.
            silence_need = LIFE_EVENTS_YOUNG_SILENCE_HOURS if young else LIFE_EVENTS_SILENCE_HOURS
            if silence_hours(uid, char_id) < silence_need and not noon_first:
                continue
            # V3.167.4 #173: пока он не ответил, её строк в диалоге не больше
            # LIFE_EVENTS_UNANSWERED_MAX. Рельса встаёт и ждёт, слот суток НЕ
            # сжигается: после его ответа она заговорит в этой же части суток.
            if not noon_first and life_backlog.is_capped(uid, char_id):
                life_backlog.note_denial(uid, 'life', 'unanswered', tz)
                continue
            # Sprinkle sends across the scan window instead of firing at the
            # boundary for everyone at once (also keeps the LLM load flat).
            if random.random() > 0.35 and first_state != 'force':
                continue
            # V3.156.0: owner ТЗ (Фогель) — «Живые ситуации». Sometimes the slice
            # of her day is a place with a photo she is about to take: that one
            # lands with the paid plate under it (the row and its price are the
            # server's, the picture only exists after he taps). A life moment
            # without a tease stays on the old rail below.
            live = None
            try:
                from services.live_situation_service import push as live_push
                live = await live_push(tg_id, char_id, part, uid=uid)
            except Exception:
                logger.exception('live situation push failed user=%s', uid)
            if live and live.get('id'):
                slots.append(part)
                _life_events_store[tg_id] = {'date': today_key, 'slots': slots}
                # live_push already committed the row and its locked photo plate.
                # Do not duplicate it or expose its text/paid scene in Telegram.
                app_ping.note(bot, tg_id, char_id, '', channel='life', generic=True)
                track_event(uid, 'life_event_shown',
                            metadata={'character_id': char_id, 'when': part, 'live': 1})
                track_event(uid, 'life_event_sent',
                            metadata={'character_id': char_id, 'when': part, 'live': 1, 'night': night_flag})
                if first_state:
                    await asyncio.to_thread(new_user_first_event.note_first_event, uid, account_hours)
                continue
            moment = await build_life_moment(tg_id, char_id, when=part)
            # Consume the slot whether or not text came back, so an empty/no-LLM
            # day does not retry the provider every scan.
            slots.append(part)
            _life_events_store[tg_id] = {'date': today_key, 'slots': slots}
            if not moment or not moment.get('text'):
                continue
            text = moment['text']
            photo = moment.get('photo')
            if not _app_delivery(bot, uid, tg_id, char_id, text, photo, origin=LIFE_ORIGIN,
                                 actions=moment.get('actions') or _life_actions(moment.get('options'), char_id),
                                 life_context=moment.get('experiment')):
                continue
            # V3.167.5 §9 (владелец ТЗ): имя события из ТЗ — по нему считается
            # DoD «≥70% аккаунтов получили ≥1 событие в первые сутки».
            # Прежнее life_event_sent остаётся: на него смотрит push-губернатор.
            track_event(uid, 'life_event_shown',
                        metadata={'character_id': char_id, 'when': part, 'has_photo': bool(photo),
                                  'anchor': moment.get('anchor') or ''})
            track_event(uid, 'life_event_sent', metadata={'character_id': char_id, 'when': part, 'has_photo': bool(photo), 'night': night_flag,
                                                           'anchor': moment.get('anchor') or ''})
            if first_state:
                await asyncio.to_thread(new_user_first_event.note_first_event, uid, account_hours)
        except TelegramForbiddenError:
            # V3.55.9: blocked — the slot is already consumed above; take the
            # whole proactive rail off so no LLM money goes to this user.
            _mark_blocked(uid)
        except Exception:
            logger.exception('life event failed user=%s', uid)

async def _channel_bonus_holds(bot):
    """V3.68.0: pay the channel bonus to users whose hold ran out and who are
    still subscribed; a user who left loses the hold. Pings the payout."""
    from config import CHANNEL_SUBSCRIBE_USERNAME, CHANNEL_SUBSCRIBE_BONUS_CREDITS
    from services import channel_bonus_service as cbs
    from services.payments import grant_photo_credits
    try:
        ids = await asyncio.to_thread(cbs.due_hold_ids)
    except Exception:
        logger.exception('channel bonus holds scan failed')
        return
    for tid in ids:
        try:
            member = await bot.get_chat_member(chat_id=f'@{CHANNEL_SUBSCRIBE_USERNAME}', user_id=tid)
        except Exception:
            logger.warning('channel bonus hold check failed user=%s', tid)
            continue
        if member.status not in ('member', 'administrator', 'creator'):
            await asyncio.to_thread(cbs.clear_hold, tid)
            continue
        balance = await asyncio.to_thread(grant_photo_credits, tid, CHANNEL_SUBSCRIBE_BONUS_CREDITS, 'channel_subscribe')
        await asyncio.to_thread(cbs.clear_hold, tid)
        if balance < 0:
            continue
        try:
            await bot.send_message(tid, f'🍑 Ты с нами уже {cbs.CHANNEL_BONUS_HOLD_DAYS} дня — спасибо, что остался в канале! '
                                        f'+{CHANNEL_SUBSCRIBE_BONUS_CREDITS} бонусных персиков уже на балансе 😘 '
                                        'Ими можно платить за гардероб, свидания и подарки.')
        except TelegramForbiddenError:
            _mark_blocked_tg(tid)
        except Exception:
            logger.warning('channel bonus ping failed user=%s', tid)
        await asyncio.sleep(0.5)


def _char_name(cid: str) -> str:
    try:
        from services.character_service import get_character
        return (get_character(cid) or {}).get('name') or cid
    except Exception:
        return cid


async def _weekly_report(bot):
    """V3.97.0: Monday 09:00 MSK — the week in one message to the admins."""
    from config import ADMIN_TELEGRAM_IDS
    from services import weekly_report
    try:
        data = await asyncio.to_thread(weekly_report.collect, 7)
        text = weekly_report.render(data, _char_name)
    except Exception:
        logger.exception('weekly report failed'); return
    for admin_id in ADMIN_TELEGRAM_IDS:
        try:
            await bot.send_message(admin_id, text)
        except Exception:
            logger.exception('weekly report send failed admin=%s', admin_id)


async def _anime_backfill(bot):
    """V3.116.68: missing anime cards get drawn by themselves once NanoGPT's daily quota resets;
    the admins see each new picture."""
    from config import ADMIN_TELEGRAM_IDS
    from aiogram.types import BufferedInputFile
    from services import anime_art
    try:
        drawn = await anime_art.backfill()
    except Exception:
        logger.exception('anime backfill failed')
        return
    for cid in drawn:
        path = await asyncio.to_thread(anime_art.card_path, cid)
        if not path:
            continue
        for admin in ADMIN_TELEGRAM_IDS:
            try:
                await bot.send_photo(admin, BufferedInputFile(path.read_bytes(), filename=path.name),
                                     caption=f'аниме-карточка нарисована сама: {cid}')
            except Exception:
                logger.debug('anime backfill notify failed admin=%s', admin, exc_info=True)


async def _life_review(bot):
    """One admin-only message exactly when the 14-day enrollment ends.

    The weekly report also carries the numbers, but the owner asked for the
    two-week check itself — this claims the review once, after day 14, and
    never sends it twice even across restarts. No user-facing push."""
    from config import ADMIN_TELEGRAM_IDS
    from services import life_experiment as life
    if life.CLOSED:
        return
    try:
        if not await asyncio.to_thread(life.review_due):
            return
        data = await asyncio.to_thread(life.collect_report)
        text = 'Итог двух недель «её день»:\n' + life.render_report(data)
    except Exception:
        logger.exception('life experiment review failed'); return
    sent = False
    for admin_id in ADMIN_TELEGRAM_IDS:
        try:
            await bot.send_message(admin_id, text)
            sent = True
        except Exception:
            logger.exception('life review send failed admin=%s', admin_id)
    if sent:
        try:
            await asyncio.to_thread(life.mark_review_sent)
        except Exception:
            logger.exception('life review mark failed')


async def _first_minutes(bot):
    """V3.97.0: one nudge for the people who went quiet in their first ten
    minutes (services/first_minutes.py) — consent step or first message."""
    from services import first_minutes as fm
    if not fm.ENABLED:
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.consent_service import has_accepted
    from services.ui_lang import user_lang, EN
    try:
        rows = await asyncio.to_thread(fm.candidates)
    except Exception:
        logger.exception('first minutes scan failed'); return
    for uid, telegram_id, char_id in rows:
        try:
            stage = 'silent' if has_accepted(telegram_id) else 'consent'
            await asyncio.to_thread(fm.mark, uid, stage, char_id or CHARACTER_ID)
            en = user_lang(telegram_id) == EN
            if stage == 'consent':
                kb = [[InlineKeyboardButton(text='✅ I am 18+ · I accept the terms' if en else '✅ Мне есть 18 · принимаю условия',
                                            callback_data='consent:accept')]]
            elif PUBLIC_BASE_URL:
                kb = [[InlineKeyboardButton(text='💬 say hi' if en else '💬 написать ей',
                                            web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))]]
            else:
                kb = []
            text = fm.text(stage, 'en' if en else 'ru')
            await bot.send_message(telegram_id, text,
                                   reply_markup=InlineKeyboardMarkup(inline_keyboard=kb) if kb else None)
            if stage == 'silent':
                _to_app_chat(uid, telegram_id, char_id or CHARACTER_ID, text)
            track_event(uid, 'first_minutes_nudge_sent', metadata={'stage': stage}, character_id=char_id or CHARACTER_ID)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('first minutes nudge failed user=%s', uid)


async def _adult_nudge(bot):
    """V3.168.0: 90 s after the 18+ tap, silent -> one short teasing line in her
    app chat with two one-tap replies (services/first_minutes.py). No governor:
    not counted against unanswered / day norm, and not held for the night."""
    from services import first_minutes as fm
    if not fm.ADULT_NUDGE_ENABLED:
        return
    try:
        rows = await asyncio.to_thread(fm.adult_nudge_candidates)
    except Exception:
        logger.exception('adult nudge scan failed'); return
    for uid, telegram_id, char_id in rows:
        char_id = char_id or CHARACTER_ID
        try:
            track_event(uid, fm.ADULT_NUDGE_EVENT, character_id=char_id)  # burn the slot first
            actions = [{'type': 'reply', 'label': lbl, 'text': __import__('services.life_event_service', fromlist=['x']).tap_reply_text(key)}
                       for lbl, key in fm.ADULT_NUDGE_OPTIONS]
            _app_delivery(bot, uid, telegram_id, char_id, fm.ADULT_NUDGE_TEXT, actions=actions)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('adult nudge failed user=%s', uid)


async def _d1_return(bot):
    """V3.171.4: up to two Day-1 return touches for a silent fresh account
    (services/d1_return.py). Ignores the unanswered mute and the day norm, but
    not the night and not a switched-off proactive rail."""
    from services import d1_return as d1
    if not d1.ENABLED:
        return
    from services.consent_service import has_accepted
    try:
        rows = await asyncio.to_thread(d1.candidates)
    except Exception:
        logger.exception('d1 return scan failed'); return
    for c in rows:
        uid, tg, lang = c['uid'], c['tg'], c['lang']
        char_id = c['char'] or CHARACTER_ID
        try:
            kind = d1.due_touch(c)
            if not kind or not has_accepted(tg):
                continue
            if kind == 'morning':
                try:
                    from services.chat_service import morning_callback
                    text = await morning_callback(tg, c['name'] or 'ты', lang, char_id)
                except Exception:
                    logger.exception('d1 morning line failed user=%s', uid)
                    text = ''
                text = text or d1.MORNING_FALLBACK.get(lang, d1.MORNING_FALLBACK['ru'])
                await asyncio.to_thread(d1.mark, uid, d1.MORNING_EVENT, char_id)   # burn the slot first
                if not _app_delivery(bot, uid, tg, char_id, text):
                    logger.warning('d1 morning touch not delivered user=%s', uid)
                continue
            from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
            # V3.116.83: the evening line continues their own talk; the teaser is the fallback.
            text = await _evening_continuation(c, char_id)
            text = text + '\n\n' + d1.VOICE_HINT.get(lang, d1.VOICE_HINT['ru']) if text else d1.evening_text(lang, uid)
            _open_first = _chat_open_markup(char_id, lang)
            await asyncio.to_thread(d1.mark, uid, d1.EVENING_EVENT, char_id,
                                    {'expires_at': d1.evening_expires(), 'd1_bonus_voice': True})
            kb = InlineKeyboardMarkup(inline_keyboard=[])
            # V3.74.8: the one-tap way into her dialog goes FIRST (answering her is the point;
            # opening the app also resets the unanswered counter), the free voice note second.
            if _open_first is not None:
                kb.inline_keyboard.extend(_open_first.inline_keyboard)
            kb.inline_keyboard.append([InlineKeyboardButton(
                text=d1.EVENING_BUTTON.get(lang, d1.EVENING_BUTTON['ru']),
                callback_data=f'{d1.CALLBACK_PREFIX}{char_id}'[:64])])
            await bot.send_message(tg, _her(text, char_id), reply_markup=kb)
            _to_app_chat(uid, tg, char_id, text)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('d1 return failed user=%s', uid)


async def _evening_continuation(c: dict, char_id: str) -> str:
    """Her evening line about what they actually talked about, or ''."""
    try:
        from services.chat_service import morning_callback
        return await morning_callback(c['tg'], c['name'] or 'ты', c['lang'], char_id, evening=True)
    except Exception:
        logger.exception('evening line failed user=%s', c['uid'])
        return ''


async def _first_evening(bot):
    """V3.116.83: the evening of the day he signed up — one line from her with
    her own words in the chat with the bot (services/d1_return.py)."""
    from services import d1_return as d1
    if not d1.ENABLED:
        return
    from services.consent_service import has_accepted
    try:
        rows = await asyncio.to_thread(d1.tonight_candidates)
    except Exception:
        logger.exception('first evening scan failed'); return
    for c in rows:
        uid, tg, lang = c['uid'], c['tg'], c['lang']
        char_id = c['char'] or CHARACTER_ID
        try:
            if not d1.tonight_due(c) or not has_accepted(tg):
                continue
            await asyncio.to_thread(d1.mark, uid, d1.TONIGHT_EVENT, char_id, {'wrote': c['wrote']})   # burn first
            text = await _evening_continuation(c, char_id) if c['wrote'] >= 2 else ''
            text = text or d1.tonight_text(lang, c['wrote'] > 0)
            await bot.send_message(tg, _her(text, char_id), reply_markup=_chat_open_markup(char_id, lang))
            _to_app_chat(uid, tg, char_id, text)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('first evening failed user=%s', uid)


async def _heavy_offer(bot):
    """V3.111.0: one honest Premium offer for a long-time free user
    (services/heavy_offer.py) — once in his life, daytime Moscow only."""
    from services import heavy_offer as ho
    if not ho.ENABLED or not _msk_daytime():
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.access_service import is_premium
    from services.consent_service import has_accepted
    from services.payments import trial_eligible
    from services.ui_lang import user_lang, EN
    from services import offer_buttons
    from config import ADMIN_TELEGRAM_IDS
    try:
        rows = await asyncio.to_thread(ho.candidates)
    except Exception:
        logger.exception('heavy offer scan failed'); return
    for uid, telegram_id, char_id, count in rows:
        try:
            if telegram_id in ADMIN_TELEGRAM_IDS or is_premium(telegram_id) or not has_accepted(telegram_id):
                continue
            # V3.167.12: то же самое, что и для карточки с замком, — диету
            # пушей не обходит ни одна очередь, которая начинает разговор.
            if not await asyncio.to_thread(_push_ok, uid, None, 'marketing'): continue
            # the slot first — a failed send must not re-fire every scan
            await asyncio.to_thread(ho.mark, uid, char_id or CHARACTER_ID, count)
            en = user_lang(telegram_id) == EN
            text = ho.text(count, 'en' if en else 'ru')
            kb = [[InlineKeyboardButton(text=t, callback_data=c)]
                  for t, c in offer_buttons.plan_rows(trial_eligible(telegram_id), en)]
            t, c = offer_buttons.all_plans_row(en)
            kb.append([InlineKeyboardButton(text=t, callback_data=c)])
            if PUBLIC_BASE_URL:
                kb.append([InlineKeyboardButton(text='💬 just keep talking' if en else '💬 просто болтать дальше',
                                                web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))])
            await bot.send_message(telegram_id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
            _to_app_chat(uid, telegram_id, char_id or CHARACTER_ID, text)
            track_event(uid, 'heavy_offer_sent_ok', metadata={'messages': count}, character_id=char_id or CHARACTER_ID)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('heavy offer failed user=%s', uid)


async def _whats_new(bot):
    """V3.129.0: once per round, «что у нас нового» to the men silent for
    11–120 days (services/whats_new.py) — daytime Moscow, small batches."""
    from services import whats_new as wn
    if not wn.ENABLED or not _msk_daytime():
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.ui_lang import user_lang, EN
    from config import ADMIN_TELEGRAM_IDS
    try:
        rows = await asyncio.to_thread(wn.candidates)
    except Exception:
        logger.exception('whats new scan failed'); return
    for uid, telegram_id, char_id in rows:
        try:
            if telegram_id in ADMIN_TELEGRAM_IDS:
                continue
            cid = char_id or CHARACTER_ID
            # V3.159.0: the gate comes before wn.mark — a round marked at
            # night and never sent would be lost for good.
            if not await asyncio.to_thread(_push_ok, uid, None, 'marketing'): continue
            await asyncio.to_thread(wn.mark, uid, cid)
            lang = 'en' if user_lang(telegram_id) == EN else 'ru'
            text = wn.text(_char_name(cid), lang)
            kb = None
            if PUBLIC_BASE_URL:
                kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                    text=wn.button_text(lang), web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))]])
            await bot.send_message(telegram_id, text, reply_markup=kb)
            _to_app_chat(uid, telegram_id, cid, text)
            track_event(uid, 'whats_new_sent_ok', metadata={'round': wn.ROUND}, character_id=cid)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('whats new failed user=%s', uid)
        await asyncio.sleep(0.2)


async def _trial_followup(bot):
    """V3.97.0: she writes before the 99 ₽ trial ends and once after it ran
    out (services/trial_followup.py) — with the week / month buttons."""
    from services import trial_followup as tf
    if not tf.ENABLED:
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.ui_lang import user_lang, EN
    from services.character_service import get_character
    from config import (PREMIUM_WEEKLY_STARS, PREMIUM_MONTHLY_STARS, PLATEGA_ENABLED,
                        PLATEGA_PREMIUM_WEEKLY_PRICE_RUB, PLATEGA_PREMIUM_PRICE_RUB)
    try:
        rows = await asyncio.to_thread(tf.candidates)
    except Exception:
        logger.exception('trial followup scan failed'); return
    for uid, telegram_id, char_id, stage in rows:
        try:
            # the slot first — a failed send must not re-fire every scan
            await asyncio.to_thread(tf.mark, uid, stage, char_id or CHARACTER_ID)
            lang = 'en' if user_lang(telegram_id) == EN else 'ru'
            try:
                name = (get_character(char_id or CHARACTER_ID) or {}).get('name', '')
            except Exception:
                name = ''
            text = tf.text(stage, name, lang)
            en = lang == 'en'
            from services import vip_offer
            if vip_offer.info(telegram_id).get('loyal'):
                # V3.104.0: his loyalty month (−50%) from the first payment.
                from services.renewal_care import stay_buttons
                kb = stay_buttons(telegram_id, en)
            else:
                kb = [[InlineKeyboardButton(text=(f'💗 a week — {PREMIUM_WEEKLY_STARS} Stars' if en
                                                  else f'💗 неделя — {PREMIUM_WEEKLY_STARS} Stars'),
                                            callback_data='buy:premium_week')]]
                if PLATEGA_ENABLED and not en:
                    kb.append([InlineKeyboardButton(text=f'💳 неделя — {PLATEGA_PREMIUM_WEEKLY_PRICE_RUB} ₽ · карта / СБП',
                                                    callback_data='platega:premium_week')])
                    kb.append([InlineKeyboardButton(text=f'💳 месяц — {PLATEGA_PREMIUM_PRICE_RUB} ₽ · карта / СБП',
                                                    callback_data='platega:premium_month')])
                else:
                    kb.append([InlineKeyboardButton(text=(f'⭐ a month — {PREMIUM_MONTHLY_STARS} Stars' if en
                                                          else f'⭐ месяц — {PREMIUM_MONTHLY_STARS} Stars'),
                                                    callback_data='buy:premium')])
            if PUBLIC_BASE_URL:
                kb.append([InlineKeyboardButton(text='💬 reply to her' if en else '💬 ответить ей',
                                                web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))])
            await bot.send_message(telegram_id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
            _to_app_chat(uid, telegram_id, char_id or CHARACTER_ID, text)
            track_event(uid, 'trial_followup_sent', metadata={'stage': stage}, character_id=char_id or CHARACTER_ID)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('trial followup failed user=%s', uid)


def _msk_daytime(now: dt.datetime | None = None) -> bool:
    """09:00–22:59 Moscow time: personal messages never wake him at night."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return 9 <= (now.hour + 3) % 24 <= 22


def _care_daytime(now: dt.datetime | None = None) -> bool:
    """V3.168.0: 10:00–22:59 Moscow. Care messages (renewal, 18+ nudge) that fall
    on the night are not cancelled — nothing is marked, the 15-minute scan picks
    them up at 10:00."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return 10 <= (now.hour + 3) % 24 <= 22


async def _paid_day1(bot):
    """V3.104.0: the day after he paid she writes first about something he told
    her (services/paid_welcome.py). Once per payment; skipped while he is here."""
    from services import paid_welcome as pw
    if not (pw.DAY1_ENABLED and _msk_daytime()):
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.ui_lang import user_lang, EN
    from services.chat_service import paid_moment
    try:
        rows = await asyncio.to_thread(pw.day1_candidates)
    except Exception:
        logger.exception('paid day1 scan failed'); return
    for uid, telegram_id, char_id, product in rows:
        char_id = char_id or CHARACTER_ID
        try:
            # the slot first — a failed send must not re-fire every scan
            await asyncio.to_thread(pw.mark, uid, pw.DAY1_EVENT, char_id, product)
            lang = 'en' if user_lang(telegram_id) == EN else 'ru'
            text = await paid_moment(telegram_id, '', 'day1', language_code='en' if lang == 'en' else None,
                                     character_id=char_id) or pw.fallback('day1', lang)
            kb = None
            if PUBLIC_BASE_URL:
                kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                    text='💬 reply to her' if lang == 'en' else '💬 ответить ей',
                    web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))]])
            await bot.send_message(telegram_id, text, reply_markup=kb)
            _to_app_chat(uid, telegram_id, char_id, text)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('paid day1 failed user=%s', uid)


async def _renewal_care(bot):
    """V3.104.0: a day before his paid week/month ends she remembers their talks
    and asks him to stay; once more after it ran out (services/renewal_care.py)."""
    from services import renewal_care as rc
    if not (rc.ENABLED and _care_daytime()):
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    from services.ui_lang import user_lang, EN
    from services.chat_service import paid_moment
    try:
        rows = await asyncio.to_thread(rc.candidates)
    except Exception:
        logger.exception('renewal care scan failed'); return
    for uid, telegram_id, char_id, stage, product in rows:
        char_id = char_id or CHARACTER_ID
        try:
            await asyncio.to_thread(rc.mark, uid, stage, char_id)
            if stage == 'ended':
                await asyncio.to_thread(rc.open_winback_bonus, uid)
            lang = 'en' if user_lang(telegram_id) == EN else 'ru'
            en = lang == 'en'
            text = await paid_moment(telegram_id, '', 'renew_soon' if stage == 'soon' else 'renew_ended',
                                     language_code='en' if en else None, character_id=char_id) or rc.fallback(stage, lang)
            kb = rc.stay_buttons(telegram_id, en)
            if PUBLIC_BASE_URL:
                kb.append([InlineKeyboardButton(text='💬 reply to her' if en else '💬 ответить ей',
                                                web_app=WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp?open=chat'))])
            await bot.send_message(telegram_id, text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb))
            _to_app_chat(uid, telegram_id, char_id, text)
            track_event(uid, 'renewal_care_sent', metadata={'stage': stage, 'product': product}, character_id=char_id)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('renewal care failed user=%s', uid)


async def _abandoned_checkout(bot):
    """V3.73.5: one soft nudge, 15 minutes after an invoice for «Без цензуры» or a
    peach pack was opened and not paid (services/abandoned_checkout.py). Not tied
    to the unanswered rails or the day norm; the night waits for the next scan."""
    from services import abandoned_checkout as ac
    if not ac.ENABLED:
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    try:
        rows = await asyncio.to_thread(ac.candidates)
        await asyncio.to_thread(ac.convert_scan)
    except Exception:
        logger.exception('abandoned checkout scan failed'); return
    for row in rows:
        uid, telegram_id, product = row['uid'], row['telegram_id'], row['product']
        char_id = row['character_id'] or CHARACTER_ID
        try:
            # V3.74.8: a fresh card/SBP link goes straight into the first button (one tap
            # to the payment page). No open-invoice event is written here, so this never
            # restarts the 15-minute clock. A failed link falls back to the old callback button.
            link = None
            amount = ac.rub_amount(product)
            from config import PLATEGA_ENABLED
            if PLATEGA_ENABLED and amount:
                try:
                    from services import platega_service
                    order_id = await asyncio.to_thread(platega_service.create_order, telegram_id, product, amount)
                    link = await platega_service.create_payment(order_id, amount, telegram_id=telegram_id)
                except Exception:
                    logger.warning('abandoned checkout link failed user=%s product=%s', telegram_id, product, exc_info=True)
            text, buttons = ac.build_message(product, direct_link=link)
            if not buttons:
                continue
            await asyncio.to_thread(ac.mark_sent, uid, product, char_id)   # first: a failed send never loops
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t, url=d[len(ac.URL_PREFIX):]) if d.startswith(ac.URL_PREFIX)
                 else InlineKeyboardButton(text=t, callback_data=d)] for t, d in buttons])
            await bot.send_message(telegram_id, text, reply_markup=kb)
            _to_app_chat(uid, telegram_id, char_id, text)
        except TelegramForbiddenError:
            _mark_blocked(uid)
        except Exception:
            logger.exception('abandoned checkout nudge failed user=%s', uid)


async def _autopay_scan(bot):
    """V3.120.0: the honest reminder before every auto-renewal charge (amount,
    date, «Отключить»), and closing renewals that never came."""
    from services import autopay
    if not autopay.ENABLED:
        return
    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
    from services.ui_lang import user_lang, EN
    try:
        lapsed = await asyncio.to_thread(autopay.lapse_overdue)
    except Exception:
        logger.exception('autopay lapse scan failed'); lapsed = []
    for row in lapsed:
        try:
            en = user_lang(row['telegram_id']) == EN
            if row['status'] == 'past_due':
                text = autopay.status_text(row, en)
            else:
                text = ('Your Stars auto-renewal did not go through, so it is off now — nothing more will be charged. '
                        'Premium can be renewed in /premium 💗' if en else
                        'Продление через Stars не прошло, поэтому автопродление выключено — больше ничего не спишется. '
                        'Продлить Premium можно в /premium 💗')
            await bot.send_message(row['telegram_id'], text)
        except TelegramForbiddenError:
            pass
        except Exception:
            logger.exception('autopay lapse message failed row=%s', row.get('id'))
    if not _msk_daytime():
        return
    try:
        rows = await asyncio.to_thread(autopay.due_reminders)
    except Exception:
        logger.exception('autopay reminder scan failed'); return
    for row in rows:
        try:
            await asyncio.to_thread(autopay.mark_reminded, row['id'], row['next_charge_at'])
            en = user_lang(row['telegram_id']) == EN
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text='❌ Turn off auto-renewal' if en else '❌ Отключить автопродление',
                                      callback_data='autopay:cancel_ask')],
                [InlineKeyboardButton(text='✅ Keep it' if en else '✅ Оставить', callback_data='autopay:keep')],
            ])
            await bot.send_message(row['telegram_id'], autopay.reminder_text(row, en), reply_markup=kb)
        except TelegramForbiddenError:
            pass
        except Exception:
            logger.exception('autopay reminder failed row=%s', row.get('id'))


async def _girl_of_day(bot):
    """V3.92.0: «🔥 Девушка дня» (switches at 03:00 MSK) — at 09:00 MSK the admins get
    the ready channel post with a «📣 В канал» button."""
    from config import ADMIN_TELEGRAM_IDS
    from services import girl_of_day
    for admin_id in ADMIN_TELEGRAM_IDS:
        try:
            await girl_of_day.send_admin_preview(bot, admin_id)
        except Exception:
            logger.exception('girl of day preview failed admin=%s', admin_id)


async def _ledger_housekeeping(bot):
    """V3.159.1: в дампе 13.11 все 31 строка subscriptions значились 'active',
    хотя 29 из них истекли ещё в сентябре. Право на Premium они не дают —
    каждая читалка сверяется с expires_at, — так что чиним не деньги, а ложь в
    учёте. Раз в сутки, за пять минут до ночного бэкапа: дампы владельца
    перестают врать сами себе."""
    try:
        from services import payments
        fixed = await asyncio.to_thread(payments.expire_stale_subscriptions)
        if fixed:
            logger.info('subscription housekeeping expired=%s', fixed)
    except Exception:
        logger.exception('subscription housekeeping failed')


async def _db_backup(bot):
    """V3.82.0: Railway Hobby has no Postgres backups — dump the DB daily and
    send it to the admins as a Telegram document."""
    from config import ADMIN_TELEGRAM_IDS
    from services import backup_service
    from aiogram.types import BufferedInputFile
    if not ADMIN_TELEGRAM_IDS:
        return
    try:
        data, counts = await asyncio.to_thread(backup_service.dump_database)
    except Exception:
        logger.exception('db backup dump failed')
        for admin_id in ADMIN_TELEGRAM_IDS:
            try:
                await bot.send_message(admin_id, '⚠️ ежедневный бэкап базы не получился, смотри логи Railway (db backup).')
            except Exception:
                pass
        return
    # V3.160.0: размер базы к сводке — том Railway не резиновый, а байты
    # картинок в дамп не кладутся. Диагностика только читает; падение не отменяет бэкап.
    storage = None
    try:
        storage = await asyncio.to_thread(backup_service.storage_report)
    except Exception:
        logger.exception('storage report failed')
    caption = backup_service.summary_line(counts, len(data), storage)
    if storage:
        logger.info('db storage bytes=%s blob_bytes=%s', storage.get('db_bytes'), storage.get('blob_bytes'))
    logger.info('db backup ready bytes=%s tables=%s', len(data), len(counts))
    for admin_id in ADMIN_TELEGRAM_IDS:
        try:
            if len(data) > backup_service.TELEGRAM_DOC_LIMIT:
                await bot.send_message(admin_id, caption + '\n⚠️ файл больше лимита Telegram (50 МБ), не отправлен.')
                continue
            await bot.send_document(admin_id, BufferedInputFile(data, filename=backup_service.backup_filename()),
                                    caption=caption[:1000], disable_notification=True)
        except Exception:
            logger.exception('db backup send failed admin=%s', admin_id)


def start_scheduler(bot):
    # V3.162.0: owner — «два пуша всего в день, не надо вот эти остальные
    # херачить». The 13 Nov dump named what he could not: over the last week
    # 2149 «жизнь без тебя», 1250 compatibility forecasts («это бред»), 1174
    # «что нового», 847 random gifts, 822 «останешься?», 694 story hooks, 398
    # day-1 pings. From now on only two things may start a conversation: her
    # morning/evening text line and the alarm the man set himself.
    # V3.167.0 (owner 16.11 «разрешаю по пушам»): the rails the 13 Nov dump
    # never actually measured — her life, the rituals, day-1, the daily gift,
    # scenario cards, the first minutes — come back through PUSH_RAILS, each by
    # its own name. The condemned noise (compatibility forecast, random gifts,
    # partner and donation pings) is not in the default list and stays dark
    # until he switches it on. MARKETING_PUSH_ENABLED=false still shuts the
    # whole block; rituals ride PUSH_RAILS alone.
    scheduler.add_job(_reminders,'interval',seconds=30,args=[bot],id='reminders',replace_existing=True)
    # V3.73.5: own flag (ABANDONED_CHECKOUT_ENABLED), not PUSH_RAILS — he started the payment himself.
    scheduler.add_job(_abandoned_checkout,'interval',minutes=5,args=[bot],id='abandoned_checkout',replace_existing=True)
    if push_rail_on('rituals') and RITUALS_ENABLED:
        scheduler.add_job(_rituals,'interval',minutes=30,args=[bot],id='rituals',replace_existing=True)
    # books, moods, bonuses he asked for and the admin screens — not first writes
    scheduler.add_job(_autopay_scan,'interval',minutes=15,args=[bot],id='autopay_scan',replace_existing=True)
    scheduler.add_job(_mood_update,'interval',hours=1,args=[bot],id='mood_update',replace_existing=True)
    # V3.68.0: channel bonus after the hold.
    scheduler.add_job(_channel_bonus_holds,'interval',hours=1,args=[bot],id='channel_bonus_holds',replace_existing=True)
    scheduler.add_job(_weekly_report,'cron',day_of_week='mon',hour=6,minute=0,args=[bot],id='weekly_report',replace_existing=True)
    # The two-week «её день» check: one admin message after day 14, never twice.
    scheduler.add_job(_life_review,'interval',hours=1,args=[bot],id='life_review',replace_existing=True)
    # V3.116.68: anime cards still missing are drawn when the NanoGPT quota allows (admin-facing only).
    scheduler.add_job(_anime_backfill,'interval',hours=1,args=[bot],id='anime_backfill',replace_existing=True)
    # V3.159.1: просроченные подписки получают честный статус перед бэкапом.
    scheduler.add_job(_ledger_housekeeping,'cron',hour=0,minute=25,args=[bot],id='ledger_housekeeping',replace_existing=True)
    # V3.82.0: daily DB backup to the admins (00:30 UTC = 03:30 MSK, quiet hours).
    scheduler.add_job(_db_backup,'cron',hour=0,minute=30,args=[bot],id='db_backup',replace_existing=True)
    # V3.92.0: «🔥 Девушка дня» channel post for the admins at 09:00 MSK.
    scheduler.add_job(_girl_of_day,'cron',hour=6,minute=0,args=[bot],id='girl_of_day',replace_existing=True)
    if MARKETING_PUSH_ENABLED:
        if push_rail_on('proactive'):
            scheduler.add_job(_proactive,'interval',hours=1,args=[bot],id='proactive',replace_existing=True)
        # V3.44.16: the day-1 hook scans often but sends at most once per user.
        if push_rail_on('day1_hook'):
            scheduler.add_job(_day1_hook,'interval',minutes=15,args=[bot],id='day1_hook',replace_existing=True)
        if push_rail_on('first_offer'):
            scheduler.add_job(_first_offer,'interval',minutes=10,args=[bot],id='first_offer',replace_existing=True)
        if push_rail_on('trial_followup'):
            scheduler.add_job(_trial_followup,'interval',minutes=15,args=[bot],id='trial_followup',replace_existing=True)
        # V3.111.0: one honest offer after 150+ messages without Premium.
        if push_rail_on('heavy_offer'):
            scheduler.add_job(_heavy_offer,'interval',minutes=30,args=[bot],id='heavy_offer',replace_existing=True)
        # V3.129.0: «что у нас нового» for the men who left (once per round)
        if push_rail_on('whats_new'):
            scheduler.add_job(_whats_new,'interval',minutes=30,args=[bot],id='whats_new',replace_existing=True)
        # V3.104.0: next-day message after a payment, and «останешься?» before the end.
        if push_rail_on('paid_day1'):
            scheduler.add_job(_paid_day1,'interval',minutes=15,args=[bot],id='paid_day1',replace_existing=True)
        if push_rail_on('renewal_care'):
            scheduler.add_job(_renewal_care,'interval',minutes=15,args=[bot],id='renewal_care',replace_existing=True)
        if push_rail_on('first_minutes'):
            scheduler.add_job(_first_minutes,'interval',minutes=3,args=[bot],id='first_minutes',replace_existing=True)
            scheduler.add_job(_adult_nudge,'interval',seconds=30,args=[bot],id='adult_nudge',replace_existing=True)
        if push_rail_on('d1_return'):
            scheduler.add_job(_d1_return,'interval',minutes=10,args=[bot],id='d1_return',replace_existing=True)
            scheduler.add_job(_first_evening,'interval',minutes=10,args=[bot],id='first_evening',replace_existing=True)
        # V3.75.0: scenario cards — scans often, one card a day per user at most.
        if push_rail_on('scenario_cards'):
            scheduler.add_job(_scenario_cards,'interval',minutes=20,args=[bot],id='scenario_cards',replace_existing=True)
        if push_rail_on('donation_reminder') and DONATION_REMINDER_ENABLED and DONATION_LINK:
            scheduler.add_job(_donation_reminder,'interval',hours=12,args=[bot],id='donation_reminder',replace_existing=True)
        # V3.62.13: partner-program reminder (real-money referral payouts).
        if push_rail_on('partner_nudge'):
            scheduler.add_job(_partner_nudge,'interval',hours=2,args=[bot],id='partner_nudge',replace_existing=True)
        # V3.44.2: new retention jobs
        if push_rail_on('random_gifts'):
            scheduler.add_job(_random_gifts,'interval',hours=6,args=[bot],id='random_gifts',replace_existing=True)
        if push_rail_on('daily_compatibility'):
            scheduler.add_job(_daily_compatibility,'interval',hours=12,args=[bot],id='daily_compatibility',replace_existing=True)
        # V3.45.0: ежедневный подарок — раз в день в 12:00
        if push_rail_on('daily_gift'):
            scheduler.add_job(_daily_gift,'cron',hour=12,minute=0,args=[bot],id='daily_gift',replace_existing=True)
        # V3.52.0: «Жизнь без тебя» — scans often, but the persisted slot log caps each
        # user to LIFE_EVENTS_MAX_PER_DAY spontaneous messages per day.
        if push_rail_on('life_events') and LIFE_EVENTS_ENABLED:
            scheduler.add_job(_life_events,'interval',minutes=LIFE_EVENTS_SCAN_MINUTES,args=[bot],id='life_events',replace_existing=True)
    if not scheduler.running: scheduler.start()

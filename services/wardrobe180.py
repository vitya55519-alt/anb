"""V3.116.23: the 180-outfit wardrobe and «📸 Фото → Выбрать сцену» — storage, money and photo spec.

Data lives in ``data/wardrobe_catalog.py`` (180 outfits) and ``data/scene_outfits.py`` (20 scenes + world map).
This module:
  * keeps what he owns for good — «Всем» (``user_unlocked_outfits``, every heroine) or «Ей»
    (``user_outfit_personal``, one heroine; V3.116.75) — and what she wears now
    (``wardrobe_state.current_outfit_id`` per heroine) plus the photo switch (``photo_outfit_mode``);
  * sells the shop for PAID peaches only (``users.photo_credits``) — one transaction inserts the ownership row
    and takes the money with a conditional UPDATE, so a double tap can never charge twice and bonus peaches are
    never touched;
  * opens «Новый Свет» looks with the story (start / places / last chapter);
  * turns a tapped photo scene into the builder spec the Seedream prompt reads (``photo_builder.BUILDER_CTX``).
"""
from __future__ import annotations

import logging
import random
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from data import nationalities as NAT
from data import scene_outfits as SO
from data import wardrobe_catalog as WC
from models.app_models import User, UserOutfitPersonal, UserUnlockedOutfit, WardrobeState, utcnow
from services.db import SessionLocal

logger = logging.getLogger(__name__)

MSK = timezone(timedelta(hours=3))
MODES = ('scene_auto', 'keep_current')
DEFAULT_MODE = 'scene_auto'
SCOPES = ('one', 'all')   # V3.116.75: bought for her alone, or for every heroine

# bot world id (services/my_world.WORLDS) -> catalog world id
BOT_TO_CATALOG_WORLD = {
    'medieval': 'medieval',
    'new_world_colonies': 'new_world_colonies',
    'cyberpunk': 'cyberpunk',
    'space': 'scifi_space',
    'dark_fantasy': 'vampire_gothic',
    'japan': 'oriental_asia',
}
STORY_WORLDS = frozenset({'new_world_colonies'})   # worlds whose looks open with the story

TAB_TITLES = {'base': 'Одежда', 'lingerie': 'Бельё', 'shop': 'Магазин 💎', 'world': 'Наряды мира',
              'nat': 'Национальное'}

NO_PAID_TEXT = 'Этот образ продаётся только за платные персики 💎🍑. Сейчас доступно: {n}'
# V3.116.28 (owner: «гардероб апокалипсиса»): inside a themed world the modern catalog is closed
WORLD_ONLY_TEXT = ('В этом мире — только его наряды: открой «🌍 Наряды мира» в Магазине. '
                   'Современная одежда — дома, в обычном мире.')


def modern_closed(world: dict | None) -> bool:
    """V3.116.28: a themed world is on (zombie, medieval, island…) — no modern base / lingerie / shop looks.
    Today's-city worlds («Невидимка», «Шкаф», «Жребий»…) keep them."""
    if not isinstance(world, dict):
        return False
    wid = str(world.get('world_id') or '')
    if wid in ('', 'default'):
        return False
    try:
        from services import my_world
        return wid not in my_world.EVERYDAY_WORLDS
    except Exception:
        return True

SOLO_NEGATIVE = 'two people, man in frame, male body, extra hands, distorted face, missing neck'
MODERN_NEGATIVE = ('modern clothes, modern swimwear, sneakers, sunglasses, plastic, electric light, modern furniture, '
                   'wristwatch, smartphone, zipper, gym, car')
MODEST_NEGATIVE = 'nude, topless, bare breasts, nipples'

_NUDE_RE = re.compile(r'(?i)(?<!no )(?<!not )\b(?:completely nude|nude|naked|topless|bare breasts|back and breasts|'
                      r'sliding completely off|wearing only)\b')
# underwear on show (clubwear bustiers, bodysuits, camisoles and a sports bra are clothes)
_LINGERIE_RE = re.compile(r'(?i)\b(?:(?<!sports )bra|bralette|lingerie|panties|briefs|thong|tanga|knickers|garter|'
                          r'stockings|balconette|demi-bra)\b')

# V3.116.78 (owner: «все промпты проверь»): a bralette under a sweater, «no bra» or stockings with a dress are clothes
# — they used to make a gym, a car or a café frame «lingerie», and the private-place rule moved her into a bedroom
_BOTTOMS_RE = re.compile(r'(?i)\b(?:panties|briefs|thong|tanga|knickers|garter|bodysuit)\b')
_OUTER_RE = re.compile(r'(?i)\b(?:sweater|sweatshirt|hoodie|cardigan|blazer|jacket|coat|shirt|blouse|(?<!lace-)top|'
                       r'leggings|jeans|trousers|pants|skirt|dress|sundress|shorts|overalls|swimsuit|bikini|costume)\b')


def shows_underwear(outfit: str) -> bool:
    """Is underwear the outfit itself (not something worn under other clothes)?"""
    return bool(_LINGERIE_RE.search(outfit) and (_BOTTOMS_RE.search(outfit) or not _OUTER_RE.search(outfit)))


# the ordinary (clothed) gate scene of each photo scene — one of main.PHOTO_MENU_ORDER
BASE_GATE = {
    'home_sofa': 'home', 'morning_bed': 'bedroom', 'kitchen_cooking': 'kitchen', 'shower_steam': 'spa',
    'foam_bath': 'spa', 'mirror_selfie': 'mirror', 'gym_workout': 'gym', 'beach_sunset': 'beach',
    'pool_day': 'pool', 'sauna_spa': 'spa', 'restaurant_date': 'restaurant', 'night_club': 'club',
    'car_night': 'car', 'park_walk': 'park', 'rooftop_city': 'rooftop', 'office_desk': 'office',
    'hotel_night': 'hotel', 'rain_window': 'home', 'cafe_morning': 'cafe', 'private_bedroom': 'lingerie',
}
BASE_GATE.update(__import__('data.scene_outfits_more', fromlist=['GATE_MORE']).GATE_MORE)   # V3.116.33: +26 scenes

POSES = {
    'casual_indoor': ('relaxed and natural, a soft smile at the camera, one hand in her hair',
                      'half-turned to the camera, weight on one hip, playful look over her shoulder'),
    'bedroom_night': ('lying on her side propped on one elbow, sleepy tender look at the camera',
                      'sitting on the edge of the bed, legs crossed, leaning slightly forward'),
    'bath_water': ('relaxed in the water, head tilted, wet strands on her neck, calm sensual gaze',
                   'turned half away, glancing back over a wet shoulder'),
    'outdoor_walk': ('walking towards the camera mid-step, natural candid smile',
                     'standing in a relaxed contrapposto, the whole outfit in frame'),
    'formal_feast': ('elegant three-quarter pose, chin slightly down, confident inviting gaze',
                     'leaning lightly on a table or railing, the line of her figure in focus'),
    'spicy_intimate': ('lying back on the sheets, one knee raised, slow inviting gaze',
                       'kneeling on the bed, back arched, looking up at the camera'),
}


# V3.116.78: cards whose place cannot hold the archetype's pose («walking» inside a car, «in the water» on a bench)
SCENE_POSES = {
    # V3.116.86: a mirror selfie — one woman, one phone, so the model has no second «reflection» to invent
    'mirror_selfie': ('a mirror selfie, the phone held low at chest height, her other hand in her hair, a soft smile',
                      'a mirror selfie turned slightly sideways, the phone in one hand, one hip pushed out, her other hand '
                      'resting on her waist'),
    'car_night': ('sitting in the passenger seat turned toward the camera, one forearm on the back of the seat, a slow smile',
                  'sitting back in her seat with her head against the headrest, looking over at the camera'),
    'sauna_spa': ('sitting on the wooden bench, leaning back with her eyes on the camera, a calm sensual gaze',
                  'sitting on the wooden bench turned half away, glancing back over a warm shoulder'),
    'shower_steam': ('standing under the running water, head tilted, both hands smoothing her wet hair back, calm sensual gaze',
                     'turned half away under the spray, glancing back over a wet shoulder'),
}

# cards that are themselves a time of day; every other card follows her clock
_NIGHT = 'evening or night'
CARD_TIME = {
    'morning_bed': 'soft morning light', 'balcony_morning': 'soft golden morning light',
    'beach_sunset': 'golden sunset light', 'river_sunset': 'golden sunset light',
    'lavender_field': 'golden hour light', 'vineyard_wine': 'golden hour light',
    **{i: _NIGHT for i in ('night_club', 'car_night', 'rooftop_city', 'office_desk', 'hotel_night', 'bridge_night',
                           'concert_crowd', 'hot_tub', 'restaurant_date', 'private_bedroom')},
}
_DAY_WORDS = re.compile(
    r'(?:,|\s+and)?\s*(?:(?:warm|crisp|soft|muted|moody|natural|bright|dappled|golden|spring|summer|overcast|afternoon|'
    r'morning)\s+)*(?:sunbeams|sunlight|daylight|sunny day|afternoon light|afternoon sun|summer sun|blue sky)'
    r'(?:\s+(?:through|shining through)\s+(?:the\s+)?(?:tall trees|fabric|window|leaves|it))?'
    r'|\bsunlit\b\s*|\bsunny\b\s*', re.I)
_TIME_LINE = re.compile(r'^TIME (?:OF DAY|SETTING):.*$', re.M)


def match_time(text: str, scene_id: str) -> str:
    """V3.116.78 (owner: «все промпты проверь»): a «📸 Фото → сцена» frame has one time of day. A card that is itself a
    time (sunset, night club) replaces her clock; on any other card a dark clock removes the card's sun."""
    head, sep, body = text.partition('\n')
    if not head.startswith('PHOTO SCENE ('):
        return text
    card = CARD_TIME.get(scene_id)
    if card:
        line = f'TIME OF DAY: {card}, as the PHOTO SCENE line says; the light matches it.'
        if card == _NIGHT:
            head = head.replace(' Outdoors, open sky light.', ' Outdoors.')
        if _TIME_LINE.search(body):
            body = _TIME_LINE.sub('', body)
            body = line + '\n' + re.sub(r'\n{2,}', '\n', body).strip('\n')
        return head + sep + body
    clock = re.search(r'^TIME OF DAY: (.*)$', body, re.M)
    from services.photo_service import is_dark_light
    if clock and is_dark_light(clock.group(1)):
        head = _DAY_WORDS.sub('', head)
        head = head.replace(' Outdoors, open sky light.', ' Outdoors at night, dark sky, the place lit by its own lamps.')
    return head + sep + body


# ── helpers ───────────────────────────────────────────────────────────────

def catalog_world(world: dict | str | None) -> str | None:
    """Catalog world id for a bot world dict / id, or None (real world or a world without its own looks)."""
    wid = world.get('world_id') if isinstance(world, dict) else world
    return BOT_TO_CATALOG_WORLD.get(str(wid or ''))


def _today() -> str:
    return datetime.now(MSK).date().isoformat()


def _msk_day(dt: datetime | None) -> str:
    if not dt:
        return ''
    return dt.replace(tzinfo=timezone.utc).astimezone(MSK).date().isoformat()


def _state(s, telegram_id: int, character_id: str, create: bool = False) -> WardrobeState | None:
    st = s.get(WardrobeState, (int(telegram_id), str(character_id)))
    if st is None and create:
        st = WardrobeState(telegram_id=int(telegram_id), character_id=str(character_id))
        s.add(st)
    return st


def unlocked_ids(telegram_id: int, character_id: str | None = None) -> set[str]:
    """What is his: looks bought for everyone plus the ones bought for ``character_id``
    (None — for anybody, e.g. to count his things)."""
    try:
        with SessionLocal() as s:
            rows = list(s.scalars(select(UserUnlockedOutfit.outfit_id).where(
                UserUnlockedOutfit.telegram_id == int(telegram_id))).all())
            q = select(UserOutfitPersonal.outfit_id).where(UserOutfitPersonal.telegram_id == int(telegram_id))
            if character_id is not None:
                q = q.where(UserOutfitPersonal.character_id == str(character_id))
            rows += list(s.scalars(q).all())
        return {r for r in rows if r in WC.WARDROBE_CATALOG}
    except Exception:
        logger.exception('wardrobe180 unlocked read failed user=%s', telegram_id)
        return set()


def _owned_all(telegram_id: int) -> set[str]:
    try:
        with SessionLocal() as s:
            return set(s.scalars(select(UserUnlockedOutfit.outfit_id).where(
                UserUnlockedOutfit.telegram_id == int(telegram_id))).all())
    except Exception:
        logger.exception('wardrobe180 shared read failed user=%s', telegram_id)
        return set()


def _personal_paid(s, tid: int) -> dict[str, int]:
    """outfit id -> peaches he already spent on it for single heroines."""
    rows = s.execute(select(UserOutfitPersonal.outfit_id, func.coalesce(func.sum(UserOutfitPersonal.paid_amount), 0))
                     .where(UserOutfitPersonal.telegram_id == int(tid))
                     .group_by(UserOutfitPersonal.outfit_id)).all()
    return {str(o): int(v or 0) for o, v in rows}


def all_price(price: int, paid_for_one: int = 0) -> int:
    """«Всем»: ×2.5 minus whatever he already paid for this look for single heroines."""
    return max(0, WC.price_all(price) - int(paid_for_one or 0))


def nation_fits(item: dict, character_id: str) -> bool:
    """A national costume is offered only to a heroine of that nation."""
    return item.get('category') != 'nat' or item.get('nation') == NAT.nation_code(character_id)


def nat_visible(telegram_id: int | None) -> bool:
    """Are national costumes open to him? config.NAT_WARDROBE — 'admin' (default), 'all' or 'off'."""
    import config
    mode = str(getattr(config, 'NAT_WARDROBE', 'admin') or 'admin').strip().lower()
    if mode in ('all', 'on', 'true', '1', 'yes'):
        return True
    if mode in ('off', 'none', 'false', '0', 'no'):
        return False
    try:
        return int(telegram_id or 0) in config.ADMIN_TELEGRAM_IDS
    except (TypeError, ValueError):
        return False


def state(telegram_id: int, character_id: str) -> dict:
    """{'current': id|'', 'current_today': bool, 'mode': 'scene_auto'|'keep_current'}"""
    try:
        with SessionLocal() as s:
            st = _state(s, telegram_id, character_id)
            cur = (st.current_outfit_id or '') if st else ''
            if cur not in WC.WARDROBE_CATALOG:
                cur = ''
            mode = (st.photo_outfit_mode or DEFAULT_MODE) if st else DEFAULT_MODE
            return {'current': cur, 'current_today': bool(cur and st and _msk_day(st.current_outfit_at) == _today()),
                    'mode': mode if mode in MODES else DEFAULT_MODE}
    except Exception:
        logger.exception('wardrobe180 state read failed user=%s', telegram_id)
        return {'current': '', 'current_today': False, 'mode': DEFAULT_MODE}


def grant(telegram_id: int, outfit_ids, character_id: str = '', source: str = 'chapter') -> list[str]:
    """Open outfits for good (free); returns the ones that were new. Duplicates are skipped."""
    new: list[str] = []
    for oid in [o for o in (outfit_ids or ()) if o in WC.WARDROBE_CATALOG]:
        try:
            with SessionLocal() as s:
                if s.get(UserUnlockedOutfit, (int(telegram_id), oid)):
                    continue
                s.add(UserUnlockedOutfit(telegram_id=int(telegram_id), outfit_id=oid, character_id=str(character_id or ''),
                                         source=source, paid_amount=0))
                s.commit()
                new.append(oid)
        except IntegrityError:
            continue
        except Exception:
            logger.exception('wardrobe180 grant failed user=%s outfit=%s', telegram_id, oid)
    return new


def story_unlocks(world: dict | None) -> list[tuple[str, str]]:
    """(outfit_id, source) pairs the «Новый Свет» story has opened by now."""
    if not world or world.get('world_id') != 'new_world_colonies':
        return []
    out = [(o, 'chapter') for o in WC.NEW_WORLD_PLACE_UNLOCKS['havana_tavern']]   # the start: Havana
    key = str(world.get('location_key') or '')
    out += [(o, 'location') for o in WC.NEW_WORLD_PLACE_UNLOCKS.get(key, ())]
    try:
        from services import new_world as _nw
        from services.my_world import total_msgs   # V3.116.74: free-play messages count too
        if _nw.chapter_no({**world, 'msg_count': total_msgs(world)}) >= WC.NEW_WORLD_FINAL_CHAPTER:
            out += [(o, 'chapter') for o in WC.NEW_WORLD_FINAL_UNLOCK]
    except Exception:
        pass
    return out


def sync_world_unlocks(telegram_id: int, character_id: str, world: dict | None) -> list[str]:
    """Persist whatever the story has opened (idempotent). Returns the newly opened ids."""
    new: list[str] = []
    for oid, src in story_unlocks(world):
        new += grant(telegram_id, [oid], character_id, src)
    return new


def unlock_place(telegram_id: int, character_id: str, place_key: str) -> list[str]:
    """Hook for my_world.set_location: the first visit to a New World shore opens its looks."""
    return grant(telegram_id, WC.NEW_WORLD_PLACE_UNLOCKS.get(str(place_key or ''), ()), character_id, 'location')


def is_allowed(outfit_id: str, unlocked: set[str], active_world: str | None) -> bool:
    """May she wear it? V3.116.25: only what is his — bought, a New World story grant or a legacy look."""
    return bool(WC.get(outfit_id)) and outfit_id in unlocked


# ── money ─────────────────────────────────────────────────────────────────

def buy(telegram_id: int, character_id: str, outfit_id: str, *, scope: str = 'one', adult_ok: bool = True,
        world: dict | None = None) -> dict:
    """Buy an outfit for PAID peaches only — ``scope`` 'one' (this heroine) or 'all' (every heroine, ×2.5
    minus what he already paid for single ones). One transaction: the ownership row (the PK refuses a
    duplicate) and a conditional UPDATE of ``photo_credits``; either both land or neither.

    Returns {'ok', 'status', 'paid_peaches_balance', 'http'} with status
    'bought' | 'already_owned' | 'no_paid' | 'not_for_sale' | 'adult' | 'unknown' | 'error'."""
    it = WC.get(outfit_id)
    cid = str(character_id or '')[:64]
    scope = scope if scope in SCOPES else 'one'
    if not it or (scope == 'one' and not cid):
        return {'ok': False, 'status': 'unknown', 'http': 400}
    if not it['paid_only'] or int(it['price_peaches']) <= 0 or not nation_fits(it, cid) \
            or (it['category'] == 'nat' and not nat_visible(telegram_id)):
        return {'ok': False, 'status': 'not_for_sale', 'http': 400}
    if it['category'] == 'lingerie' and not adult_ok:
        return {'ok': False, 'status': 'adult', 'http': 403}
    if it['category'] != 'world' and modern_closed(world):
        return {'ok': False, 'status': 'world_only', 'http': 409, 'message': WORLD_ONLY_TEXT}
    price = int(it['price_peaches'])
    tid = int(telegram_id)
    paid = func.coalesce(User.photo_credits, 0)

    def _owned(s) -> dict:
        return {'ok': True, 'status': 'already_owned', 'http': 200, 'paid_peaches_balance': _paid(s, tid)}
    try:
        with SessionLocal() as s:
            if s.get(UserUnlockedOutfit, (tid, outfit_id)) or (
                    scope == 'one' and s.get(UserOutfitPersonal, (tid, outfit_id, cid))):
                return _owned(s)
            if scope == 'all':
                price = all_price(price, _personal_paid(s, tid).get(outfit_id, 0))
                s.add(UserUnlockedOutfit(telegram_id=tid, outfit_id=outfit_id, character_id=cid,
                                         source='purchase', paid_amount=price))
            else:
                s.add(UserOutfitPersonal(telegram_id=tid, outfit_id=outfit_id, character_id=cid, paid_amount=price))
            try:
                s.flush()
            except IntegrityError:
                s.rollback()
                return _owned(s)
            res = s.execute(update(User).where(User.telegram_id == str(tid), paid >= price)
                            .values(photo_credits=paid - price).execution_options(synchronize_session=False))
            if res.rowcount != 1:
                s.rollback()
                n = _paid(s, tid)
                return {'ok': False, 'status': 'no_paid', 'http': 402, 'paid_peaches_balance': n,
                        'message': NO_PAID_TEXT.format(n=n), 'show_topup': True, 'cost': price}
            s.commit()
            return {'ok': True, 'status': 'bought', 'http': 200, 'paid_peaches_balance': _paid(s, tid),
                    'cost': price, 'scope': scope}
    except IntegrityError:
        return {'ok': True, 'status': 'already_owned', 'http': 200}
    except Exception:
        logger.exception('wardrobe180 buy failed user=%s outfit=%s', telegram_id, outfit_id)
        return {'ok': False, 'status': 'error', 'http': 500}


def _paid(s, tid: int) -> int:
    v = s.scalar(select(User.photo_credits).where(User.telegram_id == str(int(tid))))
    return int(v or 0)


# ── wearing ───────────────────────────────────────────────────────────────

def equip(telegram_id: int, character_id: str, outfit_id: str, *, adult_ok: bool, world: dict | None = None) -> str:
    """Put an outfit on her ('' takes it off). Returns 'ok' | 'unknown' | 'locked' | 'adult' | 'error'.
    V3.116.25: only an outfit that is his (bought / story / legacy)."""
    oid = str(outfit_id or '')
    if oid and oid not in WC.WARDROBE_CATALOG:
        return 'unknown'
    if oid:
        it = WC.WARDROBE_CATALOG[oid]
        if it['category'] == 'lingerie' and not adult_ok:
            return 'adult'
        if not is_allowed(oid, unlocked_ids(telegram_id, character_id), catalog_world(world)):
            return 'locked'
    try:
        with SessionLocal() as s:
            st = _state(s, telegram_id, character_id, create=True)
            st.current_outfit_id = oid or None
            st.current_outfit_at = utcnow() if oid else None
            if oid:   # the old gift wardrobe's «надеть сегодня» steps aside
                st.worn_item = None
                st.worn_day = None
            s.commit()
        return 'ok'
    except Exception:
        logger.exception('wardrobe180 equip failed user=%s outfit=%s', telegram_id, oid)
        return 'error'


def set_mode(telegram_id: int, character_id: str, mode: str) -> bool:
    if mode not in MODES:
        return False
    try:
        with SessionLocal() as s:
            st = _state(s, telegram_id, character_id, create=True)
            st.photo_outfit_mode = mode
            s.commit()
        return True
    except Exception:
        logger.exception('wardrobe180 mode failed user=%s', telegram_id)
        return False


def current_label(telegram_id: int, character_id: str) -> str:
    return WC.label_ru(state(telegram_id, character_id)['current'])


# ── what the Mini App shows ───────────────────────────────────────────────

def _lock_note(it: dict) -> str:
    price = f'💎 {it["price_peaches"]} 🍑'
    if it['world_id'] == 'new_world_colonies':
        for place, ids in WC.NEW_WORLD_PLACE_UNLOCKS.items():
            if it['id'] in ids:
                try:
                    from services import new_world as _nw
                    return f'{price} · или откроется в локации «{_nw.LOCATIONS[place][0]}»'
                except Exception:
                    return f'{price} · или откроется по сюжету'
        if it['id'] in WC.NEW_WORLD_FINAL_UNLOCK:
            return f'{price} · или откроется в главе {WC.NEW_WORLD_FINAL_CHAPTER}/6'
    return price


def wardrobe_view(telegram_id: int, character_id: str, world: dict | None = None, *, paid: int = 0,
                  bonus: int = 0) -> dict:
    cw = catalog_world(world)
    if world:
        sync_world_unlocks(telegram_id, character_id, world)
    have = unlocked_ids(telegram_id, character_id)
    shared = _owned_all(telegram_id)
    try:
        with SessionLocal() as s:
            single = _personal_paid(s, telegram_id)
    except Exception:
        single = {}
    st = state(telegram_id, character_id)

    def _row(it: dict, cat: str) -> dict:
        ok = is_allowed(it['id'], have, cw)
        return {
            'id': it['id'], 'label': it['button_label'], 'price': it['price_peaches'],
            # V3.116.75: what «Всем» costs him now (0 once it is shared)
            'price_all': 0 if it['id'] in shared else all_price(it['price_peaches'], single.get(it['id'], 0)),
            'paid_only': it['paid_only'], 'unlocked': ok, 'owned': it['id'] in have,
            'owned_all': it['id'] in shared, 'equipped': st['current'] == it['id'],
            'note': '' if ok else _lock_note(it), 'adult': cat == 'lingerie',
        }
    tabs = []
    nat_open = nat_visible(telegram_id)
    for cat in WC.CATEGORIES:
        rows = []
        for it in (WC.items(cat, cw) if cat == 'world' else WC.items(cat)):
            # national costumes: her nation's, plus whatever he has bought for everyone
            if cat == 'nat' and it['id'] not in have and not (nat_open and nation_fits(it, character_id)):
                continue
            rows.append(_row(it, cat))
        tab = {'key': cat, 'title': TAB_TITLES[cat], 'items': rows}
        if cat == 'nat':   # her own costumes first
            code = NAT.nation_code(character_id)
            rows.sort(key=lambda r: WC.WARDROBE_CATALOG[r['id']].get('nation') != code)
        if cat == 'world':
            tab['world_id'] = cw or ''
            tab['world_title'] = WC.WORLD_TITLES_RU.get(cw or '', '')
            if not cw:
                tab['hint'] = ('В этом мире пока нет своих нарядов.' if world else
                               'Наряды мира появятся, когда вы войдёте в мир: Средневековье, Новый Свет, Киберпанк, '
                               'Космос, Тёмное фэнтези или Японию.')
        tabs.append(tab)
    closed = modern_closed(world)
    if closed:   # V3.116.28: old clients drew these tabs in the zombie world — the server sends them empty
        for tab in tabs:
            if tab['key'] != 'world':
                tab['items'] = []
                tab['hint'] = WORLD_ONLY_TEXT
    # whatever world looks he owns from other worlds — wearable anywhere
    other = [WC.WARDROBE_CATALOG[o] for o in WC.WARDROBE_CATALOG if o in have
             and WC.WARDROBE_CATALOG[o]['category'] == 'world' and WC.WARDROBE_CATALOG[o]['world_id'] != cw]
    if other:
        tabs[3]['owned_elsewhere'] = [{'id': it['id'], 'label': it['button_label'], 'unlocked': True, 'owned': True,
                                       'owned_all': it['id'] in shared,
                                       'price_all': 0 if it['id'] in shared else
                                       all_price(it['price_peaches'], single.get(it['id'], 0)),
                                       'equipped': st['current'] == it['id'], 'price': 0, 'paid_only': False,
                                       'note': WC.WORLD_TITLES_RU.get(it['world_id'], ''), 'adult': False}
                                      for it in other]
    return {
        'ok': True, 'tabs': tabs, 'current_outfit_id': st['current'], 'current_label': WC.label_ru(st['current']),
        'photo_outfit_mode': st['mode'], 'paid_peaches_balance': int(paid), 'bonus_peaches_balance': int(bonus),
        'world_id': cw or '', 'world_only': closed,
    }


def closeness_level(telegram_id: int, character_id: str) -> int:
    """V3.116.30: her closeness level 1..10 — the scene looks follow it."""
    try:
        from services.photo_service import get_relationship_level
        return max(1, int(get_relationship_level(telegram_id, character_id) or 1))
    except Exception:
        return 3


def scenes_view(telegram_id: int, character_id: str, world: dict | None = None, uncensored: bool = False) -> dict:
    """The «📸 Фото → Выбрать сцену» sheet: 20 scenes (modern-only ones hidden in a world), the look each one puts
    on in scene_auto mode, and the current outfit for keep_current.

    V3.116.30: the look follows the closeness level (``outfit_next_ru`` / ``next_level`` — what the next level opens)."""
    cw = catalog_world(world)
    supported = not world or bool(cw)
    st = state(telegram_id, character_id)
    have = unlocked_ids(telegram_id, character_id)
    cur_ok = bool(st['current']) and is_allowed(st['current'], have, cw)
    level = closeness_level(telegram_id, character_id)
    step = SO.look_step(level)
    scenes = []
    for sid, sc in SO.SCENE_PHOTO_OUTFITS.items():
        if world and sid in SO.MODERN_ONLY_SCENES:
            continue
        nxt, nlv = ('', 0) if cw else SO.next_look(sid, step, bool(uncensored))
        scenes.append({'scene_id': sid, 'label': sc['button_label'], 'archetype': sc['archetype'],
                       'outfit_name_ru': SO.scene_outfit_label(sid, cw, level, bool(uncensored)),
                       'outfit_next_ru': nxt, 'next_level': nlv, 'is_wet': sc['is_wet_scene'],
                       'is_outdoor': sc['is_outdoor'], 'private': sid == 'private_bedroom'})
    return {'ok': True, 'supported': supported, 'scenes': scenes, 'photo_outfit_mode': st['mode'],
            'current_outfit_id': st['current'] if cur_ok else '', 'level': level,
            'current_label': WC.label_ru(st['current']) if cur_ok else '', 'world_id': cw or ''}


# ── the photo ─────────────────────────────────────────────────────────────

def gate_scene(scene_id: str, outfit_prompt: str, in_world: bool, category: str = '') -> str:
    """The existing photo gate this frame goes through: nude -> 'personal' (private 18+), underwear -> 'lingerie',
    otherwise the scene's ordinary place ('selfie' inside a world)."""
    if _NUDE_RE.search(outfit_prompt or ''):
        return 'personal'
    if category == 'lingerie' or shows_underwear(outfit_prompt or ''):
        return 'lingerie'
    return 'selfie' if in_world else BASE_GATE.get(scene_id, 'selfie')


def compose(telegram_id: int, character_id: str, scene_id: str, *, outfit_mode: str = '', force_nude: bool = False,
            uncensored: bool = False, adult_ok: bool = False, world: dict | None = None,
            rng: random.Random | None = None) -> dict:
    """Builder spec for photo_builder.BUILDER_CTX (kind='scene') or {'error': ...}."""
    sc = SO.scene(scene_id)
    if not sc:
        return {'error': 'bad_scene'}
    cw = catalog_world(world)
    if world and not cw:
        return {'error': 'world_unsupported'}
    if world and scene_id in SO.MODERN_ONLY_SCENES:
        return {'error': 'bad_scene'}
    st = state(telegram_id, character_id)
    mode = outfit_mode if outfit_mode in MODES else st['mode']
    have = unlocked_ids(telegram_id, character_id)
    cur = st['current']
    # an outfit she may not wear never reaches the resolver (it falls back to scene_auto there)
    if cur and not is_allowed(cur, have, cw):
        cur = ''
    if cur and WC.WARDROBE_CATALOG[cur]['category'] == 'lingerie' and not adult_ok:
        cur = ''
    nude_ok = bool(uncensored and adult_ok)
    outfit, label, outdoor = SO.resolve_scene_outfit(
        scene_id, 'uncensored_18' if nude_ok else 'romance', mode, cur or None, cw,
        have | ({cur} if cur else set()), bool(force_nude and nude_ok),
        level=closeness_level(telegram_id, character_id))
    item = WC.get(cur) if (mode == 'keep_current' and cur) else None
    if item is None and cw and not (nude_ok and sc['is_wet_scene']):
        item = WC.get(SO.WORLD_SCENE_OUTFIT_MAP[cw][sc['archetype']])
    nude = bool(_NUDE_RE.search(outfit))
    modest = bool(item and item.get('modest_sensual')) and not nude
    neg = [SOLO_NEGATIVE]
    if cw in WC.HISTORICAL_WORLDS:
        neg.append(MODERN_NEGATIVE)
    if modest or (not nude_ok):
        neg.append(MODEST_NEGATIVE)
    r = rng or random
    return {
        'kind': 'scene', 'scene_id': scene_id, 'scene': gate_scene(scene_id, outfit, bool(world), (item or {}).get('category', '')),
        'location': '' if world else sc['scene_bg_en'], 'outfit': outfit, 'label': label,
        'pose': r.choice(SCENE_POSES.get(scene_id) or POSES[sc['archetype']]), 'pose_fixed': False, 'nude': nude,
        'modest': modest,
        'outdoor': bool(outdoor), 'wet': bool(sc['is_wet_scene']), 'negative': ', '.join(neg),
        'historical': cw in WC.HISTORICAL_WORLDS, 'world': cw or '', 'mode': mode,
        'seed': r.randint(1, 2_147_483_647), 'ottoman': False,
    }


def prompt_head(spec: dict) -> str:
    """First line of the Seedream prompt for a scene frame: order = pose → outfit (+wet) → background."""
    pose = spec['pose']
    try:
        from services import mood_service as _ms, mood_visual as _mv
        _m = _ms.PHOTO_MOOD.get()
        if _m is not None:
            pose = _mv.mood_pose(pose, _m)
            # one hand holds the phone on a mirror selfie: the mood changes her face only, never her arms
            pose += (f"; face: {_mv.face_only(_m)}" if spec.get('scene_id') == 'mirror_selfie'
                     else f"; {_mv.layer(_m, 'emotion')}")
    except Exception:
        pass
    outfit = spec['outfit']
    wears = 'she wears only' if outfit.startswith('wearing only ') else 'she wears exactly'
    head = (f"PHOTO SCENE (overrides every other place, clothing and pose line): POSE: {pose}. "
            f"OUTFIT: {wears} {outfit.removeprefix('wearing only ')}")
    if spec.get('modest'):
        head += ' — a covered, modest-sensual cut: no nudity, nothing see-through at the chest'
    head += '.'
    from services.photo_builder import legs_clause
    head += legs_clause(spec['outfit'])   # V3.116.35: a track suit never comes out with one bare thigh
    if spec.get('location'):
        head += f" LOCATION: {spec['location']}."
    if spec.get('outdoor'):
        head += ' Outdoors, open sky light.'
    if spec.get('historical'):
        head += ' Period-correct setting: no modern objects anywhere in the frame.'
    if spec.get('hair'):   # V3.116.25: «💇 Причёска»
        from services.photo_builder import hair_clause
        head += hair_clause(spec['hair'])
    return head


def chat_line(telegram_id: int, character_id: str) -> str:
    """Her system prompt: what she wears now (only the outfit he put on today)."""
    try:
        st = state(telegram_id, character_id)
        if not st['current'] or not st['current_today']:
            return ''
        return (f'СЕЙЧАС НА ТЕБЕ: {WC.label_ru(st["current"])} (он выбрал это в гардеробе). '
                'Упоминай одежду естественно и изредка, когда к слову: как сидит, что чувствуешь в ней.')
    except Exception:
        return ''


def photo_clothing(telegram_id: int, character_id: str, group: str) -> str:
    """Ordinary photos the same MSK day follow the outfit he put on ('' = no override). Lingerie only in the
    intimate groups, clothes only outside them."""
    try:
        st = state(telegram_id, character_id)
        if not st['current'] or not st['current_today']:
            return ''
        it = WC.WARDROBE_CATALOG[st['current']]
        intimate = group in ('adult', 'personal')
        if it['category'] == 'lingerie':
            return it['prompt_en'] if intimate else ''
        return '' if intimate else it['prompt_en']
    except Exception:
        return ''

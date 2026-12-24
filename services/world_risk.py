"""V3.116.47 (owner ТЗ, release ②): «👁 Риск разоблачения» in «Новый Свет» — a 0…100 thread under the chapter line,
a short fork once a chapter at 60 % and the crisis «Вас почти поймали!» at 100 %.

The state lives in ``UserWorld.custom_config_json['risk']`` of the pair (telegram_id, character_id), so a new pick of
the world (a new run) starts it clean:
- ``v`` 0…100, ``delta`` the last move, ``shield`` quiet turns left (nothing grows while it lasts);
- ``fork_ch`` the chapter whose 60 % fork is used up, ``caught`` how many crises the run had;
- ``pending`` the open fork / crisis card ``{id, kind, ch, k, turns}`` — the Mini App input is locked on a crisis;
- ``just`` what he chose a moment ago — her next reply reacts to it, then it is gone.

Who can catch them is the place's own side character (the guard in Havana, the boatswain on deck, the marquis…).
Everything stays between adults and by choice: being seen is a thrill and a close call, never a punishment, a threat
or force; a bribe is a coin for a distraction, not blackmail.
"""
from __future__ import annotations

import json
import logging
import os
import random
import re
import secrets

from sqlalchemy import select

from models.app_models import UserWorld
from services.db import SessionLocal

_log = logging.getLogger(__name__)

WORLD_ID = 'new_world_colonies'
START = 10
FORK_AT = 60
CRISIS_AT = 100
AUTO_TURNS = 3          # a card left open this many of his messages (the bot chat has no buttons) resolves by itself
FORK_PRICE = max(0, int(os.getenv('WORLD_RISK_FORK_PEACHES', '20')))     # 🍑 (new unit), bonus first, then bought
BRIBE_PRICE = max(0, int(os.getenv('WORLD_RISK_BRIBE_PEACHES', '25')))

# how many people are around: the step of the thread per message (×2 when it gets intimate)
PLACE_HEAT = {'havana_tavern': 9, 'governor_hacienda': 11, 'galleon_deck': 6, 'captain_cabin': 4,
              'tortuga_port': 2, 'curacao_harbor': 4, 'french_mansion': 6, 'florida_tribe': 3, 'uncharted_cove': 0}

# place -> who can catch them (ru, en), his role, the fork question and its two exits, the crisis question
THREATS = {
    'havana_tavern': ('Комендант', 'the commandant of the guard', 'комендант гарнизона',
                      'Комендант у двери — вас могут услышать', '🤫 Погасить свечу', '🪙 Отвлечь трактирщика',
                      'Комендант на пороге. Что делаешь?'),
    'governor_hacienda': ('Офицер стражи', 'an officer of the guard', 'офицер стражи асьенды',
                          'Шпоры звенят у самой двери спальни', '🤫 Задуть канделябр',
                          '🪙 Подкупить служанку — пусть уведёт его', 'Офицер стражи распахнул дверь. Что делаешь?'),
    'galleon_deck': ('Боцман', 'the boatswain', 'боцман галеона',
                     'Боцман идёт по палубе прямо к вам', '🤫 Укрыться за бочками', '🪙 Угостить его ромом',
                     'Боцман увидел вас у борта. Что делаешь?'),
    'captain_cabin': ('Капитан', 'the captain', 'капитан галеона',
                      'Капитан спускается по трапу к каюте', '🤫 Задуть фонарь', '🪙 Отвлечь юнгу монетой',
                      'Капитан толкнул дверь каюты. Что делаешь?'),
    'tortuga_port': ('Квартирмейстер', 'the quartermaster', 'квартирмейстер Тортуги',
                     'Квартирмейстер косится на вас от костра', '🤫 Уйти в тень пирса',
                     '🪙 Бросить ему монету на ром', 'Квартирмейстер застал вас у бочек. Что делаешь?'),
    'curacao_harbor': ('Купец', 'a Dutch merchant', 'купец-голландец',
                       'Купец-голландец смотрит прямо на вас', '🤫 Затеряться среди бочек',
                       '🪙 Купить у него шёлк — пусть отвлечётся', 'Купец застал вас за складом. Что делаешь?'),
    'french_mansion': ('Маркиз', 'the marquis', 'хозяин усадьбы',
                       'Маркиз отодвигает штору салона', '🤫 Замереть за колонной', '🪙 Подкупить лакея',
                       'Маркиз вышел на веранду с лампой. Что делаешь?'),
    'florida_tribe': ('Воин племени', 'a warrior of the tribe', 'воин племени',
                      'Воин поднялся от костра и смотрит в темноту', '🤫 Уйти к лагуне', '🪙 Поднести вождю подарок',
                      'Воин племени вышел к вам из темноты. Что делаешь?'),
    'uncharted_cove': ('Моряк', 'a castaway sailor', 'моряк-скиталец',
                       'Шаги по песку совсем рядом', '🤫 Спрятаться в зарослях', '🪙 Отдать моряку флягу рома',
                       'Моряк вышел из-за пальм прямо к вам. Что делаешь?'),
}
CRISIS_OPTS = (('hide', '🤫 Спрятаться и замереть', 'риск → 35%', 0),
               ('bribe', '🪙 Откупиться / отвлечь', 'риск → 20% · 3 хода под защитой 🛡', BRIBE_PRICE),
               ('stay', '🔥 Рискнуть и остаться', 'риск → 55% · на волосок', 0))
FORK_HINTS = ('риск ↓', 'риск ↓↓ · 2 хода тишины 🛡')
LEVELS = ((30, 'calm', 'Тихо', 'Calm'), (60, 'alert', 'Настороженно', 'Alert'), (90, 'danger', 'На грани', 'On the edge'),
          (100, 'critical', 'Сейчас зайдут', 'Any second now'), (101, 'caught', 'Разоблачение', 'Caught'))

_INTIMATE = re.compile(r'(?i)(поцел|целу|обним|прижим|раздев|разден|сним(?:и|аю|ает)|снял|трога|ласка|глажу|гладь|'
                       r'грудь|груди|сосок|попк|попу|бёдр|бедр|между ног|возьми|войд|вхож|секс|трах|кончи|стон|'
                       r'ложись|на колени|сядь на|оседла|\bkiss|undress|touch|strip|moan|\bsex\b|fuck)')
_CAUTION = re.compile(r'(?i)(тише|тихо|осторожн|спрячь|прячь|спрята|запри|закрой двер|погаси|потуши|задуй|'
                      r'уйд[её]м|уходим|никто не (?:увидит|услышит)|затаи|careful|hide|quiet|lock the door)')


def _row(s, telegram_id, character_id, lock: bool = False):
    q = select(UserWorld).where(UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)
    return s.execute(q.with_for_update() if lock else q).scalar_one_or_none()


def _cfg(row) -> dict:
    try:
        d = json.loads(row.custom_config_json or '{}')
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def applies(world: dict | None) -> bool:
    """V3.116.52: every world with a story spec («Новый Свет», «Сталкер: Зона»)."""
    from services import story_worlds as sw
    return sw.applies(world)


def _sp(world_id: str | None = None):
    """The story spec of the world; «Новый Свет» when unknown — the pure helpers' default."""
    from services import story_worlds as sw
    return sw.get(world_id) or sw.nw()


def _place(cfg: dict, sp=None) -> str:
    sp = sp or _sp()
    k = str(cfg.get('current_location') or '')
    return k if k in sp.threats else sp.default_place


def _emission_opt(sp, opt: str):
    return next((e for e in ((sp.emission or {}).get('opts') or ()) if e[0] == opt), None)


def _chapter(row) -> int:
    try:
        from services.my_world import chapter_of
        return chapter_of({'world_id': row.world_id, 'msg_count': row.msg_count}) + 1
    except Exception:
        return 1


def state_of(cfg: dict) -> dict:
    st = cfg.get('risk') if isinstance(cfg.get('risk'), dict) else {}
    st.setdefault('v', START)
    st.setdefault('delta', 0)
    st.setdefault('shield', 0)
    st.setdefault('fork_ch', 0)
    st.setdefault('caught', 0)
    st.setdefault('pending', None)
    return st


def level(v: int, pending: dict | None = None) -> tuple[str, str, str]:
    if pending and pending.get('kind') == 'crisis':
        return LEVELS[-1][1:]
    for top, key, ru, en in LEVELS:
        if v < top:
            return key, ru, en
    return LEVELS[-2][1:]


def step(st: dict, text: str, place: str, chapter: int, rnd: random.Random | None = None, sp=None) -> dict:
    """One of his messages: the thread moves; a fork (once a chapter) or a crisis may open. Pure — no DB.
    V3.116.52: in the Zone a ☢️ emission may come (always once in its chapter, under the open sky by chance)."""
    rnd = rnd or random
    sp = sp or _sp()
    st['delta'] = 0
    if st.get('just'):            # his choice a moment ago: her reply reacts, the thread holds still this turn
        st['note'] = st.pop('just')
        return st
    pend = st.get('pending')
    if pend:
        pend['turns'] = int(pend.get('turns') or 0) + 1
        if pend['turns'] >= AUTO_TURNS:
            if pend.get('kind') == 'crisis':
                _resolve(st, 'hide', sp)
                st['note'] = st.pop('just', '')
            elif pend.get('kind') == 'emission':     # nobody chose: she drags him to the first shelter
                _resolve(st, sp.emission['opts'][0][0], sp)
                st['note'] = st.pop('just', '')
                st['auto_em'] = 1
            else:
                st['pending'] = None
        return st
    text = text or ''
    calm = bool(_CAUTION.search(text))
    if int(st.get('shield') or 0) > 0:
        st['shield'] = int(st['shield']) - 1
        d = -8 if calm else 0
    else:
        heat = sp.heat.get(place, 4)
        intimate = bool(_INTIMATE.search(text))
        d = (heat * 2 if intimate else heat // 2) + (rnd.randint(-2, 2) if heat else 0)
        if calm:
            d -= 10
        if heat <= 2 and not intimate:
            d -= 4                # a free shore: the tension melts away
    v0 = int(st.get('v') or 0)
    v = max(0, min(CRISIS_AT, v0 + d))
    st['v'], st['delta'] = v, v - v0
    if v >= CRISIS_AT:
        st['pending'] = {'id': secrets.token_hex(4), 'kind': 'crisis', 'ch': chapter, 'k': place, 'turns': 0}
        st['caught'] = int(st.get('caught') or 0) + 1
    elif v >= FORK_AT and int(st.get('fork_ch') or 0) != chapter:
        st['pending'] = {'id': secrets.token_hex(4), 'kind': 'fork', 'ch': chapter, 'k': place, 'turns': 0}
        st['fork_ch'] = chapter
    em = sp.emission
    if em and not st.get('pending') and int(st.get('em_ch') or 0) != chapter and (
            chapter == em['force_ch']
            or (chapter >= em['from_ch'] and place in sp.outdoor and rnd.random() < em['chance'])):
        st['pending'] = {'id': secrets.token_hex(4), 'kind': 'emission', 'ch': chapter, 'k': place, 'turns': 0}
        st['em_ch'] = chapter
    return st


_OUTCOME_EN = {
    'quiet': 'they went quiet for a moment — {who} passed by without seeing them',
    'distract': 'he paid to distract {who} — two quiet turns are theirs',
    'hide': 'they hid and froze — {who} looked around and left; it was a very close call',
    'bribe': 'he paid {who} off with a coin — he walked away, but he will remember his face',
    'stay': 'they stayed, bold — {who} saw a shadow and hesitated; they are on a razor\'s edge',
}


def _resolve(st: dict, opt: str, sp=None) -> None:
    sp = sp or _sp()
    pend = st.get('pending') or {}
    who = (sp.threats.get(pend.get('k') or '') or sp.threats[sp.default_place])[1]
    v = int(st.get('v') or 0)
    em = _emission_opt(sp, opt) if pend.get('kind') == 'emission' else None
    if em:     # ☢️ the shelter: the thread calms down, the scene moves there (``move`` — applied after the update)
        v2 = 10 if opt == 'cellar' else max(0, v - 20)
        if opt == 'cellar':
            st['shield'] = 2
        st['delta'], st['v'] = v2 - v, v2
        st['pending'] = None
        st['move'] = em[3]
        st['just'] = em[8]
        return
    if opt == 'quiet':
        v = max(0, v - 15)
    elif opt == 'distract':
        v, st['shield'] = max(0, v - 30), 2
    elif opt == 'hide':
        v = 35
    elif opt == 'bribe':
        v, st['shield'] = 20, 3
    elif opt == 'stay':
        v = 55
    st['delta'], st['v'] = v - int(st.get('v') or 0), v
    st['pending'] = None
    st['just'] = _OUTCOME_EN[opt].format(who=who)


def options(pend: dict | None, sp=None) -> list[dict]:
    if not pend:
        return []
    sp = sp or _sp()
    t = sp.threats.get(pend.get('k') or '') or sp.threats[sp.default_place]
    if pend.get('kind') == 'emission' and sp.emission:
        return [{'id': e[0], 'label': e[1], 'hint': e[4], 'price': 0} for e in sp.emission['opts']]
    if pend.get('kind') == 'crisis':
        return [{'id': i, 'label': lab, 'hint': h, 'price': BRIBE_PRICE if i == 'bribe' else 0}
                for i, lab, h, p in (sp.crisis_opts or CRISIS_OPTS)]
    return [{'id': 'quiet', 'label': t[4], 'hint': FORK_HINTS[0], 'price': 0},
            {'id': 'distract', 'label': t[5], 'hint': FORK_HINTS[1], 'price': FORK_PRICE}]


# ───────────────────────── DB ─────────────────────────

def _update(telegram_id, character_id: str, fn, lock: bool = False):
    try:
        with SessionLocal() as s:
            row = _row(s, telegram_id, character_id, lock)
            if row is None or not applies({'world_id': row.world_id}):
                return None
            cfg = _cfg(row)
            st = state_of(cfg)
            res = fn(st, row, cfg)
            st.pop('note', None)
            cfg['risk'] = st
            row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            s.commit()
            return res
    except Exception:
        _log.warning('world_risk update failed', exc_info=True)
        return None


def turn(telegram_id, character_id: str, world: dict | None, text: str) -> dict | None:
    """Every chat message of his in «Новый Свет»: move the thread. Returns the state for the prompt (with ``note``)."""
    if not applies(world) or world.get('mode') == 'free':   # V3.116.74: nothing moves in free play
        return None
    pend0: dict = {}

    def fn(st, row, cfg):
        sp = _sp(row.world_id)
        if st.get('pending'):
            pend0.update(st['pending'])
        step(st, text, _place(cfg, sp), _chapter(row), sp=sp)
        mv = st.pop('move', '')
        auto = st.pop('auto_em', 0)
        return dict(st, k=_place(cfg, sp), move=mv, auto_em=auto)
    res = _update(telegram_id, character_id, fn)
    if res and res.get('move'):    # ☢️ an emission nobody chose: the first shelter, its memory line
        _shelter(telegram_id, character_id, res['move'])
        if res.get('auto_em') and pend0:
            _remember(telegram_id, character_id, pend0, _sp(world.get('world_id')).emission['opts'][0][0], 0)
    return res


def _shelter(telegram_id, character_id: str, key: str) -> None:
    """V3.116.52: the scene moves into the shelter from the ☢️ emission (the world bar place, «📍 Новое место»)."""
    try:
        from services import my_world
        my_world.set_location(telegram_id, [character_id], key)
    except Exception:
        _log.debug('world_risk shelter failed', exc_info=True)


def view(telegram_id, character_id: str, lang: str = 'ru') -> dict | None:
    """The 👁 chip, the thread, the tip card and an open fork / crisis card for the Mini App."""
    try:
        with SessionLocal() as s:
            row = _row(s, telegram_id, character_id)
            if row is None or not applies({'world_id': row.world_id}):
                return None
            cfg = _cfg(row)
            sp = _sp(row.world_id)
            if cfg.get('mode') == 'free':   # V3.116.74: no risk in free play
                return None
    except Exception:
        _log.warning('world_risk view failed', exc_info=True)
        return None
    st, k = state_of(cfg), _place(cfg, sp)
    return _shape(st, k, telegram_id, character_id, lang, sp=sp)


def _shape(st: dict, k: str, telegram_id, character_id: str, lang: str = 'ru', sp=None) -> dict:
    sp = sp or _sp()
    t = sp.threats[k]
    ru = lang != 'en'
    pend = st.get('pending')
    key, lab_ru, lab_en = level(int(st['v']), pend)
    heat = sp.heat.get(k, 4)
    susp = None
    try:
        from services import my_world, world_story
        w = my_world.get_world(telegram_id, character_id)
        n = next((p for p in world_story.npcs(telegram_id, character_id, w) if p.name == t[0]), None)
        susp = int(n.suspicion) if n else None
    except Exception:
        pass
    card = None
    if pend:
        kind = pend.get('kind')
        pt = sp.threats.get(pend.get('k') or '') or t
        if kind == 'emission' and sp.emission:
            card = {'id': pend['id'], 'kind': kind, 'question': sp.emission['q'][0 if ru else 1],
                    'kick': sp.emission['kick'][0 if ru else 1], 'options': options(pend, sp)}
        else:
            card = {'id': pend['id'], 'kind': kind, 'question': pt[6] if kind == 'crisis' else pt[3],
                    'kick': ('разоблачение · 100%' if ru else 'caught · 100%') if kind == 'crisis' else
                            ('тревога · ' if ru else 'alarm · ') + f"{int(st['v'])}%",
                    'options': options(pend, sp)}
    return {'ok': True, 'on': True, 'v': int(st['v']), 'delta': int(st.get('delta') or 0), 'level': key,
            'label': lab_ru if ru else lab_en, 'shield': int(st.get('shield') or 0),
            'threat': t[0] if ru else t[1], 'role': t[2], 'where': t[0] + ' · ' + sp.loc(k, not ru),
            'place': sp.loc(k, not ru), 'world': sp.world_id,
            'crowd': ('людно' if heat >= 8 else 'есть глаза' if heat >= 4 else 'тихо' if heat else 'никого')
                     if ru else ('crowded' if heat >= 8 else 'watched' if heat >= 4 else 'quiet' if heat else 'nobody'),
            'suspicion': susp, 'card': card, 'lock': bool(pend and pend.get('kind') == 'crisis')}


def choose(telegram_id, character_id: str, card_id: str, opt: str, *, free: bool = False,
           lang: str = 'ru') -> dict:
    """His tap on a fork / crisis exit. A paid exit takes peaches (bonus first); a double tap never pays twice."""
    def claim(st, row, cfg):
        sp = _sp(row.world_id)
        pend = st.get('pending')
        if not pend or pend.get('id') != card_id or cfg.get('mode') == 'free':
            return {'ok': False, 'error': 'gone'}
        ids = [o['id'] for o in options(pend, sp)]
        if opt not in ids:
            return {'ok': False, 'error': 'bad_option'}
        if pend.get('claimed'):
            return {'ok': False, 'error': 'busy'}
        pend['claimed'] = opt
        return {'ok': True, 'pend': dict(pend), 'world': row.world_id,
                'price': next(o['price'] for o in options(pend, sp) if o['id'] == opt)}
    c = _update(telegram_id, character_id, claim, lock=True)
    if not c or not c.get('ok'):
        return c or {'ok': False, 'error': 'gone'}
    price, pend = int(c['price']), c['pend']
    sp = _sp(c.get('world'))
    if price and not free:
        from services.payments import get_photo_credits, spend_peaches
        if not spend_peaches(int(telegram_id), price):
            def release(st, row, cfg):
                if (st.get('pending') or {}).get('id') == card_id:
                    st['pending'].pop('claimed', None)
            _update(telegram_id, character_id, release)
            return {'ok': False, 'error': 'insufficient_peaches', 'need': price,
                    'have': get_photo_credits(int(telegram_id)), 'show_topup': True}

    moved: dict = {}

    def apply(st, row, cfg):
        _resolve(st, opt, sp)
        moved['to'] = st.pop('move', '')
        try:   # V3.116.48: a bold stay leans the ending to passion, a bribe to the secret; the epilogue remembers it
            from services import world_plot as _wp
            _wp.on_risk(cfg, opt, pend.get('k') or _place(cfg, sp), sp=sp)
        except Exception:
            _log.debug('world_plot risk link failed', exc_info=True)
        return _place(cfg, sp)
    k = _update(telegram_id, character_id, apply) or pend.get('k') or sp.default_place
    if moved.get('to'):          # ☢️ the shelter he picked: the scene moves there
        _shelter(telegram_id, character_id, moved['to'])
    _remember(telegram_id, character_id, pend, opt, price if not free else 0, sp=sp)
    out = view(telegram_id, character_id, lang) or {'ok': True}
    t = sp.threats.get(pend.get('k') or '') or sp.threats.get(k) or sp.threats[sp.default_place]
    head = []
    if price:
        head.append(f'🪙 −{price} 🍑' + (' (админ — бесплатно)' if free else ''))
    if out.get('shield'):
        head.append(f'🛡 {out["shield"]} ' + ('хода под защитой' if out['shield'] < 5 else 'ходов под защитой'))
    lines = [' · '.join(head)] if head else []
    if moved.get('to'):
        lines.append('📍 ' + sp.loc_plain(moved['to']))
    lines.append('📖 В памяти: «' + _memory_text(pend, opt, t, sp) + '»')
    out.update(ok=True, picked=opt, sys=lines, moved=moved.get('to') or '', say=next(o['label'] for o in options(pend, sp) if o['id'] == opt))
    return out


def _memory_text(pend: dict, opt: str, t: tuple, sp=None) -> str:
    sp = sp or _sp()
    who = t[0]
    em = _emission_opt(sp, opt) if pend.get('kind') == 'emission' else None
    if em:
        return em[6]
    if pend.get('kind') == 'crisis':
        caught = sp.v(who, 'застал', 'застала', 'застали')   # V3.116.53: «тётя Валя застала», «патруль застал»
        return {'hide': f'{who} едва не {caught} вас — спрятались и замерли',
                'bribe': f"Откупились: {who} {sp.v(who, 'ушёл', 'ушла', 'ушли')}, но "
                         f"{sp.v(who, 'запомнил', 'запомнила', 'запомнили')} тебя в лицо",
                'stay': f'{who} почти {caught} вас — вы рискнули и остались'}[opt]
    return (f"{t[4][2:].strip()}: {sp.who_low(who)} {sp.v(who, 'прошёл', 'прошла', 'прошли')} мимо" if opt == 'quiet'
            else f"{t[5][2:].strip()}: {sp.who_low(who)} {sp.v(who, 'отвлёкся', 'отвлеклась', 'отвлеклись')} — 2 хода тишины")


def _remember(telegram_id, character_id: str, pend: dict, opt: str, paid: int, sp=None) -> None:
    """📖 Память: crises, bribes and choices are pinned lines; the threat joins the cast with his suspicion.
    V3.116.52: a ☢️ emission is its own pinned line (where they waited it out); nobody new joins the cast."""
    try:
        from services import my_world, world_story
        w = my_world.get_world(telegram_id, character_id)
        sp = sp or _sp((w or {}).get('world_id'))
        t = sp.threats.get(pend.get('k') or '') or sp.threats[sp.default_place]
        if pend.get('kind') == 'emission':
            world_story.add_event(telegram_id, character_id, w, 'emission', _memory_text(pend, opt, t, sp),
                                  chapter=int(pend.get('ch') or 0) or None)
            return
        kind = ('bribe' if opt in ('bribe', 'distract') else 'crisis' if pend.get('kind') == 'crisis' else 'choice')
        place = sp.loc_plain(pend.get('k') or sp.default_place)
        world_story.add_event(telegram_id, character_id, w, kind, f'{place}: ' + _memory_text(pend, opt, t, sp),
                              chapter=int(pend.get('ch') or 0) or None)
        susp = {'hide': 55, 'bribe': 45, 'stay': 75, 'quiet': 35, 'distract': 30}[opt]
        was = next((p for p in world_story.npcs(telegram_id, character_id, w) if p.name == t[0]), None)
        susp = max(susp, int(was.suspicion or 0) if was else 0)   # a close call never makes him forget
        world_story.touch_npc(telegram_id, character_id, w, t[0], role=t[2], status='sus',
                              suspicion=susp, bribe=1 if opt in ('bribe', 'distract') else 0)
    except Exception:
        _log.debug('world_risk memory failed', exc_info=True)


# ───────────────────────── what she reads ─────────────────────────

_LEVEL_EN = {
    'calm': 'nobody is close; at most a light hint of the world around them',
    'alert': 'someone might notice: now and then she glances at the door and keeps her voice low; at most one short '
             'sound cue in brackets',
    'danger': 'close to being seen: steps or voices nearby; she whispers and hurries, the thrill shows; one short cue in '
              'brackets (steps, a voice, a creak)',
    'critical': 'he is almost here — steps right at the door; she freezes for a second, whispers urgently and still '
                'chooses to stay with him',
}


def prompt_line(world: dict | None, st: dict | None) -> str:
    """The risk paragraph of the chat prompt («Новый Свет» only)."""
    if not applies(world) or not st:
        return ''
    sp = _sp(world.get('world_id'))
    k = st.get('k') or (world.get('location_key') if world.get('location_key') in sp.threats else sp.default_place)
    t = sp.threats.get(k) or sp.threats[sp.default_place]
    v = int(st.get('v') or 0)
    pend = st.get('pending')
    out = f'RISK OF BEING CAUGHT: {v}%. Who could see them: {t[1]}, who right now {sp.npc_where.get(k, "is close")}. '
    if pend and pend.get('kind') == 'emission':
        out += ('THE EMISSION IS COMING: sirens wail, the sky turns blood-red and the air hums; she grabs his hand and '
                'urges him to shelter — he picks where in the app, never resolve it yourself. It stays non-graphic: '
                'only the siren, the red sky, the run and holding each other. ')
    elif pend and pend.get('kind') == 'crisis':
        out += (f'RIGHT NOW {t[1]} is at the door and nearly sees them: she freezes and whispers to him; do not resolve '
                'it yourself — wait for his choice. ')
    elif pend:
        out += f'An alarm: {t[1]} is coming closer; she whispers what she hears and waits for his move. '
    else:
        out += _LEVEL_EN[level(v)[0]].capitalize() + '. '
    if int(st.get('shield') or 0) > 0:
        out += f'They are safe for {st["shield"]} more turn(s): {t[1]} is busy elsewhere, they can relax a little. '
    if st.get('note'):
        out += f'JUST HAPPENED: {st["note"]}. React to it in this reply, in her own words. '
    return out + 'Being seen is a thrill and a close call, never a punishment; everything stays their free choice.'

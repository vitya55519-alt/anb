"""V3.116.48 (owner ТЗ, release ③): the plot of «Новый Свет» — a fork at the end of every chapter, the finale, four
endings with their art, the album and a new run (забег).

The state lives in ``UserWorld.custom_config_json['plot']`` of the pair (telegram_id, character_id), next to ``risk``:
- ``picks`` {chapter: option id} — what he chose at each crossroads (``auto`` marks the ones the story took itself);
- ``pts`` {rom, reb, pas, sec} — the hidden weights of the four endings (forks, the finale, close calls and bribes);
- ``pending`` the open crossroads card ``{id, ch, turns}`` — it never locks the input;
- ``ending`` / ``fin_seen`` — the run's ending and whether the final card was shown;
- ``just`` what he chose a moment ago — her next reply lives it, then it is gone;
- ``refs`` short «как мы …» lines of the run for the epilogue.

A fork leads INTO the next chapter: the place moves to that chapter's shore and the chapter starts at once. If he
keeps chatting past it, the card closes by itself after ``AUTO_TURNS`` messages with the first (safe) way. The
endings he opened stay in ``WorldEnding`` for good (the album, across runs and heroines); the first opening of each
one pays ``REWARD`` 🍑 once. Everything stays between adults and by choice.
"""
from __future__ import annotations

import json
import logging
import os
import re
import secrets

from sqlalchemy import select

from models.app_models import UserWorld, WorldEnding
from services.db import SessionLocal

_log = logging.getLogger(__name__)

WORLD_ID = 'new_world_colonies'
FORK_LEFT = 3            # a chapter's crossroads opens when this many messages are left in it
FINAL_AT = 140           # the finale card of chapter 6 (it starts at 125 messages)
AUTO_TURNS = 3           # a card left open this many of his messages takes the first way by itself
REWARD = max(0, int(os.getenv('WORLD_ENDING_PEACHES', '25')))   # 🍑 (new unit), the first opening of an ending only
BRANCHES = ('rom', 'reb', 'pas', 'sec')
_ORDER = {'rom': 0, 'sec': 1, 'reb': 2, 'pas': 3}

# (id, label ru, label en, place or '', branch, weight, risk delta, 18+, memory ru, memory en)
NODES: dict[int, dict] = {
    1: {'q': ('Корабль уходит на рассвете. Как бежим?', 'The ship sails at dawn. How do we escape?'),
        'opts': [
            ('back', '🌙 Тайком через чёрный ход', '🌙 Sneak out the back door', 'galleon_deck', 'rom', 2, 0, False,
             'Сбежали через чёрный ход таверны', "we slipped out through the tavern's back door"),
            ('sloop', '🗡 Угнать шлюп у стражи', '🗡 Steal a sloop from the guard', 'galleon_deck', 'reb', 2, 10, False,
             'Угнали шлюп из-под носа стражи', "we stole a sloop from under the guards' noses"),
            ('servants', '🤫 Уйти переодетыми в слуг', '🤫 Leave disguised as servants', 'galleon_deck', 'sec', 2, -10, False,
             'Ушли на корабль переодетыми в слуг', 'we boarded the ship disguised as servants'),
            ('cabin', '🔥 Запереться в каюте до отплытия', '🔥 Lock ourselves in the cabin before we sail', 'captain_cabin',
             'pas', 2, 5, True, 'Заперлись в каюте ещё до отплытия', 'we locked ourselves in the cabin before we sailed'),
        ]},
    2: {'q': ('Ветер попутный. Как входим в Тортугу?', 'A fair wind. How do we enter Tortuga?'),
        'opts': [
            ('flag', '🏴‍☠️ Под пиратским флагом', '🏴‍☠️ Under the pirate flag', 'tortuga_port', 'reb', 2, 5, False,
             'Вошли в Тортугу под пиратским флагом', 'we sailed into Tortuga under the pirate flag'),
            ('cove', '🌙 Тихо причалить в дальней бухте', '🌙 Land quietly in a far cove', 'tortuga_port', 'sec', 2, -10,
             False, 'Тихо причалили в дальней бухте Тортуги', 'we landed quietly in a far cove of Tortuga'),
            ('dawn', '💞 Встретить рассвет на палубе вдвоём', '💞 Meet the dawn on deck, just us', 'galleon_deck', 'rom',
             2, 0, False, 'Встретили рассвет на палубе вдвоём', 'we met the dawn on deck, just the two of us'),
            ('stay_in', '🔥 Не выходить из каюты до самой Тортуги', '🔥 Not leave the cabin until Tortuga',
             'captain_cabin', 'pas', 2, 5, True, 'Не выходили из каюты до самой Тортуги',
             'we did not leave the cabin until Tortuga'),
        ]},
    3: {'q': ('За вами идёт испанский фрегат. Куда уходим?', 'A Spanish frigate is on our tail. Where do we go?'),
        'opts': [
            ('smugglers', '🇳🇱 К контрабандистам Кюрасао', '🇳🇱 To the Curacao smugglers', 'curacao_harbor', 'sec', 2,
             -5, False, 'Ушли от фрегата к контрабандистам Кюрасао', 'we escaped the frigate to the Curacao smugglers'),
            ('ball', '🇫🇷 На бал к французскому маркизу', "🇫🇷 To the French marquis's ball", 'french_mansion', 'rom', 2,
             0, False, 'Сбежали от фрегата на бал к маркизу', "we ran from the frigate to the marquis's ball"),
            ('fight', '🏴‍☠️ Дать бой фрегату', '🏴‍☠️ Fight the frigate', 'curacao_harbor', 'reb', 2, 10, False,
             'Дали бой испанскому фрегату', 'we fought the Spanish frigate'),
            ('silk', '🔥 Переждать погоню в шёлковых покоях', '🔥 Wait out the chase in silk chambers', 'french_mansion',
             'pas', 2, 10, True, 'Переждали погоню в шёлковых покоях усадьбы',
             'we waited out the chase in the silk chambers of the mansion'),
        ]},
    4: {'q': ('На приёме появился испанский соглядатай', 'A Spanish spy has turned up at the reception'),
        'opts': [
            ('nobles', '🎭 Притвориться парой знати', '🎭 Pose as a noble couple', 'florida_tribe', 'sec', 2, -15, False,
             'Притворились парой знати перед соглядатаем', 'we posed as a noble couple in front of the spy'),
            ('sail', '⛵ Сразу уйти к Флориде', '⛵ Sail for Florida at once', 'florida_tribe', 'rom', 2, -5, False,
             'Ушли от соглядатая к берегам Флориды', 'we left the spy behind and sailed for Florida'),
            ('steal', '🗡 Увести у испанца шлюп', "🗡 Steal the Spaniard's sloop", 'florida_tribe', 'reb', 2, 10, False,
             'Увели у испанского соглядатая шлюп', "we stole the Spanish spy's sloop"),
            ('bedroom', '🔥 Ускользнуть в спальню, на рассвете — к Флориде', '🔥 Slip off to the bedroom, Florida at dawn',
             'florida_tribe', 'pas', 2, 15, True, 'Ускользнули в спальню прямо с бала',
             'we slipped off to the bedroom right from the ball'),
        ]},
    5: {'q': ('Вождь зовёт остаться у костров, а на старой карте — нетронутая лагуна',
              'The chief asks us to stay by the fires, and the old map shows an untouched lagoon'),
        'opts': [
            ('fires', '🪶 Ночь у костров, на рассвете — к лагуне', '🪶 A night by the fires, the lagoon at dawn',
             'uncharted_cove', 'rom', 2, 0, False, 'Провели ночь у костров племени', "we spent a night by the tribe's fires"),
            ('map', '🗺️ Искать лагуну по карте', '🗺️ Find the lagoon by the map', 'uncharted_cove', 'sec', 2, -5, False,
             'Нашли лагуну по старой карте', 'we found the lagoon by the old map'),
            ('ship', '⚔️ Отбить свой корабль', '⚔️ Take our ship back', 'uncharted_cove', 'reb', 2, 10, False,
             'Отбили свой корабль', 'we took our ship back'),
            ('swim', '🔥 Ночное купание в лагуне', '🔥 A night swim in the lagoon', 'uncharted_cove', 'pas', 2, 0, True,
             'Купались в лагуне ночью', 'we swam in the lagoon at night'),
        ]},
    6: {'q': ('Рассвет над Новым Светом. Чем всё закончится?', 'Dawn over the New World. How does it end?'),
        'final': True,
        'opts': [
            ('stay', '💞 Остаться вдвоём в лагуне', '💞 Stay in the lagoon, just us', '', 'rom', 3, 0, False,
             'Решили остаться вдвоём в лагуне', 'we chose to stay in the lagoon, just us'),
            ('raise', '🏴‍☠️ Поднять свой флаг', '🏴‍☠️ Raise our own flag', '', 'reb', 3, 0, False,
             'Подняли свой флаг над бухтой', 'we raised our own flag over the bay'),
            ('burn', '🗝 Сжечь карту — пусть никто не найдёт', '🗝 Burn the map — let nobody find us', '', 'sec', 3, 0,
             False, 'Сожгли карту, чтобы никто не нашёл', 'we burned the map so nobody would find us'),
            ('hold', '🔥 Не отпускать друг друга до утра', '🔥 Not let each other go till morning', '', 'pas', 3, 0,
             False, 'Не отпускали друг друга до утра', 'we did not let each other go till morning'),
        ]},
}

# key -> (emoji, tag ru, tag en, title ru, title en, art, hint ru, hint en, epilogue ru, epilogue en)
ENDINGS: dict[str, tuple] = {
    'rom': ('💞', 'Романтика', 'Romance', 'Тихая лагуна на двоих', 'A quiet lagoon for two', 'nw_end_rom.jpg',
            'Выбирай нежность и друг друга, а не славу и золото', 'Choose tenderness and each other over glory and gold',
            '{her} стоит босиком у самой воды и держит тебя за руку. «Помнишь, ⟦{r1}⟧? А ⟦{r2}⟧… Я бы прошла всё это '
            'ещё раз — только с тобой». Лагуна тихая, корабль качается у рифа, и больше никуда не надо бежать.',
            '{her} stands barefoot at the water\'s edge, holding your hand. "Do you remember ⟦{r1}⟧? And ⟦{r2}⟧… I would '
            'live it all again — only with you." The lagoon is quiet, the ship rocks by the reef, and there is nowhere '
            'left to run.'),
    'reb': ('🏴‍☠️', 'Бунт', 'Rebellion', 'Королева Тортуги', 'Queen of Tortuga', 'nw_end_reb.jpg',
            'Бросай вызов короне — иди путём пиратов', 'Defy the crown — take the pirate way',
            'Над бухтой поднят ваш флаг, и вся Тортуга пьёт за его хозяйку. {her} смеётся, стоя на бочке: «Помнишь, '
            '⟦{r1}⟧? А ⟦{r2}⟧… Корона пусть ищет нас хоть сто лет!» Новый Свет теперь принадлежит смелым.',
            'Your flag flies over the bay and all of Tortuga drinks to its mistress. {her} laughs, standing on a barrel: '
            '"Do you remember ⟦{r1}⟧? And ⟦{r2}⟧… Let the crown hunt us for a hundred years!" The New World belongs to '
            'the bold now.'),
    'pas': ('🔥', 'Страсть', 'Passion', 'Пламя над Карибским морем', 'Fire over the Caribbean', 'nw_end_pas.jpg',
            'Чаще выбирай риск и близость, чем осторожность', 'Choose risk and closeness over caution',
            'Рассвет застаёт вас там, где вы забыли про весь мир. {her} лениво тянется в твоих руках: «Помнишь, '
            '⟦{r1}⟧? А ⟦{r2}⟧… Мы горели, как порох, — и я ни о чём не жалею».',
            'Dawn finds you where you forgot the whole world. {her} stretches lazily in your arms: "Do you remember '
            '⟦{r1}⟧? And ⟦{r2}⟧… We burned like gunpowder — and I regret nothing."'),
    'sec': ('🗝', 'Тайна', 'Secret', 'Карта, которой нет', 'The map that is gone', 'nw_end_sec.jpg',
            'Храни секрет: прячься, откупайся, ищи тайные пути', 'Keep the secret: hide, pay your way, find hidden paths',
            'В костре догорает последняя карта — теперь лагуну не найдёт никто. {her} кладёт голову тебе на плечо: '
            '«Помнишь, ⟦{r1}⟧? А ⟦{r2}⟧… Пусть для всех мы исчезли. Наша тайна — только наша».',
            'The last map burns down in the fire — nobody will ever find the lagoon now. {her} rests her head on your '
            'shoulder: "Do you remember ⟦{r1}⟧? And ⟦{r2}⟧… Let the world think we vanished. Our secret is ours alone."'),
}
FALLBACK_REFS = (('как всё началось в таверне Гаваны', 'how it all began in the Havana tavern'),
                 ('как пахло ромом и морем', 'how it smelled of rum and the sea'))
# the side character of a place, in the genitive (risk memories → the epilogue)
_GEN = {'Комендант': 'коменданта', 'Офицер стражи': 'офицера стражи', 'Боцман': 'боцмана', 'Капитан': 'капитана',
        'Квартирмейстер': 'квартирмейстера', 'Купец': 'купца', 'Маркиз': 'маркиза', 'Воин племени': 'воина племени',
        'Моряк': 'моряка'}


def applies(world: dict | None) -> bool:
    """V3.116.52: every world with a story spec («Новый Свет», «Сталкер: Зона»)."""
    from services import story_worlds as sw
    return sw.applies(world)


def _sp(world_id: str | None = None):
    """The story spec of the world (``story_worlds``); «Новый Свет» when unknown — the pure helpers' default."""
    from services import story_worlds as sw
    return sw.get(world_id) or sw.nw()


def _row(s, telegram_id, character_id, lock: bool = False):
    q = select(UserWorld).where(UserWorld.telegram_id == str(int(telegram_id)), UserWorld.character_id == character_id)
    return s.execute(q.with_for_update() if lock else q).scalar_one_or_none()


def _cfg(row) -> dict:
    try:
        d = json.loads(row.custom_config_json or '{}')
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def state_of(cfg: dict) -> dict:
    st = cfg.get('plot') if isinstance(cfg.get('plot'), dict) else {}
    st.setdefault('picks', {})
    pts = st.get('pts') if isinstance(st.get('pts'), dict) else {}
    st['pts'] = {b: int(pts.get(b) or 0) for b in BRANCHES}
    st.setdefault('pending', None)
    st.setdefault('ending', '')
    st.setdefault('fin_seen', True)
    st.setdefault('refs', [])
    return st


def _thresholds(sp=None) -> list[int]:
    return [c[0] for c in (sp or _sp()).chapters()]


def chapter_at(n: int, sp=None) -> int:
    """1-based chapter of the story world after ``n`` messages."""
    th = _thresholds(sp)
    return max(i for i, t in enumerate(th) if n >= t) + 1


def _due(st: dict, n: int, sp=None) -> int:
    """The chapter whose crossroads should open after message ``n`` (0 — none)."""
    sp = sp or _sp()
    if st.get('ending') or st.get('pending'):
        return 0
    ch = chapter_at(n, sp)
    if str(ch) in st['picks'] or ch not in sp.nodes:
        return 0
    th = _thresholds(sp)
    if ch < len(th):
        return ch if th[ch] - n <= FORK_LEFT else 0
    return ch if n >= FINAL_AT else 0


def options(ch: int, adult: bool = False, lang: str = 'ru', owned: set | None = None, here: str = '',
            *, sp=None) -> list[dict]:
    """The ways of a crossroads for the card: label, where it leads, risk and a new outfit mark; 18+ only when
    the explicit mode is on."""
    sp = sp or _sp()
    node = sp.nodes.get(ch) or {}
    en = lang == 'en'
    out = []
    for o in node.get('opts', ()):
        oid, lru, len_, place, br, w, dr, a18 = o[:8]
        if a18 and not adult:
            continue
        hint = []
        if place and place != here:
            hint.append('→ ' + re.sub(r'^[^\wА-Яа-яЁё]+', '', sp.loc(place, en)).strip())
        elif place:
            hint.append(('stay: ' if en else 'остаёмся: ')
                        + re.sub(r'^[^\wА-Яа-яЁё]+', '', sp.loc(place, en)).strip())
        if dr:
            hint.append(('risk ' if en else 'риск ') + ('↑' if dr > 0 else '↓'))
        reg = sp.unlock_on_visit(place) if place else ''
        if reg and reg not in (owned or set()):
            hint.append('👗 ' + ('new outfit' if en else 'новый наряд'))
        out.append({'id': oid, 'label': len_ if en else lru, 'hint': ' · '.join(hint), 'adult': bool(a18), 'price': 0})
    return out


def _opt(ch: int, oid: str, sp=None) -> tuple | None:
    return next((o for o in ((sp or _sp()).nodes.get(ch) or {}).get('opts', ()) if o[0] == oid), None)


def pick_ending(st: dict, final_branch: str = '') -> str:
    pts = st['pts']
    best = max(pts.values()) if pts else 0
    top = [b for b in BRANCHES if pts.get(b, 0) == best]
    if final_branch in top:
        return final_branch
    return sorted(top, key=lambda b: _ORDER[b])[0]


def _ref(mem: str, en: bool) -> str:
    m = (mem or '').strip()
    if not m:
        return ''
    return ('how ' + m) if en else ('как мы ' + m[0].lower() + m[1:])


def apply_pick(st: dict, ch: int, oid: str, *, auto: bool = False, sp=None) -> tuple | None:
    """Pure: write the pick and its weights; returns the option tuple. The ending is decided on the finale."""
    sp = sp or _sp()
    o = _opt(ch, oid, sp)
    if not o:
        return None
    st['picks'][str(ch)] = oid + ('*' if auto else '')
    st['pts'][o[4]] = int(st['pts'].get(o[4]) or 0) + (1 if auto else int(o[5]))
    st['pending'] = None
    final = bool((sp.nodes.get(ch) or {}).get('final'))
    if not auto and not final:      # the finale itself is not a «помнишь» of the epilogue
        st['refs'] = (list(st.get('refs') or []) + [[_ref(o[8], False), _ref(o[9], True)]])[-6:]
    if final:
        st['ending'] = pick_ending(st, o[4])
        st['fin_seen'] = False
    return o


def on_risk(cfg: dict, opt: str, place: str, sp=None) -> None:
    """A close call or a bribe of «👁 Риск» leans the ending: staying bold → passion, paying / hiding → the secret.
    V3.116.52: a shelter from the Zone's ☢️ emission leans it too (the bunker → romance, a cellar → passion, the
    depot → the secret). Called inside ``world_risk``'s own update (the same config row)."""
    sp = sp or _sp()
    st = state_of(cfg)
    if st.get('ending'):
        return
    em = next((e for e in ((sp.emission or {}).get('opts') or ()) if e[0] == opt), None)
    br = em[9] if em else {'stay': 'pas', 'bribe': 'sec', 'distract': 'sec'}.get(opt)
    if br:
        st['pts'][br] += 1
    t = sp.threats.get(place or '') or sp.threats.get(sp.default_place) or ('Комендант', 'the commandant of the guard')
    who, who_en = t[0], t[1]
    gen = sp.gen.get(who, who.lower())
    ref = {'bribe': ('как ты откупился от ' + gen, 'how you paid off ' + who_en),
           'stay': ('как ' + sp.who_low(who) + ' чуть не ' + sp.v(who, 'застал', 'застала', 'застали') + ' нас',
                    'how ' + who_en + ' nearly caught us'),
           'hide': ('как мы прятались от ' + gen, 'how we hid from ' + who_en)}.get(opt)
    if em:
        ref = ('как мы ' + em[6][0].lower() + em[6][1:], em[7])
    if ref and not any(r[0] == ref[0] for r in st.get('refs') or []):
        st['refs'] = (list(st.get('refs') or []) + [list(ref)])[-6:]
    cfg['plot'] = st


def epilogue(st: dict, key: str, her: str, lang: str = 'ru', sp=None) -> str:
    sp = sp or _sp()
    en = lang == 'en'
    refs = [r[1 if en else 0] for r in (st.get('refs') or []) if r and r[1 if en else 0]]
    # the first crossroads and the boldest close call after it (else the latest crossroads)
    pick = refs[:1]
    rest = refs[1:]
    bold = re.compile(r'paid off|nearly caught|hid from|emission' if en else r'откупился|чуть не застал|прятались от|выброс')
    risky = [r for r in rest if bold.search(r)]
    pick += (risky[-1:] or rest[-1:])
    while len(pick) < 2:
        pick.append(sp.fallback_refs[len(pick)][1 if en else 0])
    return sp.endings[key][9 if en else 8].format(her=her or ('She' if en else 'Она'), r1=pick[0], r2=pick[1])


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
            cfg['plot'] = st
            row.custom_config_json = json.dumps(cfg, ensure_ascii=False)
            s.commit()
            return res
    except Exception:
        _log.warning('world_plot update failed', exc_info=True)
        return None


def _her(character_id: str) -> str:
    try:
        from services.world_story import her_name
        n = her_name(character_id)
        return '' if n == 'Она' else n
    except Exception:
        return ''


def turn(telegram_id, character_id: str, world: dict | None) -> dict | None:
    """Every chat message of his: a card left open long enough takes the first way; a crossroads may open.
    Returns the state for the prompt (``note`` — the pick of a moment ago, ``fork`` — the open question)."""
    if not applies(world) or world.get('mode') == 'free':   # V3.116.74: nothing moves in free play
        return None
    out: dict = {}

    def fn(st, row, cfg):
        sp = _sp(row.world_id)
        n = int(row.msg_count or 0) + 1          # this message of his
        if st.get('just'):
            out['note'] = st.pop('just')
        pend = st.get('pending')
        if pend:
            pend['turns'] = int(pend.get('turns') or 0) + 1
            if pend['turns'] >= AUTO_TURNS:
                ch = int(pend.get('ch') or 0)
                o = apply_pick(st, ch, (sp.nodes[ch]['opts'][0][0]) if ch in sp.nodes else '', auto=True, sp=sp)
                if o:
                    out['note'] = ('the story took its own course: ' + o[9]
                                   + ('' if not st.get('ending') else
                                      f' — and the story reached its ending «{sp.endings[st["ending"]][4]}»'))
                    out['auto'] = ch
                    if st.get('ending'):
                        out['ending'] = st['ending']
        else:
            ch = _due(st, n, sp)
            if ch:
                st['pending'] = {'id': secrets.token_hex(4), 'ch': ch, 'turns': 0}
        p2 = st.get('pending')
        if p2:
            out['fork'] = sp.nodes[int(p2['ch'])]['q'][1]
            out['final'] = bool(sp.nodes[int(p2['ch'])].get('final'))
        out['ending_now'] = st.get('ending') or ''
        return dict(out)
    res = _update(telegram_id, character_id, fn)
    if res and res.get('ending'):
        _close(telegram_id, character_id, res['ending'])
    return res


def _here(cfg: dict, sp=None) -> str:
    return str(cfg.get('current_location') or (sp or _sp()).default_place)


def _owned(cfg: dict) -> set:
    return {str(x) for x in (cfg.get('unlocked_outfits') or [])}


def view(telegram_id, character_id: str, lang: str = 'ru', *, adult: bool | None = None) -> dict | None:
    """The open crossroads card, the final card (once) and the album for the Mini App."""
    try:
        with SessionLocal() as s:
            row = _row(s, telegram_id, character_id)
            if row is None or not applies({'world_id': row.world_id}):
                return None
            cfg = _cfg(row)
            run = max(1, int(cfg.get('run') or 1))
            sp = _sp(row.world_id)
            if cfg.get('mode') == 'free':   # V3.116.74: no crossroads or finale cards in free play
                return None
    except Exception:
        _log.warning('world_plot view failed', exc_info=True)
        return None
    st = state_of(cfg)
    en = lang == 'en'
    if adult is None:
        try:
            from services.explicit_mode import is_on_for
            adult = is_on_for(int(telegram_id))
        except Exception:
            adult = False
    card = None
    pend = st.get('pending')
    if pend and int(pend.get('ch') or 0) in sp.nodes:
        ch = int(pend['ch'])
        node = sp.nodes[ch]
        card = {'id': pend['id'], 'kind': 'final' if node.get('final') else 'fork', 'ch': ch,
                'kick': (('Chapter ' if en else 'Глава ') + str(ch) + (' · finale' if en else ' · финал')
                         if node.get('final') else ('Chapter ' if en else 'Глава ') + str(ch) + (' · choice' if en else ' · выбор')),
                'question': node['q'][1 if en else 0],
                'options': options(ch, adult, lang, _owned(cfg), _here(cfg, sp), sp=sp)}
    alb = album(telegram_id, lang, sp.world_id)
    fin = None
    if st.get('ending') and not st.get('fin_seen'):
        fin = final_card(telegram_id, character_id, st, lang, alb, sp=sp)
    return {'ok': True, 'on': True, 'run': run, 'card': card, 'ending': st.get('ending') or '', 'fin': fin,
            'album': alb, 'picks': len([k for k in st['picks']]), 'world': sp.world_id,
            'wname': sp.name[1 if en else 0]}


def album(telegram_id, lang: str = 'ru', world_id: str = WORLD_ID) -> dict:
    """«🏆 Концовки» of one world (V3.116.52: each story world keeps its own album)."""
    sp = _sp(world_id)
    en = lang == 'en'
    got = {}
    try:
        with SessionLocal() as s:
            for r in s.scalars(select(WorldEnding).where(WorldEnding.telegram_id == str(int(telegram_id)),
                                                          WorldEnding.world_id == sp.world_id)).all():
                got[r.ending] = r
    except Exception:
        _log.warning('world_plot album failed', exc_info=True)
    items = []
    for k, e in sp.endings.items():
        r = got.get(k)
        items.append({'key': k, 'emoji': e[0], 'tag': e[2 if en else 1], 'open': bool(r),
                      'title': e[4 if en else 3] if r else e[2 if en else 1] + ' · ???',
                      'art': '/webapp/art/' + e[5] if r else '', 'hint': '' if r else e[7 if en else 6],
                      'epilogue': (r.epilogue or '') if r else ''})
    return {'open': len(got), 'total': len(sp.endings), 'items': items, 'reward': REWARD}


def final_card(telegram_id, character_id: str, st: dict, lang: str = 'ru', alb: dict | None = None,
               *, sp=None) -> dict | None:
    sp = sp or _sp()
    key = st.get('ending') or ''
    if key not in sp.endings:
        return None
    e = sp.endings[key]
    en = lang == 'en'
    text = ''
    try:
        with SessionLocal() as s:
            r = s.scalars(select(WorldEnding).where(WorldEnding.telegram_id == str(int(telegram_id)),
                                                     WorldEnding.world_id == sp.world_id,
                                                     WorldEnding.ending == key)).first()
            text = (r.epilogue or '') if r else ''
    except Exception:
        pass
    if not text or en:
        text = epilogue(st, key, _her(character_id), lang, sp=sp)
    alb = alb or album(telegram_id, lang, sp.world_id)
    return {'key': key, 'emoji': e[0], 'tag': e[2 if en else 1], 'title': e[4 if en else 3], 'art': '/webapp/art/' + e[5],
            'epilogue': text, 'open': alb['open'], 'total': alb['total'], 'reward': int(st.get('reward') or 0)}


def _close(telegram_id, character_id: str, key: str) -> int:
    """The run reached ``key``: the album row (once per ending), the reward (the first time only) and the pinned
    «🏆 Концовка» line in «📖 Память». Returns the peaches paid now."""
    paid = 0
    try:
        from services import my_world, world_story
        w = my_world.get_world(telegram_id, character_id)
        sp = _sp((w or {}).get('world_id'))
        st = _read_state(telegram_id, character_id) or state_of({})
        text = epilogue(st, key, _her(character_id), 'ru', sp=sp)
        new = False
        with SessionLocal() as s:
            r = s.scalars(select(WorldEnding).where(WorldEnding.telegram_id == str(int(telegram_id)),
                                                     WorldEnding.world_id == sp.world_id,
                                                     WorldEnding.ending == key)).first()
            if r is None:
                s.add(WorldEnding(telegram_id=str(int(telegram_id)), world_id=sp.world_id, ending=key,
                                  character_id=character_id, run=max(1, int((w or {}).get('run') or 1)),
                                  title=sp.endings[key][3][:80], epilogue=text[:900]))
                s.commit()
                new = True
        if new and REWARD:
            from services.payments import grant_photo_credits
            if grant_photo_credits(int(telegram_id), REWARD, reason=f'world_end:{sp.world_id}:{key}') > 0:
                paid = REWARD
        world_story.add_event(telegram_id, character_id, w, 'ending',
                              f'{sp.endings[key][1]} · «{sp.endings[key][3]}»', chapter=6)
        if paid:
            def mark(st2, row, cfg):
                st2['reward'] = paid
            _update(telegram_id, character_id, mark)
        my_world.track(telegram_id, 'world_ending', ending=key, first=new, world=sp.world_id)
    except Exception:
        _log.warning('world_plot close failed', exc_info=True)
    return paid


def _read_state(telegram_id, character_id: str) -> dict | None:
    try:
        with SessionLocal() as s:
            row = _row(s, telegram_id, character_id)
            return state_of(_cfg(row)) if row is not None else None
    except Exception:
        return None


def choose(telegram_id, character_id: str, card_id: str, oid: str, *, adult: bool = False, lang: str = 'ru') -> dict:
    """His tap on a way of the crossroads: the weights, the place of the next chapter (its costume opens on the
    first visit), the chapter starts at once; a double tap never applies twice."""
    info: dict = {}

    def fn(st, row, cfg):
        sp = _sp(row.world_id)
        info['sp'] = sp
        pend = st.get('pending')
        if not pend or pend.get('id') != card_id or cfg.get('mode') == 'free':
            return {'ok': False, 'error': 'gone'}
        ch = int(pend.get('ch') or 0)
        o = _opt(ch, oid, sp)
        if not o or (o[7] and not adult):
            return {'ok': False, 'error': 'bad_option'}
        apply_pick(st, ch, oid, sp=sp)
        if o[6]:
            from services import world_risk as _wr
            rs = _wr.state_of(cfg)
            rs['v'] = max(0, min(_wr.CRISIS_AT - 1, int(rs.get('v') or 0) + int(o[6])))
            rs['delta'] = int(o[6])
            cfg['risk'] = rs
        chs = sp.chapters()
        th = [c[0] for c in chs]
        jump = 0
        if ch < len(th) and int(row.msg_count or 0) < th[ch]:
            row.msg_count = th[ch]                 # the next chapter starts right now
            jump = ch + 1
        st['just'] = ('he chose: ' + o[9] + (f' — a new chapter begins: {chs[ch][3]}' if jump else '')
                      + (f' — the story reached its ending «{sp.endings[st["ending"]][4]}»: live this final moment '
                         'with him, tender and full' if st.get('ending') else ''))
        info.update(ch=ch, jump=jump, place=o[3], here=_here(cfg, sp),
                    ending=st.get('ending') or '', mem=o[8], branch=o[4])
        return {'ok': True}
    c = _update(telegram_id, character_id, fn, lock=True)
    if not c or not c.get('ok'):
        return c or {'ok': False, 'error': 'gone'}
    sp = info['sp']
    en = lang == 'en'
    sys_lines: list[str] = []
    unlocked = []
    if info['place'] and info['place'] != info['here']:
        from services import my_world
        w0 = my_world.get_world(telegram_id, character_id)
        had = set((w0 or {}).get('unlocked_outfits') or [])
        my_world.set_location(telegram_id, [character_id], info['place'])
        w1 = my_world.get_world(telegram_id, character_id)
        unlocked = [x for x in ((w1 or {}).get('unlocked_outfits') or []) if x not in had]
    if info['jump']:
        from services.world_story import ROMAN
        n = info['jump']
        chs = sp.chapters()
        sys_lines.append(f'📜 Глава {ROMAN[n - 1]} · «{chs[n - 1][1]}»' if not en
                         else f'📜 Chapter {ROMAN[n - 1]} · «{chs[n - 1][2]}»')
        for nm in sp.chapter_outfits(n, en)[:2]:   # V3.116.52: the Zone's chapter looks join «🌍 Наряды мира»
            sys_lines.append(('👗 New in the world wardrobe: «' + nm + '»') if en else ('👗 В гардеробе мира: «' + nm + '»'))
    for x in unlocked:
        nm = sp.outfit_name(x, en)
        if nm:
            sys_lines.append(('👗 New outfit: «' + nm + '»') if en else ('👗 Открыт наряд «' + nm + '»'))
    try:
        from services import my_world, world_story
        w = my_world.get_world(telegram_id, character_id)
        world_story.add_event(telegram_id, character_id, w, 'choice', info['mem'], chapter=info['ch'])
    except Exception:
        _log.debug('world_plot memory failed', exc_info=True)
    sys_lines.append(('📖 In memory: «' if lang == 'en' else '📖 В памяти: «') + info['mem'] + '»')
    paid = 0
    if info['ending']:
        paid = _close(telegram_id, character_id, info['ending'])
        e = sp.endings[info['ending']]
        sys_lines.append(f'🏆 {"Ending" if lang == "en" else "Концовка"} · {e[2 if lang == "en" else 1]}'
                         + (f' · +{paid} 🍑' if paid else ''))
    out = view(telegram_id, character_id, lang, adult=adult) or {'ok': True}
    opt = _opt(info['ch'], oid, sp)
    out.update(ok=True, picked=oid, sys=sys_lines, jump=info['jump'], unlocked=unlocked,
               say=opt[2] if lang == 'en' else opt[1])
    return out


def seen(telegram_id, character_id: str) -> bool:
    def fn(st, row, cfg):
        st['fin_seen'] = True
        return True
    return bool(_update(telegram_id, character_id, fn))


def replay_config(telegram_id, character_id: str, deja: bool) -> dict | None:
    """The config of run N+1: the outfits stay for good; «Дежавю» keeps a faint echo of the ending she lived."""
    try:
        with SessionLocal() as s:
            row = _row(s, telegram_id, character_id)
            if row is None or not applies({'world_id': row.world_id}):
                return None
            cfg = _cfg(row)
            roles = row.roles or ''
            wid = row.world_id
    except Exception:
        return None
    st = state_of(cfg)
    out = {'unlocked_outfits': [str(x) for x in (cfg.get('unlocked_outfits') or [])][:20], '_roles': roles,
           '_world': wid}
    if deja:
        prev = st.get('ending') or ''
        out['deja'] = {'ending': prev, 'run': max(1, int(cfg.get('run') or 1))}
    return out


# ───────────────────────── what she reads ─────────────────────────

def prompt_line(world: dict | None, st: dict | None) -> str:
    """The plot paragraph of the chat prompt (every story world: «Новый Свет», «Сталкер: Зона»)."""
    if not applies(world):
        return ''
    sp = _sp(world.get('world_id'))
    ENDINGS = sp.endings   # noqa: N806 — the world's own endings below
    st = st or {}
    out = []
    if st.get('note'):
        out.append(f'JUST HAPPENED in the plot: {st["note"]}. Play it in this reply, in her own words.')
    end = st.get('ending_now') or ((world.get('plot') or {}).get('ending') if isinstance(world.get('plot'), dict) else '')
    if st.get('fork'):
        if st.get('final'):
            out.append(f'THE FINALE IS NEAR: {st["fork"]} He decides in the app; she feels the dawn of their story and '
                       'wonders aloud how it should end, never deciding for him.')
        else:
            out.append(f'A CROSSROADS IS NEAR (he decides in the app): {st["fork"]} She brings it up naturally in this '
                       'reply, weighing the ways aloud, and never decides for him.')
    elif end in ENDINGS:
        out.append(f'EPILOGUE: their story reached the ending «{ENDINGS[end][4]}». They live in it now — no more '
                   'crossroads; tender, unhurried, full of what they went through.')
    deja = world.get('deja') if isinstance(world.get('deja'), dict) else None
    if deja and deja.get('ending') in ENDINGS:
        out.append(f'DÉJÀ VU: now and then she vaguely feels she has lived this before — a dream-like flash of '
                   f'«{ENDINGS[deja["ending"]][4]}»; at most a light hint once in a while, never a retelling.')
    return ' '.join(out)

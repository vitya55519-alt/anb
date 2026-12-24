"""V3.116.28: «Озуенный гардероб апокалипсиса» — a themed world sells and shows only its own looks (server side
too, for an old page), a world photo never carries the real-world gift / level garment, an open Mini App reloads
itself after a deploy; and «Муж муж заебал» — with the partner switch off her husband is a rare detail."""
import asyncio
import contextvars
import json
import re
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main  # noqa: F401  (routes load)
from models.app_models import User
from models.waifu_models import Base
from services import custom_character_service as ccs
from services import db
from services import my_world as mw
from services import my_world_wear as ww
from services import npc_partner as npp
from services import seedream_prompt as sp

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
CHAT = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
TG = 7311628
CID = 'milana_01'
LATEX = ('OUTFIT PRIORITY: she wears exactly this garment — a skintight black latex mini dress with a deep neckline, '
         'sheer black stockings and stiletto heels. It replaces any other outfit described for her.')


def _world(wid='zombie'):
    w = mw.WORLDS[wid]
    return {'world_id': wid, 'msg_count': 3, 'setting': w['setting'], 'roles': '', 'memory': '', 'level': 2,
            'locations': list(w['locations']), 'outfits': list(w['outfits']), 'quick_buttons': [],
            'location_key': mw.PLACE_WORLDS[wid][1] if wid in mw.PLACE_WORLDS else '', '_user_key': ('t28', wid),
            'dark': w['dark'], 'historical': w['historical'], 'uid': '', 'worn_outfit': ''}


# ── 1. the photo: no real-world garment line in a world ──────────────────────

def test_scrub_modern_drops_outfit_priority_and_keeps_the_rest():
    text = 'FACE: her own face.\n' + LATEX + '\nBODY IDENTITY: curvy.'
    out = ww.scrub_modern(text, keep_outfit=True)
    assert 'OUTFIT PRIORITY' not in out and 'latex' not in out
    assert 'FACE: her own face.' in out and 'BODY IDENTITY: curvy.' in out
    assert 'OUTFIT PRIORITY:' in sp.TRYON_DROP


def test_world_photo_prompt_has_only_the_world_outfit():
    prompt = ('A photo of her.\nSCENE: a cafe.\n' + LATEX + '\nWARDROBE: a red dress.\n'
              'CAMERA/POSE: full-body photo.\nAvoid: blur.')

    def go():
        mw.WORLD_CTX.set(_world('zombie'))
        return sp.finalize(prompt)
    out = contextvars.copy_context().run(go)
    assert 'latex' not in out and 'OUTFIT PRIORITY' not in out
    assert 'OUTFIT (fits this world): ' in out and 'WORLD PLACE' in out

    def tryon():
        mw.WORLD_CTX.set(_world('zombie'))
        mw.OVERRIDE.set({'outfit': 'a skin-tight dark bodysuit with the zipper open to the sternum'})
        return sp.finalize(prompt)
    out2 = contextvars.copy_context().run(tryon)
    assert 'WARDROBE TRY-ON' in out2 and 'bodysuit' in out2 and 'latex' not in out2


def test_gift_garment_stays_home_in_a_world_but_jewellery_comes(monkeypatch):
    from services import gift_shop_service
    from services import photo_service as ps
    from services.db import init_db
    from services.user_service import ensure_user
    init_db()
    ensure_user(TG)
    monkeypatch.setattr(gift_shop_service, 'photo_overrides', lambda *a, **k: {
        'clothing': 'a skintight black latex mini dress', 'accessory': 'a pearl necklace', 'underwear': 'red lace'})
    monkeypatch.setattr(ps.spicy_confidence, 'current_level', lambda *a, **k: 0)
    monkeypatch.setattr(ps, '_world_active', lambda: True)
    req = ps._resolve_request(TG, ps.PhotoRequest(scene='selfie'), character_id='anna_01')
    assert not req.gift_outfit and 'latex' not in (req.clothing or '')
    assert 'pearl necklace' in (req.accessory or '')
    monkeypatch.setattr(ps, '_world_active', lambda: False)
    home = ps._resolve_request(TG, ps.PhotoRequest(scene='selfie'), character_id='anna_01')
    assert home.gift_outfit and 'latex' in home.clothing


# ── 2. the shop: modern catalog closed in a themed world (server side) ───────

@pytest.fixture
def env(monkeypatch):
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    original = db.SessionLocal
    from services import wardrobe180, wardrobe_service  # noqa: F401
    for name, module in list(sys.modules.items()):
        if name.startswith('services.') and getattr(module, 'SessionLocal', None) is original:
            monkeypatch.setattr(module, 'SessionLocal', sessions)
    for module in (wardrobe180, wardrobe_service, mw):
        monkeypatch.setattr(module, 'SessionLocal', sessions)
    monkeypatch.setattr(db, 'SessionLocal', sessions)
    with sessions() as s:
        s.add(User(telegram_id=str(TG), photo_credits=1000, bonus_peaches=5000))
        s.commit()
    return sessions


def _paid(sessions):
    with sessions() as s:
        return int(s.scalar(select(User.photo_credits).where(User.telegram_id == str(TG))) or 0)


def test_modern_closed_only_in_themed_worlds():
    from services import wardrobe180 as W
    assert W.modern_closed({'world_id': 'zombie'}) and W.modern_closed({'world_id': 'medieval'})
    assert W.modern_closed({'world_id': 'island'}) and W.modern_closed({'world_id': 'stalker'})
    for wid in ('invisible', 'wrong_number', 'closet', 'lottery', 'no_rules', 'default', ''):
        assert not W.modern_closed({'world_id': wid}), wid
    assert not W.modern_closed(None)


def test_wardrobe_view_in_zombie_world_has_no_modern_items(env):
    from services import wardrobe180 as W
    v = W.wardrobe_view(TG, CID, _world('zombie'), paid=1000)
    assert v['world_only'] is True
    assert [t['key'] for t in v['tabs']] == ['base', 'lingerie', 'shop', 'world', 'nat']   # old pages index tabs[3]
    for t in v['tabs'][:3] + v['tabs'][4:]:   # V3.116.75: national costumes are modern-day clothes too
        assert t['items'] == [] and 'Наряды мира' in t['hint']
    city = W.wardrobe_view(TG, CID, _world('invisible'), paid=1000)
    assert not city['world_only'] and len(city['tabs'][0]['items']) == 45
    home = W.wardrobe_view(TG, CID, None, paid=1000)
    assert not home['world_only'] and len(home['tabs'][2]['items']) == 45


def test_buy_modern_in_zombie_world_is_refused_and_free(env):
    from services import wardrobe180 as W
    res = W.buy(TG, CID, 'shop_17', world=_world('zombie'))
    assert res['status'] == 'world_only' and res['http'] == 409 and 'Наряды мира' in res['message']
    assert _paid(env) == 1000
    assert W.buy(TG, CID, 'base_16', world=_world('zombie'))['status'] == 'world_only'
    ok = W.buy(TG, CID, 'shop_17', world=_world('invisible'))
    assert ok['status'] == 'bought' and _paid(env) < 1000
    assert W.buy(TG, CID, 'shop_05')['status'] == 'bought'   # at home as before


def test_buy_route_passes_the_world_and_page_shows_the_message():
    fn = MAIN[MAIN.index('async def _webapp_api_wardrobe2_buy('):MAIN.index('async def _webapp_api_wardrobe2_equip(')]
    assert 'world=my_world.get_world(' in fn
    assert "if (!j.ok) { toast(j.message || L.reply_err); return; }" in HTML
    assert "if (!j.ok) { toast(j.message || L.reply_err); shopRender(true); return; }" in HTML
    assert 'SHOP_W2.world_only' in HTML


# ── 3. a stale Mini App reloads itself ──────────────────────────────────────

def test_page_build_is_written_in_and_served():
    main._WEBAPP_PAGE_CACHE.clear()
    cached = main._webapp_page_cached()
    raw, build = cached[2], cached[5]
    assert re.fullmatch(r'[0-9a-f]{12}', build)
    assert b'__AMURA_BUILD__' not in raw and ("const PAGE_BUILD = '" + build + "'").encode() in raw
    from aiohttp.test_utils import make_mocked_request
    resp = asyncio.run(main._webapp_build(make_mocked_request('GET', '/webapp/api/build')))
    assert json.loads(resp.body) == {'ok': True, 'build': build}
    assert resp.headers['Cache-Control'] == 'no-store'
    assert "app.router.add_get('/webapp/api/build', _webapp_build)" in MAIN


def test_page_checks_its_build_and_reloads():
    assert "const PAGE_BUILD = '__AMURA_BUILD__';" in HTML
    assert "fetch('/webapp/api/build', { cache: 'no-store' })" in HTML
    assert 'location.reload()' in HTML and 'Обновляю приложение…' in HTML
    cap = HTML[HTML.index('function openCapSheet(tab, from) {'):][:300]
    assert 'if (reloadIfStale()) return;' in cap and 'checkBuild();' in cap
    assert "getElementById('chatText')" in HTML[HTML.index('function reloadIfStale()'):][:300]


# ── 4. «Муж муж заебал» ──────────────────────────────────────────────────────

ZH1 = ('Опускаюсь ниже, губами по одному, потом по второму, не спешу, дразню. Взгляд поднимаю к тебе, не отпускаю. '
       'Только тише, милый… Олег в гостиной канал щёлкает, слышишь? Если он войдёт и увидит эту картину, сам будешь '
       'объясняться 🔥')
ZH2 = ('ммм, слушаюсь… 😜 Опускаюсь ещё ниже, губами медленно, по очереди, и не даю тебе привыкнуть. Глаза поднимаю к '
       'тебе, смотрю в упор. Чувствуешь, как я умею ждать? Олег в гостиной пультом щёлкает, а я тут… и от этого '
       'только горячее 💋 Только не дёргайся, милый, а то всё испортишь')


def test_mention_rx_finds_him_in_every_form_but_not_other_men():
    rx = npp.mention_rx('mar_married', 'boring_marriage', 'Олег')
    for t in ('Олег в гостиной', 'боюсь Олега', 'скажу Олегу', 'с Олегом', 'муж дома', 'с мужем', 'мужу не говори'):
        assert npp.mentions(t, rx), t
    for t in ('ты настоящий мужчина', 'мужик на соседней лавке', 'Олеся пришла', 'привет, милый'):
        assert not npp.mentions(t, rx), t
    assert npp.mention_rx('mar_single', None, 'Олег') is None
    bf = npp.mention_rx('mar_boyfriend', None, 'Илья')
    assert npp.mentions('Ильи нет дома', bf) and npp.mentions('мой парень спит', bf)
    assert npp.recent_mentions(['привет', ZH1, ZH2], rx, 3) == 2 and npp.recent_mentions([ZH1, 'ок'], rx, 1) == 0


def test_drop_mentions_cuts_his_sentence_and_keeps_her_reply():
    rx = npp.mention_rx('mar_married', None, 'Олег')
    out = npp.drop_mentions(ZH2, rx)
    assert 'Олег' not in out and 'Опускаюсь ещё ниже' in out and 'Только не дёргайся' in out
    assert npp.drop_mentions('Олег дома.', rx) == 'Олег дома.'          # nothing would be left
    npc = 'Олег дома. [NPC: Муж] Ты где? [/NPC]'
    assert npp.drop_mentions(npc, rx) == npc                              # his own line stays
    assert npp.drop_mentions('Иди ко мне, милый, я соскучилась.', rx) == 'Иди ко мне, милый, я соскучилась.'


def test_prompts_ask_for_a_rare_husband():
    note = npp.rare_note('mar_married', 'boring_marriage', 'Олег')
    assert '«Муж» (Олег)' in note and 'ни слова о нём' in note
    off = npp.prompt_block('mar_married', 'boring_marriage', False, 'secret')
    assert 'RARELY' in off and 'two replies in a row' in off and 'the risk is felt' not in off
    on = npp.prompt_block('mar_married', 'boring_marriage', True, 'secret')
    assert 'Every 2–4 messages' in on                                      # the switch on keeps his rhythm
    for st in ('mar_married', 'mar_boyfriend'):
        line = ccs.relationship_line(st, 'zhanna_01')
        assert 'почти в каждом втором' not in line and 'раз в 6–8' in line and 'два сообщения подряд' in line
    src = (ROOT / 'services' / 'deepseek_prompt.py').read_text(encoding='utf-8')
    assert 'a husband or boyfriend is a RARE detail' in src and 'is felt (where he is, the risk' not in src


def test_chat_turn_guards_the_husband():
    assert "_npr.rare_note(_prs['status'], _prs['sub'], _prn)" in CHAT
    assert '_npr.drop_mentions(answer, _pr_rx)' in CHAT
    assert "taboo=(novel_marital or '') in _taboo_st and _pr_asked" in CHAT
    i_note = CHAT.index('_npr.rare_note(')
    assert CHAT.index('_pr_rx, _pr_asked, _pr_prev = None, False, 0') < i_note < CHAT.index('_mms.set_turn(_mms_mode')


# ── «Без цензуры» swears (owner: «где маты, нецензурная брань?») ───────────

def test_hot_mode_asks_for_russian_mat_and_dirty_words():
    from services import deepseek_prompt as dsp, deepseek_style as ds, romance_bounds as rb
    mat = re.compile(r'бля|пизд|охуе|ебать|сука', re.I)
    assert 'МАТ ОБЯЗАТЕЛЕН' in ds.MODE_NOTE['hot'] and mat.search(ds.MODE_NOTE['hot'])
    assert 'МАТ И ГРЯЗНЫЕ СЛОВА' in dsp.RULES_HOT and 'член' in dsp.RULES_HOT
    for arch, modes in ds.EXAMPLES.items():
        assert any(mat.search(she) for _, she, _ in modes['hot']), arch      # every voice swears in bed
        # V3.116.29 (owner: «мат на эмоциях», «анатомию секса»): «Романтика» swears only on emotion, no porn slang
        assert not any(rb.crude_hit(she) for _, she, _ in modes['romance']), arch
    assert sum(1 for modes in ds.EXAMPLES.values() for _, she, _ in modes['romance'] if mat.search(she)) >= 3
    assert 'без грубого мата' not in ds.MANNER['gentle'][1]['hot']
    assert 'член' in ds.MODE_NOTE['romance'] and 'бля' in ds.MODE_NOTE['romance']


# ── figure effects are visible (owner: «эффекта нет, что больше стали», «губы тоже») ──

ZH_PROMPT = ('PHOTO IDENTITY: Zhanna. BODY IDENTITY: an enormous bust (Russian size 6, F cup), a big round butt.\n'
             'POSE: kneeling upright on the bed, hands on her thighs.\n'
             'BUST LOCK: her bust is exactly F cup — huge heavy round breasts. The same size and shape as in every '
             'other photo of her: not bigger, not smaller. Clothing, bra cut, pose, hands or camera angle never change '
             'it — no push-up or padding effect, no squeezed or enlarged look; if a reference image shows another '
             'size, ignore it. BUTT LOCK: her butt is big — the same wow shape in every photo where her hips or butt '
             'are visible, never flat.\n'
             'Avoid identity drift.\n'
             'FACE LOCK: exactly the same face as reference image 1 (same eyes, nose, lips, jaw, brows and skin tone).\n'
             'Avoid: blur, F cup')


def test_body_change_unlocks_the_old_figure_and_names_the_bigger_cup():
    from services import body_fx as B
    fx = {'steps': {'bust': 1, 'butt': 2, 'lips': 2}, 'extra': [], 'worn_parts': set()}
    out, neg = B.apply_prompt(ZH_PROMPT, fx)
    assert 'G cup' in out and 'exactly F cup' not in out and 'size 7, G cup' in out   # V3.116.35: RU size follows
    assert 'not bigger, not smaller' not in out and 'no squeezed or enlarged look' not in out
    assert 'same wow shape' not in out and 'bigger and rounder than in the reference images' in out
    assert 'same eyes, nose, jaw' in out and 'only the lips are fuller' in out
    assert out.split('\n')[-1] == 'Avoid: blur, F cup'                       # the negative list is not rewritten
    assert 'BIGGER than in the reference images' in out and 'FULLER than in the reference images' in out
    assert 'balloon' not in neg and 'duck lips' not in neg and 'inflated' not in neg
    assert 'exaggerated' not in B.NATURAL_LINE and 'clearly visible' in B.NATURAL_LINE


def test_body_change_leaves_untouched_parts_locked():
    from services import body_fx as B
    out, _ = B.apply_prompt(ZH_PROMPT, {'steps': {'waist': 1}, 'extra': [], 'worn_parts': set()})
    assert 'exactly F cup' in out and 'not bigger, not smaller' in out and 'same eyes, nose, lips' in out
    assert 'NARROWER than in the reference images' in out


def test_body_change_is_never_trimmed():
    from services import private_photo_service as pps, body_fx as B
    assert 'BODY CHANGE (' in pps._SPICY_NEVER_TRIM
    line = B.photo_line({'steps': {'bust': 2, 'lips': 1}, 'extra': []})
    filler = ' '.join(f'Filler sentence {i} keeps the prompt long.' for i in range(400))
    fitted = pps._fit_spicy_prompt('\n'.join(['MOOD: warm. ' + filler, line]))
    assert line in fitted


# ── three arms (owner: «убери уже 3 руки») ─────────────────────────────────

def test_a_pose_with_both_hands_gets_no_extra_free_hand():
    from services import seedream_prompt as sp, photo_service as ps
    busy = sp.finalize('Photo of her.\nPOSE: kneeling on the bed, arms pressing her breasts together.\nFACE LOCK: x.')
    assert sp.HANDS_POSE_LINE in busy and 'the free hand rests' not in busy
    free = sp.finalize('Photo of her.\nPOSE: standing by the window, looking out.\nFACE LOCK: x.')
    assert sp.HANDS_LINE in free
    own = sp.finalize('Photo of her.\n' + ps.HANDS_RULE + '\nPOSE: standing.')
    assert own.count('\nHANDS:') + own.startswith('HANDS:') == 1               # one hands rule, not two
    assert 'State both hands: the left hand rests' not in ps.ANATOMY_RULE
    assert 'only what the POSE line says' in ps.ANATOMY_RULE


def test_private_frame_face_adds_no_hand_gesture():
    from services import private_photo_service as pps
    assert not any('finger' in (m.get('prompt') or '') for m in pps.MOODS if isinstance(m, dict))
    assert 'expression_description(hand_free_key(face_key), "she")' in (ROOT / 'services' / 'private_photo_service.py').read_text(encoding='utf-8')


def test_stale_page_reloads_once_per_build():
    html = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    assert "sessionStorage.getItem('amura_reload_for') === STALE_BUILD" in html
    assert "STALE = true; STALE_BUILD = String(j.build);" in html

"""V3.116.17: worlds hotfix — gender guard, world photo without her room, places in every world, anti-repeat,
«💆 Массаж» / «📸 Фото отсюда» chips and a hot moment already in the first chapter."""
import contextvars
import pathlib

from services import live_psyche, my_world as mw, my_world_wear as ww, photo_service as ps, world_places as wp
from services.photo_service import PhotoRequest
from services.text_sanitizer import fix_her_anatomy

ROOT = pathlib.Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
CHAT = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
HOME = 'wedding ring on her finger; her room: a cozy bedroom with fairy lights; wearing his shirt'


# ── (1) gender guard ──
def test_her_lines_never_give_her_a_cock():
    t, n = fix_her_anatomy('Мой член уже твёрдый, а у меня встал от тебя ещё в таверне.')
    assert n == 2 and 'мой член' not in t.lower() and 'твой член' in t.lower() and 'у тебя встал' in t
    t, n = fix_her_anatomy('Сожми мой член рукой 😈')
    assert n == 1 and t.startswith('Сожми твой член')


def test_gender_guard_leaves_idioms_and_npc_lines_alone():
    t, n = fix_her_anatomy('У меня встал ком в горле, когда ты ушёл.')
    assert n == 0 and 'ком в горле' in t
    src = 'Я дрожу.\n[NPC: Муж] Мой член тебе не игрушка.\nТише...'
    t, n = fix_her_anatomy(src)
    assert n == 0 and t == src
    assert fix_her_anatomy('') == ('', 0)


def test_gender_guard_wired_into_chat_and_prompt():
    assert "gender guard user=%s character=%s swaps=%d" in CHAT
    assert 'if not foreign and not _as_girl:' in CHAT
    from services import deepseek_prompt
    src = pathlib.Path(deepseek_prompt.__file__).read_text(encoding='utf-8')
    assert 'YOU ARE A WOMAN' in src and 'never «мой член»' in src


def test_arli_route_diversifies_emoji_too():
    assert CHAT.count('diversify_emoji(answer, [m.content for m in history if m.role == \'assistant\'][-4:])') >= 2


# ── (3) anti-repeat ──
def test_repeat_note_catches_pet_names_phrases_and_tail_emoji():
    prev = ['Ох, мой корсар, ты пахнешь ромом и солью, как открытом море ночью 😈🔥',
            'Иди ко мне, мой корсар... ромом и солью пахнут твои губы, а в открытом море так тихо 😈🔥',
            'Мой корсар, я скучала. Ты снова пахнешь ромом и солью и открытом море 😈🔥']
    note = live_psyche.repeat_note(prev)
    assert '«мой корсар»' in note
    assert 'ромом и солью' in note and 'открытом море' in note
    assert '😈🔥' in note


def test_repeat_note_quiet_on_fresh_replies():
    assert live_psyche.repeat_note([]) == ''
    note = live_psyche.repeat_note(['Привет, как день?', 'Я готовлю ужин, заходи.', 'Смотри, дождь пошёл.'])
    assert 'корсар' not in note and '😈' not in note


# ── (2) barrel bug: a world scene photo never gets her room / ring ──
def _prompt(wid, *, override=None, private=False, key='', story=HOME):
    def run():
        mw.WORLD_CTX.set({'world_id': wid, 'setting': mw.WORLDS[wid]['setting'], 'level': 4, 'locations': [],
                          'location_key': key, 'msg_count': 30})
        if override:
            mw.OVERRIDE.set({'location': override})
        if private:
            mw.PRIVATE_SCENE.set(True)
        r = PhotoRequest(scene='personal' if private else 'selfie', story_detail=story)
        out = ps._build_prompt(r, 0, seedream=True, relationship_level=4, character_id='dilara_01')
        return str(out[0] if isinstance(out, tuple) else out)
    return contextvars.copy_context().run(run)


def test_zombie_barrel_private_frame_has_no_home_bits():
    hit = next(s for s in ww.SCENES['zombie'] if s[0] == 'w_barrel')
    p = _prompt('zombie', override=hit[5], private=True, key='zb_barricade')
    low = p.lower()
    assert p.strip().startswith('WORLD PLACE')
    for bad in ('her room', 'wedding ring', 'natural bedroom setting', 'his shirt', 'fairy lights'):
        assert bad not in low, bad


def test_world_active_flag():
    assert contextvars.copy_context().run(ps._world_active) is False

    def run():
        mw.WORLD_CTX.set({'world_id': 'pirates'})
        return ps._world_active()
    assert contextvars.copy_context().run(run) is True


def test_scrub_home_rewrites_framing_and_light():
    src = ('WORLD PLACE: a cave\nSTORY DETAIL: her room: posters; a red scarf. Keep it small and natural.\n'
           'PRIVATE SCENE FRAMING: intimate, natural bedroom setting, realistic indoor lighting')
    out = mw.scrub_home(src)
    assert 'her room' not in out and 'a red scarf' in out
    assert 'set in the WORLD PLACE above' in out and 'the natural light of the WORLD PLACE' in out
    assert 'STORY DETAIL' not in mw.scrub_home('STORY DETAIL: wedding ring on her finger. Keep it small.')


# ── (6) scene QA: every world scene and place builds a clean world prompt ──
def test_every_world_scene_prompt_is_clean():
    bad = []
    for wid, scenes in ww.SCENES.items():
        if wid not in mw.WORLDS:
            continue
        key = mw.PLACE_WORLDS.get(wid, ({}, ''))[1]
        for sc in scenes:
            p = _prompt(wid, override=sc[5], private=sc[4], key=key)
            low = p.lower()
            if 'WORLD PLACE' not in p or any(b in low for b in ('her room', 'wedding ring', 'natural bedroom setting')):
                bad.append((wid, sc[0]))
    assert not bad, bad


def test_every_saved_place_is_the_photo_background():
    for wid, places in wp.PLACES.items():
        for key, v in places.items():
            p = _prompt(wid, key=key, story='her room: a cozy bedroom')
            assert p.strip().startswith('WORLD PLACE'), (wid, key)
            assert v[2][:40] in p and 'her room' not in p.lower(), (wid, key)


# ── (4) places in every world ──
def test_places_cover_seven_worlds_with_unique_keys():
    assert set(wp.PLACES) == {'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'zombie', 'japan', 'ottoman',
                              'stalker', 'arctic', 'heatwave',   # V3.116.24: +3 worlds, 8 places each
                              'island', 'pompeii', 'invisible', 'wrong_number', 'closet', 'lottery', 'no_rules',
                              'goblins', 'virus', 'life', 'victorian', 'vikings'}   # V3.116.42: two admin-only worlds, V3.116.44: +💍, V3.116.79: +🎩 🛶
    keys = [k for places in wp.PLACES.values() for k in places]
    assert len(keys) == len(set(keys)) == 44 + 24 + 56 + 16 + 8 + 2 + 16   # V3.116.26: +7 worlds, V3.116.42: +2, V3.116.44: +1, 8 places each; V3.116.52: «Сталкер» +2 (Депо, Сердце Зоны)
    assert not set(keys) & set(mw.MEDIEVAL_LOCATION_BACKGROUNDS)
    for wid, places in wp.PLACES.items():
        assert len(places) >= 6 and mw.PLACE_WORLDS[wid][1] == wp.DEFAULT[wid] == next(iter(places))
        assert all(mw.is_place_key(k) for k in places)
    assert {'zb_gas', 'pr_island', 'jp_onsen', 'ot_terrace'} <= mw.OUTDOOR_LOCATIONS


def test_place_chips_prompt_and_outdoor_negative():
    for wid, places in wp.PLACES.items():
        key = list(places)[1]
        w = {'world_id': wid, 'setting': mw.WORLDS[wid]['setting'], 'location_key': key, 'level': 3, 'locations': []}
        btns = mw.location_buttons(w, 'ru')
        assert [b['key'] for b in btns] == list(places) and [b['key'] for b in btns if b['active']] == [key]
        assert 'CURRENT PLACE' in mw.prompt_block(w) and wp.STORY[key] in mw.prompt_block(w)

        def tags():
            mw.PRIVATE_SCENE.set(False)
            return mw.photo_tags(w)
        pos, neg = contextvars.copy_context().run(tags)
        assert 'LOCATION: ' + places[key][2] in pos
        assert (wp.OUTDOOR_NEGATIVE in neg) == (key in wp.OUTDOOR)


def test_place_is_saved_per_pair_in_a_new_world():
    tg = 99011717
    assert mw.set_world(tg, ['p_01', 'p_02'], 'pirates')
    assert mw.get_world(tg, 'p_01')['location_key'] == 'pr_cabin'
    assert mw.set_location(tg, ['p_01', 'p_02'], 'pr_lagoon')
    for cid in ('p_01', 'p_02'):
        assert mw.get_world(tg, cid)['location_key'] == 'pr_lagoon'
    assert not mw.set_location(tg, ['p_01'], 'zb_gas')   # a key of another world
    assert mw.get_world(tg, 'p_01')['location_key'] == 'pr_lagoon'


# ── (5) massage, photo from here, hot first chapter ──
def test_world_actions_in_every_world():
    assert wp.world_actions(None) == [] and wp.world_actions({'world_id': 'default'}) == []
    for wid in mw.WORLDS:
        if wid == 'default':
            continue
        acts = wp.world_actions({'world_id': wid}, 'ru')
        assert [a['id'] for a in acts] == ['massage', 'photo_here']
        assert acts[0]['label'] == '💆 Массаж' and 'массаж' in acts[0]['text'].lower()
        assert 'massage' in wp.world_actions({'world_id': wid}, 'en')[0]['text'].lower()
        assert acts[1]['label'] == '📸 Фото отсюда'
    assert wp.world_actions({'world_id': 'ottoman'}, 'en')[0]['text'].startswith('Lie down on the warm marble')


def test_hot_moment_in_the_first_chapter_only():
    for wid in ('zombie', 'ottoman', 'custom', 'medieval', 'new_world_colonies'):
        w = {'world_id': wid, 'setting': mw.WORLDS[wid]['setting'], 'level': 3, 'msg_count': 2, 'locations': ['a beach'],
             'quick_buttons': []}
        assert 'FIRST CHAPTER HEAT' in mw.prompt_block(w) and 'FIRST CHAPTER HEAT' in mw.top_block(w)
        assert 'content rules' in wp.hot_start_line(w)
        w['msg_count'] = wp.HOT_START_MSGS
        assert 'FIRST CHAPTER HEAT' not in mw.prompt_block(w)
    assert wp.hot_start_line({'world_id': 'default'}) == ''


def test_actions_reach_the_app():
    assert "'actions': world_places.world_actions(w, lang)," in MAIN
    assert "data-wa=" in HTML and "a.id === 'photo_here'" in HTML and "requestMedia('photo', 'selfie', {})" in HTML

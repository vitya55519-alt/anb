import asyncio
import json
import pathlib

from services import my_world, my_world_wear, personality_override as po

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_every_world_has_8_plus_scenes_with_both_blocks():
    for wid in ('medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'zombie', 'japan'):
        items = my_world_wear.scene_items({'world_id': wid})
        assert len(items) >= 8, wid
        assert any(i['private'] for i in items) and any(not i['private'] for i in items), wid
        assert len({i['id'] for i in items}) == len(items)
    assert len(my_world_wear.scene_items({'world_id': 'medieval'})) == 20   # V3.116.3: +10


def test_custom_world_scenes_come_from_minimax_config():
    cfg = my_world.parse_custom_config(json.dumps({
        'custom_locations_en': ['a', 'b', 'c', 'd', 'e', 'f', 'g'],
        'custom_scenes': [{'label': '🏰 Зал', 'prompt': 'hall', 'private': False},
                          {'label': '🛏 Покои', 'prompt': 'bedchamber', 'private': True}]}))
    assert len(cfg['custom_locations_en']) == 7 and len(cfg['custom_scenes']) == 2
    items = my_world_wear.scene_items({'world_id': 'custom', 'custom_scenes': cfg['custom_scenes'], 'locations': []})
    assert [i['private'] for i in items] == [False, True]


def test_medieval_wardrobe_is_revealing_and_negative_blocks_modern():
    items = my_world_wear.wardrobe_items({'world_id': 'medieval'})
    assert len(items) >= 8
    for it in items:
        txt = it['prompt'].lower()
        assert 'cleavage' in txt or 'neckline' in txt
        assert 'no coat' in txt and 'no bag' in txt
    allp = ' '.join(i['prompt'] for i in items).lower()
    assert 'corset' in allp and 'revealing' in allp
    for w in ('handbag', 'modern coat', 'modest closed dress', 'high neckline', 'trench coat'):
        assert w in my_world.ANTI_MODERN_NEGATIVE


def test_admin_personality_permissions_priority_and_reset(monkeypatch):
    import config
    import main
    from services import webapp_service
    admin, user = 775601, 775602
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {admin})
    state = {'id': user}
    monkeypatch.setattr(webapp_service, 'validate_init_data', lambda s: {'x': 1})
    monkeypatch.setattr(webapp_service, 'init_data_user', lambda p: {'id': state['id'], 'first_name': 'U'})

    class Req:
        query = {'init_data': 'x', 'character_id': 'lexi_01'}
        method = 'GET'

        def __init__(self, body=None, method='GET'):
            self._b, self.method = body, method

        async def json(self):
            return self._b

    run = lambda r: asyncio.run(main._webapp_api_admin_personality(r))
    assert run(Req()).status == 403
    assert run(Req({'character_id': 'lexi_01', 'scope': 'global', 'text': 'hacked'}, 'POST')).status == 403
    assert po.resolve('lexi_01', user) == {}
    state['id'] = admin
    assert run(Req()).status == 200
    r = run(Req({'character_id': 'lexi_01', 'scope': 'global', 'text': 'GLOBAL cheeky voice'}, 'POST'))
    assert r.status == 200
    r = run(Req({'character_id': 'lexi_01', 'scope': 'admin_only', 'text': 'ADMIN test voice'}, 'POST'))
    assert json.loads(r.body)['active_scope'] == 'admin_only'
    # priority: admin sees admin_only, everyone else sees global
    assert po.resolve('lexi_01', admin)['text'] == 'ADMIN test voice'
    assert po.resolve('lexi_01', user)['text'] == 'GLOBAL cheeky voice'
    blk = po.block_for('lexi_01', admin)
    assert 'CHARACTER PERSONALITY (HIGHEST PRIORITY)' in blk and 'ADMIN test voice' in blk
    assert 'both solo and Duo, both Romance and Uncensored' in blk
    assert 'ADMIN test voice' not in po.block_for('lexi_01', user)
    # reset returns the default
    run(Req({'character_id': 'lexi_01', 'scope': 'admin_only', 'action': 'reset'}, 'POST'))
    assert po.resolve('lexi_01', admin)['text'] == 'GLOBAL cheeky voice'
    run(Req({'character_id': 'lexi_01', 'scope': 'global', 'action': 'reset'}, 'POST'))
    assert po.resolve('lexi_01', admin) == {} and po.block_for('lexi_01', admin) == ''


def test_chat_service_applies_override_at_every_prompt_site():
    src = (ROOT / 'services/chat_service.py').read_text()
    assert src.count('system += _personality_block(user_id, character_id)') == src.count('= _build_prompt_for(user_id, character_id)(')
    html = (ROOT / 'webapp/index.html').read_text()
    assert 'Админ: изменить характер' in html and '/webapp/api/admin/personality' in html

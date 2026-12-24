"""V3.116.10: modes + 10-message 18+ test drive, compact heroine card (2×2 tiles, role / stories / intimacy sheets),
«🧠 Что она помнит» API, story memory ≤800 chars, HARD SAFETY BOUNDARY, «Роль · 100 🍑»."""
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
CHAT = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')


@pytest.fixture()
def user(monkeypatch):
    from services.db import init_db, SessionLocal
    from models.app_models import User
    import config
    init_db()
    monkeypatch.setattr(config, 'UNCENSORED_UNLOCK_ENABLED', True)
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', set())
    from services import access_service
    monkeypatch.setattr(access_service, 'is_premium', lambda tid: False)
    tid = 7700116
    with SessionLocal() as s:
        u = s.query(User).filter_by(telegram_id=str(tid)).first()
        if u is None:
            u = User(telegram_id=str(tid), name='T')
            s.add(u)
        u.spicy_mode, u.uncensored_trial_used, u.uncensored_unlocked_at = True, 0, None
        s.commit()
    return tid


def _row(tid):
    from services.db import SessionLocal
    from models.app_models import User
    with SessionLocal() as s:
        return s.query(User).filter_by(telegram_id=str(tid)).first()


def test_trial_counts_to_ten_then_paywall(user):
    from services import uncensored_unlock as uu, explicit_mode
    assert explicit_mode.is_on(_row(user))            # the test drive counts as the mode being on
    assert not uu.trial_over_for(user)
    for i in range(1, 11):
        assert uu.note_trial(user) == i
    assert uu.note_trial(user) == 0                    # capped at 10
    assert _row(user).uncensored_trial_used == 10
    assert not explicit_mode.is_on(_row(user))        # no silent free 18+ after 10
    assert uu.trial_over_for(user)
    p = uu.trial_over_payload()
    assert p['error'] == 'trial_over' and p['trial_used'] == 10
    assert p['card']['title'] == 'Тест-драйв 18+ закончился (10/10) 🔥'
    assert p['card']['unlock'].startswith('🔥 Открыть Без цензуры — ') and p['card']['premium'] == '👑 Оформить Premium'
    assert p['card']['romance'] == '💬 Вернуться в Романтику и Поддержку'
    assert 'Сюжет и память сохранены' in p['card']['text']


def test_paid_user_never_counts(user, monkeypatch):
    from services import uncensored_unlock as uu
    monkeypatch.setattr(uu, 'entitled_for', lambda tid: True)
    assert uu.note_trial(user) == 0
    assert _row(user).uncensored_trial_used == 0


def test_server_wiring():
    assert MAIN.count('_uu_t.trial_over_for') == 2 and 'trial_over_payload()' in MAIN
    assert 'uncensored_unlock.trial_left(user) <= 0' in MAIN
    assert 'note_trial(user_id)' in CHAT and 'if _unc_on and not caller_scene:' in CHAT
    from models.app_models import User
    assert 'uncensored_trial_used' in User.__table__.columns


def test_hard_safety_boundary_in_uncensored_prompt():
    from services import uncensored_unlock as uu
    b = uu.prompt_block('Анна')
    assert '[HARD SAFETY BOUNDARY]' in b and '25 or older' in b and 'stepmother is not a blood relative' in b
    assert '[HARD SAFETY BOUNDARY]' in uu.prompt_block('Анна', admin=True)


def test_story_memory_800_chars_keeps_now_line():
    from services import scene_memory as sm
    assert sm.MAX_CHARS == 800 and sm.UPDATE_EVERY == 8 and '800 символов' in sm.SUMMARY_PROMPT
    text = '\n'.join(f'- факт номер {i} ' + 'слово ' * 12 for i in range(40)) + '\n- Сейчас: они на кухне'
    out = sm.clip_chars(text)
    assert len(out) <= 800 and out.endswith('- Сейчас: они на кухне')


def test_memory_panel_items_add_delete():
    from services.db import init_db, SessionLocal
    from services import memory_panel as mp, scene_memory
    from models.app_models import SceneMemory
    init_db()
    uid, cid = 91116, 'anna'
    with SessionLocal() as s:
        s.add(SceneMemory(user_id=uid, character_id=cid, summary='- Он пилот\n- Они ездили на море\n- Сейчас: ужин'))
        s.commit()
    it = mp.add_fact(uid, cid, 'Меня зовут Виктор, люблю горы')
    assert isinstance(it, dict) and it['id'].startswith('u') and it['kind'] == 'user'
    assert mp.add_fact(uid, cid, ' ') == 'empty'
    assert mp.add_fact(uid, cid, 'мне 16 лет') == 'unsafe'
    items = mp.items(uid, cid)
    assert items[0]['text'] == 'Меня зовут Виктор, люблю горы' and len(items) <= 8
    assert [i['text'] for i in items if i['kind'] == 'story'] == ['Он пилот', 'Они ездили на море', 'Сейчас: ужин']
    assert mp.delete_item(uid, cid, 's1')
    assert scene_memory.get(uid, cid) == '- Он пилот\n- Сейчас: ужин'
    assert mp.delete_item(uid, cid, it['id'])
    assert not mp.delete_item(uid + 1, cid, 'u1')      # someone else's row is never touched
    assert all(i['kind'] == 'story' for i in mp.items(uid, cid))


def test_memory_routes():
    assert "add_get('/webapp/api/characters/{character_id}/memory'" in MAIN
    assert "add_post('/webapp/api/characters/{character_id}/memory'" in MAIN
    assert "add_delete('/webapp/api/memory/{item_id}'" in MAIN


def test_mode_cards_text():
    for t in ("ms_normal_t: 'Романтика и Поддержка'", "'Душевное общение, поддержка и тёплый флирт'",
              "'Та, кто всегда выслушает, поймёт и не осудит'", "'Воплощение любых твоих фантазий без ограничений'",
              "'Откровенные фото, голосовые и горячие сюжеты'", "'Тест-драйв: 10 сообщений (далее 50 ₽ или Premium)'",
              "ms_btn: 'Выбрать этот режим', ms_btn_spicy: 'Выбрать 18+ режим'",
              "ms_note: 'Начатые диалоги не пропадут: сюжет и память сохраняются при переключении'"):
        assert t in HTML, t


def test_trial_wall_and_card_tiles_in_app():
    assert "pj.error === 'trial_over'" in HTML and 'function showTrialOver' in HTML
    assert "openUnlockSheet(p, 'trial')" in HTML and "quickBuy('spicy')" in HTML and 'postMode(false, false)' in HTML
    # V3.116.72: «💋 Её нрав» took the place of «🖼️ Галерея»
    for i in ('charModeSw', 'charTiles', 'tileRole', 'tileStory', 'tileManner', 'tileIntim',
              'roleSheet', 'mannerSheet', 'storySheet', 'intimSheet', 'memList', 'memInput', 'memAdd'):
        assert f'id="{i}"' in HTML, i
    for t in ('🎭 Роль · 100 🍑', '📖 Миры и сюжеты', '💋 Её нрав', '❤️ Близость', '🧠 Что она помнит', '✍️ Добавить факт о себе'):
        assert t in HTML, t
    # the long settings left the first screen: they sit in the sheets
    assert "roleSlot: ['charMarital'], mannerSlot: ['charManner']" in HTML
    assert "intimSlot: ['charRelBar', 'charPathBar', 'charCollectBar']" in HTML
    assert HTML.index('id="charTiles"') < HTML.index('id="charBio"')


def test_role_price_100():
    import config
    assert config.ROLE_CHANGE_PEACHES == config.MARITAL_CHANGE_PEACHES == 100
    assert 'ROLE_CHANGE_PEACHES as _rcp' in MAIN and "status=402 if _res.get('error') == 'peaches'" in MAIN

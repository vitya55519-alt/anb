"""V3.112.0: owner metrics fixes — context window, photo nudge, first event at noon, her-day hooks,
/stats reasons, the start photo card of the top heroine."""
import asyncio
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dialogue_window_is_16_lines_3500_chars():
    from services import chat_service as cs, scene_memory as sm
    assert cs.LLM_HISTORY_TAIL_MESSAGES == 16 and cs.LLM_HISTORY_TAIL_CHARS == 3500
    assert sm.WINDOW == 16 and sm.UPDATE_EVERY == 8


def test_photo_nudge_fires_on_4th_and_12th_message_only_without_photos(monkeypatch):
    from services import photo_nudge as pn
    for his, photos, want in ((4, 0, True), (12, 0, True), (5, 0, False), (3, 0, False), (4, 1, False)):
        monkeypatch.setattr(pn, '_counts', lambda u, c, h=his, p=photos: (h, p))
        assert bool(pn.note(1, 'snezhana_01', 'Снежана')) is want, (his, photos)
    monkeypatch.setattr(pn, '_counts', lambda u, c: (4, 0))
    assert 'камеру' in pn.note(1, 'x', 'Снежана')
    cs = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
    assert 'photo_nudge as _pn' in cs
    html = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
    assert '#sceneShot.nudge' in html and "localStorage.setItem('shotUsed'" in html


def test_stats_reasons_are_one_total_per_reason():
    from services.analytics_service import format_rail_lines
    line = [l for l in format_rail_lines({'held_by_reason': {
        'life:unanswered': 114, 'life:night': 103, 'ritual:night': 57, 'scenario:night': 1}}) if l.startswith('почему')][0]
    assert line.count('ночь') == 1 and 'ночь 161' in line and 'без ответа 114' in line


def test_first_event_held_at_night_goes_out_at_noon_msk():
    from services import new_user_first_event as nf
    assert nf.in_noon_window(dt.datetime(2026, 12, 13, 9, 30))       # 12:30 MSK
    assert not nf.in_noon_window(dt.datetime(2026, 12, 13, 6, 0))    # 09:00 MSK
    sch = (ROOT / 'services' / 'scheduler_service.py').read_text(encoding='utf-8')
    assert "_gov_why == 'night' and first_state" in sch and 'noon_first' in sch
    assert 'if not noon_first and life_backlog.is_capped' in sch


def test_her_day_ends_with_a_hook():
    from services import life_event_service as L
    p = L._system_prompt('Аня', 'day', [], '', 'везёт машину в сервис', '')
    assert 'Закончи ОДНИМ крючком' in p and 'ревность' in p and 'обещание кадра' in p
    assert 'везёт машину в сервис' in p
    assert 'long_memory.facts' in (ROOT / 'services' / 'life_event_service.py').read_text(encoding='utf-8')


def test_start_hero_card_is_snezhana_with_two_doors(monkeypatch):
    import main
    monkeypatch.setattr(main, 'PUBLIC_BASE_URL', 'https://example.test')
    monkeypatch.setattr(main, 'track_event', lambda *a, **k: None)
    path = main._hero_photo_path('snezhana_01')
    assert path and Path(path).exists()
    sent = {}

    class _Msg:
        async def answer_photo(self, photo, caption=None, reply_markup=None):
            sent.update(caption=caption, kb=reply_markup)
            return None

    assert asyncio.run(main._send_hero_card(_Msg(), 'ru', 'snezhana_01', path, None, 1))
    rows = sent['kb'].inline_keyboard
    assert rows[0][0].text == '💬 Ответить ей'                       # V3.116.83: she greets him first
    assert 'open=chat&char=snezhana_01&entry=card' in rows[0][0].web_app.url
    assert rows[1][0].text == '👗 Выбрать другую девушку'
    assert sent['caption'].startswith('Привет, это Снежана')

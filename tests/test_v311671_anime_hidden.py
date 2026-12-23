"""V3.116.71: owner «пока скрой от всех аниме» — the «🌸 Аниме» tab is hidden from users (config.ANIME_TAB:
'admin' by default, 'all', 'off'). Hidden means: no anime cards in the list (so no tab), no switching it on,
and a user who had picked her anime version gets his usual photos again."""
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
ADMIN = 990001


@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    from services import db as dbm
    from models.app_models import Base
    Base.metadata.create_all(dbm.engine)
    from services import anime_art
    import config
    monkeypatch.setattr(anime_art, 'CACHE_DIR', tmp_path / 'anime')
    monkeypatch.setattr(config, 'ADMIN_TELEGRAM_IDS', {ADMIN})
    anime_art._MODE.clear()
    anime_art._IDS = None
    yield
    anime_art._MODE.clear()


def test_default_is_admin_only(monkeypatch):
    import config
    src = (ROOT / 'config.py').read_text(encoding='utf-8')
    assert 'ANIME_TAB = (os.getenv("ANIME_TAB", "admin")' in src
    from services import anime_art
    monkeypatch.setattr(config, 'ANIME_TAB', 'admin')
    assert anime_art.visible(ADMIN) and not anime_art.visible(123) and not anime_art.visible(None)


@pytest.mark.parametrize('mode,user,admin', [('all', True, True), ('off', False, False), ('admin', False, True)])
def test_modes(monkeypatch, mode, user, admin):
    import config
    from services import anime_art
    monkeypatch.setattr(config, 'ANIME_TAB', mode)
    assert anime_art.visible(555) is user and anime_art.visible(ADMIN) is admin


def test_hidden_user_gets_his_usual_photos_back(monkeypatch):
    """He had opened her from the tab before it was hidden: the row stays, the drawing does not."""
    import config
    from services import anime_art, photo_service, spend_service
    monkeypatch.setattr(config, 'ANIME_TAB', 'all')
    anime_art.set_mode(31, 'vika_01', True)
    anime_art.set_mode(ADMIN, 'vika_01', True)
    assert anime_art.is_on(31, 'vika_01')
    monkeypatch.setattr(config, 'ANIME_TAB', 'admin')
    anime_art._MODE.clear()
    assert anime_art.is_on(31, 'vika_01') is False and anime_art.on_ids(31) == set()
    assert anime_art.is_on(ADMIN, 'vika_01') is True and anime_art.on_ids(ADMIN) == {'vika_01'}
    spend_service.set_spend_user(31)
    try:
        assert photo_service.art_style('vika_01') != 'anime_v'
    finally:
        spend_service.set_spend_user(0)
    monkeypatch.setattr(config, 'ANIME_TAB', 'all')     # shown again later: his pick comes back as it was
    anime_art._MODE.clear()
    assert anime_art.is_on(31, 'vika_01') is True


def test_character_list_has_no_anime_cards_for_him(monkeypatch):
    import config
    from services import anime_art, webapp_service
    monkeypatch.setattr(anime_art, 'ready_ids', lambda: {'vika_01'})
    monkeypatch.setattr(config, 'ANIME_TAB', 'admin')
    users = {c['id']: c for c in webapp_service.api_characters(telegram_id=555)}
    admins = {c['id']: c for c in webapp_service.api_characters(telegram_id=ADMIN)}
    assert 'vika_01' in users and users['vika_01']['anime_card'] is None
    assert not any(c['anime_card'] for c in users.values())
    assert admins['vika_01']['anime_card'] and admins['vika_01']['anime_card'].startswith('/webapp/anime/vika_01')


def test_switch_on_refused_and_client_hides_the_tab():
    j = MAIN.index('async def _webapp_api_anime_mode')
    body = MAIN[j:j + 1800]
    assert "if on and not anime_art.visible(telegram_id):" in body and "'error': 'hidden'" in body
    assert '<button data-seg="anime" id="segAnime" style="display:none"></button>' in HTML
    i = HTML.index('function renderCharacters(list) {')
    head = HTML[i:i + 700]
    assert "const hasAnime = (list || []).some(c => c.anime_card);" in head
    assert "segA.style.display = hasAnime ? '' : 'none';" in head
    assert "CHAR_SEG = 'official';" in head

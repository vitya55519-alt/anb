"""V3.116.50: «✨ Настрой её под себя» — what a newcomer can change (hair, outfit, manner, status, world)
and the «Подробнее» screen where every item says where it lives and opens that very place.
V3.116.83: her first line comes first; the card is a small block under it."""
import pathlib
import re

HTML = (pathlib.Path(__file__).resolve().parents[1] / 'webapp' / 'index.html').read_text(encoding='utf-8')


def _fn(name: str) -> str:
    i = HTML.index('function ' + name + '(')
    j = HTML.index('\n}\n', i)
    return HTML[i:j]


def test_a_newcomer_gets_her_line_and_the_card_sits_under_it():
    # V3.116.83: the tall card stood instead of her first line; now she writes first
    load = _fn('loadChatHistory')
    assert 'else requestChatOpener(characterId);' in load and 'introWanted' not in load
    assert 'if (!mine && j.history.length) showIntroStrip(characterId);' in load
    opener = _fn('requestChatOpener')
    assert opener.index('box.innerHTML = html ||') < opener.index('showIntroStrip(characterId);') < opener.index('renderChatHints(')
    show = _fn('showIntroStrip')
    assert '!introWanted(CHAT)' in show and "insertAdjacentHTML('beforeend'" in show   # under her line, not over it
    assert 'return !!c && !c.custom;' in _fn('introFits')
    assert 'return introFits(c) && !!(ME && ME.new_user);' in _fn('introWanted')   # V3.116.51: newcomers only


def test_card_offers_every_thing_and_the_details_screen():
    items = _fn('introItems')
    for k, ru in (('hair', 'Причёска'), ('outfit', 'Одежда'), ('manner', 'Манера общения'), ('marital', 'Семейное положение')):
        assert "k: '" + k + "'" in items and "'" + ru + "'" in items
    strip = _fn('introStripHtml')
    assert 'class="chat-empty introstrip" id="introStrip"' in strip   # his own first line removes it like any empty state
    assert 'introItems().map' in strip and 'data-ixrow="' in strip    # a chip opens the screen on that item
    assert 'data-ixmore="1"' in strip and "'Подробнее'" in strip
    for gone in ('introStart', 'data-ixstart', 'showIntroCard', '▶ Начать диалог'):
        assert gone not in HTML, gone


def test_detail_screen_says_where_and_links_every_item():
    view = _fn('openIntroView')
    assert '<div class="ixwhere">📍' in view and "'Где: '" in view
    assert 'data-ixgo="' in view
    assert 'id="ixItem_\' + x.k' in view and 'ixfocus' in view
    assert '<div class="overlay" id="introView">' in HTML and 'id="introBody"' in HTML
    items = _fn('introItems')
    assert items.count(' w: ru ?') == 5 and items.count(' go: ru ?') == 5   # V3.116.54: + 🌍 Мир
    assert '«🎬 Готовые сцены» → большая кнопка «💇 Причёска»' in items
    assert '«📸 Фото» → «👗 Гардероб»' in items
    assert 'её карточка в каталоге → «💋 Её нрав»' in items   # V3.116.72: its own tile now
    assert '«🎭 Роль» → «💍 Семейное положение»' in items


def test_links_open_the_real_places():
    go = _fn('introGo')
    assert 'openHairSheet(closeFeature)' in go
    assert 'openWardrobe()' in go
    assert 'openCharPage({ dataset: { id: CHAT.id } })' in go
    assert "if (k === 'manner') openMannerSheet(); else openRoleSheet();" in go
    assert "k === 'manner' ? 'charVoice' : 'charMaritalChips'" in go
    # the ids the links rely on exist
    for i in ('id="charVoice"', 'id="charMaritalChips"', 'id="roleSheet"', 'id="mannerSheet"', 'id="wdSheet"',
              'id="featview"'):
        assert i in HTML


def test_facts_on_the_screen_match_the_app():
    from services import hair_pick
    items = _fn('introItems')
    n = len(hair_pick.options())
    assert re.search(r'\b%d укладки' % n, items) and ('— %d варианта' % n) in items
    from services import char_voice
    assert ('один из %d' % len(char_voice.VOICES)) in items
    from config import ROLE_CHANGE_PEACHES, MARITAL_CHANGE_PEACHES
    assert 'Смена — %d 🍑' % ROLE_CHANGE_PEACHES in items
    assert 'Первая смена бесплатно, дальше %d 🍑' % MARITAL_CHANGE_PEACHES in items
    from services import sub_scenarios
    married = [o[1] for o in sub_scenarios.SUB_SCENARIOS['mar_married']]
    assert len(married) == 5
    for t in married:
        assert t.lower() in items.lower()


def test_more_tab_keeps_the_screen_reachable():
    assert '<button id="featIntro" class="hot full">' in HTML
    assert "getElementById('featIntro').addEventListener('click', () => { closeCapSheet(); openIntroView(''); });" in HTML
    assert "g('featIntro').style.display = introFits(CHAT) ? '' : 'none';" in HTML   # V3.116.51: for everyone


def test_noir_gold_only():
    css = HTML[HTML.index('/* V3.116.50:'):HTML.index('.ps-card .ps-next {')]
    assert 'var(--accent)' in css and 'var(--gold-hi)' in css
    assert not re.search(r'#(?:e91e63|ff4081|9c27b0|8e24aa|ff69b4|c2185b)', css, re.I)


def test_world_is_on_the_list_and_its_link_opens_the_worlds():
    # V3.116.54 (владелец: «а как же миры?»)
    items = _fn('introItems')
    assert "k: 'world', ic: '🌍'" in items and "'Мир'" in items
    assert '«⚡ Ещё» → «🌍 Мой мир»' in items and '«📖 Миры и сюжеты»' in items
    assert "if (k === 'world') { openWorldSheet(); return; }" in _fn('introGo')
    assert 'семейное положение · мир' in _fn('openModeScreen')
    from services import my_world
    ready = [w for w in my_world.catalog('ru') if w['id'] not in (my_world.DEFAULT, 'custom')]
    assert len(ready) > 20 and 'больше 20 готовых миров' in items
    assert 'custom' in my_world.PREMIUM_WORLDS and 'миры с 💎 и свой мир — с Premium' in items

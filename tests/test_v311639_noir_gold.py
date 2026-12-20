"""V3.116.39 — «Чёрное золото»: the whole Mini App in the noir/gold palette."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
CSS = INDEX[:INDEX.index('</style>')]


def test_root_palette_is_noir_gold():
    root = CSS[CSS.index(':root'):CSS.index('}', CSS.index(':root'))]
    for pin in ('--bg: #0c0b0a', '--accent: #c9a45c', '--accent2: #a8823e', '--text: #f2ece1',
                '--on: #1a1407', '--danger: #e5484d', '--acg:', '--me:', '--serif:'):
        assert pin in root, pin
    assert "setHeaderColor('#0c0b0a')" in INDEX or 'setHeaderColor("#0c0b0a")' in INDEX


def test_no_old_pink_purple_left():
    low = INDEX.lower()
    for old in ('#e8447f', '#1a1023', '#b844e8', '#ff4f8b', '#ff4d8d', '#8e44ff', '#ff4fa3', '#1b1230'):
        assert old not in low, old


def test_gradients_use_one_gold_var_and_his_bubble_is_champagne():
    assert 'linear-gradient(135deg, var(--accent), var(--accent2))' not in INDEX
    assert INDEX.count('var(--acg)') >= 20
    m = re.search(r'\.msg\.user\s*\{[^}]*\}', CSS)
    assert m and 'var(--me)' in m.group(0) and 'var(--on)' in m.group(0)


def test_text_on_solid_gold_is_dark():
    assert '.chat-media button.hot { background: var(--acg); color: var(--on); }' in CSS
    assert '.capsheet .chat-media button.hot { color: var(--on);' in CSS
    assert '.capsheet .chat-media button.hot .lb, .capsheet .chat-media button.hot .ds { color: var(--on);' in CSS
    assert CSS.count('color: var(--on)') >= 60


def test_heading_font_bundled_and_served():
    for name in ('cormorant_cyr.woff2', 'cormorant_lat.woff2'):
        p = ROOT / 'webapp' / 'art' / name
        assert p.is_file() and p.stat().st_size > 10_000
        assert f'/webapp/art/{name}' in INDEX
    assert (ROOT / 'webapp' / 'art' / 'cormorant_OFL.txt').is_file()
    assert 'fonts.googleapis' not in INDEX and 'fonts.gstatic' not in INDEX
    assert "'woff2': 'font/woff2'" in MAIN
    assert re.match(r'^[a-z0-9_]{1,40}\.(jpg|png|webp|woff2)$', 'cormorant_cyr.woff2')
    assert 'font-family: var(--serif)' in CSS


def test_level_button_is_not_browser_white():
    m = re.search(r'#featLevel \{[^}]*\}', CSS)
    assert m and 'background: var(--card2)' in m.group(0) and 'color: var(--gold-hi)' in m.group(0)

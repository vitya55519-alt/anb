"""V3.72.9: chat UI redesign — prices, one-line header, sheet, nudge, events."""
import random
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _js():
    return max(re.findall(r'<script[^>]*>(.*?)</script>', HTML, re.S), key=len)


def test_node_check_and_no_raw_interpolation_in_new_js():
    p = Path('/tmp/_v3729.js')
    p.write_text(_js(), encoding='utf-8')
    r = subprocess.run(['node', '--check', str(p)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    a = HTML.index('let CAP_TAB')
    b = HTML.index('// V3.167.27: the fold-arrow listener above owns')
    assert '${' not in HTML[a:b]
    assert '${' not in HTML[HTML.index('function lbAnimateRun'):HTML.index("document.getElementById('lbAnimate').addEventListener")]


def test_prices_400_and_500_everywhere():
    import config
    assert config.CIRCLE_PEACH_COST in (400, 400 * config.PEACH_SCALE)
    assert config.HOT_CIRCLE_PEACH_COST in (500, 500 * config.PEACH_SCALE)
    assert 'circle: 400, hot_circle: 500' in HTML
    assert '2000 🍑' not in HTML and '2 000 🍑' not in HTML


def test_header_is_one_line_without_old_strip_and_dress():
    assert 'id="guestBar"' not in HTML and 'id="chatInvite"' not in HTML
    assert 'class="duocol"' not in HTML
    assert "'👗 50" not in HTML
    assert "getElementById('chatAll').textContent = '🎒'" in HTML   # V3.116.25: «👥 50» -> «⚡ Ещё»
    assert 'id="chatPhoto2"' in HTML and 'id="hdMain"' in HTML
    assert 'height: 38px; width: 38px' in HTML and 'width: 36px; height: 36px; border: 2px solid' in HTML
    assert 'function chatSubText' in HTML and "' ур.'" in HTML


def test_photo_preview_and_fullscreen_buttons():
    assert 'max-width: 200px; max-height: 220px; object-fit: cover' in HTML
    assert 'id="lbAnimate"' in HTML and 'id="lbDownload"' in HTML
    assert "source: 'fullscreen'" in HTML and "kind: 'video5'" in HTML


def test_bottom_bar_chips_sparkle_and_sheet_tabs():
    assert 'id="chipRow"' in HTML and 'id="sparkleBtn"' in HTML
    for t in ('fantasy', 'gifts', 'more'):
        assert 'data-ctab="%s"' % t in HTML and 'data-tab="%s"' % t in HTML
    assert 'id="wishCircle"' in HTML and 'id="wishSecret"' in HTML
    assert 'id="duoRow"' in HTML and 'visualViewport' in HTML
    assert 'max-height: 70vh' in HTML
    assert "'sparkle_kbd'" in HTML and "'header_duet'" in HTML
    # the two wide panels are no longer visible strips above the input
    assert 'id="featMenuBtn" class="featmenu" type="button" style="display:none"' in HTML


def test_feed_has_no_permanent_circle_plate():
    from services import hot_circle_service as h
    assert h.offer_for(1, 'x', 'привет', 'ммм обними меня', is_custom=False,
                       adult_confirmed=True, level=5, auto=False) is None
    assert 'native_nudge' in HTML and 'data-nudge' in HTML


def test_native_nudge_frequency_and_conditions(monkeypatch):
    from services import native_nudge as n
    n._store = {}
    rng = random.Random(1)
    # never fires when not aroused / not after voice
    for _ in range(40):
        assert n.check(7, aroused=False, after_voice=False, secret_ok=True, rng=rng) is None
    # fires at the first fitting moment, then waits 15-20 messages
    first = n.check(7, aroused=True, after_voice=False, secret_ok=True, rng=rng)
    assert first in n.OFFERS
    gap = 0
    got = None
    while got is None and gap < 40:
        gap += 1
        got = n.check(7, aroused=True, after_voice=True, secret_ok=True, rng=rng)
    assert 15 <= gap <= 20
    assert got != first            # alternates
    # once a day per type: both used today -> nothing more today
    for _ in range(60):
        assert n.check(7, aroused=True, after_voice=True, secret_ok=True, rng=rng) is None
    # secret needs adult/level
    n._store = {}
    outs = {n.check(9, aroused=True, after_voice=True, secret_ok=False, rng=rng) for _ in range(30)}
    assert 'secret_500' not in outs


def test_events_wired():
    for ev in ('chat_sheet_opened', 'photo_fullscreen_animate_clicked',
               'native_video_nudge_shown', 'native_video_nudge_clicked'):
        assert "'%s'" % ev in MAIN, ev
    assert "/webapp/api/ui-event" in MAIN and "/webapp/api/ui-event" in HTML
    assert 'secret_500' in MAIN and 'circle_400' in MAIN


def test_fullscreen_animate_is_paid_admin_free():
    i = MAIN.index('async def _webapp_api_chat_fantasy')
    seg = MAIN[i:i + 9000]
    assert 'from_fullscreen' in seg and 'frame_is_hers' in seg
    assert 'ADMIN_TELEGRAM_IDS' in seg

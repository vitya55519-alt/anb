"""V3.73.0: the mood modal — vertical scale, five steps, marker, bottom action, event."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _render(score, state, admin=False, price=50):
    a = HTML.index('const MOOD_STEPS = [')
    b = HTML.index('function moodModalClose()')
    code = ("const R = (s, ...a) => a.length ? s.replace(/\\{(\\d+)\\}/g, (m, n) => (a[+n] !== undefined ? a[+n] : m)) : s;\n"
            "const esc = s => String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;');\n"
            + HTML[a:b] + "\nprocess.stdout.write(moodModalHtml(%s, 'Вика', %s, %d));"
            % (json.dumps({'score': score, 'state': state}), 'true' if admin else 'false', price))
    r = subprocess.run(['node', '-e', code], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_five_steps_with_hints_and_active_one():
    h = _render(4, 'happy')
    for t in ('🔥 Заведена', '😊 Рада тебе', '😌 Нейтрально', '😒 Обиделась', '😡 Недовольна'):
        assert t in h
    for hint in ('Ждёт смелых шагов и фото', 'Открыта к тёплому флирту', 'Спокойное ровное общение',
                 'Отвечает сухо и закрыто', 'Злится из-за грубости'):
        assert hint in h
    assert h.count('mm-step on') == 1 and 'data-mm-step="happy"' in h.split('mm-step on')[1][:80]
    assert 'Настроение Вика' in h and 'id="mmClose"' in h
    # top to bottom: aroused first, angry last
    assert h.index('data-mm-step="aroused"') < h.index('data-mm-step="calm"') < h.index('data-mm-step="angry"')


def test_marker_follows_the_score():
    up = _render(8, 'aroused')
    mid = _render(0, 'calm')
    low = _render(-6, 'angry')
    pos = lambda h: int(re.search(r'id="mmMarker" style="bottom:(\d+)%"', h).group(1))
    assert pos(up) > pos(mid) > pos(low)
    assert pos(mid) == 50
    assert '<b>+8</b>' in up and '<b>0</b>' in mid and '<b>\u22126</b>' in low
    assert 'mm-bar' in mid


def test_bottom_button_switches_on_sign():
    for sc, st in ((0, 'calm'), (4, 'happy'), (9, 'aroused')):
        h = _render(sc, st)
        assert '🎁 Поднять настроение' in h and 'Помириться' not in h
    for sc, st in ((-3, 'offended'), (-8, 'angry')):
        h = _render(sc, st, price=50)
        assert '💐 Помириться · 50 🍑' in h and 'Поднять настроение' not in h


def test_admin_switcher_only_for_admin():
    assert _render(0, 'calm', admin=True).count('data-mm-set=') == 5
    assert 'data-mm-set=' not in _render(0, 'calm', admin=False)


def test_wiring_trigger_event_and_no_raw_interpolation():
    assert "e.target.closest('#chatSub')" in HTML and 'moodModalOpen()' in HTML
    assert 'id="moodModal"' in HTML and "'mood_modal_opened'" in HTML
    a = HTML.index('const MOOD_STEPS = [')
    b = HTML.index('let MOOD_GIFT_BUSY')
    assert '${' not in HTML[a:b]
    assert "'mood_modal_opened'" in MAIN and "'mood_state'" in MAIN
    assert "'score': _m['score']" in MAIN
    sc = max(re.findall(r'<script[^>]*>(.*?)</script>', HTML, re.S), key=len)
    Path('/tmp/_v3730.js').write_text(sc, encoding='utf-8')
    assert subprocess.run(['node', '--check', '/tmp/_v3730.js']).returncode == 0
    # mobile: the card never scrolls sideways
    assert 'overflow-x: hidden' in HTML[HTML.index('.mm-card {'):HTML.index('.mm-h {')]


def test_bouquet_lifts_her_out_of_the_minus():
    from services import micro_gifts, mood_service as mood
    import tests.test_v3728_emotions_gifts_admin as t
    u = t._uid(990730)
    mood.set_score(u, 'g_77', -10)
    r = micro_gifts.apply(u, 'g_77', 'bouquet')
    assert r['score'] >= 0 and r['reconcile'] is True

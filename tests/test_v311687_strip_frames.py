"""V3.116.87 (owner: «Тогда смысл игры?»): the paid «Раздеть» / «Попа» / «Грудь» sat under every frame of the
strip game, so the rounds could be skipped. A dressed frame of the game now has no such buttons and the server
refuses them; only a won round undresses her. The lines under the frames say what is really happening."""
import asyncio
import json
from pathlib import Path

import main
from services import strip_game_phrases as sgp
from services import webapp_service
from test_v3727_strip_game_analytics import _credits, _drive

INDEX = (Path(__file__).resolve().parents[1] / 'webapp' / 'index.html').read_text(encoding='utf-8')


class _Req:
    query = {'init_data': 'x'}

    def __init__(self, body):
        self._body = body

    async def json(self):
        return self._body


def _tap(action, url):
    resp = asyncio.run(main._webapp_api_photo_action(
        _Req({'character_id': 'anna', 'action': action, 'media_url': url})))
    return resp.status, json.loads(resp.text)


def _status_of(line):
    return next(k for k, pool in sgp.PHRASES.items() if line in pool)


def test_game_frames_cannot_be_undressed_outside_the_game(monkeypatch):
    tid = 880187
    call, _calls, uid = _drive(monkeypatch, tid, 1000)
    _, start = call('start')
    call('move', 'rock')
    _, off = call('pick', 'top')
    # the first line invites, the next one follows the piece that came off — neither claims the other
    assert not _status_of(start['phrase']).endswith('_off')
    assert _status_of(off['phrase']) == _status_of(start['phrase']) + '_off'

    for url in (start['photo_url'], off['photo_url']):
        for action in ('undress', 'butt', 'chest'):
            status, body = _tap(action, url)
            assert (status, body['error']) == (409, 'game_frame'), (url, action)
    assert _credits(tid) == 1000

    call('move', 'rock')
    _, final = call('final', 'butt')
    assert final['nude'] is True and _credits(tid) == 750

    shots = {e['media_url']: e for e in webapp_service.api_chat_history(uid, 'anna') if e['media_kind'] == 'photo'}
    for url, nude in ((start['photo_url'], False), (off['photo_url'], False), (final['photo_url'], True)):
        assert (shots[url]['origin'], shots[url]['nude']) == ('strip', nude)
    # the paid final is bare already: «Раздеть» under it draws and charges nothing
    status, body = _tap('undress', final['photo_url'])
    assert status == 200 and body['already_nude'] is True and _credits(tid) == 750


def test_the_app_hides_the_buttons_under_a_dressed_game_frame():
    assert "const inGame = m.origin === 'strip' && !m.nude;" in INDEX
    assert "(inGame ? '' : '<div class=\"phact\">'" in INDEX
    assert "nude: !!j.nude, origin: 'strip'" in INDEX

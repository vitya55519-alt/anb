"""V3.116.87 (owner: «анимации добавляй»): live motion in the Mini App and her emoji on his line."""
import asyncio
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import services.chat_service as cs
from services import deepseek_prompt, intimacy_style, mood_service, webapp_service
from services.memory_service import get_recent_messages, save_message
from services.user_service import ensure_user

HTML = (Path(__file__).resolve().parents[1] / 'webapp' / 'index.html').read_text(encoding='utf-8')


def _fn(name: str) -> str:
    i = HTML.index('function ' + name + '(')
    return HTML[i:HTML.index('\n}\n', i)]


def _seed(tid: int) -> int:
    """History long enough to step over the scripted onboarding demo (5th/7th)."""
    uid = ensure_user(tid, 'motion', language_code='ru')
    for i in range(8):
        save_message(uid, 'anna_01', 'user', f'привет {i}')
    return uid


# ── the hidden [REACT:..] tag ──────────────────────────────────────────────

@pytest.mark.parametrize('raw', [
    '[MOOD:happy|+1] [REACT:😂] ахаха',
    '[mood:calm|0][react: ❤️]ахаха',
    '[REACT 🔥] ахаха',
    'ахаха [REACT:',
])
def test_the_tag_never_reaches_him(raw):
    for out in (cs._clean(raw), ' '.join(cs.novel_pair(raw)), intimacy_style.tts_prep(raw)):
        assert 'react' not in out.lower() and 'mood' not in out.lower(), out


def test_only_listed_emoji_count():
    assert mood_service.parse_reaction('[REACT:😂] x') == '😂'
    assert mood_service.parse_reaction('[REACT:❤] x') == '❤️'   # no variation selector
    assert mood_service.parse_reaction('[REACT:🍆] x') is None
    assert mood_service.parse_reaction('[REACT:<b>] x') is None
    assert mood_service.parse_reaction('просто текст 😂') is None


@pytest.mark.parametrize('uncensored', [False, True])
def test_the_model_is_asked_and_the_short_prompt_keeps_it(uncensored):
    block = mood_service.prompt_block('anna_01', 'calm', roleplay_ok=False, uncensored=uncensored)
    assert '[REACT:эмодзи]' in block
    out = deepseek_prompt.rebuild([
        {'role': 'system', 'content': 'Ты — Анна, 26 лет.'},
        {'role': 'system', 'content': block},
        {'role': 'user', 'content': 'привет'},
    ], unc_on=uncensored, adult=True)
    kept = next(m['content'] for m in out if m['content'].startswith('ЭМОЦИИ.'))
    assert '[REACT:эмодзи]' in kept and '❤️ 😂 🥰 🔥 😮 🥺 🙄 😢' in kept


def test_never_two_of_his_lines_in_a_row():
    uid = ensure_user(988001, 'gap', language_code='ru')
    ids = [save_message(uid, 'anna_01', 'user', f'm{i}') for i in range(3)]
    assert mood_service.set_reaction(uid, 'anna_01', ids[0], '[REACT:😂]') == '😂'
    assert mood_service.pop_reaction(uid, 'anna_01') == '😂'
    assert mood_service.pop_reaction(uid, 'anna_01') is None            # read once
    assert mood_service.set_reaction(uid, 'anna_01', ids[1], '[REACT:🔥]') is None
    assert mood_service.set_reaction(uid, 'anna_01', ids[2], '[REACT:🔥]') == '🔥'
    mood_service.forget_reaction(uid, 'anna_01')
    assert mood_service.pop_reaction(uid, 'anna_01') is None


def test_her_own_line_and_a_strangers_line_get_none():
    uid = ensure_user(988002, 'own', language_code='ru')
    hers = save_message(uid, 'anna_01', 'assistant', 'привет')
    assert mood_service.set_reaction(uid, 'anna_01', hers, '[REACT:😂]') is None
    other = ensure_user(988003, 'other', language_code='ru')
    his = save_message(other, 'anna_01', 'user', 'привет')
    assert mood_service.set_reaction(uid, 'anna_01', his, '[REACT:😂]') is None


def test_app_turn_carries_the_reaction_and_history_keeps_it(monkeypatch):
    import main

    uid = _seed(988004)
    answers = iter(['[MOOD:happy|+1] [REACT:😂] ахаха, вот наглец', '[MOOD:calm|0] ну да'])

    async def fake(messages, **kw):
        text = next(answers) if kw.get('purpose') == 'dialogue' else 'ок'
        return SimpleNamespace(text=text, provider='test', model='test', complete=True)

    monkeypatch.setattr(cs, 'generate_text', fake)

    def turn(text):
        resp = asyncio.run(main._webapp_chat_turn(
            988004, {'first_name': 'motion', 'language_code': 'ru'}, 'anna_01', text))
        assert resp.status == 200, resp.body
        return json.loads(resp.body)

    first = turn('мой кот украл котлету')
    assert first['react'] == '😂'
    assert 'REACT' not in first['reply'] and 'MOOD' not in first['reply']
    assert 'react' not in turn('ок')

    rows = webapp_service.api_chat_history(uid, 'anna_01')
    assert [(r['content'], r['react']) for r in rows if 'react' in r] == [('мой кот украл котлету', '😂')]
    assert all('REACT' not in m.content for m in get_recent_messages(uid, 'anna_01', 10))


# ── the Mini App ───────────────────────────────────────────────────────────

def test_the_eight_motions_are_wired():
    assert 'aliveCards(grid)' in HTML and 'IntersectionObserver' in _fn('aliveCards')            # live photo
    assert 'liveTyping(' in _fn('sendChat') and "R('стирает…')" in _fn('liveTyping')              # typing…erasing
    assert 'chatReact(mine, j.react)' in _fn('sendChat')                                          # her emoji
    assert "cls === 'user' && m.react" in _fn('chatBubble')
    assert 'av.dataset.mood = m.state' in _fn('moodApply')                                        # aura
    assert "img.classList.add('develop')" in HTML                                                 # photo develops
    assert 'levelUpShow(CHAT_LEVEL)' in _fn('loadChatLevel')                                      # new level
    assert "n.classList.add('fresh')" in HTML and "n.dataset.old = '1'" in _fn('loadChatHistory')  # spring, not history
    assert 'dataset.tod = chatDaytime()' in _fn('openChat')                                       # hour of day
    css = HTML[HTML.index('/* V3.116.87:'):HTML.index('</style>')]
    for mood in ('happy', 'aroused', 'offended', 'angry'):
        assert f'data-mood="{mood}"' in css
    for tod in ('morning', 'day', 'evening', 'night'):
        assert f'data-tod="{tod}"' in css
    assert 'prefers-reduced-motion' in css and not re.search(r'pink|purple|violet|magenta', css)

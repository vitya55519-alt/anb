"""V3.71.9: the persona anchor rides at the head of the last user message."""
import os
import re
from pathlib import Path

os.environ.setdefault("TELEGRAM_TOKEN", "123456:test-fake-token-for-static-tests-only")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-for-static-tests-only")
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from services import chat_service as cs  # noqa: E402

SRC = (Path(__file__).resolve().parents[1] / 'services' / 'chat_service.py').read_text(encoding='utf-8')


def test_solo_anchor_names_the_heroine():
    a = cs.persona_anchor(['Агата'])
    assert a.startswith('[Якорь образа: Ты — Агата, живая девушка, а не ИИ')
    assert a.count('Агата') == 2 and a.endswith(']')
    assert 'языковая модель' in a and '«окно чата»' in a


def test_duo_anchor_names_both():
    a = cs.persona_anchor(['Агата', 'Алиса'])
    assert 'Агата и Алиса' in a and a.count('Агата и Алиса') == 2


def test_anchor_goes_before_his_words_and_does_not_change_them():
    out = cs.anchor_user_content('ты ИИ?', ['Агата'])
    anchor, _, text = out.partition('\n\n')
    assert anchor.startswith('[Якорь образа') and text == 'ты ИИ?'
    assert cs.anchor_user_content('привет', []) == 'привет'


def test_switch_off(monkeypatch):
    monkeypatch.setattr(cs, 'PERSONA_ANCHOR_ENABLED', False)
    assert cs.anchor_user_content('привет', ['Агата']) == 'привет'


def test_anchor_does_not_change_how_much_history_is_kept():
    def build(content):
        msgs = [{'role': 'system', 'content': 'persona'}]
        for i in range(40):
            msgs.append({'role': 'user' if i % 2 == 0 else 'assistant', 'content': f'реплика {i}'})
        msgs.append({'role': 'user', 'content': content})
        return msgs
    plain = cs._cap_history_tail(build('вопрос'))
    anchored = cs._cap_history_tail(build(cs.anchor_user_content('вопрос', ['Агата'])))
    assert len(plain) == len(anchored)
    assert [m['content'] for m in plain[:-1]] == [m['content'] for m in anchored[:-1]]
    assert sum(m['role'] == 'system' for m in anchored) == 1   # only messages[0]
    assert anchored[-1]['role'] == 'user' and anchored[-1]['content'].endswith('вопрос')


def test_reply_wiring_is_miniMax_safe():
    # the anchor is NOT a new system message: it is part of the user content
    assert "anchor_user_content(messages[_i].get('content') or '', anchor_names)" in SRC
    assert not re.search(r'role.{1,6}system.{1,40}persona_anchor', SRC)
    assert not re.search(r'persona_anchor\(.{0,60}\)\}?.{0,40}"role": "system"', SRC)
    assert SRC.count('anchor_user_content(messages[_i]') == 1

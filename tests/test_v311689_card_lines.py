"""V3.116.89: a built-in heroine's catalogue card says what is happening and who she is (owner: «описание под фото
не интересное … Вариант А, только убери слова болтушка и шептунья»)."""
import json
from pathlib import Path

from data.card_lines import CARD_LINES, card_line
from services import char_voice
from services.character_card_service import DEFAULT_CARDS, SCENARIO_HOOKS, _OLD_BIO_SHA

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
BANNED = ('болтуш', 'шептун')
LANGS = ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn')


def test_every_builtin_heroine_has_both_lines():
    assert set(DEFAULT_CARDS) <= set(CARD_LINES)
    for cid, (line, role) in CARD_LINES.items():
        assert line and role, cid
        assert len(line) <= 40 and len(role) <= 40, (cid, line, role)
    lines = [line for line, _ in CARD_LINES.values()]
    assert len(set(lines)) == len(lines)          # no two heroines say the same


def test_custom_heroine_has_no_line():
    assert card_line('custom_123') == ('', '')


def test_the_two_words_are_gone_from_what_users_read():
    shown = [title for _, title, _, _ in {**char_voice.VOICES, **char_voice.SEXY}.values()]
    shown += [t for pair in CARD_LINES.values() for t in pair]
    shown += [c['short_bio'] for c in DEFAULT_CARDS.values()]
    shown += list(SCENARIO_HOOKS.values()) + [HTML]
    for text in shown:
        assert not any(w in text.lower() for w in BANNED), text[:80]
    assert char_voice.VOICES['sunny'][1] == 'Душа компании'
    assert char_voice.SEXY['whisper'][1] == 'Ночная нежность'


def test_prod_bio_of_olesya_is_replaced_on_start():
    assert '40d6a43036fe' in _OLD_BIO_SHA['olesya_01']


def test_lines_are_translated():
    for lang in LANGS:
        d = json.loads((ROOT / 'data' / 'i18n' / f'{lang}.json').read_text(encoding='utf-8'))
        for cid, pair in CARD_LINES.items():
            for text in pair:
                from services.content_i18n import key_of
                assert d.get(key_of(text)), (lang, cid, text)
        for text in ('Душа компании', 'Ночная нежность'):
            assert d.get(text), (lang, text)


def test_api_and_client_use_the_lines():
    api = (ROOT / 'services' / 'webapp_service.py').read_text(encoding='utf-8')
    assert "'card_line': card_line(card.character_id)[0]" in api
    assert "'card_role': card_line(card.character_id)[1]" in api
    assert 'const words = c.card_line' in HTML
    assert '<div class="sit">${esc(c.card_line)}</div>' in HTML
    assert '<div class="role">${esc(c.card_role)}</div>' in HTML
    assert '<div class="bio">${esc(c.bio)}</div>' in HTML     # a custom heroine keeps her author's text

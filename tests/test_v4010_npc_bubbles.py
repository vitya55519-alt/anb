"""V3.101.0: side characters speak in the same GLM answer: [GIRL] + [NPC: Имя], one request, no NPC voice."""
from pathlib import Path

from services import npc_lines, arliai_route

MAIN = Path('main.py').read_text(encoding='utf-8')
CHAT = Path('services/chat_service.py').read_text(encoding='utf-8')
WEB = Path('webapp/index.html').read_text(encoding='utf-8')


def test_girl_only():
    her, npcs = npc_lines.split('[GIRL]Держись ближе ко мне.[/GIRL]')
    assert her == 'Держись ближе ко мне.' and npcs == []


def test_girl_then_npc():
    her, npcs = npc_lines.split('[GIRL]Коля, тише.[/GIRL]\n[NPC: Коля] *хрипло* «Тихо, оба. Слышите?» 😬[/NPC]')
    assert her == 'Коля, тише.'
    assert npcs == [{'name': 'Коля', 'text': 'Тихо, оба. Слышите?', 'pos': 'after'}]


def test_npc_then_girl():
    her, npcs = npc_lines.split('[NPC: Таксист]Куда едем, молодёжь?[/NPC][GIRL]На набережную, и побыстрее.[/GIRL]')
    assert her == 'На набережную, и побыстрее.'
    assert npcs[0]['name'] == 'Таксист' and npcs[0]['pos'] == 'before'


def test_untagged_fallback_and_unclosed():
    raw = 'Просто ответ без тегов. Как дела?'
    assert npc_lines.split(raw) == (raw, [])
    her, npcs = npc_lines.split('[GIRL]Я тут.[NPC: Бармен]Ещё по одной?')
    assert her == 'Я тут.' and npcs[0]['text'] == 'Ещё по одной?'


def test_history_attribution_and_wiring():
    assert npc_lines.history_line('Коля', 'Двери закрой.') == '[Персонаж сцены — Коля]: Двери закрой.'
    assert "_npc_hl(getattr(m, 'sender_name', None), m.content)" in CHAT
    assert "sender_type='npc', sender_name=_n['name']" in CHAT
    assert '_npl.RULE' in CHAT and '[GIRL]' in npc_lines.RULE and '[NPC:' in npc_lines.RULE
    assert arliai_route.MAX_TOKENS == 550


def test_tts_gets_girl_text_only():
    # the voice is made from `said` (her text) — NPC lines leave only as npc_parts / plain bot messages
    assert "payload['npc_parts']" in MAIN and "_npl.take(telegram_id, character_id)" in MAIN
    assert 'async def _send_npc_lines' in MAIN
    her, npcs = npc_lines.split('[GIRL]Я с тобой.[/GIRL][NPC: Коля]Пошли, пошли.[/NPC]')
    assert 'Коля' not in her and 'Пошли' not in her


def test_pending_handoff_clears():
    npc_lines.note(1, 'rita_01', [{'name': 'Коля', 'text': 'х', 'pos': 'after'}])
    npc_lines.note(1, 'rita_01', [])
    assert npc_lines.take(1, 'rita_01') == []
    npc_lines.note(1, 'rita_01', [{'name': 'Коля', 'text': 'х', 'pos': 'after'}])
    assert npc_lines.take(1, 'rita_01')[0]['name'] == 'Коля' and npc_lines.take(1, 'rita_01') == []


def test_npc_saved_and_serialized(tmp_path):
    from services.memory_service import save_message, get_recent_messages
    from services.user_service import ensure_user
    uid = ensure_user(900001)
    save_message(uid, 'rita_01', 'assistant', 'Двери закрой.', sender_type='npc', sender_name='Коля')
    save_message(uid, 'rita_01', 'assistant', 'Я тут.')
    rows = get_recent_messages(uid, 'rita_01', 5)
    assert [(r.sender_type, r.sender_name) for r in rows] == [('npc', 'Коля'), ('girl', None)]


def test_frontend_npc_bubble():
    assert "if (m.sender_type === 'npc') return npcBubble(" in WEB
    assert "npcLand(j.npc_parts, 'before')" in WEB and "npcLand(j.npc_parts, 'after')" in WEB
    assert '.msg.npc' in WEB


def test_direct_address_forces_npc_block():
    assert npc_lines.addressed('Дед Коля, ответь', 'Снежана') == 'дед Коля'
    assert npc_lines.addressed('Коля, что скажешь?', 'Снежана') == 'Коля'
    assert npc_lines.addressed('Снежана, ответь', 'Снежана') == ''
    assert npc_lines.addressed('Где то рядом дед Коля', 'Снежана') == ''
    note = npc_lines.direct_note('дед Коля')
    assert '[NPC: дед Коля]' in note and 'Не отвечай за него' in note
    assert '_npl.direct_note(_who)' in CHAT
    assert 'не цитируй' in npc_lines.RULE
    from services import deepseek_prompt
    out = deepseek_prompt.rebuild([{'role': 'system', 'content': 'Ты — Снежана.'},
                                   {'role': 'system', 'content': note}, {'role': 'user', 'content': 'Дед Коля, ответь'}],
                                  unc_on=True)
    assert any(m['content'].startswith('[ОН ОБРАЩАЕТСЯ НЕ К ТЕБЕ') for m in out)


def test_spaced_tags_from_glm():
    raw = '[ GIRL ] Бля, Коля, руки вперёд! [/GIRL]\n[ NPC : дед Коля ] Ладно-ладно, только нервничаю. [ / NPC ]'
    her, npcs = npc_lines.split(raw)
    assert her == 'Бля, Коля, руки вперёд!'
    assert npcs == [{'name': 'дед Коля', 'text': 'Ладно-ладно, только нервничаю.', 'pos': 'after'}]


def test_stray_tags_never_shown_or_voiced():
    from services.chat_service import message_block, _clean
    assert npc_lines.strip_tags('[ GIRL ] Привет [/GIRL]') == 'Привет'
    assert '[' not in message_block('[ GIRL ] Привет, иди сюда [/GIRL]')
    assert 'GIRL' not in _clean('[ GIRL ] Привет, иди сюда. [/GIRL]')

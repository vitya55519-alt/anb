"""V3.117.0: the partner of her marital status as [NPC: Роль] — toggle per status / завязка, secret vs watching,
never in her voice."""
import asyncio

import pytest

from services import npc_lines, npc_partner as npp

CASES = [
    ('mar_boyfriend', 'bf_next_room', 'Парень', '🎭 Парень участвует в диалоге'),
    ('mar_married', 'friends_wife', 'Муж', '🎭 Друг (муж) участвует в диалоге'),
    ('mar_married', 'bosses_wife', 'Начальник', '🎭 Начальник (муж) участвует в диалоге'),
    ('mar_married', 'stepmom', 'Отец', '🎭 Отец участвует в диалоге'),
    ('mar_married', 'boring_marriage', 'Муж', '🎭 Муж участвует в диалоге'),
    ('mar_married', 'husband_away', 'Муж', '🎭 Муж (звонки / приезд)'),
    ('mar_divorced', 'just_divorced', 'Бывший', '🎭 Бывший муж участвует в диалоге'),
    ('mar_open', 'he_knows', 'Партнёр', '🎭 Партнёр участвует в диалоге'),
]


@pytest.mark.parametrize('status,sub,tag,label', CASES)
def test_role_and_label_per_status(status, sub, tag, label):
    r = npp.role_for(status, sub)
    assert r['tag'] == tag and r['label'] == label
    assert r['subtitle'] == 'Будет отвечать текстом в чате (без голоса и фото)'


def test_single_hides_the_block_and_trip_has_its_own_pills():
    assert npp.role_for('mar_single', 'free_chat') is None and npp.role_for('') is None
    assert npp.prompt_block('mar_single', '', True, 'watching') == ''
    assert npp.role_for('mar_married', 'husband_away')['pills'] == {
        'secret': '📞 Звонки / внезапный приезд', 'watching': '📹 Смотрит по видеосвязи'}
    assert npp.role_for('mar_married', 'stepmom')['pills'] == {'secret': '🫣 Тайно за спиной', 'watching': '🔥 На его глазах'}


def test_secret_and_watching_give_different_prompts():
    sec = npp.prompt_block('mar_married', 'stepmom', True, 'secret')
    wat = npp.prompt_block('mar_married', 'stepmom', True, 'watching')
    assert '[ACTIVE NPC PARTNER]' in sec and '[NPC: Отец]' in sec and 'next bedroom' in sec
    assert 'approves the forbidden closeness' in wat and 'next bedroom' not in wat
    assert 'Every 2–4 messages' in sec and 'never appears in her photos' in sec
    assert 'active world' in npp.prompt_block('mar_boyfriend', '', True, 'secret', world_on=True)


def test_off_bans_npc_tags_but_keeps_the_distance():
    off = npp.prompt_block('mar_married', 'friends_wife', False)
    assert '[NPC PARTNER OFF]' in off and 'never write any [NPC: …] block' in off and 'behind the wall' in off
    npcs = [{'name': 'Муж', 'text': 'ты где?', 'pos': 'after'}, {'name': 'дед Коля', 'text': 'тихо!', 'pos': 'after'}]
    assert npp.drop_when_off(npcs, 'mar_married', 'friends_wife', False, world_on=False) == []
    assert [n['name'] for n in npp.drop_when_off(npcs, 'mar_married', 'friends_wife', False, world_on=True)] == ['дед Коля']
    assert npp.drop_when_off(npcs, 'mar_married', 'friends_wife', True, world_on=False) == npcs


@pytest.mark.parametrize('tag', npp.TAGS)
def test_npc_lines_never_reach_tts(tag, monkeypatch):
    from services import voice_humanize, voice_service
    raw = f'[GIRL]тише, он рядом[/GIRL] [NPC: {tag}]Ты там скоро?[/NPC]'
    her, npcs = npc_lines.split(raw)
    assert her == 'тише, он рядом' and npcs[0]['name'] == tag
    seen = {}

    monkeypatch.setattr(voice_humanize, 'to_speech', lambda t, c=None: (seen.setdefault('t', t), t)[1])
    try:
        asyncio.run(voice_service.synthesize_bytes(raw, character_id='lexi_01'))
    except Exception:
        pass
    assert 'скоро' not in seen.get('t', '') and 'тише' in seen.get('t', '')


def test_wired_in_chat_api_ui_and_message_voice():
    chat = open('services/chat_service.py', encoding='utf-8').read()
    assert '_npp.prompt_block(' in chat and '_npp.drop_when_off(' in chat
    main = open('main.py', encoding='utf-8').read()
    assert "'/webapp/api/chat/npc_partner'" in main and "'npc_partner': npc" in main
    html = open('webapp/index.html', encoding='utf-8').read()
    assert 'function renderNpcPartner' in html and 'id="charNpc"' in html
    mv = open('services/message_voice_service.py', encoding='utf-8').read()
    assert "== 'npc'" in mv and '_npc_split(visible)' in mv

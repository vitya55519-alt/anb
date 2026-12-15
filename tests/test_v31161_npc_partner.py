"""V3.116.1: «🎭 Партнёр участвует в диалоге» — one switch for every marital status and «завязка»."""
import pytest

from services import npc_partner as npp
from services import npc_lines
from services.chat_service import message_block
from tests.test_v3728_emotions_gifts_admin import _uid


# ---- mapping: role name, caption, hidden for «Свободна» ----------------------

@pytest.mark.parametrize('status,sub,tag,label', [
    ('mar_boyfriend', None, 'Парень', '🎭 Парень участвует в диалоге'),
    ('mar_boyfriend', 'bf_next_room', 'Парень', '🎭 Парень участвует в диалоге'),
    ('mar_married', 'friends_wife', 'Муж', '🎭 Друг (муж) участвует в диалоге'),
    ('mar_married', 'bosses_wife', 'Начальник', '🎭 Начальник (муж) участвует в диалоге'),
    ('mar_married', 'stepmom', 'Отец', '🎭 Отец участвует в диалоге'),
    ('mar_married', 'boring_marriage', 'Муж', '🎭 Муж участвует в диалоге'),
    ('mar_married', 'husband_away', 'Муж', '🎭 Муж (звонки / приезд)'),
    ('mar_married', None, 'Муж', '🎭 Муж участвует в диалоге'),
    ('mar_divorced', 'just_divorced', 'Бывший', '🎭 Бывший муж участвует в диалоге'),
    ('mar_open', 'he_knows', 'Партнёр', '🎭 Партнёр участвует в диалоге'),
])
def test_role_mapping(status, sub, tag, label):
    assert npp.tag_name(status, sub) == tag
    u = npp.ui(status, sub, False, None)
    assert u['visible'] and u['label'] == label and u['tag'] == tag
    assert u['enabled'] is False and u['mode'] == 'secret'           # off + «Тайно» by default
    assert u['subtitle'] == 'Будет отвечать текстом в чате (без голоса и фото)'
    assert [m['id'] for m in u['modes']] == ['secret', 'watching']


@pytest.mark.parametrize('status', ['mar_single', None, '', 'mar_with_you', 'mar_wife'])
def test_hidden_for_single(status):
    assert npp.config_for(status) is None
    assert npp.ui(status, None, True, 'watching') == {'visible': False}
    assert npp.prompt_block(status, None, True, 'watching') == ''
    assert npp.prompt_block(status, None, False, 'secret') == ''


def test_pills_default_and_husband_away():
    assert [m['title'] for m in npp.ui('mar_open', None, True, 'secret')['modes']] == ['🫣 Тайно за спиной', '🔥 На его глазах']
    assert [m['title'] for m in npp.ui('mar_married', 'husband_away', True, 'x')['modes']] == \
        ['📞 Звонки / внезапный приезд', '📹 Смотрит по видеосвязи']


# ---- prompt: secret vs watching vs off ---------------------------------------

def test_secret_and_watching_differ():
    s = npp.prompt_block('mar_married', 'stepmom', True, 'secret')
    w = npp.prompt_block('mar_married', 'stepmom', True, 'watching')
    for p in (s, w):
        assert '[ACTIVE NPC PARTNER]' in p and '[NPC: Отец]' in p and '[/NPC]' in p and '2–4' in p
    assert 'спит в соседней спальне' in s and 'спит в соседней спальне' not in w
    assert 'наблюдает или одобряет' in w and 'наблюдает или одобряет' not in s
    assert npp.prompt_block('mar_married', 'stepmom', True, 'bogus') == s     # unknown mode → secret


def test_world_adaptation_line():
    p = npp.prompt_block('mar_divorced', None, True, 'watching', world_on=True)
    assert '[NPC: Бывший]' in p and 'world' in p


def test_off_bans_npc_tags_but_keeps_distance():
    p = npp.prompt_block('mar_married', 'friends_wife', False, 'watching')
    assert '[ACTIVE NPC PARTNER]' not in p
    assert 'never output any [NPC: …] block' in p and 'off-screen' in p
    # in a world only the partner is silenced, side characters keep talking
    pw = npp.prompt_block('mar_married', 'friends_wife', False, 'secret', world_on=True)
    assert '[NPC: Муж]' in pw and 'never output any' not in pw


def test_filter_npcs():
    npcs = [{'name': 'муж', 'text': 'ты где?', 'pos': 'after'}, {'name': 'дед Коля', 'text': 'эй', 'pos': 'before'}]
    assert [n['name'] for n in npp.filter_npcs(npcs, 'mar_married', 'bosses_wife', False)] == ['дед Коля']
    assert [n['name'] for n in npp.filter_npcs(npcs, 'mar_married', 'bosses_wife', True)] == ['Начальник', 'дед Коля']
    assert npp.filter_npcs(npcs, 'mar_single', None, False) == npcs


# ---- TTS isolation -----------------------------------------------------------

@pytest.mark.parametrize('name', npp.ROLE_NAMES + ('бывший муж', 'Партнер'))
def test_every_npc_variant_is_cut_from_tts(name):
    raw = f'[GIRL]Тише, он рядом…[/GIRL]\n[NPC: {name}]Ты там скоро?[/NPC]'
    assert npp.strip_npc_blocks(raw).replace('[GIRL]', '').replace('[/GIRL]', '').strip() == 'Тише, он рядом…'
    spoken = message_block(raw)
    assert 'Ты там скоро' not in spoken and 'NPC' not in spoken and 'Тише, он рядом' in spoken
    # spacing / case variants and an unclosed block
    for v in (f'[ npc : {name} ]Ты там скоро?[ / NPC ] ок', f'ок [NPC:{name}]Ты там скоро?'):
        assert 'Ты там скоро' not in message_block(v)


def test_split_keeps_npc_out_of_her_text():
    her, npcs = npc_lines.split('[GIRL]Привет[/GIRL][NPC: Муж]Кто там?[/NPC]')
    assert her == 'Привет' and npcs[0]['name'] == 'Муж'


def test_photo_prompt_stays_solo():
    from services import photo_service as ps
    assert 'No man' in ps.SOLO_NEGATIVE and 'only person' in ps.SOLO_NEGATIVE


# ---- storage per (user, character) -------------------------------------------

def test_storage_roundtrip():
    uid = _uid(913500001)
    assert npp.get(uid, 'anna') == (False, 'secret')
    assert npp.set_for(uid, 'anna', enabled=True) == (True, 'secret')
    assert npp.set_for(uid, 'anna', mode='watching') == (True, 'watching')
    assert npp.get(uid, 'anna') == (True, 'watching')
    assert npp.get(uid, 'other') == (False, 'secret')
    with pytest.raises(ValueError):
        npp.set_for(uid, 'anna', mode='nope')


def test_state_follows_status_and_sub():
    from services import sub_scenarios
    from services.db import SessionLocal
    from models.relationship_models import UserCharacterRelationship as R
    from sqlalchemy import select
    uid = _uid(913500002)
    assert npp.state(uid, 'anna')['status'] == 'mar_single'
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == uid, R.character_id == 'anna'))
        if row is None:
            row = R(user_id=uid, character_id='anna', path_axis=0.0)
            s.add(row)
        row.marital_status = 'mar_married'
        s.commit()
    sub_scenarios.set_for(uid, 'anna', 'stepmom')
    st = npp.state(uid, 'anna')
    assert st['status'] == 'mar_married' and st['sub'] == 'stepmom'
    assert npp.tag_name(st['status'], st['sub']) == 'Отец'

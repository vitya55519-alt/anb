"""V3.116.2 hotfix: Cyrillic look-alike tags, the mandatory [NPC] answer, world lock, text finish, name guard."""
import pytest

from services import long_memory as lm
from services import npc_lines
from services import npc_partner as npp
from services.chat_service import _clean, message_block
from services.text_sanitizer import finish_bubble, finish_message


# ---- 1. broken tags with Cyrillic letters --------------------------------------

@pytest.mark.parametrize('raw', [
    '[ГIRL]Тише, он рядом…[/ГIRL][НPC: Муж]Ты там скоро?[/НPC]',
    '[GIRL]Тише, он рядом…[/ГIRL][NPC: Муж]Ты там скоро?[/NPC]',
    '[ГІRL]Тише, он рядом…[/GIRL]\n[НРС: Муж]Ты там скоро?',
    '[ гirl ]Тише, он рядом…[ / girl ][ нpc : Муж ]Ты там скоро?[/npc]',
])
def test_cyrillic_tags_are_parsed(raw):
    her, npcs = npc_lines.split(raw)
    assert her == 'Тише, он рядом…'
    assert npcs and npcs[0]['name'] == 'Муж' and npcs[0]['text'] == 'Ты там скоро?'


@pytest.mark.parametrize('raw', [
    '[ГIRL]Тише, он рядом…[/ГIRL] [НPC: Муж]Ты там скоро?[/НPC]',
    '[ГIRL] Тише, он рядом…',
    'Тише, он рядом… [/ГIRL]',
])
def test_no_raw_tag_reaches_bubble_or_tts(raw):
    for out in (message_block(raw), _clean(raw), npc_lines.strip_tags(npc_partner_strip(raw))):
        assert 'IRL' not in out and 'PC' not in out and 'Ты там скоро' not in out
        assert 'Тише, он рядом' in out


def npc_partner_strip(t):
    return npp.strip_npc_blocks(t)


# ---- 2. normalization ------------------------------------------------------------

@pytest.mark.parametrize('src,want', [
    ('ну давай…', 'Ну давай…'),
    ('я фыркаю', 'Я фыркаю.'),
    ('«Вот так смотри, Пак', '«Вот так смотри, Пак»'),
    ('Привет!', 'Привет!'),
    ('ладно 😏', 'Ладно 😏'),
    ('— да, иду', '— Да, иду.'),
    ('', ''),
])
def test_finish_bubble(src, want):
    assert finish_bubble(src) == want


def test_finish_message_per_bubble():
    assert finish_message('ну давай\n\nя фыркаю!') == 'Ну давай.\n\nЯ фыркаю!'


def test_npc_bubble_is_finished():
    _her, npcs = npc_lines.split('[GIRL]ок[/GIRL][NPC: Муж]ты там ванну оставила')
    assert npcs[0]['text'] == 'Ты там ванну оставила.'


# ---- 3. direct address → mandatory [NPC] ----------------------------------------

@pytest.mark.parametrize('text', [
    'Артём, как спалось?', 'Артем, как ты смотришь на это?', 'муж, ты где?', 'Эй, начальник, иди сюда',
    'Ну что, Артём?', 'Слушай. Отец, ты спишь?',
])
def test_addressed_partner(text):
    assert npp.addressed_partner(text, 'Артём')


@pytest.mark.parametrize('text', ['а муж где?', 'мой муж скучный', 'Артёмка придёт завтра', 'привет'])
def test_not_addressed(text):
    assert not npp.addressed_partner(text, 'Артём')


def test_direct_note_demands_npc_block():
    n = npp.direct_note('Муж', 'Артём')
    assert 'ОБЯЗАТЕЛЬНО' in n and '[NPC: Муж]' in n and 'Артём' in n


def test_filter_renames_partner_by_name():
    out = npp.filter_npcs([{'name': 'Артём', 'text': 'x', 'pos': 'after'}], 'mar_married', 'friends_wife', True,
                          partner_name='Артём')
    assert out[0]['name'] == 'Муж'
    assert npp.filter_npcs([{'name': 'Артем', 'text': 'x', 'pos': 'after'}], 'mar_married', None, False,
                           partner_name='Артём') == []


# ---- world lock, watching, one timeline ------------------------------------------

def test_world_lock_bans_peaceful_life():
    p = npp.prompt_block('mar_married', 'friends_wife', True, 'secret', world={'world_id': 'zombie', 'setting': 'руины'})
    assert 'WORLD LOCK' in p and 'Зомби-апокалипсис' in p and 'ванна' in p and 'телевизор' in p and 'офис' in p


def test_watching_keeps_him_awake_and_timeline():
    w = npp.prompt_block('mar_married', 'stepmom', True, 'watching', partner_name='Артём')
    s = npp.prompt_block('mar_married', 'stepmom', True, 'secret')
    assert 'WATCHING' in w and 'WATCHING' not in s
    assert 'Артём' in w and 'ONE TIMELINE' in s
    a = npp.prompt_block('mar_married', 'stepmom', True, 'secret', awake=True)
    assert 'AWAKE' in a and 'AWAKE' not in s


# ---- 4. long memory: a name he never typed is not saved -------------------------

def test_name_guard():
    his = 'привет, я Пак, работаю в сервисе'
    assert not lm.name_fact_ok('name', 'Его зовут Фогель', his)
    assert lm.name_fact_ok('name', 'Его зовут Пак', his)
    assert lm.name_fact_ok('car', 'Ездит на BMW', his)
    assert lm.name_fact_ok('name', 'Его зовут Фогель', None)   # legacy callers unchanged

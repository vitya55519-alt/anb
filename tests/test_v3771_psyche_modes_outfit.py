"""V3.84.3: one live psychology per mode, wardrobe garment replaces the default outfit, Karina, bust."""
import json
import re
from pathlib import Path

from services import live_psyche as lp, live_talk, draft_service

ROOT = Path(__file__).resolve().parent.parent


def _src(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def test_midnight_and_uncensored_share_duality_and_draft_sync():
    for blk in (lp.block(midnight=True), lp.block(unc_on=True)):
        low = blk.lower()
        assert 'желание и стыд' in low and 'в одной реплике' in low
        assert 'черновика' in low and 'прорываться' in low          # the nerve reaches the main reply
        assert 'ревность' in low and 'страх' in low                   # conditions held by feeling
        assert 'тянется' in low                                       # inertia
        assert 'от первого лица' in low


def test_depth_differs_between_midnight_and_uncensored():
    assert 'высокая чувственность' in lp.block(midnight=True)
    assert 'фильтров' in lp.block(unc_on=True) and 'высокая чувственность' not in lp.block(unc_on=True)


def test_no_dispatcher_tone_is_forbidden_not_used():
    # the block names the banned phrases only inside the prohibition
    for blk in (lp.block(midnight=True), lp.block(unc_on=True)):
        assert 'никаких «кто первый»' in blk
    assert lp.dispatcher_free('мне страшно, только не отдавай им')
    assert not lp.dispatcher_free('Давай по очереди, кто первый?')
    assert not lp.dispatcher_free('Это договор.')


def test_romance_flirts_without_explicit_text():
    blk = lp.block(romance=True)
    assert 'флиртуй' in blk and 'Без допроса' in blk and 'прямой 18+' in blk
    assert 'ГЛУБИНА' not in blk


def test_invariants_in_every_mode():
    for blk in (lp.block(), lp.block(romance=True), lp.block(midnight=True), lp.block(unc_on=True)):
        assert 'без звёздочек' in blk and 'без скобок' in blk
        assert 'Одно сообщение на ход' in blk
        assert '«бот»' in blk and 'нейросеть' in blk and 'из приюта' in blk
        assert 'Имена' in blk


def test_block_stays_compact():
    assert len(lp.block(unc_on=True)) < 2000
    assert len(lp.block(romance=True)) < 1100


def test_voice_clean_strips_asterisks():
    assert '*' not in lp.voice_clean('*тихо смеюсь* ну ты и **наглый**')
    assert lp.voice_clean('привет') == 'привет'


def test_one_message_all_modes_with_open_cap():
    long = '\n\n'.join(['а' * 300, 'б' * 300, 'в' * 300])
    assert '\n' not in live_talk.one_message(long, live_talk.ONE_MESSAGE_MAX_OPEN)
    assert len(live_talk.one_message(long)) <= live_talk.ONE_MESSAGE_MAX
    assert len(live_talk.one_message(long, live_talk.ONE_MESSAGE_MAX_OPEN)) > live_talk.ONE_MESSAGE_MAX
    src = _src('services/chat_service.py')
    assert 'if not _unc_on and not duo_chat and not foreign and not _as_girl' not in src


def test_old_conflicting_wording_is_gone():
    unc = _src('services/uncensored_unlock.py')
    assert 'open hook or direct command' not in unc
    chat = _src('services/chat_service.py')
    assert 'прямым приказом' not in chat and 'live_psyche' in chat
    d = draft_service.DRAFT_FORMAT_SUFFIX
    assert 'короче и сдержаннее' not in d and 'тем же нервом' in d and 'прорываются' in d


def test_wardrobe_garment_replaces_default_outfit():
    src = _src('services/photo_service.py')
    assert "if wd.get('clothing') and not request.customized:" in src
    assert "pack_outfits=(), gift_outfit=True" in src
    assert 'OUTFIT PRIORITY: she wears exactly this garment' in src
    assert src.index('OUTFIT PRIORITY') < src.index("f'WARDROBE: {wardrobe}")


def test_karina_is_registered_adult_with_big_bust():
    d = json.loads(_src('data/characters/karina_01.json'))
    assert d.get('id', 'karina_01') == 'karina_01'
    assert (ROOT / 'data/references/karina/00_karina_canonical_face.png').exists()
    ps = _src('services/photo_service.py')
    assert re.search(r"'karina_01': '[^']*bust[^']*J cup", ps)
    assert 'karina_01' in _src('services/character_card_service.py')


def test_lexi_and_lana_have_bigger_bust():
    ps = _src('services/photo_service.py')
    assert re.search(r"'lexi_01': '[^']*J cup", ps)
    assert re.search(r"'lana_01': '[^']*K cup", ps)
    assert 'J cup' in _src('data/characters/lexi_01.json')
    assert 'K cup' in _src('data/characters/lana_01.json')
    assert re.search(r"'karina_01': '[^']*enormous[^']*J cup", ps)


def test_director_input_is_detected_and_ruled():
    names = ['Карина']
    assert lp.is_director_input('Карина сделала это пьяной, перепутала мужа с соседом, и теперь ей стыдно', names)
    assert lp.is_director_input('[Карина проспала и теперь ей страшно]', names)
    assert not lp.is_director_input('Карина, ты где?', names)
    assert not lp.is_director_input('Я сделал это и мне стыдно', names)
    r = lp.DIRECTOR_RULE
    assert 'канон сцены' in r and 'только «я»' in r and '1–3' in r and 'бредом' in r
    assert '_director' in _src('services/chat_service.py') and 'cap_sentences' in _src('services/chat_service.py')


def test_cap_sentences_keeps_one_short_bubble():
    long = ' '.join(f'Это длинная фраза номер {i}.' for i in range(12))
    out = lp.cap_sentences(long)
    assert out.count('.') <= 3 and len(out) <= 330 and '\n' not in out
    assert lp.cap_sentences('Мне стыдно. Прости.') == 'Мне стыдно. Прости.'

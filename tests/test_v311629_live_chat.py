"""V3.116.29: live chat — emotional мат + anatomy in «Романтика», the 5-message shock arc, rotated moves instead of
one template, the scene move («поехали в библиотеку»), the scene photo keeps the outfit the card names."""
from __future__ import annotations

import os
import random
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ.setdefault('TELEGRAM_TOKEN', '123:test')
os.environ.setdefault('MINIMAX_API_KEY', 'x')

from services import deepseek_style as ds, live_chat as lc, romance_bounds as rb  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
T0 = datetime(2026, 12, 18, 2, 0, tzinfo=timezone.utc)


# ── shock arc ────────────────────────────────────────────────────────────────

def test_detect_format_cases():
    assert lc.detect_format('давай займёмся сексом') == 'sex'
    assert lc.detect_format('хочу втроём с твоей подругой') == 'group'
    assert lc.detect_format('давай анал') == 'anal'
    assert lc.detect_format('сделай мне минет') == 'oral'
    assert lc.detect_format('как погода у тебя?') == ''
    assert lc.detect_format('расскажи про свой день') == ''


def test_arc_goes_1_to_5_and_the_format_is_done_forever():
    st = lc.load(None)
    stages = []
    # V3.116.95: each step needs a real word from him, not only «ну давай»
    for i, text in enumerate(['давай займёмся сексом', 'ну давай, мне важно, чтобы тебе было хорошо со мной',
                              'я никуда не тороплюсь, просто хочу быть с тобой', 'обещаю, что буду нежным и внимательным',
                              'ты мне очень нравишься, и всё будет так, как ты захочешь']):
        st, stage, fmt = lc.advance(st, text, T0 + timedelta(minutes=i))
        stages.append(stage)
        assert fmt == 'sex'
    assert stages == [1, 2, 3, 4, 5]
    assert 'sex' in st['done'] and not st['active']
    # the second time the same proposal is no shock any more
    st, stage, _ = lc.advance(st, 'давай займёмся сексом', T0 + timedelta(minutes=10))
    assert stage == 0


def test_stop_resets_and_unrelated_talk_pauses():
    st, stage, _ = lc.advance(lc.load(None), 'давай анал', T0)
    assert stage == 1
    st, stage, _ = lc.advance(st, 'как погода?', T0 + timedelta(minutes=1))   # «погода» is not «да»
    assert stage == 0 and st['active'] == 'anal' and st['n'] == 1
    st, stage, _ = lc.advance(st, 'не бойся, я буду очень нежным и рядом', T0 + timedelta(minutes=2))
    assert stage == 2
    st, stage, fmt = lc.advance(st, 'стоп, не надо', T0 + timedelta(minutes=3))
    assert stage == -1 and fmt == 'anal' and not st['active'] and 'anal' not in st['done']
    assert 'СТОП' in lc.note(-1, 'anal') and 'переводишь разговор' in lc.note(-1, 'anal')
    st, stage, _ = lc.advance(st, 'стоп', T0 + timedelta(minutes=4))   # nothing active: nothing to stop
    assert stage == 0


def test_arc_goes_cold_after_the_window():
    st, _, _ = lc.advance(lc.load(None), 'давай анал', T0)
    st, stage, _ = lc.advance(st, 'ну давай', T0 + lc.WINDOW + timedelta(minutes=1))
    assert stage == 0 and not st['active']


def test_note_is_a_game_never_a_refusal():
    for stage in range(1, 5):   # V3.116.36: «sex» keeps 5 steps; the length depends on the step (lc.need)
        n = lc.note(stage, 'sex', hot=True)
        assert f'шаг {stage} из 5' in n and lc.LABELS['sex'] in n
        assert 'не отказ' in n and '«стоп»' in n
    assert 'Это его победа' in lc.note(5, 'sex') and 'захотела' in lc.note(5, 'sex')
    assert lc.note(0, 'sex') == '' and lc.note(6, 'sex') == ''


# ── scene moves ──────────────────────────────────────────────────────────────

def test_detect_move_cases():
    assert lc.detect_move('поехали в библиотеку') == ('going', 'в библиотеку')
    assert lc.detect_move('мы едем в библиотеку') == ('going', 'в библиотеку')
    assert lc.detect_move('вот мы и в библиотеке') == ('arrived', 'в библиотеке')
    assert lc.detect_move('Умница едем домой') == ('going', 'домой')
    assert lc.detect_move('вот мы и дома') == ('arrived', 'дома')
    assert lc.detect_move('пошли ко мне') == ('going', 'к нему домой')
    for text in ('давай перейдём на ты', 'мы в шоке', 'я дома сижу', 'расскажи о себе'):
        assert lc.detect_move(text) == ('', ''), text


def test_move_state_and_note_drop_the_old_room():
    st = lc.move_state('going', 'в библиотеку')
    assert 'направляетесь в библиотеку' in st and 'Прежнее место осталось позади' in st
    note = lc.move_note('going', 'в библиотеку', 'поехали в библиотеку')
    assert note.startswith('[СМЕНА МЕСТА]') and 'шкаф' in note and 'не пиши, что ты всё ещё там' in note


def test_scene_state_block_follows_his_move():
    from services import scene_memory
    blk = scene_memory.state_block('Вы в комнате у шкафа')
    assert 'пока он сам не сменит место' not in blk and 'вы переходите туда' in blk


def test_scene_card_forget():
    from services import scene_card_service as scs
    scs._store[777] = {'zhanna_01': {'at': 9_999_999_999, 'card': {'place': 'у шкафа'}}, 'other': {'at': 1}}
    scs.forget(777, 'zhanna_01')
    assert 'zhanna_01' not in (scs._store.get(777) or {}) and 'other' in scs._store.get(777)


# ── vocabulary: emotional мат + anatomy in «Романтика», porn slang stays «Без цензуры» ─────

def test_crude_hit_separates_emotional_mat_from_porn_slang():
    assert rb.crude_hit('выеби меня, сучка')
    assert rb.crude_hit('хочу твой хуй')
    assert not rb.crude_hit('бля, как хорошо, ты входишь в меня')
    assert not rb.crude_hit('охуеть… твой член такой горячий')
    assert rb.consent_leak('выеби меня, сучка', adult=True)
    assert not rb.consent_leak('пиздец как я тебя хочу, сожми мою грудь', adult=True)


def test_romance_prompt_names_anatomy_and_allows_emotional_mat():
    note = ds.MODE_NOTE['romance']
    assert 'член' in note and 'киска' in note and 'бля' in note and 'без порно-слов' in note
    assert 'хуй' in ds.MODE_NOTE['hot'] and 'МАТ ОБЯЗАТЕЛЕН' in ds.MODE_NOTE['hot']


# ── anti-template ────────────────────────────────────────────────────────────

def test_block_rotates_moves_and_never_repeats_the_last_three():
    blk = ds.block('romance', 'gentle', random.Random(5), shock=(), adult=True)
    m = re.search(r'ХОД ЭТОГО ОТВЕТА: (.+?)\. Закончи (.+?)\.', blk)
    assert m and m.group(1) in ds.MOVES['romance'] and m.group(2) in ds.ENDINGS
    ds._RECENT_MOVES.clear()
    picks = [ds.pick_move('hot', random.Random(i), user=42) for i in range(8)]
    for i in range(1, 8):
        assert picks[i] not in picks[max(0, i - ds.RECENT_KEEP):i]


def test_rules_have_no_rigid_scheme():
    blk = ds.block('talk', 'sassy', random.Random(2), shock=(), adult=False)
    assert 'не по одной схеме' in blk
    assert 'Сначала эмоция на ЕГО слова' not in blk and 'В конце крючок' not in blk
    assert ds.TALK_ADULT_MAT not in blk
    assert ds.TALK_ADULT_MAT in ds.block('talk', 'sassy', random.Random(2), shock=(), adult=True)


def test_shock_block_has_no_sample_lines_and_drops_the_move():
    blk = ds.block('hot', 'playful', random.Random(3), shock=(2, 'oral'), adult=True)
    assert 'УЛОМАЙ МЕНЯ» — шаг 2 из 4' in blk and 'ХОД ЭТОГО ОТВЕТА' not in blk   # V3.116.36: oral = 4 steps
    assert not re.findall(r'^— (.+)$', blk, re.M)   # V3.116.95: no lines to copy — her own words
    assert 'Он: ' not in blk and 'ТОЛЬКО за неё' in blk   # no «Он:» line for DeepSeek to continue as him
    assert ds.clean('[LIRL] Ладно, сдаюсь… [/LIRL]') == 'Ладно, сдаюсь…'
    assert ds.clean('Я тут [SCENE: кухня]') == 'Я тут [SCENE: кухня]'
    duo = '[GIRL] Привет [/GIRL]\n[NPC: Муж] Кто там? [/NPC]'
    assert ds.clean(duo).count('[GIRL]') == 1 and '[/GIRL]' in ds.clean(duo) and '[/NPC]' in ds.clean(duo)
    done = ds.block('hot', 'playful', random.Random(3), shock=(5, 'oral'), adult=True)
    assert 'сама сдалась' in done and 'ХОД ЭТОГО ОТВЕТА' in done


def test_shock_block_has_no_mat_for_a_shy_unconfirmed_one():
    for _ in range(10):
        blk = ds.block('talk', 'shy', random.Random(_), shock=(1, 'group'), adult=False)
        assert 'Бля' not in blk


def test_freshness_bans_the_worn_opener_words_and_question_endings():
    reps = ['Ммм, милый… Отставляю бокал и тянусь к тебе 😏 Что скажешь?',
            'Ммм… милый, отставляю бокал и прижимаюсь 😏 А ты?',
            'Ой, милый, прижимаюсь к тебе сильнее 😏 Хочешь ещё?']
    f = ds.freshness(reps)
    assert '«Ммм»' in f and '«милый»' in f and 'прижимаюсь' in f and '😏' in f and 'без вопроса' in f
    assert ds.freshness(['одно']) == ''


def test_apply_puts_freshness_into_the_style_block():
    msgs = [{'role': 'system', 'content': 'card'}]
    for a in ('Ммм, милый, иду к тебе', 'Ммм… милый, обнимаю'):
        msgs += [{'role': 'user', 'content': 'привет'}, {'role': 'assistant', 'content': a}]
    msgs.append({'role': 'user', 'content': 'иди ко мне'})
    out = ds.apply(msgs, 'romance', rng=random.Random(1), force=True)
    style = [m['content'] for m in out if m['role'] == 'system' and m['content'].startswith(ds.HEAD)]
    assert style and 'СВЕЖЕСТЬ' in style[0]


# ── wiring ───────────────────────────────────────────────────────────────────

def test_chat_service_wiring():
    src = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
    assert '_lc.register_turn' in src and '[SHOCK_ARC]' in src and '[SCENE_MOVE]' in src
    assert 'scene_card_service.forget' in src and '_lc.move_state' in src
    assert 'not _shock_on' in src and 'set_turn_extras' in src
    assert 'character_id not in DIRTY_FROM_START' in src


def test_model_has_shock_column():
    from models.relationship_models import UserCharacterRelationship as R
    assert 'shock_json' in R.__table__.columns


def test_prompt_parts_diagnostic():
    src = (ROOT / 'services' / 'prompt_budget.py').read_text(encoding='utf-8')
    assert '[PROMPT_PARTS]' in src


# ── scene photo keeps the outfit the card names (owner: «на фото из одежды это платье») ──

def test_spicy_scene_outfits_keep_the_named_garments():
    from data import scene_outfits as SO
    rw = SO.SCENE_PHOTO_OUTFITS['rain_window']['outfit_prompt_spicy_en']
    assert 'sweater' in rw and 'thigh-high socks' in rw and 'not a dress' in rw
    keys = {'home_sofa': 'crop top', 'morning_bed': 'camisole', 'night_club': 'corset', 'rooftop_city': 'trench',
            'pool_day': 'one-piece', 'car_night': 'leather biker jacket', 'mirror_selfie': 'crop top',
            'cafe_morning': 'cardigan', 'private_bedroom': 'garter belt', 'kitchen_cooking': 'apron'}
    for sid, word in keys.items():
        assert word in SO.SCENE_PHOTO_OUTFITS[sid]['outfit_prompt_spicy_en'], sid


def test_photo_service_pins_the_builder_outfit_and_place():
    src = (ROOT / 'services' / 'photo_service.py').read_text(encoding='utf-8')
    assert "_bspec.get('outfit')" in src and 'pinned_outfit = True' in src
    assert "location = str(_bspec['location'])" in src


# ── screenshot «мы в машине едем в приют — что ты несёшь?» ──────────────────

def test_fresher_scene_card_beats_an_old_pinned_state():
    from services import scene_memory as sm
    assert 'в машине' in sm.fresher_state('у стены в подворотне', 100.0, {'place': 'в машине'}, 200.0)
    assert sm.fresher_state('Вы направляетесь в приют', 300.0, {'place': 'в машине'}, 200.0) == 'Вы направляетесь в приют'
    assert sm.fresher_state('у окна', 100.0, {}, 0.0) == 'у окна'
    src = (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')
    assert 'scene_memory.fresher_state(' in src and 'scene_card_service.current_at(' in src


def test_comma_after_a_sentence_end_is_dropped():
    from services import text_sanitizer as ts
    assert ts.finish_bubble('кусая губу., Входи уже') == 'Кусая губу. Входи уже.'
    assert ts.finish_bubble('Ну..., ладно') == 'Ну..., ладно.'


# ── V3.116.29: a course / clinic bought for one heroine can be bought again for another ──────────────────────
def test_body_shop_is_per_heroine_for_courses_and_clinic(monkeypatch):
    import sys
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool
    from models.app_models import User, UserBodyItem
    from models.waifu_models import Base
    from services import body_fx as B, db
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    original = db.SessionLocal
    for name, module in list(sys.modules.items()):
        if name.startswith('services.') and getattr(module, 'SessionLocal', None) is original:
            monkeypatch.setattr(module, 'SessionLocal', sessions)
    monkeypatch.setattr(B, 'SessionLocal', sessions)
    tg = 7311629
    with sessions() as s:
        s.add(User(telegram_id=str(tg), photo_credits=5000, bonus_peaches=0))
        s.commit()
    for iid in ('clinic_lips', 'fitness', 'push_bra'):
        assert B.buy(tg, iid)['status'] == 'bought'
        assert B.buy(tg, iid)['status'] == 'already_owned'          # one is waiting in the bag
    assert B.use(tg, 'zhanna_01', 'clinic_lips')['ok'] and B.use(tg, 'zhanna_01', 'fitness')['ok']
    assert B.use(tg, 'zhanna_01', 'push_bra')['status'] == 'on'
    hers = {r['id']: r for r in B.shop_view(tg, None, 'zhanna_01')['items']}
    other = {r['id']: r for r in B.shop_view(tg, None, 'dilara_01')['items']}
    assert hers['clinic_lips']['on_her'] and not hers['clinic_lips']['owned']
    assert not other['clinic_lips']['owned'] and not other['clinic_lips']['on_her']   # buyable for Дилара
    assert other['push_bra']['owned'] and not other['push_bra']['on_her']            # underwear: one for all
    assert B.buy(tg, 'clinic_lips')['status'] == 'bought' and B.buy(tg, 'fitness')['status'] == 'bought'
    assert B.buy(tg, 'push_bra')['status'] == 'already_owned'
    assert B.use(tg, 'dilara_01', 'clinic_lips')['ok'] and B.use(tg, 'dilara_01', 'push_bra')['status'] == 'on'
    with sessions() as s:
        assert s.get(UserBodyItem, (tg, 'clinic_lips')).paid_total == 1600
        assert int(s.scalar(select(User).where(User.telegram_id == str(tg))).photo_credits) == 5000 - 800 * 2 - 400 * 2 - 250
    html = Path('webapp/index.html').read_text(encoding='utf-8')
    assert "it.on_her" in html and "'/webapp/api/body/use', { item_id: it.id }" in html

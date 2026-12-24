"""V3.116.76 (owner: «общение как с живым человеком», «романтику не про секс, чтобы мягко переводил в без цензуры»,
«статус бесплатный пункт, я ее муж», «поломалась, поревновала, потом согласилась»)."""
import asyncio
import contextvars
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import main
from models.app_models import User
from models.relationship_models import UserCharacterRelationship as Rel
from models.waifu_models import Base
from services import chat_service as cs
from services import consent_service
from services import deepseek_style as ds
from services import live_chat, live_talk, marital_arcs as mar, minor_guard, romance_bounds as rb, trophy_service
from services import wife_game as wg
from services.db import SessionLocal, engine
from services.llm_provider_service import LLMResult
from services.user_service import ensure_user

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
NOW = datetime(2026, 12, 24, 12, 0)


@pytest.fixture(autouse=True, scope='module')
def _db():
    Base.metadata.create_all(engine)


def _tg():
    tg = 6_760_000_000 + random.randrange(10 ** 6)
    ensure_user(tg, 'Витя', language_code='ru')
    return tg


# ── «я её муж» game ──────────────────────────────────────────────────────────

def test_the_ask_is_heard_and_ordinary_talk_is_not():
    for t in ('переспи с другим', 'спи с другим, я разрешаю', 'разрешаю изменить мне', 'измени мне', 'отдайся другому',
              'хочу чтобы ты переспала с другим', 'а давай ты с соседом переспишь', 'Мы женаты. Спи с другим мужчиной',
              'хочу посмотреть как ты с другим'):
        assert wg.is_cheat_ask(t), t
    for t in ('ты спала с другим?', 'не смей спать с другим', 'запрещаю спать с другими', 'ты мне изменяешь?',
              'спи с другим одеялом', 'можешь изменить настройки', 'пора спать', 'мы с другом пошли пить', 'поспи с котом'):
        assert not wg.is_cheat_ask(t), t


def test_the_ask_is_not_taken_as_yes_to_her_photo(monkeypatch):
    class Msg:
        role, media_url, content = 'assistant', None, 'хочешь покажу, в чём я сейчас? жми на камеру внизу 👀'
    monkeypatch.setattr('services.memory_service.get_recent_messages', lambda *a: [Msg])
    assert main._accepts_her_photo_offer(1, 'anna_01', 'давай')
    assert not main._accepts_her_photo_offer(1, 'anna_01', 'давай ты переспишь с другим')


def test_heuristic_and_judge_words():
    assert wg.heuristic('стоп') == 'stop' and wg.heuristic('а стоп-слово у нас будет') != 'stop'
    assert wg.heuristic('ты обязана') == 'rude' and wg.heuristic('или я уйду') == 'rude'
    assert wg.heuristic('ну давай пожалуйста') == 'weak'
    assert wg.heuristic('я люблю только тебя и всегда буду рядом') == 'yes'
    assert wg.parse_verdict('ОТВЕТИЛ') == 'yes' and wg.parse_verdict('слабо.') == 'weak'
    assert wg.parse_verdict('ГРУБО') == 'rude' and wg.parse_verdict('не знаю') == ''


def test_five_doubts_then_yes_and_shorter_the_next_time():
    st, turn = wg.advance({}, 'переспи с другим', now=NOW)
    assert (turn['kind'], turn['step'], turn['n'], turn['total']) == ('ask', 'shock', 1, 5)
    st, turn = wg.advance(st, 'ну давай', 'weak', now=NOW)
    assert turn['kind'] == 'weak' and turn['n'] == 1
    for n, step in enumerate(('jealousy', 'fear', 'curiosity', 'terms'), start=2):
        st, turn = wg.advance(st, 'объясняю', 'yes', now=NOW)
        assert (turn['kind'], turn['step'], turn['n']) == ('ask', step, n)
    st, turn = wg.advance(st, 'согласен на всё', 'yes', now=NOW)
    assert turn['kind'] == 'give' and not st['active'] and st['wins'] == 1
    st2, morning = wg.advance(st, 'доброе утро', now=NOW + timedelta(hours=8))
    assert morning == {'kind': 'morning'}
    _st, turn = wg.advance(st2, 'спи с другим', now=NOW + timedelta(hours=9))
    assert (turn['step'], turn['total']) == ('again', 3)


def test_rude_moves_back_she_sulks_and_thaws_stop_closes_daily_talk_waits():
    st, _ = wg.advance({}, 'переспи с другим', now=NOW)
    st, _ = wg.advance(st, 'ты у меня одна', 'yes', now=NOW)
    st, turn = wg.advance(st, 'ты обязана', 'rude', now=NOW)
    assert turn['kind'] == 'rude' and turn['n'] == 1 and st['sulk']
    st, turn = wg.advance(st, 'ну чего ты', 'weak', now=NOW)
    assert turn['kind'] == 'sulk'
    st, turn = wg.advance(st, 'прости меня, я дурак', 'yes', now=NOW)
    assert turn['kind'] == 'thaw' and not st['sulk'] and turn['n'] == 1
    same, turn = wg.advance(st, 'что на ужин?', 'other', now=NOW)
    assert turn == {} and same['i'] == st['i'] and same['active']
    closed, turn = wg.advance(st, 'стоп', 'stop', now=NOW)
    assert turn == {'kind': 'stop'} and not closed['active'] and not closed.get('wins')
    assert not wg.fresh(st, NOW + timedelta(hours=80))['active']


def test_every_turn_has_a_note_and_she_does_not_say_yes_early():
    for step in wg.DOUBTS:
        turn = {'kind': 'ask', 'n': 1, 'total': 5, 'step': step}
        assert 'ещё НЕ согласна' in wg.note(turn) and wg.examples(turn)
    for kind in ('weak', 'rude', 'sulk', 'thaw'):
        turn = {'kind': kind, 'n': 2, 'total': 5, 'step': 'fear'}
        assert wg.note(turn) and wg.stage_text(turn) and wg.examples(turn)
    assert 'согласилась' in wg.note({'kind': 'give'}) and 'стоп' not in wg.note({'kind': ''})
    assert 'Сразу прекращаешь' in wg.note({'kind': 'stop'})


def test_state_is_stored_next_to_the_arc_and_the_judge_is_asked(monkeypatch):
    uid, asked = ensure_user(_tg(), 'Витя'), []

    async def fake(messages, **kw):
        asked.append(kw['purpose'])
        return LLMResult('ОТВЕТИЛ', 'nanogpt', 'x', True, '')
    monkeypatch.setattr('services.llm_provider_service.generate_text', fake)
    turn = asyncio.run(wg.register_turn(uid, 'lexi', 'переспи с другим'))
    assert turn['step'] == 'shock' and asked == []          # the ask itself needs no judge
    turn = asyncio.run(wg.register_turn(uid, 'lexi', 'я тебя люблю и никуда не денусь', 'Ты охуел?'))
    assert turn['step'] == 'jealousy' and asked == [wg.PURPOSE]
    assert wg.active(uid, 'lexi') and not wg.free_wife(uid, 'lexi')
    wg.set_free_wife(uid, 'lexi', True)
    assert wg.free_wife(uid, 'lexi') and wg.active(uid, 'lexi')
    wg.set_free_wife(uid, 'lexi', False)                    # another status pick closes the game
    assert not wg.active(uid, 'lexi') and not wg.free_wife(uid, 'lexi')


# ── the chat turn ────────────────────────────────────────────────────────────

def _wife(tg, char='anna_01'):
    uid = ensure_user(tg, 'Витя')
    with SessionLocal() as s:
        s.add(Rel(user_id=uid, character_id=char, path_axis=0.0, marital_status='mar_wife'))
        s.commit()
    return uid


def _turn(tg, text, monkeypatch, *, mode_on, char='anna_01', answer='Ты охуел?) ||| Я твоя жена'):
    cap = []

    async def fake(messages, **kw):
        cap.append(messages)
        return LLMResult('ОТВЕТИЛ' if kw.get('purpose') == wg.PURPOSE else answer, 'minimax', 'MiniMax-M3', True, '')
    monkeypatch.setattr(cs, 'generate_text', fake)
    monkeypatch.setattr('services.llm_provider_service.generate_text', fake)
    monkeypatch.setattr('services.girl_of_day.current', lambda now=None: None)
    monkeypatch.setattr('services.explicit_mode.is_on', lambda user: mode_on)
    monkeypatch.setattr(cs, '_adult_ok', lambda t: True)

    def go():
        box = {}
        live_chat.VICTORY.set(box)
        out = asyncio.run(cs.reply(tg, 'Витя', text, language_code='ru', character_id=char))
        return out, box
    out, box = contextvars.copy_context().run(go)
    system = '\n'.join(str(m['content']) for m in cap[-1] if m['role'] == 'system')
    return out, box, system


def test_wife_has_doubts_in_uncensored_and_the_app_gets_the_counter(monkeypatch):
    tg = _tg()
    _wife(tg)
    _out, box, system = _turn(tg, 'переспи с другим', monkeypatch, mode_on=True)
    assert 'УЛОМАЙ МЕНЯ' in system and 'сомнение 1 из 5' in system and 'ШОК' in system
    assert box == {'doubt': {'n': 1, 'total': 5}}


def test_romance_leads_to_uncensored_and_runs_no_game(monkeypatch):
    tg = _tg()
    uid = _wife(tg)
    out, box, system = _turn(tg, 'переспи с другим', monkeypatch, mode_on=False,
                             answer='Хорошо, раздеваюсь для тебя и иду к нему трахаться.')
    assert 'УЛОМАЙ МЕНЯ' not in system and box == {} and not wg.active(uid, 'anna_01')
    assert 'РОМАНТИКА — МЯГКИЙ ПЕРЕХОД' in system and 'ТЕМП РОМАНТИКИ' in system
    assert 'ез цензуры' in out                                   # the played-out answer became her own redirect


def test_the_dirty_from_start_girl_is_bold_but_not_sexual_in_romance(monkeypatch):
    tg = _tg()
    _out, _box, system = _turn(tg, 'привет', monkeypatch, mode_on=False, char='agata_01', answer='привет)')
    assert cs.ROMANCE_BOLD_LINE in system and cs.TENDER_DIRTY_LINE not in system


def test_story_earned_wife_still_gets_the_finale_and_the_free_wedding_does_not():
    tg = _tg()
    uid = _wife(tg)

    class Ctx:
        telegram_id, character_id = tg, 'anna_01'
    assert not trophy_service._free_wife(Ctx, 'mar_wife')
    wg.set_free_wife(uid, 'anna_01', True)
    assert trophy_service._free_wife(Ctx, 'mar_wife') and not trophy_service._free_wife(Ctx, 'mar_with_you')


# ── the free wedding: «когда свободна, а потом свадьба» ──────────────────────

def test_the_proposal_and_the_calling_off_are_heard():
    for yes in (mar.PROPOSAL_TEXT, mar.PROPOSAL_TEXT_EN, 'выйдешь за меня?', 'пойдешь за меня замуж',
                'замуж за меня пойдёшь?', 'стань моей женой', 'давай поженимся!'):
        assert mar.is_proposal(yes), yes
    for no in ('выйди за меня на смену', 'выходи за мной во двор', 'пойдешь за меня за хлебом?',
               'если бы ты вышла за меня', 'за меня не переживай', 'расскажи про свадьбу'):
        assert not mar.is_proposal(no), no
    for off in ('свадьбы не будет', 'я передумал жениться', 'передумал', 'шучу)', 'отменяем свадьбу',
                'это я пошутил про свадьбу'):
        assert mar._CALL_OFF.search(off), off
    for keep in ('я передумал идти в кино', 'шучу что ли, конечно да', 'свадьба будет у моря', 'не будет гостей'):
        assert not mar._CALL_OFF.search(keep), keep


def test_free_wedding_goes_step_by_step_and_can_be_called_off():
    tg = _tg()

    def say(text, status='mar_single'):
        step, note = mar.wedding_turn(tg, 'anna_01', status, text)
        assert not step or note.startswith('ИСТОРИЯ «Свадьба»')
        return step

    assert say('привет') == '' and not mar.engaged(tg, 'anna_01')
    assert say(mar.PROPOSAL_TEXT) == 'propose' and mar.engaged(tg, 'anna_01')
    assert [say(t) for t in ('я серьёзно', 'какое платье?', 'позовём маму', 'поехали')] \
        == ['yes', 'prepare', 'prepare', 'day']
    assert not mar.engaged(tg, 'anna_01') and mar.WEDDING_DAY == 4
    assert say('выходи за меня') == 'propose' and say('передумал') == 'cancel' and not mar.engaged(tg, 'anna_01')
    assert say('выходи за меня', 'mar_married') == ''                  # she is taken
    assert say('выходи за меня', 'mar_with_you') == 'propose'
    assert say('привет', 'mar_boyfriend') == '' and not mar.engaged(tg, 'anna_01')   # the status moved on


def test_the_big_wedding_and_the_free_one_never_run_together():
    tg = _tg()
    wedding = mar.ARCS['wedding']
    assert wedding.title_ru == 'Пышная свадьба'
    mar.wedding_turn(tg, 'anna_01', 'mar_single', mar.PROPOSAL_TEXT)
    mar.start(tg, 'anna_01', wedding, 0)                                # he bought the ring instead
    assert not mar.engaged(tg, 'anna_01')
    assert mar.wedding_turn(tg, 'anna_01', 'mar_single', mar.PROPOSAL_TEXT) == ('', '')


def test_the_wedding_happens_in_the_chat_and_she_becomes_his_wife(monkeypatch):
    tg = _tg()
    uid = ensure_user(tg, 'Витя')
    _out, box, system = _turn(tg, mar.PROPOSAL_TEXT, monkeypatch, mode_on=False, answer='Ты серьёзно?..')
    assert 'ИСТОРИЯ «Свадьба», шаг «Предложение»' in system and box == {}
    # his 5th message is the newcomer's scripted-selfie slot: it must not swallow the wedding
    for text in ('да, серьёзно', 'какое платье хочешь?', 'всё готово'):
        _out, box, system = _turn(tg, text, monkeypatch, mode_on=False, answer='хорошо)')
        assert 'ИСТОРИЯ «Свадьба»' in system and box == {}
    _out, box, system = _turn(tg, 'идём расписываться', monkeypatch, mode_on=False, answer='Муж мой...')
    assert 'СЕГОДНЯ ваш день' in system and box == {'married': True}
    with SessionLocal() as s:
        row = s.query(Rel).filter_by(user_id=uid, character_id='anna_01').one()
        assert (row.marital_status, row.sub_scenario) == ('mar_wife', None)
    assert wg.free_wife(uid, 'anna_01')                                 # the game is open, no finale trophy
    _out, box, system = _turn(tg, 'выходи за меня', monkeypatch, mode_on=False, answer='уже вышла)')
    assert 'ИСТОРИЯ «Свадьба»' not in system and box == {}


def test_the_wife_status_is_not_bought_and_the_page_offers_the_proposal(monkeypatch):
    from aiohttp.test_utils import make_mocked_request
    tg = _tg()
    consent_service.accept(tg)
    monkeypatch.setattr(main.webapp_service, 'validate_init_data', lambda s: [('user', '{}')])
    monkeypatch.setattr(main.webapp_service, 'init_data_user', lambda pairs: {'id': tg})

    def post(status):
        req = make_mocked_request('POST', '/webapp/api/chat/marital?init_data=x')

        async def body():
            return {'character_id': 'anna_01', 'status': status}
        req.json = body
        r = asyncio.run(main._webapp_api_chat_marital(req))
        return r.status, json.loads(r.body)

    def page(lang='ru'):
        req = make_mocked_request('GET', f'/webapp/api/marital/arc?init_data=x&character_id=anna_01&lang={lang}')
        return json.loads(asyncio.run(main._webapp_api_marital_arc(req)).body)

    assert post('mar_wife')[0] == 400 and post('mar_with_you')[0] == 400
    data = page()
    assert data['can_propose'] and not data['engaged'] and data['proposal_text'] == mar.PROPOSAL_TEXT
    assert page('en')['proposal_text'] == mar.PROPOSAL_TEXT_EN
    mar.wedding_turn(tg, 'anna_01', 'mar_single', mar.PROPOSAL_TEXT)
    data = page()
    assert data['engaged'] and not data['can_propose']
    assert post('mar_boyfriend')[0] == 200 and not mar.engaged(tg, 'anna_01')   # a new status ends the engagement
    data = page()
    assert not data['can_propose'] and not data['engaged']


def test_a_teen_simile_is_cut_out_of_her_reply():
    for said, kept in (('колени трясутся, будто мне шестнадцать. «Иди сюда, муж»', 'колени трясутся. «Иди сюда, муж»'),
                       ('краснею, как в пятнадцать лет, и целую тебя', 'краснею, и целую тебя'),
                       ('сердце колотится, словно мне снова 16!', 'сердце колотится!'),
                       ('мне опять семнадцать, что ли…', 'что ли…')):
        assert minor_guard.filter_reply(said) == (kept, 'age'), said
    for said in ('жду тебя как в 15 минут назад', 'отдала мне опять 15 персиков', 'вернусь как будто в 17 часов'):
        assert minor_guard.filter_reply(said) == (said, ''), said


# ── Romance words, live messages ─────────────────────────────────────────────

def test_live_voice_is_warm_in_romance_and_short_messages():
    def go():
        ds.set_turn_extras(adult=True, warm=True, user=1)
        return ds.block('romance', 'sassy', random.Random(3), taboo=True)
    warm = contextvars.copy_context().run(go)
    assert 'тепло и поддержка, не секс' in warm and 'киска' not in warm and '|||' in warm
    assert 'живой человек в мессенджере' in warm

    def wife():
        ds.set_turn_extras(adult=True, wife={'kind': 'ask', 'n': 3, 'total': 5, 'step': 'fear'})
        return ds.block('hot', 'sassy', random.Random(3))
    blk = contextvars.copy_context().run(wife)
    assert 'УЛОМАЙ МЕНЯ' in blk and 'СТРАХ' in blk and any(x in blk for x in wg.EXAMPLES['fear'])
    for arch, lines in ds.WARM_EXAMPLES.items():
        assert arch in ds.MANNER and any('ез цензур' in she for _, she in lines), arch


def test_short_messages_survive_and_extra_ones_are_joined():
    four = 'раз.\n\nдва.\n\nтри.\n\nчетыре.'
    assert live_talk.one_message(four) == 'раз. два. три. четыре.'
    assert live_talk.one_message(four, bubbles=3) == 'раз.\n\nдва.\n\nтри. четыре.'
    assert cs._cap_bubbles('Раз. Два.\n\nТри.\n\nЧетыре. Пять.', limit=3, hard=760) == 'Раз. Два.\n\nТри.'


def test_a_cut_inside_her_quoted_words_is_closed():
    out = cs._cap_bubbles('Слушай.\n\n«Я твоя жена. И сама выбираю. Всегда.»', limit=3, hard=760)
    assert out.count('«') == out.count('»') == 1


def test_the_morning_after_her_yes_comes_first():
    def go():
        ds.set_turn_extras(adult=True, wife={'kind': 'morning'})
        return ds.block('hot', 'sassy', random.Random(5), taboo=True)
    blk = contextvars.copy_context().run(go)
    assert 'своё «да»' in blk and any(x in blk for x in wg.EXAMPLES['morning'])


def test_romance_lines_name_the_button():
    assert '«Без цензуры»' in rb.level_block(3, adult=True) and 'не про секс' in rb.level_block(3, adult=True)
    assert 'Без цензуры' in cs.ROMANCE_BOLD_LINE


def test_only_the_last_of_her_short_messages_has_the_play_button():
    insert = HTML.split('\nfunction insertChatReply(')[1].split('\nfunction ')[0]
    assert 'ts: null, mute: true }));' in insert and 'mute: i < a.length - 1, cont: true' in insert
    assert 'm.content && !m.mute) ? ` data-say=' in HTML and '.msg.cont .th-h { display: none; }' in HTML
    assert 'mute: p.mute, cont: p.cont' in HTML


def test_app_has_the_proposal_the_counter_and_the_switch():
    assert "'mar_divorced', 'mar_open'];" in HTML and 'marital_wife_pick' not in HTML
    arc = HTML.split('\nasync function loadMaritalArc(')[1].split('\nasync function openMaritalStep(')[0]
    assert "L.arc_ring + ' · ' + L.marital_free" in arc and 'proposeInChat(c, j.proposal_text)' in arc
    assert 'j.engaged' in arc and 'queueChatText(text)' in arc and 'id="charMaritalChips"></div><div class="marc" id="charWed">' in HTML
    assert "j.married && CHAT) { CHAT.marital = 'mar_wife'" in HTML
    assert "extra = {**(extra or {}), 'married': True}" in (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "R('Сомневается… {0} из {1}', j.doubt.n, j.doubt.total)" in HTML
    # drawn where her answer lands: ``box`` and ``duoPlayed`` live only in insertChatReply
    insert = HTML.split('\nfunction insertChatReply(')[1].split('\nfunction ')[0]
    assert 'j.doubt' in insert and 'j.doubt' not in HTML.split('\nfunction renderChatReply(')[1].split('\nfunction ')[0]
    assert 'async function chatUncensored(' in HTML and "h.action === 'uncensored'" in HTML
    main_src = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "'action': 'uncensored'" in main_src and "'doubt': _victory['doubt']" in main_src
    hint = main_src.split("payload.setdefault('chat_hint', {'text': '")[1].split("'")[0]
    ruk = json.loads(HTML.split('\nconst RUK = ')[1].split(';\n')[0])
    ruv = json.loads(HTML.split('\nconst RUV = ')[1].split(';\n')[0])
    assert hint in ruk and 'Сомневается… {0} из {1}' in ruk
    assert all(len(v) == len(ruk) for v in ruv.values())

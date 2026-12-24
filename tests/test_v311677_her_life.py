"""V3.116.77 (owner: «в какое время ни напиши — в примерочной, а я продаю… безмозглый заскриптованный NPC»): her
day is written by the model per (user, heroine) and goes on from day to day; an ordinary talk answers what he
wrote instead of a random «move»; «live» photo teasers come from the same day."""
import asyncio
import json
import random

import pytest

from models.waifu_models import Base
from services import deepseek_style as ds
from services import her_life
from services import live_situation_service as lss
from services import llm_provider_service as llm
from services import memory_service
from services.db import engine
from services.llm_provider_service import LLMResult
from services.user_service import ensure_user

DAY = {'утро': 'Сижу в очереди в МФЦ с талоном А47 и злюсь на автомат.',
       'день': 'Разбираю заказ для Марины, она опять передумала с цветом штор.',
       'вечер': 'Иду к Лейле забирать своего рыжего кота, он у неё гостил.',
       'ночь': 'Лежу и листаю объявления о квартирах с балконом.',
       'на_уме': 'Хозяйка квартиры подняла аренду на пять тысяч, и я считаю это наглостью.',
       'спросить': 'Стоит ли торговаться с хозяйкой или сразу искать новую?',
       'завтра': 'В субботу смотрю однушку у метро.'}


@pytest.fixture(autouse=True, scope='module')
def _db():
    Base.metadata.create_all(engine)


@pytest.fixture(autouse=True)
def _clean():
    her_life._failed.clear()
    her_life._building.clear()
    yield


def _who():
    tg = 6_770_000_000 + random.randrange(10 ** 6)
    return ensure_user(tg, 'Витя', language_code='ru'), tg


def _llm(monkeypatch, *texts):
    calls = []
    left = list(texts)

    async def fake(messages, *, max_tokens=None, temperature=None, purpose=''):
        calls.append({'purpose': purpose, 'messages': messages})
        text = left.pop(0) if len(left) > 1 else left[0]
        return LLMResult(text=text, provider='test', model='test')
    monkeypatch.setattr(llm, 'generate_text', fake)
    return calls


def _json(**extra):
    return 'вот:\n```json\n' + json.dumps({**DAY, **extra}, ensure_ascii=False) + '\n```'


def test_parse_reads_the_day_and_drops_bad_fields():
    got = her_life.parse(_json(вечер='Забираю племянника из школы.'))
    assert got['на_уме'] == DAY['на_уме'] and got['утро'] == DAY['утро'] and 'вечер' not in got
    assert her_life.parse('не знаю') is None
    assert her_life.parse(json.dumps({'утро': 'а', 'день': 'б'}, ensure_ascii=False)) is None
    assert her_life.parse(json.dumps({'на_уме': 'x', 'утро': 'а'}, ensure_ascii=False)) is None


def test_the_day_is_written_once_and_the_reply_reads_it(monkeypatch):
    uid, tg = _who()
    calls = _llm(monkeypatch, _json())

    async def twice():
        return await her_life.ensure(uid, tg, 'anna_01'), await her_life.ensure(uid, tg, 'anna_01')
    first, second = asyncio.run(twice())
    assert first == second and len(calls) == 1 and calls[0]['purpose'] == 'her_life'
    asked = calls[0]['messages'][1]['content']
    assert 'Героиня (взрослая женщина)' in asked and 'Сегодня' in asked

    note = her_life.directive(uid, tg, 'anna_01')
    assert note.startswith(her_life.HEAD)
    assert 'На уме: ' + DAY['на_уме'] in note and 'Хочется у него спросить' in note
    assert any(f'Сейчас: {DAY[p]}' in note for p in her_life.PARTS)
    assert 'Сначала ответь на то, что сказал и спросил ОН' in note
    first = her_life.directive(uid, tg, 'anna_01', opening=True)
    assert DAY['на_уме'] in first and 'сказал и спросил ОН' not in first


def test_a_told_story_is_not_started_again(monkeypatch):
    uid, tg = _who()
    _llm(monkeypatch, _json())
    asyncio.run(her_life.ensure(uid, tg, 'anna_01'))
    memory_service.save_message(uid, 'anna_01', 'assistant',
                                'представляешь, хозяйка квартиры подняла аренду на пять тысяч, это наглость')
    note = her_life.directive(uid, tg, 'anna_01')
    assert 'Про это ты уже рассказывала' in note and 'На уме: ' not in note


def test_without_a_day_she_makes_it_up_and_a_failure_waits(monkeypatch):
    uid, tg = _who()
    calls = _llm(monkeypatch, 'ой')
    assert 'придумай сама' in her_life.directive(uid, tg, 'anna_01')

    async def twice():
        return await her_life.ensure(uid, tg, 'anna_01'), await her_life.ensure(uid, tg, 'anna_01')
    assert asyncio.run(twice()) == (None, None) and len(calls) == 2   # asked once more, then left alone


def test_the_next_day_goes_on_from_the_last_one(monkeypatch):
    uid, tg = _who()
    her_life._save(uid, 'anna_01', {**DAY, 'day': '2001-01-01'})
    calls = _llm(monkeypatch, _json())
    note = her_life.directive(uid, tg, 'anna_01')
    assert 'В прошлый раз у тебя было' in note and DAY['завтра'] in note
    asyncio.run(her_life.ensure(uid, tg, 'anna_01'))
    asked = calls[0]['messages'][1]['content']
    assert 'Предыдущие дни' in asked and DAY['завтра'] in asked
    # his other girls are not to live the same story
    asyncio.run(her_life.ensure(uid, tg, 'alisa_01'))
    assert 'такие же сюжеты' in calls[1]['messages'][1]['content']


def test_a_wiped_dialog_wipes_her_days(monkeypatch):
    uid, tg = _who()
    _llm(monkeypatch, _json())
    asyncio.run(her_life.ensure(uid, tg, 'anna_01'))
    assert her_life.entries(uid, 'anna_01')
    memory_service.reset_conversation(uid, 'anna_01')
    assert not her_life.entries(uid, 'anna_01')


def test_the_live_teaser_comes_from_her_day(monkeypatch):
    uid, tg = _who()
    _llm(monkeypatch, _json())
    sit = asyncio.run(lss._from_her_day(tg, 'anna_01', 'evening', uid))
    assert sit['seed'] == DAY['вечер'] and sit['key'] == 'life_evening' and DAY['вечер'] in sit['intro']
    assert DAY['вечер'] in lss._system_prompt('evening', sit, 'Анна', '', [])
    assert 'примерочн' not in lss._system_prompt('evening', sit, 'Анна', '', [])


def test_the_live_teaser_without_a_day_is_left_to_her(monkeypatch):
    uid, tg = _who()
    _llm(monkeypatch, 'нет')
    sit = asyncio.run(lss._from_her_day(tg, 'anna_01', 'day', uid))
    assert sit['key'] == 'now_day' and 'придумай сама' in sit['intro']


@pytest.mark.parametrize('said, want', [
    ('привет', 'поздоровался'),
    ('ну ясно', 'написал коротко'),
    ('что делаешь?', 'спрашивает о тебе'),
    ('[Якорь образа: в платье] как прошёл день', 'спрашивает о тебе'),
    ('а ты как считаешь, стоит менять работу?', 'задал вопрос'),
    ('меня сегодня начальник довёл до белого каления', 'а у тебя такого сегодня не было'),
    ('смотрел фильм про космос, финал странный', 'по-настоящему'),
])
def test_an_ordinary_talk_answers_what_he_wrote(said, want):
    note = ds.block('talk', said=said)
    assert 'НА ЕГО СООБЩЕНИЕ' in note and want in note and 'ХОД ЭТОГО ОТВЕТА' not in note
    assert 'ХОД ЭТОГО ОТВЕТА' in ds.block('hot', said=said)


def test_a_question_about_his_life_is_not_about_hers():
    assert 'не про твою' in ds.react_line('а ты что думаешь, увольняться мне?')
    assert 'не про твою' not in ds.react_line('а ты веришь в гороскопы, скажи честно?')


def test_a_detail_she_just_said_is_not_described_again():
    assert her_life.told('Сижу на подоконнике с бокалом вина, в ушах старый джаз.',
                         ['сижу на подоконнике, вино, в ушах джаз)'])
    assert not her_life.told('Сижу на подоконнике с бокалом вина, в ушах старый джаз.',
                             ['когда ты придёшь, я тебя очень буду ждать сегодня вечером'])


def test_her_line_is_never_answered_by_the_editor(monkeypatch):
    from types import SimpleNamespace
    from services import chat_service as cs
    seen = []

    async def fake(messages, **kw):
        seen.append(messages)
        return SimpleNamespace(text='<<<\nты где стоишь-то?\n>>>')
    monkeypatch.setattr(cs, 'generate_text', fake)
    # three questions are ordinary chat: no editor at all
    line = 'посреди дороги? ты где стоишь? что с ней?'
    assert asyncio.run(cs._rewrite_if_needed([], 'машина заглохла', line, {'name': 'Карина'})) == line
    assert not seen
    out = asyncio.run(cs._rewrite_if_needed([], 'машина заглохла', 'я ж не настоящая. ты где стоишь?',
                                            {'name': 'Карина'}))
    system, user = seen[0][0]['content'], seen[0][1]['content']
    assert 'Не отвечай на черновик' in system and 'не отвечай на него' in user and 'я ж не настоящая' in user
    assert out.lower().startswith('ты где') and '<' not in out


def test_the_camera_offer_waits_while_he_tells_of_a_trouble(monkeypatch):
    from services import photo_nudge as pn
    monkeypatch.setattr(pn, '_counts', lambda u, c: (4, 0))
    assert not pn.note(1, 'anna_01', 'Анна', 'меня начальник выбесил')
    assert 'камеру' in pn.note(1, 'anna_01', 'Анна', 'что делаешь?')
    monkeypatch.setattr(pn, '_counts', lambda u, c: (5, 0))
    monkeypatch.setattr(pn, '_his_lines', lambda u, c, n: ['меня начальник выбесил'][:n])
    assert 'камеру' in pn.note(1, 'anna_01', 'Анна', 'ну и ладно')
    monkeypatch.setattr(pn, '_his_lines', lambda u, c, n: ['что делаешь?'][:n])
    assert not pn.note(1, 'anna_01', 'Анна', 'ну и ладно')


def test_a_long_field_ends_on_a_sentence():
    long = 'Кирилл опять тянет с оплатой. ' * 20
    got = her_life.parse(json.dumps({**DAY, 'на_уме': long}, ensure_ascii=False))
    assert len(got['на_уме']) <= 361 and got['на_уме'].endswith('оплатой.')


def test_her_day_survives_the_prompt_rebuild():
    from services import deepseek_prompt
    assert her_life.HEAD in deepseek_prompt._KEEP_SYSTEM
    from services import spend_service
    assert 'her_life' in spend_service.AUX_PURPOSES

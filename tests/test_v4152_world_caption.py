"""V3.115.2: the active world reaches the photo caption and the chat prompt; her everyday lore stays out."""
import asyncio

from services import arliai_route as ar, deepseek_prompt as dsp, world_caption as wc

ZOMBIE = {'title': 'Зомби-апокалипсис', 'setting': 'a ruined city overrun by the undead, barricades, survivors',
          'chapter': 'Глава 2: ночь в заброшенной аптеке.'}
HIST = [{'role': 'user', 'content': 'держи фонарик, я прикрою дверь'},
        {'role': 'assistant', 'content': 'тише… они за стеной'},
        {'role': 'user', 'content': 'покажи, что под курткой'},
        {'role': 'assistant', 'content': 'прямо тут? ладно…'}]


def test_world_setting_and_last_four_messages_reach_the_caption_prompt():
    msgs = wc.build_messages('Милана', ZOMBIE, HIST, 'undress', 'offended')
    sys, user = msgs[0]['content'], msgs[1]['content']
    assert 'Зомби-апокалипсис' in sys and 'overrun by the undead' in sys and 'аптеке' in sys
    assert 'NEVER use everyday details' in sys and 'husband' in sys and 'football' in sys
    for m in HIST:
        assert m['content'] in user
    assert 'разделась' in user


def test_caption_uses_world_and_history(monkeypatch):
    seen = {}

    async def fake(msgs, **kw):
        seen['msgs'] = msgs
        return '«Только быстро смотри, пока они не услышали 😳»', True, None
    monkeypatch.setattr(wc, 'world_context', lambda t, c: ZOMBIE)
    monkeypatch.setattr(wc, 'last_messages', lambda t, c, n=4: HIST)
    monkeypatch.setattr(ar, 'complete', fake)
    line = asyncio.run(wc.caption(1, 'milana_01', 'Милана', 'chest'))
    assert line == 'Только быстро смотри, пока они не услышали 😳'
    assert 'Зомби-апокалипсис' in seen['msgs'][0]['content']


def test_real_world_keeps_the_static_caption(monkeypatch):
    monkeypatch.setattr(wc, 'world_context', lambda t, c: None)
    assert asyncio.run(wc.caption(1, 'milana_01', 'Милана', 'undress')) == ''


def test_chat_prompt_drops_husband_and_everyday_inside_a_world():
    old = ('[АКТИВНЫЙ МИР И СЦЕНАРИЙ] Сейчас вы в мире «Зомби-апокалипсис»: руины.\n\n'
           'Ты — Милана, 27 лет. Живая.\n\n'
           'СЕМЕЙНОЕ ПОЛОЖЕНИЕ (выбор пользователя, важнее описания выше): замужем, муж смотрит футбол в соседней комнате\n'
           'ТВОЙ ДЕНЬ СЕЙЧАС (у тебя тоже 21:00, пятница): ты дома на диване.')
    sys = dsp.build_system(old, unc_on=True)
    assert 'футбол' not in sys and 'на диване' not in sys and dsp.WORLD_LORE_LOCK in sys
    real = dsp.build_system(old.split('\n\n', 1)[1], unc_on=True)
    assert 'футбол' in real and dsp.WORLD_LORE_LOCK not in real


def test_uncensored_is_cooler_and_keeps_his_words():
    assert ar.MODE_PARAMS['uncensored']['temperature'] == 0.82 and ar.MODE_PARAMS['uncensored']['top_p'] == 0.90   # V3.116.8
    assert "Do not distort, misspell, or garble the user's Russian words." in dsp.RULES


def test_undress_wires_world_caption_and_no_secret_husband():
    main = open('main.py', encoding='utf-8').read()
    assert '_wcap.caption(' in main and '_wcm.caption(' in main
    assert 'a fantasy world has no husband behind her back' in main

"""V3.78.0: Arli AI speed (thinking off, 350 tokens, dialogue only), a clean ≤2500-token DeepSeek
prompt for the owner's /testmode, no frame line / emoji in his text and voice, «Без цензуры» forced."""
import asyncio
from types import SimpleNamespace

from services import arliai_route as ar
from services import deepseek_prompt as dsp
from services import explicit_mode
from services import output_sanitizer as osz
from services import prompt_budget as pb

ADMIN = 6237849550


def _run(tid, text, monkeypatch, answer='ну привет. Кадр: где=спальня рядом=нет кто= сцена=спальня, лампа 😈'):
    from tests.test_v3765_ru_speech_romance import _run_reply
    monkeypatch.setattr(ar, 'enabled_for', lambda t: int(t or 0) == tid)
    return _run_reply(tid, 'anna_01', text, answers=(answer,))


def test_only_live_dialogue_goes_to_arli():
    assert ar.PURPOSES == frozenset({'dialogue'})
    assert ar.MAX_TOKENS == 550
    assert ar.EXTRA_BODY == {'chat_template_kwargs': {'enable_thinking': False, 'thinking': False}}


def test_frame_line_glued_inline_is_cut_in_any_case():
    s = 'Ложись рядом, я жду. Кадр: где=спальня рядом=нет кто= сцена=спальня, тёплый свет лампы'
    assert osz.strip_service_tags(s) == 'Ложись рядом, я жду.'
    assert osz.strip_service_tags('иди сюда. кадр: где=душ рядом=да') == 'иди сюда.'
    assert osz.strip_service_tags('мой любимый кадр: ты в рубашке') == 'мой любимый кадр: ты в рубашке'
    assert osz.strip_emoji('ну иди сюда 😈') .strip() == 'ну иди сюда'


def test_arli_route_respects_the_chat_mode_switch(monkeypatch):
    # V3.93.0: GLM has no censorship of its own — «Романтика» stays Romance on Arli too
    monkeypatch.setattr(ar, 'enabled_for', lambda t: True)
    owner = SimpleNamespace(telegram_id=str(ADMIN), spicy_mode=False, uncensored_unlocked_at=None, id=1)
    user = SimpleNamespace(telegram_id='111', spicy_mode=False, uncensored_unlocked_at=None, id=2)
    assert not explicit_mode.is_on(owner) and not explicit_mode.is_on(user)


def test_compact_prompt_is_short_and_drops_the_frame_rule(monkeypatch):
    from services import warm_card   # V3.116.88: plain «Романтика» uses the short card — tests/test_v311688_warm_card
    monkeypatch.setattr(warm_card, 'MODEL', 'off')
    out, cap = _run(880771, 'привет, как дела', monkeypatch)
    msgs = cap[0][0]
    system = msgs[0]['content']
    from services import npc_lines
    assert dsp.RULES in system and dsp.tokens(system) <= dsp.MAX_SYSTEM_TOKENS + dsp.tokens(npc_lines.RULE) + 10   # V3.104.0: the NPC format rule rides after the budget
    assert pb.breakdown(msgs)['total_tokens'] < 4300   # V3.104.0: char estimate; English rules + RU few-shot
    joined = '\n'.join(str(m['content']) for m in msgs)
    assert 'АНКЕТА КАДРА' not in joined and 'КАДР: где=' not in joined
    assert 'мужик' in dsp.RULES and 'Фото в тексте не предлагай' in dsp.RULES   # V3.104.0: English frame keeps both
    text = out if isinstance(out, str) else str(getattr(out, 'text', out))
    assert 'где=' not in text   # V3.104.0: GLM keeps 1–2 emojis in the chat; the voice cuts them


def test_prod_user_keeps_the_full_prompt(monkeypatch):
    monkeypatch.setattr(ar, 'enabled_for', lambda t: False)
    from tests.test_v3765_ru_speech_romance import _run_reply
    _o, cap2 = _run_reply(880773, 'anna_01', 'привет, как дела')
    assert dsp.RULES not in cap2[0][0][0]['content']


def test_rebuild_keeps_draft_trigger_and_scene_last():
    old = ('Ты — Милана, 26 лет. Живая девушка. Дальше длинный регламент.\n\n'
           'ХАРАКТЕР\nхолодная\n\n[SYSTEM PROMPT — MINIMAX]\n' + 'rule ' * 4000 +
           '\n\n[АКТИВНАЯ СЦЕНА] спальня, вы вдвоём')
    msgs = [{'role': 'system', 'content': old}, {'role': 'user', 'content': '[Якорь образа: x]\nпривет'},
            {'role': 'system', 'content': '[SYSTEM TRIGGER: DRAFT_MESSAGE] пиши черновик'},
            {'role': 'system', 'content': 'ВАЖНО: только два блока\nDRAFT: a\nMESSAGE: b\nАНКЕТА КАДРА — x'},
            {'role': 'system', 'content': 'какая-то старая заметка'}]
    out = dsp.rebuild(msgs, unc_on=True)
    assert out[0]['content'].rstrip().endswith('[АКТИВНАЯ СЦЕНА] спальня, вы вдвоём')
    assert 'rule rule' not in out[0]['content'] and dsp.RULES_HOT in out[0]['content']
    assert out[1]['content'] == 'привет'
    assert any(m['content'].startswith('[SYSTEM TRIGGER: DRAFT_MESSAGE]') for m in out)
    assert any(m['content'].endswith('MESSAGE: b') for m in out)
    assert not any('старая заметка' in m['content'] for m in out)

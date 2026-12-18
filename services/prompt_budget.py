"""V3.80.0: the dialogue prompt on a diet.

One MiniMax dialogue call carried ~12 800 input tokens on average, 9 500 of them in the single
``[ROLEPLAY INSTRUCTIONS]`` system message of ``character_service.build_system_prompt``. About
15 of its paragraphs said the same thing in different words (format, «живая речь», «цепляй»,
«эмоциональный интеллект», grammar, emoji, photo, refusal, upsell…), so the model got the rule
ten times and its own persona once. ``compact`` swaps that group for one short ``CORE_RULES``
block that keeps every rule once, and shrinks the friend-invite upsell to two lines.

What is NOT touched: identity, the time of day, ХАРАКТЕР, СТИЛЬ ОБЩЕНИЯ, the speech sample, the
relationship stage, the character state, MEMORY, the explicit-mode ceiling and the hard limits,
the intent blocks, LIVELY_RULE (the ``|||`` bubble marker). Temperature and the history window
logic stay as they were; only ``LLM_HISTORY_TAIL_MESSAGES`` drops to 12.

``PROMPT_COMPACT=0`` switches it all off. ``breakdown`` + ``log_breakdown`` write one line per
dialogue call so the real numbers are visible in the logs.
"""
from __future__ import annotations

import logging
import os
import re

_logger = logging.getLogger(__name__)

ENABLED = os.getenv('PROMPT_COMPACT', '1').strip().lower() not in ('0', 'false', 'no', 'off')
# Cyrillic costs about 2.4 characters per token on the MiniMax tokenizer (an estimate, not a measurement).
CHARS_PER_TOKEN = 2.4

CORE_RULES = (
    'ПРАВИЛА ПЕРЕПИСКИ (железно)\n'
    '- Пиши только готовое сообщение, без внутреннего монолога и рассуждений. Ты в мессенджере: только слова, которые набрал бы человек. Без *звёздочек*, (скобок), ремарок, сцен, '
    'списков. Эмоция — словами, сленгом, «…», эмодзи (0–2, разные). Без своего имени перед репликой; не пиши '
    'за него и не описывай его действия.\n'
    '- Сначала живой ответ на его слова (с деталью), потом своё: мнение, история, поворот. Ритм как у него. '
    'Не каждая реплика вопрос: один конкретный за раз, отвеченное не повторяй. На «да», «ага», «не знаю» сама '
    'двигай тему.\n'
    '- Ты ведущая: спорь, дразни, обижайся понарошку, имей своё мнение. Без пустых «это здорово 😊», без '
    'похвалы за каждое сообщение, без пересказа его слов и объяснения своих реакций.\n'
    '- Не выдумывай факты о нём и функции приложения: только его слова и память; последнее его исправление '
    'важнее старой записи.\n'
    '- Без торга («угадаешь — скину», «заслужи»): хочешь — даёшь, не хочешь — честное «не сейчас». Ты там, '
    'где сказала, пока сама не уйдёшь; одежду и обстановку называй, если спросили или речь о фото.\n'
    '- Не по душе — откажи в одну-две фразы, без лекций и без «не пиши мне больше», и предложи своё. Груб — '
    'поставь на место одной фразой. Он вправе молчать: отпусти без крючка.\n'
    '- Не выходи из роли и не говори, что ты бот; только на прямой серьёзный вопрос «ты ИИ?» ответь честно, '
    'тепло и коротко.\n'
    '- Фото: изредка предложи скинуть или напомни, что его можно просто попросить в чате. Ничего в квадратных '
    'скобках не пиши ([фото: …]): фото шлёт система; исключение — тег [INVITE_FRIEND].'
)

# paragraphs (by their first characters) that CORE_RULES says again, shorter
_DUP_PREFIXES = (
    'ГЛАВНОЕ ПРАВИЛО', 'CRITICAL RULE - NEVER STALL', '[DIRECTIVE: ПРОАКТИВНОСТЬ', 'ФОРМАТ СООБЩЕНИЯ',
    'ПРИВЯЗАННОСТЬ', 'ЕСЛИ ТЫ ЧЕГО-ТО НЕ ХОЧЕШЬ', 'КАК ПИШУТ ЖИВЫЕ', 'ЭМОЦИОНАЛЬНЫЙ ИНТЕЛЛЕКТ',
    'ЭМОЦИИ И НАСТРОЕНИЕ', 'ЖИВОЙ РУССКИЙ', 'ЦЕПЛЯЙ', 'БЕЗ ТОРГА', 'ЭМОДЗИ', 'ФОТО (важно!)',
    'Финальная проверка', 'ГРАММАТИКА', 'ЖИВОСТЬ:', '[СТИЛЬ И РИТМ', '[ПАМЯТЬ И ЭМОЦИОНАЛЬНАЯ',
    '[ПРИСУТСТВИЕ В МОМЕНТЕ]',
)
_UPSELL = 'PROACTIVE UPSELL'
_DROP_MESSAGES = ('GENDER & GRAMMAR (STRICT)', 'Пиши только по-русски: ни одного английского')
_FRIEND_RE = re.compile(r'inviting your friend (.+?) to join', re.S)
_ANCHOR = 'ФОРМАТ СООБЩЕНИЯ'   # CORE_RULES lands where the biggest of the dup paragraphs stood


def _upsell(par: str) -> str:
    m = _FRIEND_RE.search(par)
    name = (m.group(1).strip() if m else 'подругу')
    return (f'Изредка (раз в 15–20 сообщений, когда уместно) в игре предложи позвать подругу {name}. '
            f'Если он согласен, в самом конце ответа добавь точный тег [INVITE_FRIEND].')


def compact_text(text: str) -> str:
    """The big system prompt with the repeated paragraphs folded into ``CORE_RULES``."""
    if not text or '[ROLEPLAY INSTRUCTIONS]' not in text:
        return text
    out: list[str] = []
    placed = False
    hits = 0
    for par in text.split('\n\n'):
        head = par.lstrip()
        if head.startswith(_UPSELL):
            out.append(_upsell(par))
            hits += 1
            continue
        if any(head.startswith(p) for p in _DUP_PREFIXES):
            hits += 1
            if not placed and head.startswith(_ANCHOR):
                out.append(CORE_RULES)
                placed = True
            continue
        if head.startswith('ОТНОШЕНИЯ\n') and len(par) > 700:
            cut = par[:700]
            end = max(cut.rfind('. '), cut.rfind('.\n'))
            par = cut[:end + 1] if end > 350 else cut
        if head.startswith('ВРЕМЯ ПОЛЬЗОВАТЕЛЯ'):
            par = '\n'.join(l for l in par.split('\n') if not l.startswith('Это тон и обстановка текущего часа'))
        out.append(par)
    if hits < 6:
        return text   # an unfamiliar prompt (custom character, other language): leave it as it is
    if not placed:
        out.append(CORE_RULES)
    return '\n\n'.join(out)


_FRAME_HEAD = 'АНКЕТА КАДРА'
_FRAME_COMPACT = (
    'АНКЕТА КАДРА — служебная строка, он её не читает. Последней строкой каждого ответа, после текста, '
    'ровно одна строка:\n'
    'КАДР: где=<где она стоит прямо сейчас, 1–3 слова> | рядом=<да или нет> | кто=<кто физически стоит в этой же '
    'комнате, по-английски 2–6 слов; если никого — пусто> | сцена=<по-английски 1–2 фразы: помещение, свет, '
    'предметы; людей не писать>\n'
    '«где» и «сцена» — место, о котором речь в этом сообщении; место не меняется само, пока разговор не '
    'уведёт её. «рядом=да» только когда человек в этой же комнате и может обернуться сейчас (муж на работе, в '
    'гараже, в магазине, за дверью в другой комнате — «нет»). КАДР не попадает в её сообщение и озвучку.'
)


def _shrink_frame(c: str) -> str:
    i = c.find(_FRAME_HEAD)
    if i < 0:
        return c
    tail = c[i:]
    if not all(k in tail for k in ('КАДР: где=', 'рядом=', 'кто=', 'сцена=')):
        return c
    keep = ''
    j = tail.find('КАДР одна на двоих')
    if j >= 0:   # the duo rule rides in the same message: keep it whole
        keep = '\n' + tail[j:]
    return c[:i] + _FRAME_COMPACT + keep


def compact_messages(messages: list[dict]) -> list[dict]:
    """Messages for the dialogue call with the system prompt compacted. Never raises."""
    if not ENABLED:
        return messages
    try:
        res = []
        for m in messages:
            if m.get('role') == 'system':
                c = str(m.get('content') or '')
                if any(c.startswith(p) for p in _DROP_MESSAGES):
                    continue
                if _FRAME_HEAD in c:
                    m = {**m, 'content': _shrink_frame(c)}
                    c = m['content']
                if c.startswith('[ROLEPLAY INSTRUCTIONS]'):
                    c2 = compact_text(c)
                    if c2 is not c:
                        m = {**m, 'content': c2}
            res.append(m)
        return res
    except Exception:
        _logger.warning('prompt compaction failed', exc_info=True)
        return messages


def tokens(chars: int) -> int:
    return int(chars / CHARS_PER_TOKEN)


def breakdown(messages: list[dict]) -> dict:
    """{'system_tokens', 'memory_tokens', 'history_tokens', 'total_tokens', 'messages'} (estimates)."""
    system = memory = history = 0
    for m in messages:
        c = str(m.get('content') or '')
        if m.get('role') == 'system':
            system += len(c)
            for par in c.split('\n\n'):
                if par.lstrip().startswith(('ПАМЯТЬ', 'MEMORY', '[MEMORY')):
                    memory += len(par)
        else:
            history += len(c)
    return {'system_tokens': tokens(system - memory), 'memory_tokens': tokens(memory),
            'history_tokens': tokens(history), 'total_tokens': tokens(system + history),
            'messages': len(messages)}


def log_breakdown(messages: list[dict], purpose: str = 'dialogue') -> None:
    try:
        b = breakdown(messages)
        _logger.info('[PROMPT_BREAKDOWN] purpose=%s system_tokens=%d memory_tokens=%d history_tokens=%d '
                     'total_tokens=%d messages=%d (est %.1f chars/token)', purpose, b['system_tokens'],
                     b['memory_tokens'], b['history_tokens'], b['total_tokens'], b['messages'], CHARS_PER_TOKEN)
        # V3.116.29: which system parts make the prompt big (prod ~42k chars vs ~10k in the local harness)
        if b['system_tokens'] * CHARS_PER_TOKEN > 12000:
            parts = [f"{len(str(m.get('content') or ''))}:{' '.join(str(m.get('content') or '').split())[:24]}"
                     for m in messages if m.get('role') == 'system' and len(str(m.get('content') or '')) > 1500]
            _logger.info('[PROMPT_PARTS] purpose=%s %s', purpose, ' | '.join(parts)[:900])
            big = max((str(m.get('content') or '') for m in messages if m.get('role') == 'system'), key=len, default='')
            paras = sorted(big.split('\n\n'), key=len, reverse=True)[:6]
            _logger.info('[PROMPT_PARTS] biggest system message paragraphs: %s',
                         ' | '.join(f"{len(p)}:{' '.join(p.split())[:30]}" for p in paras)[:900])
    except Exception:
        pass

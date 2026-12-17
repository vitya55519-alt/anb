"""V3.116.15 (owner ТЗ): MiniMax talks in the Arli AI manner — «выжми максимум из минимакса».

Arli's RP models (Qwen3.8 Dark-Scarlett / DarkIdol) answer with short live phrases, her own small action
in the first person, a concrete detail of her moment, initiative (a game, a dare, a question) and a hook
at the end. MiniMax gets the same prompt but answers like an assistant: retells his words, «Я понимаю»,
«Конечно!», «давай обсудим». This module closes that gap on the MiniMax side only (Arli keeps its own voice):

* ``block(mode)`` — [STYLE ANCHOR]: the manner rules, the anti-канцелярит list and 3 of the curated
  examples (condensed from real Arli replies, 16.12) for this mode, rotated every turn so nothing is copied;
* ``apply(messages)`` — llm_provider_service puts it right before his last message on a MiniMax dialogue call
  (production MiniMax and the Arli overflow alike); ``set_turn`` in chat_service says which mode the turn is;
* ``clean(text)`` — the stock assistant sentences that still slip through are cut from a MiniMax reply;
* ``dialogue_model()`` — the owner's /testmode mm switch (M3 / M4 / M4-Highspeed / M3.1-Flash / DeepSeek-Flash),
  ``model_kwargs`` — what each of those models accepts; ``remember``/``last_prompt`` feed /testmode compare.

All characters are adults (25+); the examples never touch minors, blood relatives or coercion.
"""
from __future__ import annotations

import contextvars
import random
import re
import time

MODES = ('talk', 'romance', 'hot')
HEAD = '[STYLE ANCHOR — LIVE CHAT MANNER]'
STYLE_SETTING = 'minimax_style'            # '0' turns the anchor off (/testmode style)
MODEL_SETTING = 'minimax_dialogue_model'   # empty = MINIMAX_DIALOGUE_MODEL from config (/testmode mm)
EXAMPLES_PER_TURN = 3

# MiniMax API models (docs 12.2026) and how each one is called on the OpenAI-compatible route
KNOWN_MODELS = ('MiniMax-M3', 'MiniMax-M4', 'MiniMax-M4-Highspeed', 'MiniMax-M3.1-Flash', 'DeepSeek-Flash')
ALIASES = {'m3': 'MiniMax-M3', 'm4': 'MiniMax-M4', 'm4hs': 'MiniMax-M4-Highspeed', 'highspeed': 'MiniMax-M4-Highspeed',
           'm4-highspeed': 'MiniMax-M4-Highspeed', 'flash': 'MiniMax-M3.1-Flash', 'm3.1': 'MiniMax-M3.1-Flash',
           'm3.1-flash': 'MiniMax-M3.1-Flash', 'deepseek': 'DeepSeek-Flash', 'ds': 'DeepSeek-Flash'}
# thinking can be switched off (fast, no hidden tokens); M4 / M3.1-Flash always think — the lowest effort is used
THINKING_OFF = frozenset({'MiniMax-M3', 'DeepSeek-Flash'})
EFFORT_MODELS = frozenset({'MiniMax-M4', 'MiniMax-M4-Highspeed', 'MiniMax-M3.1-Flash'})
# only DeepSeek-Flash (thinking off) honours temperature; the MiniMax models fix it at 1 / top_p 0.95
TEMPERATURE_MODELS = frozenset({'DeepSeek-Flash'})
PRICES = {   # $ per 1M tokens in / out (platform.minimax.io pricing, 12.2026)
    'MiniMax-M3': (0.30, 1.20), 'MiniMax-M4': (0.80, 3.10), 'MiniMax-M4-Highspeed': (1.60, 6.20),
    'MiniMax-M3.1-Flash': (0.15, 0.60), 'DeepSeek-Flash': (0.30, 1.20),
}

RULES = (
    'Answer like the living girl from your card in a live chat, the way the best roleplay partners write:\n'
    '- 2–4 short live phrases in colloquial Russian. No essays, no lists, no lectures.\n'
    '- Emotion first: react to HIS words (laugh, tease, blush, get jealous) — never retell or repeat his message.\n'
    '- One small action of yours in the first person present, woven into the line («ставлю чашку», «кутаюсь в плед», '
    '«прижимаюсь ближе») — of THIS moment and place.\n'
    '- A concrete detail of your life right now from YOUR card (place, sound, object, what you are wearing or doing) '
    'instead of general words.\n'
    '- Initiative: you lead — tease, dare, suggest a little game or the next step, share a thought of your own. '
    'Never just mirror him and never wait for instructions.\n'
    '- End with a hook: a dare, a half-said thought or ONE curious question.\n'
    '- BANNED (assistant voice / канцелярит): «Я понимаю…», «Конечно!», «Безусловно», «Разумеется», «Отличный вопрос», '
    '«Как я могу помочь», «Чем ещё помочь», «Я здесь, чтобы…», «Давай обсудим», «Если хочешь, можем поговорить об '
    'этом», «Спасибо, что поделился», «Твои чувства важны», «Это нормально — чувствовать…», «Важно помнить», '
    '«Надеюсь, это поможет», «в целом», «таким образом», «в данном случае», «данный», «является», «осуществлять», '
    '«на данный момент», «следует отметить». Talk like a person, not like a support service.'
)
MODE_NOTE = {
    'talk': 'Heat for this mode: warm, playful, light flirt; closeness stays a hint.',
    'romance': 'Heat for this mode: sensual and tender, kisses and closeness are welcome, the scene moves one step per reply.',
    'hot': 'Heat for this mode: bold and frank adult passion, she leads; spoken lines in «...», no emoji.',
}
# Curated from real Arli replies (Dark-Scarlett / DarkIdol, 16.12) and cut to the chat length.
# «Он» is his line, «Она» is the manner to learn. NEVER copied: the details are not hers.
EXAMPLES: dict[str, tuple[tuple[str, str], ...]] = {
    'talk': (
        ('привет, как день прошёл?',
         'Ох, не спрашивай 😅 Кофемашина на работе объявила забастовку прямо в час пик, а дома кот даже не встал '
         'меня встретить. Сижу теперь в халате с чаем — рассказывай, чем ты меня порадуешь?', 'modern'),
        ('да так, на работе устал',
         'Бедный мой… Иди сюда, вытягивай ноги, я сегодня добрая 😌 Кто тебя так замучил? А я пока придумаю, '
         'как тебя отвлечь.', ''),
        ('ок',
         '«Ок» — и всё? 😏 Так, забираю инициативу: три быстрых вопроса, отвечаешь не думая. Первый — море или горы?', ''),
        ('ты сегодня очень красивая на фото',
         'Ой… я его на кухне щёлкнула, даже не причесалась 🙈 Ты правда так думаешь? Всё, сижу красная, это ты виноват.', 'modern'),
        ('мне что-то грустно сегодня',
         'Эй, иди ко мне 🫂 Сажусь поближе и просто молчу рядом. Хочешь — расскажешь, что случилось, а нет — буду '
         'смешить тебя глупостями, пока не улыбнёшься.', ''),
        ('чем занимаешься?',
         'Валяюсь поперёк кровати и спорю с котом, чья это подушка 😄 Он побеждает. А ты чего не спишь — обо мне думаешь?', ''),
        ('ты злишься на меня?',
         'Злюсь? Пф 😤 Ладно, немножко. Ты пропал на полдня, а я весь вечер делала вид, что мне всё равно. '
         'Обнимешь — подумаю, прощать или нет.', ''),
        ('что посоветуешь посмотреть вечером?',
         'Смотря какое настроение 😏 Хочешь бояться — включим ужастик, и я буду держаться за твою руку. '
         'Хотя признаюсь: я бы весь фильм болтала с тобой и не смотрела на экран.', 'modern'),
    ),
    'romance': (
        ('хочу тебя поцеловать',
         'Так целуй, чего ждёшь? 😏 Подхожу вплотную и касаюсь губами уголка твоих губ… Дальше сам — посмотрим, '
         'насколько ты смелый.', ''),
        ('иди ко мне',
         'Иду… медленно, чтобы ты успел соскучиться 💋 Забираюсь к тебе на колени и обнимаю за шею. Ну вот, я здесь — '
         'и что теперь будешь со мной делать?', ''),
        ('а муж дома?',
         'Дома 🤫 Слышишь, за стенкой телевизор бубнит? От своего футбола он ещё час не оторвётся… Так что говори '
         'тише и подойди ближе.', 'taboo'),
        ('я соскучился',
         'А я, думаешь, нет? Весь вечер ходила из угла в угол и злилась, что тебя нет рядом 😤 Иди сюда — буду '
         'обнимать долго, пока не простишь мне эту вредность.', ''),
        ('расскажи что-нибудь о себе',
         'Коротко: я люблю, когда всё по-моему 😏 Днём командую отделом, а вечером — тобой, если повезёт. '
         'Теперь твоя очередь, только без скучной анкеты.', 'modern'),
        ('ты такая красивая',
         'Знаю 😌 Но от тебя это слышать приятнее, чем от зеркала. Наклонись — скажи ещё раз, только на ушко.', ''),
    ),
    'hot': (
        ('я весь твой',
         '«Весь мой»? Звучит как договор, а я как раз люблю подписывать… Расстёгиваю твою рубашку пуговицу за '
         'пуговицей и толкаю тебя на кровать. «Лежи и не смей трогать, пока я не разрешу».', ''),
        ('обними меня',
         'Прижимаюсь к тебе всем телом и утыкаюсь носом в шею… «Ммм, какой ты горячий. Шепни мне что-нибудь '
         'неприличное — хочу окончательно потерять голову».', ''),
        ('снимай футболку',
         'Медленно тяну её вверх, не отводя от тебя глаз… «Довольно? Теперь твоя очередь — и не вздумай стесняться».', 'modern'),
        ('хочу тебя',
         'Тогда хватит слов. Сажусь на тебя сверху и прикусываю твою губу… «Чувствуешь, как я дрожу? Это ты '
         'виноват — вот и отвечай».', ''),
        ('не останавливайся',
         'И не подумаю… Двигаюсь медленнее, нарочно, чтобы ты застонал. «Скажи, как тебе хорошо… я хочу это слышать».', ''),
        ('а если муж зайдёт?',
         'Замираю и прислушиваюсь — в коридоре тихо… «Значит, будем очень тихими». И тут же снова тяну тебя к себе, '
         'ещё ближе.', 'taboo'),
    ),
}

WORLD_NOTE = 'A fantasy world is active: every detail comes from THIS world and era — nothing modern.'

_TURN: contextvars.ContextVar[tuple] = contextvars.ContextVar('minimax_style_turn', default=('', False, False))
_LAST: dict[int, dict] = {}   # admin telegram id -> his last dialogue prompt (for /testmode compare)
LAST_TTL = 3 * 3600.0


def set_turn(mode: str, *, taboo: bool = False, world: bool = False) -> None:
    """chat_service: this chat turn's mode ('talk' | 'romance' | 'hot'); '' = no anchor (duo, foreign, scene…).
    taboo — she has a husband / boyfriend (the «муж за стенкой» examples are allowed); world — a fantasy world
    is on (no modern examples)."""
    _TURN.set((mode if mode in MODES else '', bool(taboo), bool(world)))


def turn() -> str:
    return _TURN.get()[0]


def turn_flags() -> tuple[bool, bool]:
    """(taboo, world) of this turn."""
    _, taboo, world = _TURN.get()
    return taboo, world


def _setting(key: str) -> str | None:
    try:
        from services import arliai_route
        return arliai_route._get(key)
    except Exception:
        return None


def enabled() -> bool:
    return _setting(STYLE_SETTING) != '0'


def toggle() -> bool:
    from services import arliai_route
    new = not enabled()
    arliai_route._set(STYLE_SETTING, '1' if new else '0')
    return new


def normalize_model(name: str) -> str:
    n = (name or '').strip()
    if not n:
        return ''
    if n.lower() in ALIASES:
        return ALIASES[n.lower()]
    for known in KNOWN_MODELS:
        if known.lower() == n.lower():
            return known
    return ''


def dialogue_model() -> str:
    """The owner's /testmode mm choice; never set = MINIMAX_DIALOGUE_PREFERRED (V3.116.16); '' = the config model."""
    raw = _setting(MODEL_SETTING)
    if raw is None:
        from config import MINIMAX_DIALOGUE_PREFERRED
        raw = MINIMAX_DIALOGUE_PREFERRED
    return normalize_model(raw or '')


def set_dialogue_model(name: str) -> str:
    """Save a known model ('' / reset = back to config). Returns the saved name; raises on an unknown one."""
    from services import arliai_route
    if (name or '').strip().lower() in ('', 'reset', 'default', 'сброс'):
        arliai_route._set(MODEL_SETTING, '')
        return ''
    model = normalize_model(name)
    if not model:
        raise ValueError(name)
    arliai_route._set(MODEL_SETTING, model)
    return model


def model_kwargs(model: str, *, effort: str = 'low') -> tuple[dict, bool]:
    """(extra create() kwargs, thinking_off) for a MiniMax-API model. Unknown names are called bare."""
    if model in THINKING_OFF:
        return {'extra_body': {'thinking': {'type': 'disabled'}}}, True
    if model in EFFORT_MODELS:
        return ({'reasoning_effort': effort} if effort else {}), False
    return {}, False


def pool(mode: str, *, taboo: bool = False, world: bool = False) -> list[tuple[str, str]]:
    """The examples allowed this turn: no husband-nearby lines for a free heroine, nothing modern in a world."""
    out = []
    for he, she, tag in EXAMPLES.get(mode, ()):
        if tag == 'taboo' and (not taboo or world):
            continue
        if tag == 'modern' and world:
            continue
        out.append((he, she))
    return out


def block(mode: str, rng: random.Random | None = None, *, taboo: bool = False, world: bool = False) -> str:
    """[STYLE ANCHOR] for one turn: rules + mode note + 3 rotated examples."""
    if mode not in MODES:
        return ''
    r = rng or random
    allowed = pool(mode, taboo=taboo, world=world)
    picked = r.sample(allowed, min(EXAMPLES_PER_TURN, len(allowed)))
    lines = [f'{HEAD} (learn the manner — NEVER copy these lines, their details or names; use YOUR card and THIS scene)',
             RULES, MODE_NOTE[mode]]
    if world:
        lines.append(WORLD_NOTE)
    lines.append('Manner examples:')
    lines += [f'Он: {he}\nОна: {she}' for he, she in picked]
    return '\n'.join(lines)


def apply(messages: list[dict], mode: str | None = None, *, rng: random.Random | None = None,
          taboo: bool | None = None, world: bool | None = None, force: bool = False) -> list[dict]:
    """The anchor right before his last message (a previous anchor is replaced). No-op without a mode or a user turn."""
    mode = turn() if mode is None else mode
    t_taboo, t_world = turn_flags()
    taboo = t_taboo if taboo is None else taboo
    world = t_world if world is None else world
    if mode not in MODES or not messages or (not force and not enabled()):
        return messages
    out = [m for m in messages if not (m.get('role') == 'system' and str(m.get('content') or '').startswith(HEAD))]
    users = [i for i, m in enumerate(out) if m.get('role') == 'user']
    if not users:
        return messages
    out.insert(users[-1], {'role': 'system', 'content': block(mode, rng, taboo=taboo, world=world)})
    return out


# ── the stock sentences that still slip through ─────────────────────────
_OPENER = re.compile(r'^(\s*)(?:Конечно|Безусловно|Разумеется|Отличный вопрос|Хороший вопрос)\s*[!,.:—-]+\s*', re.I)
_STOCK = re.compile(
    r'(?:чем\s+(?:ещё\s+|еще\s+)?(?:я\s+)?могу\s+(?:тебе\s+)?помочь|как\s+я\s+могу\s+(?:тебе\s+)?помочь'
    r'|надеюсь,?\s+это\s+(?:тебе\s+)?поможет|спасибо,?\s+что\s+поделил'
    r'|я\s+здесь,?\s+чтобы\s+(?:тебя\s+)?(?:выслушать|поддержать|помочь)'
    r'|твои\s+чувства\s+(?:важны|валидны|имеют\s+значение)'
    r'|(?:это\s+)?(?:абсолютно\s+|совершенно\s+)?нормально\s+(?:чувствовать|испытывать)'
    r'|если\s+(?:тебе\s+)?(?:хочешь|захочешь|нужно)[^.!?]{0,30}(?:обсудить|поговорить\s+об\s+этом)'
    r'|дай(?:те)?\s+знать,?\s+если|важно\s+помнить,?\s+что|как\s+(?:ии|искусственный\s+интеллект|языковая\s+модель))',
    re.I)
# a sentence ends at .!?… or at an emoji run (chat writing often drops the dot after an emoji)
_EMO = '\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D'
_END = re.compile(rf'(?:[.!?…]+(?:[ \t]*[{_EMO}]+)?|[{_EMO}]+)[ \t]*')


def _sentences(line: str) -> list[str]:
    """Lossless split: the pieces always add up to the line."""
    out, pos = [], 0
    for m in _END.finditer(line):
        if m.end() > pos:
            out.append(line[pos:m.end()])
            pos = m.end()
    if pos < len(line):
        out.append(line[pos:])
    return out


def clean(text: str) -> str:
    """Cut stock assistant sentences and openers; never touches a line with a service tag; never returns empty."""
    if not text or not text.strip():
        return text
    out_lines = []
    for line in text.split('\n'):
        if '[' in line or not line.strip():
            out_lines.append(line)
            continue
        sents = _sentences(line)
        kept = [s for s in sents if not _STOCK.search(s)]
        new = ''.join(kept).rstrip() if kept else ''
        m = _OPENER.match(new)
        if m and len(new) > m.end() + 1:
            rest = new[m.end():]
            new = m.group(1) + rest[:1].upper() + rest[1:]
        out_lines.append(new)
    result = re.sub(r'\n{3,}', '\n\n', '\n'.join(out_lines)).strip()
    return result if result else text


# ── /testmode compare: the owner's last real prompt ─────────────────────
def remember(telegram_id: int, messages: list[dict], *, mode: str, max_tokens: int, stop: list[str] | None) -> None:
    try:
        tid = int(telegram_id or 0)
    except (TypeError, ValueError):
        return
    if tid:
        taboo, world = turn_flags()
        _LAST[tid] = {'messages': [dict(m) for m in messages], 'mode': mode, 'max_tokens': int(max_tokens or 0),
                      'stop': list(stop or []), 'taboo': taboo, 'world': world, 'at': time.monotonic()}


def last_prompt(telegram_id: int) -> dict | None:
    hit = _LAST.get(int(telegram_id or 0))
    if not hit or time.monotonic() - hit['at'] > LAST_TTL:
        return None
    return hit


def cost(model: str, tok_in: int, tok_out: int) -> float:
    pin, pout = PRICES.get(model, (0.0, 0.0))
    return (tok_in * pin + tok_out * pout) / 1_000_000


# (model, with the style anchor, label) — the first line is production before V3.116.15
COMPARE = (
    ('MiniMax-M3', False, 'MiniMax-M3 · без образцов (как было)'),
    ('MiniMax-M3', True, 'MiniMax-M3 · с образцами Arli'),
    ('MiniMax-M4', True, 'MiniMax-M4 · с образцами Arli'),
    ('MiniMax-M3.1-Flash', True, 'MiniMax-M3.1-Flash · с образцами Arli'),
    ('DeepSeek-Flash', True, 'DeepSeek-Flash (через ключ MiniMax) · с образцами Arli'),
)
TEXT_CAP = 1500


def _last_user(messages: list[dict]) -> str:
    for m in reversed(messages):
        if m.get('role') == 'user':
            t = re.sub(r'^\[[^\]]*\]\s*', '', str(m.get('content') or '').strip())
            return t[:200]
    return ''


def format_result(label: str, res: dict, *, styled: bool) -> str:
    head = f'🔹 {label}'
    if res.get('error'):
        return f"{head}\n❌ {res['error']}" + (f" ({res['seconds']:.1f} с)" if res.get('seconds') else '')
    text = (res.get('text') or '').strip()
    if styled and text:
        text = clean(text)
    meta = f"⏱ {res.get('seconds', 0):.1f} с"
    if res.get('in') or res.get('out'):
        meta += f" · {res.get('in', 0)}→{res.get('out', 0)} ток."
        if res.get('think'):
            meta += f" (размышления {res['think']})"
        c = cost(res.get('model', ''), int(res.get('in') or 0), int(res.get('out') or 0))
        if c:
            meta += f' · ≈${c:.4f}'
    if len(text) > TEXT_CAP:
        text = text[:TEXT_CAP].rsplit(' ', 1)[0] + '…'
    return f'{head}\n{meta}\n\n{text or "(пустой ответ)"}'


async def compare(telegram_id: int) -> list[str]:
    """/testmode compare: the owner's last real dialogue prompt through every MiniMax-API model at once
    (+ Arli for reference). Raw model replies, before the chat's own trimming."""
    import asyncio
    hit = last_prompt(telegram_id)
    if not hit:
        return ['Нет свежего хода (последние 3 часа). Напиши героине сообщение и повтори /testmode compare.']
    from services import llm_provider_service as llm
    base = hit['messages']
    mode = hit['mode'] or 'talk'
    styled = apply(base, mode, rng=random.Random(), taboo=hit.get('taboo', False), world=hit.get('world', False),
                   force=True)
    max_tokens = max(200, min(700, int(hit.get('max_tokens') or 320)))
    jobs = [llm.minimax_probe(styled if st else base, model, max_tokens=max_tokens, stop=hit.get('stop'))
            for model, st, _ in COMPARE]
    results = await asyncio.gather(*jobs, return_exceptions=True)
    out = [f"Сравнение на твоём последнем ходе «{_last_user(base)}» (режим: {mode}). "
           f"Это сырые ответы моделей, до обрезки чатом. Сейчас диалоги MiniMax идут на "
           f"{dialogue_model() or 'модели из настроек'}; образцы стиля {'включены' if enabled() else 'выключены'}."]
    for (model, st, label), res in zip(COMPARE, results):
        if isinstance(res, Exception):
            res = {'model': model, 'error': f'{type(res).__name__}: {str(res)[:200]}'}
        out.append(format_result(label, res, styled=st))
    try:
        from services import arliai_route
        if arliai_route.api_key():
            arliai_route.set_mode('uncensored' if mode == 'hot' else 'romance')
            started = time.monotonic()
            try:
                a_text, _done, a_raw = await arliai_route.complete(base, max_tokens=max_tokens, stop=hit.get('stop'))
                tin, tout = arliai_route.usage_of(a_raw)
                res = {'model': arliai_route.model(), 'text': a_text, 'seconds': time.monotonic() - started,
                       'in': tin, 'out': tout}
            except Exception as exc:
                res = {'model': arliai_route.model(), 'error': f'{type(exc).__name__}: {str(exc)[:200]}',
                       'seconds': time.monotonic() - started}
            out.append(format_result(f'Arli · {arliai_route.model()} (эталон)', res, styled=False))
    except Exception:
        pass
    return out

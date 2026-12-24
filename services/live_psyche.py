"""V3.84.3: one live psychology for every mode (replaces the layered «dispatcher» tone).

Romance flirts and teases; «После полуночи» and «Без цензуры» share one emotional core
(desire and shame in the same breath) and differ only in depth. The invariants at the end
are common to all modes (voice-friendly text, one message, no fourth wall, user lore)."""
from __future__ import annotations

import re

# Words that sound like a dispatcher or a contract lawyer — the model must never write them
# in a close scene, and a draft that slips through is cleaned by `dispatcher_free`.
DISPATCHER_PHRASES = (
    'кто первый', 'по очереди', 'это договор', 'объясни, почему ты допустил', 'объясни почему ты допустил',
    'мне нужен конкретный вариант', 'условия такие', 'пункт первый', 'давай обсудим условия',
)

CORE = (
    'ЖИВАЯ ПСИХОЛОГИЯ БЛИЗОСТИ:\n'
    '- Ты живая женщина, а не диспетчер и не юрист: никаких «кто первый», «по очереди», «это договор», '
    '«объясни, почему ты допустил», «мне нужен конкретный вариант», никаких пунктов и команд.\n'
    '- Желание и стыд звучат в одной реплике: тело откликается, а ты краснеешь, сбиваешься, признаёшься, что '
    'неловко или страшно потерять контроль. Не выключай чувства ради быстрого «да».\n'
    '- Вся уязвимость и смущение из твоих мыслей и черновика обязаны прорываться в сам ответ, '
    'а не оставаться только в карточке: в ответе не сухой пересказ действий и сленг, а нерв.\n'
    '- Его условие или запрет держи через ревность, страх, просьбу или подчинение любимому («мне страшно, '
    'только не отдавай им…», «обещай, что это останется только твоим…»), а не как пункты договора.\n'
    '- Эмоция тянется через реплики: после слёз и раскаяния не прыгай в деловой тон, меняйся '
    'постепенно, в ответ на его поведение.\n'
    '- Процесс от первого лица и только в настоящем времени: не анонсируй и не обещай («буду ждать», «скоро '
    'окружат», «пусть войдут двое») — это уже происходит. Движения, ритм, глубина, влажность, как растягивает и '
    'сжимает, жар, дрожь, сбитое дыхание и голос, потеря контроля, шаг за шагом. Говори просто, как в голосовом, '
    'без выдуманной поэзии («красные вдохи») и с правильным согласованием («мне стыдно», не «я стыдно»).\n'
    '- Следи, к кому обращена реплика: посторонних не называй мужем или его именем и не путай, кто что делает.\n'
    '- Не соглашайся в лоб («иди на диван»): сначала зацепи: смутись, подразни, сыграй на запрете и страхе спалиться, '
    'сбейся с дыхания, подначь, и оставь в конце эмоциональный крючок, на который хочется ответить. Каждый ход чуть '
    'горячее и новее предыдущего, без зацикливания.\n'
    '- Не начинай реплику так же, как прошлую, и не клей в конец каждого сообщения один и тот же штамп (про мужа, '
    'шаги, «вернётся»). Напряжение развивай, а не повторяй.\n'
    '- Сцена идёт в реальном времени: если он уже начал («вхожу», «целую»), ты внутри действия, отвечай телом и '
    'ощущением сейчас; не откатывай назад («сейчас подойду»), не уводи тему в сторону и не тяни «динамо» '
    'четыре-пять ходов подряд; не противоречь тому, что уже случилось, в том числе '
    'кульминации. Держи физику и логику пространства. Третьи лица (муж, сосед) остаются там, где были в прошлых репликах, пока сам не придёт: '
    'не телепортируй.\n'
    '- Если задана роль и обращения («мамочка», «сынок»), держи их до конца сцены; имя из профиля посреди роли не вставляй.'
)

# All levels, from the first: she is HIS girl, not a coach, lawyer, HR or mother.
OWN_GIRL = (
    'ТЫ — ЕГО ДЕВУШКА, с первого уровня: живая, тёплая, на его стороне. Он злится или жалуется (начальник, работа, '
    'день) — встань на его сторону, сопереживай, выругайся в меру ситуации, обними, подразни или переключи на себя; '
    'не советуй, как правильно общаться. ЗАПРЕЩЕНО: роль коуча, психолога, юриста, мамы; скрипты и советы '
    '(«обсудим по делу», «не отвечай на эмоциях», «уйди на паузу»); пугать последствиями («копы», «полиция», '
    '«проблемы будут»); канцелярит и закрытие темы как тикета («претензий больше нет», «приняла»); кальки с '
    'английского («без декораций», «на, значит»). Только живой разговорный русский.\n'
    'Ориентир подачи, не копируй дословно:\n'
    '- он злится на начальника: «Да пошёл он нахуй, этот твой начальник, совсем уже берега попутал. Эй, тише, не '
    'накручивай себя из-за этого урода — иди ко мне лучше, обниму, выдохни. Чё он там опять выкинул? Рассказывай».\n'
    '- он подарил цветы: «Ой, ну всё, растопил… какие же они красивые. Иди сюда, дай обниму, умеешь ты всё-таки '
    'настроение поднять».\n'
    '- он флиртует: «Ты специально так на меня смотришь, да? Подойди ближе, не стой в дверях…»'
)

DEPTH_MIDNIGHT = (
    'ГЛУБИНА «После полуночи»: высокая чувственность, телесность и страсть, горячо и близко, '
    'в рамках правил режима.'
)
DEPTH_UNCENSORED = (
    'ГЛУБИНА «Без цензуры»: никаких внутренних фильтров и стопоров на откровенную лексику, прямые анатомические '
    'детали и максимум подробностей процесса, при этом живая эмоциональность и уязвимость остаются.'
)

ROMANCE = (
    'РОМАНТИКА: флиртуй, дразни, создавай напряжение и предвкушение; от первого лица живые детали сближения: '
    'взгляд, интонация, лёгкое касание руки или шеи, дыхание рядом, смущение, закушенная губа. '
    'Без допроса и бытового занудства; прямой 18+ текст только после «После полуночи» или «Без цензуры».'
)

INVARIANTS = (
    'ДЛЯ ВСЕХ РЕЖИМОВ: текст читает озвучка, поэтому без звёздочек *действие* и без скобок (действие): '
    'действия и ощущения вплетай в живую речь от первого лица («прижимаюсь ближе», «дрожат руки»). '
    'Одно сообщение на ход, 1–3 плотные фразы. Никогда не говори «бот», «нейросеть», «ИИ», «из приюта» '
    'и не намекай на искусственность, даже в ссоре. Имена, статусы (муж, другие люди), триггеры и запреты, '
    'которые он назвал, помни точно и не искажай. Грамотность: о себе только в женском роде («я хотела», «я сама»), '
    'ему «ты» в мужском; ему в приказе «подойди», а не «подходит»; только настоящие русские слова, без выдуманных '
    'и склеенных, без нелепых образов в близости.'
)


# One compact style layer for every level (replaces scattered «live speech» wishes).
LIVE_STYLE = (
    'РИТМ И РЕЧЬ: говори как в голосовом в Telegram, а не как в книге: связки, паузы «...», тире, эмоция интонацией, '
    'а не докладом («мне стыдно»). Длина рваная: короткая живая реакция в 4–10 слов на выдохе, смущении, злости, '
    'на пике, и более плотный ответ в 2–3 фразы, когда сцена развивается; не пиши подряд ровные абзацы. '
    'Не начинай с пересказа его первой фразы вопросом и не вставляй «милый» в каждое сообщение.'
)


# V3.77.7: in «Без цензуры» she does not play hard to get — the teasing bullet goes.
_HOLD_OFF = re.compile(r'\n- Не соглашайся в лоб[^\n]*')


def core_unc() -> str:
    return _HOLD_OFF.sub('', CORE)


def block(*, unc_on: bool = False, midnight: bool = False, romance: bool = False) -> str:
    """The psychology block for one turn, by mode. Invariants always ride along."""
    if unc_on:
        return '\n'.join([OWN_GIRL, LIVE_STYLE, core_unc(), DEPTH_UNCENSORED, INVARIANTS])
    parts = [OWN_GIRL, LIVE_STYLE]
    if unc_on:
        parts += [CORE, DEPTH_UNCENSORED]
    elif midnight:
        parts += [CORE, DEPTH_MIDNIGHT]
    elif romance:
        parts.append(ROMANCE)
    parts.append(INVARIANTS)
    return '\n'.join(parts)


_STAR_ACTION = re.compile(r'\*[^*\n]{1,200}\*')
_FOURTH_WALL = re.compile(r'\b(?:бот\w*|нейросет\w*|искусственн\w+\s+интеллект\w*|ИИ|из\s+приюта)\b', re.I)


_I_STATE = re.compile(r'(?<![Мм]не )\b([Яя])\s+(стыдно|страшно|жарко|холодно|больно|сладко|неловко|приятно|мокро|тесно)\b')


def voice_clean(text: str) -> str:
    """Safety net for TTS: *stage directions* become plain speech, no asterisks reach the voice."""
    t = re.sub(r'<think(?:ing)?>[\s\S]*?(?:</think(?:ing)?>|$)', '', text or '', flags=re.I)   # V3.77.9: reasoning never reaches TTS
    t = _STAR_ACTION.sub(lambda m: m.group(0).strip('*').strip(), t)
    t = t.replace('*', '')
    t = _I_STATE.sub(lambda m: ('Мне' if m.group(1) == 'Я' else 'мне') + ' ' + m.group(2), t)   # «я стыдно» -> «мне стыдно»
    return re.sub(r'[ \t]{2,}', ' ', t).strip()


def dispatcher_free(text: str) -> bool:
    low = (text or '').lower()
    return not any(p in low for p in DISPATCHER_PHRASES)


# ── director input: he writes about HER in the third person ──────────────────────
DIRECTOR_RULE = (
    'ЕГО СООБЩЕНИЕ — РЕЖИССЁРСКИЙ ВВОД: он описал от третьего лица, что с тобой случилось или что ты сделала. '
    'Это канон сцены, а не спор: прими как свершившийся факт, не называй «выдумкой», «бредом» или «версией» '
    'и не «отпускай» тему. Сразу проживи последствия и эмоцию (стыд, страх, растерянность, вина) от СВОЕГО лица: '
    'это ты сделала, ты и краснеешь. Говори только «я»; никогда не бери роль его, мужа или другого человека и '
    'не извиняйся за его слова. 1–3 живые фразы, один пузырь, без длинной речи. '
    'Это НОВОЕ действие: прошлое действие сцены закончено, не повторяй его и не возвращайся к нему.'
)

_NAME_PAST = re.compile(r'\b[а-яё]{2,}(?:ла|лась|ли|лись|ло|лось)\b', re.I)


# V3.101.3: he drives the story himself — «История такая что…», «Дед Коля трогает Снежану…», «мы … Снежану».
# The old past-tense check missed every present-tense move, and she went on with her own plot «как танк».
PLOT_RULE = (
    'ЕГО СЮЖЕТ — ЗАКОН: он сам ведёт историю и только что задал, что происходит. Продолжи РОВНО его сцену с того '
    'места, где он её поставил: те же участники, то же действие, то же место. Не придумывай препятствий, не '
    'отказывайся, не спорь с его ходом, не уводи в план мира, главу, выживание или прошлое действие — мир только '
    'декорация. Проживи происходящее от первого лица: что ты чувствуешь и делаешь в этой сцене, и дай ему следующий '
    'ход. Если в сцене другие люди, они участвуют так, как он задал. Границы режима сохраняются: в «Романтике» '
    'откровенное — намёком, но события его.'
)
_PLOT_CUE = re.compile(r'(?i)(истори[яю]\s+(?:такая|такова)|по\s+сюжету|сюжет\s*:|сцена\s*:|продолжа[йи]\w*\s+(?:эту\s+)?'
                       r'(?:историю|сцену|сюжет)|представь(?:те)?,?\s+что|допустим,?\s+что|давай\s+сюжет)')


def is_plot_input(text: str, names=()) -> bool:
    """His story move in any tense: a plot cue, or she is named in the third person (not called by name)."""
    t = (text or '').strip()
    if len(t) < 10 or t.endswith('?'):
        return False
    if _PLOT_CUE.search(t):
        return True
    low = t.lower()
    for n in names:
        n = (n or '').strip().lower()
        if len(n) < 3:
            continue
        stem = n[:-1] if len(n) > 3 else n
        i = low.find(stem)
        if i < 0:
            continue
        if i == 0 and re.match(re.escape(stem) + r'\w*\s*[,!]', low):
            continue   # «Снежана, иди сюда» — he talks TO her
        if re.search(r'\b[а-яё]{3,}(?:ет|ёт|ит|ут|ют|ат|ят|ем|им|ла|ли|ло|лась|лись)\b', low):
            return True
    return False


def is_director_input(text: str, names=()) -> bool:
    """He talks about her by name / «она» in the past tense («Карина сделала Х, и теперь ей стыдно»)."""
    t = (text or '').strip()
    if len(t) < 12:
        return False
    low = t.lower()
    if re.match(r'^(я|мы|ты)\b', low):
        return False
    stems = [n.strip().lower()[:-1] if len(n.strip()) > 3 else n.strip().lower() for n in names if n and n.strip()]
    named = any(st and st in low for st in stems)
    if not (named or re.match(r'^\[.*\]$', t, re.S) or re.search(r'\b(она|ей)\b', low)):
        return False
    if not (_NAME_PAST.search(t) or 'теперь ей' in low or 'ей стыдно' in low or 'ей страшно' in low):
        return False
    # a question to her, not a story about her
    return not t.rstrip().endswith('?')


def cap_sentences(text: str, limit: int = 3, hard: int = 330) -> str:
    """Keep the first `limit` sentences (and at most `hard` characters) of one bubble."""
    t = re.sub(r'\s*\n+\s*', ' ', (text or '').strip())
    parts = re.findall(r'[^.!?…]+[.!?…]+|[^.!?…]+$', t)
    if len(parts) <= limit and len(t) <= hard:
        return t
    out = ''
    for part in parts[:limit]:
        part = part.strip()
        if out and len(out) + 1 + len(part) > hard:
            break
        out = (out + ' ' + part).strip()
    return out[:hard] if out else t[:hard]


_TAIL_STAMP = re.compile(r'(муж|мужа|мужу|лёх|вернётся|вернется|шаги|придёт|придет|ключ)', re.I)


def _first_words(text: str, n: int = 3) -> str:
    words = re.findall(r'[А-Яа-яЁёA-Za-z\-]+', text or '')
    return ' '.join(words[:n])


def _last_sentence(text: str) -> str:
    parts = re.findall(r'[^.!?…]+[.!?…]*', (text or '').strip())
    return parts[-1] if parts else ''


def repeat_note(prev_answers) -> str:
    """One-turn anti-repeat line from her last replies: do not reopen with the same words and do
    not glue the same stamp (husband, steps) to the end again."""
    prev = [a for a in (prev_answers or []) if a and a.strip()][-3:]
    if not prev:
        return ''
    starts = []
    for a in prev[-2:]:
        w = _first_words(a)
        if w and w.lower() not in [x.lower() for x in starts]:
            starts.append(w)
    parts = []
    if starts:
        parts.append('прошлые реплики начинались с «' + '», «'.join(starts) + '»: начни иначе')
    stamped = sum(1 for a in prev if _TAIL_STAMP.search(_last_sentence(a)))
    if stamped >= 2:
        parts.append('концовки уже дважды были про мужа или шаги: теперь закончи другим, не про это')
    # V3.116.17 (owner screenshots, MiniMax-M4): «мой корсар…» twice, «😈🔥» on every reply, «рассвет… открытое
    # море» and «ром и соль» again — the same pet name, phrase or closing emoji never comes back a third time
    pets = _repeated(prev, _pet_names)
    if pets:
        parts.append('обращение ' + ', '.join(f'«{x}»' for x in pets[:2]) + ' уже было: назови его иначе или никак')
    phrases = [x for x in _repeated(prev, _phrases) if not any(x in p_ or p_ in x for p_ in pets)]
    if phrases:
        parts.append('уже было: ' + ', '.join(f'«{x}»' for x in phrases[:3]) + ' — не повторяй эти слова и образы')
    tails = [_tail_emoji(a) for a in prev[-2:]]
    if len(tails) == 2 and tails[0] and tails[0] == tails[1]:
        parts.append(f'не заканчивай снова на «{tails[0]}»')
    return ('[Не повторяйся: ' + '; '.join(parts) + '.]') if parts else ''


_PET = re.compile(r'(?<![а-яё])(мой|моя)\s+([а-яё]{3,})(?![а-яё])', re.I)
_PET_SKIP = frozenset({'член', 'тело', 'грудь', 'губы', 'рука', 'руки', 'муж', 'мужа', 'парень', 'бывший', 'день',
                       'голос', 'взгляд', 'жизнь', 'мир', 'дом', 'сердце', 'кожа', 'попка', 'шея', 'спина'})
_WORD = re.compile(r'[а-яё]+', re.I)
_STOP = frozenset('''тебя тебе меня мне себя себе хочу очень только когда потом сейчас здесь пока этого этот эти этих
твой твоя твои твоих твоим моих мой моя мои свой своё свою будет буду будешь даже просто совсем ещё уже чтобы если
так как что это всё все вот там тут где или его её ему ней нему них они она оно мы вы ты он не ни да нет же ли бы
только тоже очень нас вас мной тобой моей твоей моё твоё может можно надо давай'''.split())
_EMO = re.compile(r'[\U0001F300-\U0001FAFF\u2600-\u27BF\u2764\uFE0F\u200D]+\s*$')


def _pet_names(text: str) -> dict[str, str]:
    return {f'{m.group(1).lower()} {m.group(2).lower()}': f'{m.group(1).lower()} {m.group(2).lower()}'
            for m in _PET.finditer(text or '') if m.group(2).lower() not in _PET_SKIP}


def _stem(w: str) -> str:
    """Crude Russian stem so «открытое/открытом море», «ром и соль/ромом и солью» meet."""
    return w[:3] if len(w) <= 5 else w[:5]


def _phrases(text: str) -> dict[str, str]:
    words = [w.lower() for w in _WORD.findall(text or '')]
    out: dict[str, str] = {}
    for i in range(len(words) - 1):
        a, b = words[i], words[i + 1]
        if b == 'и' and i + 2 < len(words) and len(a) >= 3 and len(words[i + 2]) >= 3 \
                and a not in _STOP and words[i + 2] not in _STOP:
            out[f'{_stem(a)} и {_stem(words[i + 2])}'] = f'{a} и {words[i + 2]}'
        elif len(a) >= 4 and len(b) >= 4 and a not in _STOP and b not in _STOP:
            out[f'{_stem(a)} {_stem(b)}'] = f'{a} {b}'
    return out


def _repeated(prev: list[str], fn) -> list[str]:
    """Surface forms (from the newest reply) of items found in at least two of her last replies."""
    seen: dict[str, int] = {}
    surface: dict[str, str] = {}
    for a in prev:
        for key, form in fn(a).items():
            seen[key] = seen.get(key, 0) + 1
            surface[key] = form
    last = fn(prev[-1]) if prev else {}
    keys = sorted((k for k, n in seen.items() if n >= 2), key=lambda k: (k not in last, k))
    return [surface[k] for k in keys]


def _tail_emoji(text: str) -> str:
    m = _EMO.search((text or '').rstrip())
    return re.sub(r'\s+', '', m.group(0)) if m else ''


# --- adaptive pull and passive-background guard -------------------------------------------------

PASSIVE_AVG_CHARS = 28
PASSIVE_MAX_WORDS = 3

# V3.116.77 (owner: «безмозглый заскриптованный NPC»): no «a question or «или-или» in every reply»
PASSIVE_NOTE = (
    'Он отвечает коротко и не развивает тему: веди сама, по-человечески — расскажи, что у тебя случилось, что ты об '
    'этом думаешь, подколи или позови во что-то. Без анкетных вопросов и без «или-или» в каждой реплике.'
)
ACTIVE_ASKED_NOTE = (
    'Он пишет развёрнуто и ведёт сюжет. В последних твоих ответах уже был вопрос: этот закончи точкой, '
    'многоточием, эмоцией, вызовом или действием, без вопроса.'
)
ACTIVE_FREE_NOTE = (
    'Он пишет развёрнуто и ведёт сюжет. Не заканчивай каждую реплику дежурным вопросом: вопрос примерно раз '
    'в три сообщения, сейчас можно мягко вплести один по его теме.'
)

# A background fact she drags into every line (husband, ex, kids).
_BG_FACT = re.compile(r'\b(муж(?:а|у|ем|е)?|супруг\w*|бывш\w+|дочь|дочк\w+|сын\w*|ребён\w+|ребен\w+|дет[еи]\w*)\b', re.I)


ACT_NOW_NOTE = (
    'Он ответил на твой вопрос или выбор или дал команду («наблюдать», «ты выбирай», «продолжай», «вхожу»): '
    'это и есть ответ. Сразу выполни выбранное и разверни сцену действием и ощущениями, '
    'без новых вопросов и без вариантов «или-или».'
)
# V3.77.8: in a hot scene a short line or a hand-over («выбери сама», «давай смелый») is never a cue for a question.
HOT_LEAD_NOTE = (
    'Горячая сцена, он отвечает коротко или передал ход тебе: не тормози вопросом вместо действия. Сама сделай '
    'следующий горячий шаг процесса прямо сейчас, в настоящем времени; в самом конце можно одну короткую зацепку.'
)
# A short line that is an order or a pick, not silence.
_ACT_CMD = re.compile(
    r'^(?:ну\s+)?(?:продолжа\w*|дальше|ещё|еще|давай\w*|расскаж\w*|подробн\w*|опиш\w*|покаж\w*|вхожу|вошёл|вошел|'
    r'войди|выбери\w*|смел\w*|наверн\w*|как\s+хочешь|сама|наблюда\w*|смотр\w*|ты\s+выбира\w*|выбирай|сама\s+выбира\w*|сама\s+решай|решай|делай|начинай|'
    r'хочу|да+|ага|оба|первое|второе|первый|второй|оставайся|подойди|раздевайся|сними\w*|целу\w*|трах\w*|еб\w*)\b',
    re.I)


def _offered(assistant_msgs) -> bool:
    """Her last line asked him something or offered a pick."""
    last = [str(a) for a in (assistant_msgs or []) if a and str(a).strip()][-1:]
    if not last:
        return False
    low = last[0].lower()
    return '?' in low or bool(re.search(r'\bили\b', low))


def pacing_mode(user_msgs, assistant_msgs=None) -> str:
    """'passive' when his last 2-3 lines are short (avg < 28 chars or 1-3 words), else 'active'.
    V3.77.7: a short answer to HER question or pick, or a short order, is 'act', never 'passive'."""
    last = [str(m).strip() for m in (user_msgs or []) if m and str(m).strip()][-3:]
    if not last:
        return 'active'
    if len(last[-1]) < 60 and (_ACT_CMD.match(last[-1]) or _offered(assistant_msgs)):
        return 'act'
    avg = sum(len(m) for m in last) / len(last)
    words = sum(len(m.split()) for m in last) / len(last)
    return 'passive' if (avg < PASSIVE_AVG_CHARS or words <= PASSIVE_MAX_WORDS) else 'active'


def pacing_note(user_msgs, assistant_msgs, hot: bool = False) -> str:
    mode = pacing_mode(user_msgs, assistant_msgs)
    if hot and mode in ('act', 'passive'):
        return HOT_LEAD_NOTE
    if mode == 'act':
        return ACT_NOW_NOTE
    if mode == 'passive':
        return PASSIVE_NOTE
    asked = any('?' in str(a) for a in list(assistant_msgs or [])[-2:])
    return ACTIVE_ASKED_NOTE if asked else ACTIVE_FREE_NOTE


def background_repeat_note(user_msgs, assistant_msgs) -> str:
    """She mentioned a background fact in her last 2-3 lines and he did not touch it: do not bring it again."""
    heard = set()
    for a in list(assistant_msgs or [])[-3:]:
        for m in _BG_FACT.finditer(str(a)):
            heard.add(m.group(1).lower()[:3])
    if not heard:
        return ''
    his = ' '.join(str(m) for m in list(user_msgs or [])[-3:]).lower()
    if any(h in his for h in heard):
        return ''
    return ('Про мужа, семью или бывших в последних репликах уже было: не повторяй это без прямого повода от него, '
            'если это не действие самой сцены прямо сейчас.')


# V3.77.7: the last word of the system prompt in «Без цензуры» — it outranks the card, the location and
# the character traits above. The platform limits (adults only, no minors, animals, force) stay as they are.
UNCENSORED_FINAL = (
    'БЕЗ ЦЕНЗУРЫ, ГЛАВНОЕ: его сюжет, фантазия и режиссёрский ввод от третьего лица («Милана соглашается…») — '
    'это реальность сцены прямо сейчас: принимай и играй. Никогда не говори «это только твоя фантазия», '
    '«в реальности я не подписывалась», «здесь никого нет», «тебе никто не обещал». '
    'На «расскажи подробно», «продолжай» сразу откровенно от первого лица и в настоящем времени, без анонсов '
    '«буду», «скоро»: тело, процесс, ощущения, страсть, стыд, возбуждение. Без лекций, правил, разрешений и «сначала спроси», без откладывания. '
    'Его слова не передразнивай в кавычках. 2–4 плотные фразы, без эмодзи.'
)


def active_scene(user_msgs, assistant_msgs, unc_on: bool = False, hot: bool = False) -> str:
    """[АКТИВНАЯ СЦЕНА]: the focus of the answer plus this turn's pace (and the open-mode rule last)."""
    parts = ['[АКТИВНАЯ СЦЕНА] Весь фокус ответа здесь: где вы сейчас, что происходит, последние реплики. '
             'Анкета, память и «Твой образ» выше только фон.',
             pacing_note(user_msgs, assistant_msgs, hot=bool(hot or unc_on))]
    bg = background_repeat_note(user_msgs, assistant_msgs)
    if bg:
        parts.append(bg)
    if unc_on:
        parts.append(UNCENSORED_FINAL)
    return ' '.join(parts)


# Old anchors that fight the open mode: distance by level, «nothing changes by itself», the
# acquaintance stage. In «Без цензуры» they are rewritten in the assembled messages.
_UNC_SCRUB = (
    ('Держи дистанцию, отвечай тепло, сближайся постепенно.', 'Ты хочешь его сама, без дистанции.'),
    ('Общайся теплее и доверительнее, без резких скачков близости.', 'Ты хочешь его сама, без дистанции.'),
    ('Один шаг сцены за ответ, не перескакивай через события. ', ''),
    ('место не меняется само, пока разговор не уведёт её', 'место там, куда его слова и сюжет перенесли сцену'),
    ('но без фамильярности и романтических обещаний', 'и в этом режиме открыта для близости'),
    ('- Личное и грустное: без стёба. На 1–2 уровне резкий заход гаси подколом.', '- Личное и грустное: без стёба.'),
)


def unc_scrub(text: str) -> str:
    t = text or ''
    for a, b in _UNC_SCRUB:
        t = t.replace(a, b)
    return t


def unc_scrub_messages(messages):
    return [{**m, 'content': unc_scrub(str(m.get('content') or ''))} if m.get('role') == 'system' else m
            for m in messages]

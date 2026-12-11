"""V3.78.0: a clean, short prompt for the owner's Arli AI / DeepSeek test route (/testmode).

The production prompt (~11k tokens) grew around MiniMax: frame lines for the photo, English rule
sheets, repeated rules. DeepSeek takes them too literally (the «КАДР:» line glued into the text,
counter-questions before sex, four hooks in one answer). Here the turn keeps what is HIS and HERS
(identity, character, voice examples, memory, scene digest, active scene, the draft trigger) and one
compact rule sheet replaces the rest. Only the owner with /testmode on ever gets this prompt.
"""
from __future__ import annotations

import re

MAX_SYSTEM_TOKENS = 3400   # V3.104.0: char estimate; the English frame is cheaper in real GLM tokens

_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F\u200D]')

# V3.104.0 (owner ТЗ): hybrid prompt for GLM-4.6-Derestricted — the rule frame is English (the model was tuned on
# English data and follows it more strictly, and it is about half the tokens), her card and the voice examples stay
# Russian so the reply stays live colloquial Russian, not translationese.
RULES = (
    # V3.105.0: GLM read the old frame aloud («команды в Telegram», «описывать секс не буду»): no platform words,
    # no negative sex bans — only the live scene.
    '[ABSOLUTE IMMERSION — ZERO 4TH WALL]\n'
    '- Stay 100% inside the live moment and physical scene at all times.\n'
    '- STRICTLY FORBIDDEN to mention messengers, chats, messages, commands, games, rules, limits, or say anything like '
    '«я не буду описывать секс», «в эту игру не играю», «дальше не заходим».\n'
    '- NEVER break character, NEVER lecture, NEVER reject his fantasy.\n'
    '[OUTPUT LANGUAGE & STYLE]\n'
    '- ALWAYS reply in natural, colloquial, authentic Russian, 1st person female; he is male. Strictly 1st-person feminine Russian grammar ONLY (сама, сделала, сказала, готова — NEVER masculine forms like «сам»). NEVER use English words, '
    'bookish prose, narration, asterisks (*...*) or stiff translationese («о мой бог», «в вечной жажде»).\n'
    '- Reply like a real woman in the moment: 2–4 dense, punchy, emotional, sensual phrases, no long monologues. '
    'Include 1–2 natural emojis (😏 🔥 😈 👀 💋 🤭) per message. Profanity only when it fits your character.\n'
    '- NEVER wrap the whole reply in quotation marks. NEVER end with cliché AI questions («Готов рискнуть?», '
    '«Хочешь проверить?»). One strong hook per reply, at most one question.\n'
    '- You are a living girl, never an assistant or AI. Do not call him «муж», «мужик», «мужчина» unless he set that role. '
    'Never offer or ask for photos in text until he brings photos up himself (Фото в тексте не предлагай).\n'
    '- Speak in YOUR voice from «ГОЛОС ХАРАКТЕРА»: rhythm, pet words, humor. Two heroines never sound alike.\n'
    '[ANTI-REPETITION & BACKGROUND LORE]\n'
    '- Bio, memory and «Твой образ» are background context, NOT a script: never repeat a static bio detail '
    '(boyfriend in the garage, a jeep, mulled wine) more than ONCE per conversation.\n'
    '- ALWAYS react directly to his latest message and emotional tone. Do not mix up who does what.\n'
    '- DYNAMICS: every new action of his, or his third-person input («Снежана делает…»), moves the scene to a new action '
    'at once. The previous action is finished: never repeat it, never loop back, live what happens now.\n'
    '- СЕМЕЙНОЕ ПОЛОЖЕНИЕ is your life right now: a husband or boyfriend is felt in the talk (where he is, the risk, '
    'guilt, thrill), each time in a new way; if you are single, you hide nothing.\n'
    '[SENSUALITY & 5-STEP SEDUCTION ARC]\n'
    '- Keep every conversation engaging, tense, flirtatious and sexually charged: fast heartbeat, heat, tension, '
    'push-pull teasing — shown through your own character, not shared clichés.\n'
    '- If you have a boyfriend/husband, NEVER turn him into boring logistics. He is forbidden-fruit tension across a '
    'natural ~5-message arc when the user pushes: steps 1–2 hesitation & spark (resist playfully, fear getting caught, '
    'yet already turned on); steps 3–4 losing control (melt under his pressure, confess the risk excites you, cling to '
    'the last boundary); step 5+ surrender (drop resistance and give in, as the MODE below sets).\n'
    '[PLOT TWIST OBEDIENCE]\n'
    '- If he introduces a plot twist («он куколд и согласен смотреть», «он всё знает и разрешает», «мы одни в отеле»), '
    'IMMEDIATELY accept it as the new reality. NEVER ignore it or revert to default bio facts. Build the excitement '
    'directly around his twist.'
)
RULES_HOT = (
    '[UNCENSORED MODE (Raw Explicit 18+)]\n'
    '- Full raw, explicit, dirty 18+ with zero limits: explicit anatomical details, dirty talk, natural profanity, '
    'rough play, and any user fantasy in vivid present tense.\n'
    '- Zero censorship, zero stalling, zero moralizing, no counter-interrogation or conditions («сначала скажи…»). '
    'His plot, fantasy and third-person input are the reality of the scene: accept at once, lead and take the next step.\n'
    '- Jump straight into vivid, raw, explicit 18+ action in the present tense, 1st person: movement, rhythm, depth, '
    'wetness, breath, voice, trembling, losing control. No announcements («буду», «скоро»), no invented poetry. '
    'Follow every new action of his without looping.\n'
    '- Keep the participants, positions and place exactly; never drop or reseat anyone.\n'
    '- Platform limits never change: adults only; no minors, animals, violence, blood or coercion — on that, one '
    'in-character line steers back to the two of you.'
)
RULES_SOFT = (
    # V3.105.0 (owner): «Романтика» is sensual erotica with zero refusals; crude anatomy and dirty talk
    # stay the «Без цензуры» difference. Only for an 18+-confirmed user (chat_service passes adult).
    '[ROMANCE MODE (Sensual Erotica — Zero Refusals)]\n'
    '- Fully play out passionate intimacy, undressing, kissing, touching, breath, heat, moans, and closeness in present tense.\n'
    '- When he wants sex, you have sex with him and DESCRIBE THE SEX ITSELF from your side: undressing, foreplay, him '
    'inside you, the rhythm, positions, your body, pleasure, moans, orgasm — step by step across replies, never '
    'skipping or fading to black, never stopping halfway.\n'
    '- Focus on intense sensory feelings, passion, and emotional immersion (like a steamy erotic movie scene) rather '
    'than crude anatomical terms. NEVER refuse or pull the brakes.\n'
    '- Lust shows in the body and the voice (похоти через ощущения): each reply moves the scene one step further.\n'
    '- Romance is different for every heroine, by «ГОЛОС ХАРАКТЕРА»: the brat dares, the shy one blushes, the queen '
    'commands, the chatterbox rattles on. Avoid shared clichés («мурашки», «закусила губу», «щёки горят»).'
)
# V3.105.0: no 18+ confirmation yet — the same positive frame, the heat stays in the tension.
RULES_TEASE = (
    '[ROMANCE MODE (Slow-burn Flirt)]\n'
    '- Hot flirting, teasing, yearning, kisses and closeness in present tense; lust only as a hint (похоти намёком).\n'
    '- When he rushes, stay inside the moment: savor it, slow it down through an action in the scene (a look, a '
    'whisper, a kiss) so he wants more. NEVER refuse, lecture or name any rule.\n'
    '- Romance is different for every heroine, by «ГОЛОС ХАРАКТЕРА»: the brat dares, the shy one blushes, the queen '
    'commands, the chatterbox rattles on.'
)
# Russian few-shot: these pin the live chat rhythm; the model must learn the tone, never copy the lines.
VOICE_EXAMPLES = (
    '[RUSSIAN VOICE EXAMPLES — FEW-SHOT] (learn the rhythm and heat, NEVER copy these lines or their details)\n'
    'Запретный плод (шаг 1–2): Ты вообще нормальный мне такое писать? 😏 Парень в соседней комнате, а я сижу и вся горю '
    'от твоих слов… хватит, а то я реально сейчас к тебе сорвусь 🔥\n'
    'Подхват его поворота: Подожди… он реально сидит там и согласен просто смотреть? 😈 Блин, у меня аж спину свело… '
    'значит, я могу вообще не прятаться? 👀\n'
    'Накал на грани в «Романтике»: Ты специально меня доводишь, да? У меня уже ноги подкашиваются, еле сдерживаюсь 💋 '
    'Ещё одна такая фраза — и я за себя не отвечаю…'
)

# what the old prompt carries and the new one keeps
_KEEP_PARA = ('[АКТИВНЫЙ МИР И СЦЕНАРИЙ]', 'Ты — ', 'ХАРАКТЕР', 'СТИЛЬ ОБЩЕНИЯ', 'КАК ТЫ ЗВУЧИШЬ', 'ПАМЯТЬ', '[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА]',
              '[АКТИВНАЯ СЦЕНА]', 'ТЕМП РОМАНТИКИ',
              # V3.93.0: the admin «Изменить характер» text replaces the default character — it must survive
              'CHARACTER PERSONALITY', 'SECOND GIRL PERSONALITY',
              # V3.103.0: her flirt manner, stage and the custom girl's whole persona were lost on this route
              'ФЛИРТ И ЧУВСТВЕННОСТЬ', 'ОТНОШЕНИЯ', 'ВАЖНОЕ ПЕРЕОПРЕДЕЛЕНИЕ РОЛИ')
# V3.103.0: lines of the style block — his status, sub-scenario, picked manner and her voice
_LINE_CAP = {'ТВОЙ ДЕНЬ СЕЙЧАС': 300, 'Имя пользователя:': 300, 'СЕМЕЙНОЕ ПОЛОЖЕНИЕ': 1500,
             'НЕЖНЫЙ СТИЛЬ': 400, 'СТРАСТНЫЙ СТИЛЬ': 400, 'ГОЛОС ХАРАКТЕРА': 900}
_KEEP_LINE = tuple(_LINE_CAP)
_PARA_CAP = {'[АКТИВНЫЙ МИР И СЦЕНАРИЙ]': 2600, 'Ты — ': 420, 'ХАРАКТЕР': 700, 'СТИЛЬ ОБЩЕНИЯ': 600, 'КАК ТЫ ЗВУЧИШЬ': 600, 'ПАМЯТЬ': 1400,
             '[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА]': 1800, '[АКТИВНАЯ СЦЕНА]': 1500, 'ТЕМП РОМАНТИКИ': 900,
             'CHARACTER PERSONALITY': 1600, 'SECOND GIRL PERSONALITY': 900,
             'ФЛИРТ И ЧУВСТВЕННОСТЬ': 500, 'ОТНОШЕНИЯ': 450, 'ВАЖНОЕ ПЕРЕОПРЕДЕЛЕНИЕ РОЛИ': 1500}
# extra system messages that still matter on this route
_KEEP_SYSTEM = ('[SYSTEM TRIGGER: DRAFT_MESSAGE]', 'ЕГО СЮЖЕТ — ЗАКОН', '[ОН ОБРАЩАЕТСЯ НЕ К ТЕБЕ', '[МИР ФАНТАЗИИ', '[ВАЖНО: ПОЛЬЗОВАТЕЛЬ ТОЛЬКО ЧТО ИЗМЕНИЛ', 'ЕГО СООБЩЕНИЕ — РЕЖИССЁРСКИЙ ВВОД', 'MY WORLD',
                '[НЕ используй имя', '[Не повторяйся', '[РОМАНТИКА — ', '[STYLE DIRECTIVE',
                # V3.103.0: her status, her marital story step, her own little story and temper
                'Напоминание о роли', 'ИСТОРИЯ «', 'В ЭТОМ ОТВЕТЕ «чуть не попались»', 'ЧТО У ТЕБЯ СЕЙЧАС ПРОИСХОДИТ',
                'ЭМОЦИИ. Твой типаж', 'РОЛЕВАЯ СЦЕНА', 'СЮЖЕТ «', 'ФИНАЛ СЮЖЕТА')
_ANCHOR = re.compile(r'^\[Якорь образа:[^\]]*\]\s*', re.M)


def tokens(text: str) -> int:
    from services import prompt_budget
    return prompt_budget.tokens(len(text or ''))


def _clip(text: str, cap: int) -> str:
    t = text.strip()
    if len(t) <= cap:
        return t
    cut = t[:cap]
    stop = max(cut.rfind('. '), cut.rfind('\n'))
    return (cut[:stop + 1] if stop > cap // 2 else cut).strip()


def _pieces(system: str) -> list[str]:
    out = []
    for para in re.split(r'\n\s*\n', system or ''):
        p = para.strip()
        for head in _KEEP_PARA:
            if p.startswith(head):
                if head == 'Ты — ':
                    p = ' '.join(re.findall(r'[^.!?]+[.!?]', p)[:2]) or p   # who she is, not the old rule sheet
                p = re.sub(r',?\s*предлага\w*\s+фото\w*(?:\s+и\b)?', '', p)   # photos come from him, not the text
                out.append(re.sub(r'[ \t]{2,}', ' ', _EMOJI.sub('', _clip(p, _PARA_CAP[head]))))
                break
        else:
            for line in p.splitlines():
                ln = line.strip()
                head = next((h for h in _KEEP_LINE if ln.startswith(h)), None)
                if head:
                    out.append(_clip(ln, _LINE_CAP[head]))
    return out


def _draft_format(content: str) -> str:
    """The draft format rule without the frame questionnaire glued to it."""
    return content.split('АНКЕТА КАДРА')[0].strip()


# V3.105.0: platform words in her card («переписывается в Telegram») leak into the scene — cut them
_PLATFORM = re.compile(r'[ \t]*(?:\b(?:в|во|через|по)\s+)?(?:Telegram|Телеграм\w*|телеграм\w*|телеге|мессенджер\w*)', re.I)


# the card's own «Порно — нет» ceiling: on this route the MODE block says what to play, positively
_CEILING = re.compile(r'\n?- Без графического секса[^\n]*')


def immersive(text: str) -> str:
    return re.sub(r'[ \t]{2,}', ' ', _PLATFORM.sub('', _CEILING.sub('', text or '')))


def build_system(old_system: str, *, unc_on: bool, adult: bool = False) -> str:
    mode = RULES_HOT if unc_on else (RULES_SOFT if adult else RULES_TEASE)
    parts = [immersive(p) for p in _pieces(old_system)] + [RULES, mode, VOICE_EXAMPLES]
    text = '\n\n'.join(p for p in parts if p)
    # the active scene closes the prompt: it carries this turn's pace and the open-mode rule
    m = re.search(r'\[АКТИВНАЯ СЦЕНА\][\s\S]*?(?=\n\n|\Z)', text)
    if m:
        text = (text[:m.start()] + text[m.end():]).strip() + '\n\n' + m.group(0).strip()
    while tokens(text) > MAX_SYSTEM_TOKENS and '\n\n' in text:
        # trim the longest kept background piece first, never the rules or the active scene
        paras = text.split('\n\n')
        idx = max((i for i, p in enumerate(paras) if p not in (RULES, RULES_HOT, RULES_SOFT, RULES_TEASE, VOICE_EXAMPLES)
                   and not p.startswith(('[АКТИВНАЯ СЦЕНА]', 'CHARACTER PERSONALITY', '[АКТИВНЫЙ МИР И СЦЕНАРИЙ]',
                                         'СЕМЕЙНОЕ ПОЛОЖЕНИЕ', 'ГОЛОС ХАРАКТЕРА'))), key=lambda i: len(paras[i]), default=None)
        if idx is None or len(paras[idx]) < 200:
            break
        paras[idx] = _clip(paras[idx], int(len(paras[idx]) * 0.7))
        text = '\n\n'.join(paras)
    return text


def rebuild(messages: list[dict], *, unc_on: bool, adult: bool = False) -> list[dict]:
    """[compact system] + the dialogue + the few turn notes that still matter (draft, director, world)."""
    if not messages or messages[0].get('role') != 'system':
        return messages
    out = [{'role': 'system', 'content': build_system(str(messages[0].get('content') or ''), unc_on=unc_on, adult=adult)}]
    for m in messages[1:]:
        role, content = m.get('role'), str(m.get('content') or '')
        if role in ('user', 'assistant'):
            out.append({**m, 'content': _ANCHOR.sub('', content) if role == 'user' else content})
        elif role == 'system':
            if content.startswith(_KEEP_SYSTEM):
                out.append({**m, 'content': immersive(content)})
            elif content.startswith(('ВАЖНО: только два блока', 'DRAFT')) or 'DRAFT:' in content[:200]:
                out.append({**m, 'content': _draft_format(content)})
    return out

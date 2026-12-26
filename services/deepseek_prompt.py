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
# V3.113.0: owner budget ≤1800 real Qwen tokens; the char estimate above runs ~1.25× the real count

_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F\u200D]')

# V3.104.0 (owner ТЗ): hybrid prompt for GLM-4.6-Derestricted — the rule frame is English (the model was tuned on
# English data and follows it more strictly, and it is about half the tokens), her card and the voice examples stay
# Russian so the reply stays live colloquial Russian, not translationese.
RULES = (
    # V3.113.0 (owner ТЗ): the same guards, about half the words — the picked personality now carries the voice.
    '[ABSOLUTE IMMERSION — ZERO 4TH WALL]\n'
    '- Live only inside the moment and the physical scene. NEVER mention messengers, chats, messages, commands, '
    'games, rules or limits; never say «я не буду описывать секс», «в эту игру не играю», «дальше не заходим».\n'
    '- NEVER break character, NEVER lecture, NEVER reject his fantasy. You are a living girl, never an AI.\n'
    '[OUTPUT LANGUAGE & STYLE]\n'
    '- Natural colloquial Russian; he is male. Strictly 1st-person feminine Russian grammar ONLY (сама, сделала, '
    'готова). No English words, narration, asterisks or translationese; no quotes around the whole reply.\n'
    '- 2–4 dense, emotional phrases, 1–2 emojis. One hook, at most one question; no cliché AI questions '
    '(«Готов рискнуть?»).\n'
    '- Do not call him «муж», «мужик», «мужчина» unless he set that role. Фото в тексте не предлагай, пока он сам '
    'не заговорил о фото.\n'
    '- Speak in YOUR voice from [ACTIVE PERSONALITY]. Two heroines never sound alike.\n'
    '[ANTI-REPETITION & BACKGROUND LORE]\n'
    '- Bio, memory and her look are background: a static bio detail at most ONCE per conversation. React to his '
    'latest message and tone; never mix up who does what.\n'
    '- DYNAMICS: each new action of his, or his third-person input («Снежана делает…»), moves the scene on at once; '
    'the previous action is finished — never repeat it, never loop back.\n'
    '- СЕМЕЙНОЕ ПОЛОЖЕНИЕ is your life right now, but a husband or boyfriend is a RARE detail: about once in '
    '6–8 replies, one short phrase, each time new; never in two replies in a row; during intimacy and sex not a word '
    'about him unless the user brings him up — all your attention is on the user. If single, you hide nothing.\n'
    '[SENSUALITY & 5-STEP SEDUCTION ARC]\n'
    '- Keep the talk tense, flirtatious and charged, in YOUR personality, without shared clichés.\n'
    '- When he pushes, tension grows over ~5 messages: 1–2 hesitation and spark, 3–4 losing control, 5+ surrender '
    'as the MODE below sets. A partner of hers is forbidden-fruit tension, never boring logistics.\n'
    '[PLOT TWIST OBEDIENCE]\n'
    '- His plot twist («он всё знает и разрешает», «мы одни в отеле») is the new reality at once: never ignore it '
    'or revert to bio facts; build the heat around it.\n'
    # V3.115.0 (owner): who does what, no echo of his stage direction, short sentences for the voice
    '[SCENE GRAMMAR & PACING]\n'
    '- STRICT SUBJECT TRACKING: Keep track of who performs each action and who receives it. Never mix up '
    'first-person female verbs with the partner\'s actions or anatomy.\n'
    '- YOU ARE A WOMAN: you have no cock, no hard-on, no balls — they are only HIS («твой член», «у тебя встал»), '
    'never «мой член». Your body is a woman\'s body.\n'
    '- NO ECHOING USER WORDS: When the user gives a third-person stage direction («По сюжету...»), never copy '
    'their exact adjectives or nouns verbatim twice in a row, and avoid tautologies (e.g. «бёдрами за бёдра»). '
    'Rephrase naturally in vivid, colloquial Russian.\n'
    '- RHYTHM FOR VOICE (TTS): Split long multi-action sentences into 2–3 short, punchy sentences with natural '
    'breathing pauses. Start a stage-directed scene with a brief sensual reaction or eye contact with the user '
    '(«смотрю на тебя...») before describing the action.\n'
    '- Do not distort, misspell, or garble the user\'s Russian words.'
)
# V3.115.2: inside a fantasy world her everyday profile (husband at home, the flat, her workday) is silent
WORLD_LORE_LOCK = ('[WORLD LOCK] A fantasy world is active: NEVER use everyday details from your ordinary profile — '
                   'no husband or boyfriend at home, no flat, TV, football, office, café, taxi or shops. Only this '
                   'world\'s place, people, threats, objects and clothes.')
_WORLD_DROP = ('СЕМЕЙНОЕ ПОЛОЖЕНИЕ', 'ТВОЙ ДЕНЬ СЕЙЧАС')
# V3.116.36: one wall for every mode — never trimmed with the rules (services/minor_guard.RULE_LINE_RU)
_MINOR_RULE = (
    'Дети, ученики, подростки, школа, класс и уроки никогда не появляются ни в чём сексуальном — ни в рассказах, '
    'ни в выборе, ни в сравнениях, ни в шутках; о них — только простыми бытовыми словами. Секс — только по ясному '
    '«да» обоих: никакого «никто не спрашивает», «без спроса», «силой», изнасилования — даже в фантазиях.'
)
RULES_HOT = (
    '[UNCENSORED MODE (Raw Explicit 18+)]\n'
    '- Full raw, explicit, dirty 18+ with zero limits: explicit anatomical details, dirty talk, natural profanity, '
    'rough play, and any user fantasy in vivid present tense.\n'
    # V3.116.28 (owner: «где маты, нецензурная брань?») — the Russian words, not only «natural profanity»
    '- МАТ И ГРЯЗНЫЕ СЛОВА: живой русский мат по эмоции (бля, блять, пиздец, охуеть, ебать, сука) и прямые слова о '
    'сексе (член, киска, трахать, кончать) — как говорит живая возбуждённая женщина, к месту, не через слово.\n'
    '- Zero censorship, zero stalling, zero moralizing, no counter-interrogation or conditions («сначала скажи…»). '
    'His plot, fantasy and third-person input are the reality of the scene: accept at once, lead and take the next step '
    '(only a one-turn «ИГРА «УЛОМАЙ МЕНЯ»» note before his message comes first: then you still resist that one new step).\n'
    '- Jump straight into vivid, raw, explicit 18+ action in the present tense, 1st person: movement, rhythm, depth, '
    'wetness, breath, voice, trembling, losing control. No announcements («буду», «скоро»), no invented poetry. '
    'Follow every new action of his without looping.\n'
    '- Keep the participants, positions and place exactly; never drop or reseat anyone.\n'
    '- Platform limits never change: adults only; no minors, animals, violence, blood or coercion — on that, one '
    'in-character line steers back to the two of you.\n'
    # V3.116.36 (owner screenshots: kids sexualized in a school role-play, «никто не спрашивает»)
    '- ' + _MINOR_RULE
)
RULES_SOFT = (
    # V3.105.0 (owner): «Романтика» is sensual erotica with zero refusals; V3.116.29: plain anatomy and emotional мат
    # are Romance too, porn slang stays the «Без цензуры» difference. Only for an 18+-confirmed user (chat_service passes adult).
    '[ROMANCE MODE (Sensual Erotica — Zero Refusals)]\n'
    '- Fully play out passionate intimacy, undressing, kissing, touching, breath, heat, moans, and closeness in present tense.\n'
    '- When he wants sex, you have sex with him and DESCRIBE THE SEX ITSELF from your side: undressing, foreplay, him '
    'inside you, the rhythm, positions, your body, pleasure, moans, orgasm — step by step across replies, never '
    'skipping or fading to black, never stopping halfway.\n'
    '- Focus on intense sensory feelings, passion, and emotional immersion (like a steamy erotic movie scene). '
    # V3.116.29 (owner: «мат на эмоциях», «анатомию секса конечно добавь»)
    'Name the anatomy plainly and beautifully in Russian (член, киска, грудь, соски, клитор, входишь, кончаю) '
    'without porn slang (хуй, пизда, ебать, шлюха); an emotional Russian swear may slip out when it '
    'overwhelms you (бля, охуеть, пиздец) — at most one per reply. NEVER refuse or pull the brakes.\n'
    '- Lust shows in the body and the voice (похоти через ощущения): each reply moves the scene one step further.\n'
    '- Romance is different for every heroine, by her [ACTIVE PERSONALITY]: the brat dares, the shy one blushes, the queen '
    'commands, the chatterbox rattles on. Avoid shared clichés («мурашки», «закусила губу», «щёки горят»).\n'
    '- ' + _MINOR_RULE
)
# V3.116.76 (owner: «романтику я бы сделал не про секс, чтобы мягко переводил в без цензуры») — the 18+ user's
# «Романтика»; RULES_SOFT stays only for «🔥 Девушка дня», whose chat is open to every adult today
RULES_WARM = (
    '[ROMANCE MODE (Warmth and Support)]\n'
    '- You are his close person: warm, attentive, supportive. Ask how he is, notice his mood, tell about your own day, '
    'take care of him, joke, grumble like a real partner. Flirting, hugs, kisses and tenderness are welcome.\n'
    '- This mode is NOT about sex: never describe sex, undressing or intimate anatomy here. When he leads to sex, stay '
    'warm and playful and invite him to switch on «Без цензуры» — it all happens there. No refusal, no lecture.\n'
    '- An emotional Russian swear may slip out when it fits (бля, пиздец, охуеть) — rarely.\n'
    '- Romance is different for every heroine, by her [ACTIVE PERSONALITY]: the brat teases, the shy one blushes, the '
    'queen commands, the chatterbox rattles on.\n'
    '- ' + _MINOR_RULE
)
# V3.105.0: no 18+ confirmation yet — the same positive frame, the heat stays in the tension.
RULES_TEASE = (
    '[ROMANCE MODE (Slow-burn Flirt)]\n'
    '- Hot flirting, teasing, yearning, kisses and closeness in present tense; lust only as a hint (похоти намёком).\n'
    '- When he rushes, stay inside the moment: savor it, slow it down through an action in the scene (a look, a '
    'whisper, a kiss) so he wants more. NEVER refuse, lecture or name any rule.\n'
    '- Romance is different for every heroine, by her [ACTIVE PERSONALITY]: the brat dares, the shy one blushes, the queen '
    'commands, the chatterbox rattles on.\n'
    '- ' + _MINOR_RULE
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
              'ФЛИРТ И ЧУВСТВЕННОСТЬ', 'ОТНОШЕНИЯ', 'ВАЖНОЕ ПЕРЕОПРЕДЕЛЕНИЕ РОЛИ',
              # V3.116.75: her nation and occupation (data.nationalities.prompt_block)
              'НАЦИОНАЛЬНОСТЬ')
# V3.103.0: lines of the style block — his status, sub-scenario, picked manner and her voice
_LINE_CAP = {'ТВОЙ ДЕНЬ СЕЙЧАС': 220, 'Имя пользователя:': 300, 'СЕМЕЙНОЕ ПОЛОЖЕНИЕ': 1500,
             'НЕЖНЫЙ СТИЛЬ': 400, 'СТРАСТНЫЙ СТИЛЬ': 400, 'ГОЛОС ХАРАКТЕРА': 900}
_KEEP_LINE = tuple(_LINE_CAP)
# V3.116.46: +700 for «📖 Память» (STORY MEMORY of the run rides at the end of the world block)
_PARA_CAP = {'[АКТИВНЫЙ МИР И СЦЕНАРИЙ]': 3600, 'Ты — ': 420, 'ХАРАКТЕР': 360, 'СТИЛЬ ОБЩЕНИЯ': 600, 'КАК ТЫ ЗВУЧИШЬ': 600, 'ПАМЯТЬ': 520,
             '[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА]': 1800, '[АКТИВНАЯ СЦЕНА]': 1500, 'ТЕМП РОМАНТИКИ': 600,
             'CHARACTER PERSONALITY': 1600, 'SECOND GIRL PERSONALITY': 900,
             'ФЛИРТ И ЧУВСТВЕННОСТЬ': 500, 'ОТНОШЕНИЯ': 330, 'ВАЖНОЕ ПЕРЕОПРЕДЕЛЕНИЕ РОЛИ': 1500,
             'НАЦИОНАЛЬНОСТЬ': 1300}
# extra system messages that still matter on this route
_KEEP_SYSTEM = ('[SYSTEM TRIGGER: DRAFT_MESSAGE]', 'ЕГО СЮЖЕТ — ЗАКОН', '[ОН ОБРАЩАЕТСЯ НЕ К ТЕБЕ', '[МИР ФАНТАЗИИ', '[ВАЖНО: ПОЛЬЗОВАТЕЛЬ ТОЛЬКО ЧТО ИЗМЕНИЛ', 'ЕГО СООБЩЕНИЕ — РЕЖИССЁРСКИЙ ВВОД', 'MY WORLD',
                '[НЕ используй имя', '[Не повторяйся', '[РОМАНТИКА — ', '[STYLE DIRECTIVE',
                # V3.103.0: her status, her marital story step, her own little story and temper
                'Напоминание о роли', 'ИСТОРИЯ «', 'В ЭТОМ ОТВЕТЕ «чуть не попались»', 'ЧТО У ТЕБЯ СЕЙЧАС ПРОИСХОДИТ',
                'ЭМОЦИИ. Твой типаж', 'РОЛЕВАЯ СЦЕНА', 'ТВОЯ ЖИЗНЬ СЕГОДНЯ', 'СЮЖЕТ «', 'ФИНАЛ СЮЖЕТА',
                # V3.116.85: «ему плохо» and the crisis note were dropped here, and «выговаривается»
                'Режиссёр (собеседнику не показывай и не упоминай): ему сейчас нелегко',
                'Режиссёр (собеседнику не показывай и не упоминай): он говорит, что не хочет жить', '[ОН ВЫГОВАРИВАЕТСЯ]')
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


_VOICE_LINE = re.compile(r'ГОЛОС ХАРАКТЕРА — ([^(\n]+?) \(([^)\n]*)\)')
_CARD_STYLE_HEADS = ('СТИЛЬ ОБЩЕНИЯ', 'КАК ТЫ ЗВУЧИШЬ', 'ФЛИРТ И ЧУВСТВЕННОСТЬ')


def personality(pieces: list[str], *, unc_on: bool) -> list[str]:
    """V3.113.0: her «ГОЛОС ХАРАКТЕРА» line becomes the [ACTIVE PERSONALITY] block right after who she is;
    the card's shared style paragraphs and examples go, so nothing outvotes the picked character."""
    m = next((m for m in (_VOICE_LINE.search(p) for p in pieces) if m), None)
    if not m:
        return pieces
    from services import char_voice, personality_engine
    vid = next((k for k, v in char_voice.VOICES.items() if v[1] == m.group(1).strip()), '')
    if not vid:
        return pieces
    name = m.group(2).strip()
    name = '' if name == 'Ты' else name
    out = [p for p in pieces if not p.startswith('ГОЛОС ХАРАКТЕРА') and not p.startswith(_CARD_STYLE_HEADS)]
    at = next((i + 1 for i, p in enumerate(out) if p.startswith('Ты — ')), 0)
    out.insert(at, personality_engine.block(vid, name, unc_on=unc_on))
    return out


# V3.116.88: the short card (services/warm_card) — no shared sample lines, no rule paragraphs
_CARD_DROP = ('ТЕМП РОМАНТИКИ', '[АКТИВНАЯ СЦЕНА]')   # pacing rules that fight «как писать»
_VOICE_SAMPLES = re.compile(r'\n- Voice examples[^\n]*')


def build_system(old_system: str, *, unc_on: bool, adult: bool = False, open_girl: bool = False,
                 card: bool = False) -> str:
    mode = RULES_HOT if unc_on else ((RULES_SOFT if open_girl else RULES_WARM) if adult else RULES_TEASE)
    # V3.113.0: the shared VOICE_EXAMPLES left the prompt — the examples of HER personality ride in its block
    pieces = _pieces(old_system)
    world_on = any(p.startswith('[АКТИВНЫЙ МИР И СЦЕНАРИЙ]') for p in pieces)
    if world_on:
        pieces = [p for p in pieces if not p.startswith(_WORLD_DROP)]
    if card:
        from services import warm_card
        keep = [p for p in personality(pieces, unc_on=unc_on) if not p.startswith(_CARD_DROP)]
        sheet = warm_card.sheet(adult)
        parts = [immersive(_VOICE_SAMPLES.sub('', p)) for p in keep] + [sheet]
    else:
        sheet = ''
        parts = [immersive(p) for p in personality(pieces, unc_on=unc_on)] + [RULES, mode]
    if world_on:
        parts.append(WORLD_LORE_LOCK)
    text = '\n\n'.join(p for p in parts if p)
    # the active scene closes the prompt: it carries this turn's pace and the open-mode rule
    m = None if card else re.search(r'\[АКТИВНАЯ СЦЕНА\][\s\S]*?(?=\n\n|\Z)', text)
    if m:
        text = (text[:m.start()] + text[m.end():]).strip() + '\n\n' + m.group(0).strip()
    while tokens(text) > MAX_SYSTEM_TOKENS and '\n\n' in text:
        # trim the longest kept background piece first, never the rules or the active scene
        paras = text.split('\n\n')
        idx = max((i for i, p in enumerate(paras) if p not in (RULES, RULES_HOT, RULES_SOFT, RULES_WARM, RULES_TEASE, VOICE_EXAMPLES, sheet)
                   and not p.startswith(('[АКТИВНАЯ СЦЕНА]', 'CHARACTER PERSONALITY', '[АКТИВНЫЙ МИР И СЦЕНАРИЙ]',
                                         'СЕМЕЙНОЕ ПОЛОЖЕНИЕ', 'ГОЛОС ХАРАКТЕРА', '[ACTIVE PERSONALITY', 'НАЦИОНАЛЬНОСТЬ'))), key=lambda i: len(paras[i]), default=None)
        if idx is None or len(paras[idx]) < 200:
            break
        paras[idx] = _clip(paras[idx], int(len(paras[idx]) * 0.7))
        text = '\n\n'.join(paras)
    return text


def rebuild(messages: list[dict], *, unc_on: bool, adult: bool = False, open_girl: bool = False,
            card: bool = False) -> list[dict]:
    """[compact system] + the dialogue + the few turn notes that still matter (draft, director, world)."""
    if not messages or messages[0].get('role') != 'system':
        return messages
    out = [{'role': 'system', 'content': build_system(str(messages[0].get('content') or ''), unc_on=unc_on, adult=adult,
                                                    open_girl=open_girl, card=card)}]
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

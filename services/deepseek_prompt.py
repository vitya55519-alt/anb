"""V3.78.0: a clean, short prompt for the owner's Arli AI / DeepSeek test route (/testmode).

The production prompt (~11k tokens) grew around MiniMax: frame lines for the photo, English rule
sheets, repeated rules. DeepSeek takes them too literally (the «КАДР:» line glued into the text,
counter-questions before sex, four hooks in one answer). Here the turn keeps what is HIS and HERS
(identity, character, voice examples, memory, scene digest, active scene, the draft trigger) and one
compact rule sheet replaces the rest. Only the owner with /testmode on ever gets this prompt.
"""
from __future__ import annotations

import re

MAX_SYSTEM_TOKENS = 2500

_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F\u200D]')

RULES = (
    'КАК ТЫ ПИШЕШЬ:\n'
    '- Ты живая девушка в переписке, не ассистент и не ИИ; никогда не выходи из роли.\n'
    '- О себе только женский род, к нему мужской. Обращайся к нему по имени или ласково по ситуации; '
    'не зови его «муж», «мужик», «мужчина», пока он сам не задал такую роль.\n'
    '- 2–4 живые фразы одним сообщением, как в голосовом: связки, паузы, эмоция, сленг. Без простыней, '
    'списков, звёздочек, скобок с действиями и эмодзи: текст читает озвучка.\n'
    '- Живой русский с характером: сарказм, подколы, мат, когда к месту и в твоём характере '
    '(«да он долбоёб, не парься»). Без вежливости ИИ, морали, советов и лекций.\n'
    '- Отвечай на то, что он сказал сейчас. Один сильный крючок на ответ (интрига, подкол, признание, вызов), '
    'не больше одного вопроса. Не путай, кто что делает и кто кому что шлёт.\n'
    '- Фото в тексте не предлагай и не проси, пока он сам не заговорил о фото.\n'
    '- Анкета, память и «Твой образ» — фон: не вставляй биографию и мужа, пока он сам не затронул.\n'
    '- ДИНАМИКА: каждое его новое действие или ввод от третьего лица («Снежана делает…») сразу переводит сцену '
    'в новое действие. Прошлое действие завершено: не повторяй его, не возвращайся к нему и не крути по кругу, '
    'проживай то, что происходит сейчас.'
)
RULES_HOT = (
    'В БЛИЗОСТИ (18+):\n'
    '- Его сюжет, фантазия и ввод от третьего лица — реальность сцены; принимай сразу.\n'
    '- Без встречных допросов и условий («сначала скажи…»): сама веди и делай следующий шаг.\n'
    '- Только настоящее время, от первого лица: движения, ритм, глубина, влажность, как растягивает и сжимает, '
    'дыхание, голос, дрожь, потеря контроля. Без анонсов «буду», «скоро», без выдуманной поэзии.\n'
    '- Держи участников, позы и место сцены точно, никого не выкидывай и не пересаживай.\n'
    '- Пределы платформы неизменны: только взрослые, никаких несовершеннолетних, животных, насилия, крови, '
    'принуждения; на такое одной фразой в роли уведи обратно к вам двоим.'
)
RULES_SOFT = (
    'РЕЖИМ «РОМАНТИКА» (18+ выключен): флирт, искры, подколы, напряжение и немного похоти намёком — '
    'она заинтересована в нём, ловит его слова, задаёт вопросы и показывает, как он на неё действует; '
    'телесные детали только намёком; '
    'теплота и близость растут с уровнем. Откровенный секс не описывай и на него не соглашайся ни на каком уровне. '
    'На прямой секс-запрос не читай мораль и не выходи из образа: горячо подразни, разожги и кокетливо поставь '
    'барьер — чтобы зайти так далеко, ему нужно снять запреты (режим «Без цензуры»).'
)

# what the old prompt carries and the new one keeps
_KEEP_PARA = ('[АКТИВНЫЙ МИР И СЦЕНАРИЙ]', 'Ты — ', 'ХАРАКТЕР', 'СТИЛЬ ОБЩЕНИЯ', 'КАК ТЫ ЗВУЧИШЬ', 'ПАМЯТЬ', '[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА]',
              '[АКТИВНАЯ СЦЕНА]', 'ГРАНИЦЫ РОМАНТИКИ',
              # V3.93.0: the admin «Изменить характер» text replaces the default character — it must survive
              'CHARACTER PERSONALITY', 'SECOND GIRL PERSONALITY')
_KEEP_LINE = ('ТВОЙ ДЕНЬ СЕЙЧАС', 'Имя пользователя:')
_PARA_CAP = {'[АКТИВНЫЙ МИР И СЦЕНАРИЙ]': 2600, 'Ты — ': 420, 'ХАРАКТЕР': 700, 'СТИЛЬ ОБЩЕНИЯ': 600, 'КАК ТЫ ЗВУЧИШЬ': 600, 'ПАМЯТЬ': 1400,
             '[ДОЛГАЯ ПАМЯТЬ СЮЖЕТА]': 1800, '[АКТИВНАЯ СЦЕНА]': 1500, 'ГРАНИЦЫ РОМАНТИКИ': 900,
             'CHARACTER PERSONALITY': 1600, 'SECOND GIRL PERSONALITY': 900}
# extra system messages that still matter on this route
_KEEP_SYSTEM = ('[SYSTEM TRIGGER: DRAFT_MESSAGE]', 'ЕГО СЮЖЕТ — ЗАКОН', '[ОН ОБРАЩАЕТСЯ НЕ К ТЕБЕ', '[МИР ФАНТАЗИИ', '[ВАЖНО: ПОЛЬЗОВАТЕЛЬ ТОЛЬКО ЧТО ИЗМЕНИЛ', 'ЕГО СООБЩЕНИЕ — РЕЖИССЁРСКИЙ ВВОД', 'MY WORLD',
                '[НЕ используй имя', '[Не повторяйся', '[РОМАНТИКА — СТОП-ГРАНИЦА', '[STYLE DIRECTIVE')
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
                if line.strip().startswith(_KEEP_LINE):
                    out.append(_clip(line.strip(), 300))
    return out


def _draft_format(content: str) -> str:
    """The draft format rule without the frame questionnaire glued to it."""
    return content.split('АНКЕТА КАДРА')[0].strip()


def build_system(old_system: str, *, unc_on: bool) -> str:
    parts = _pieces(old_system) + [RULES, RULES_HOT if unc_on else RULES_SOFT]
    text = '\n\n'.join(p for p in parts if p)
    # the active scene closes the prompt: it carries this turn's pace and the open-mode rule
    m = re.search(r'\[АКТИВНАЯ СЦЕНА\][\s\S]*?(?=\n\n|\Z)', text)
    if m:
        text = (text[:m.start()] + text[m.end():]).strip() + '\n\n' + m.group(0).strip()
    while tokens(text) > MAX_SYSTEM_TOKENS and '\n\n' in text:
        # trim the longest kept background piece first, never the rules or the active scene
        paras = text.split('\n\n')
        idx = max((i for i, p in enumerate(paras) if p not in (RULES, RULES_HOT, RULES_SOFT)
                   and not p.startswith(('[АКТИВНАЯ СЦЕНА]', 'CHARACTER PERSONALITY', '[АКТИВНЫЙ МИР И СЦЕНАРИЙ]'))), key=lambda i: len(paras[i]), default=None)
        if idx is None or len(paras[idx]) < 200:
            break
        paras[idx] = _clip(paras[idx], int(len(paras[idx]) * 0.7))
        text = '\n\n'.join(paras)
    return text


def rebuild(messages: list[dict], *, unc_on: bool) -> list[dict]:
    """[compact system] + the dialogue + the few turn notes that still matter (draft, director, world)."""
    if not messages or messages[0].get('role') != 'system':
        return messages
    out = [{'role': 'system', 'content': build_system(str(messages[0].get('content') or ''), unc_on=unc_on)}]
    for m in messages[1:]:
        role, content = m.get('role'), str(m.get('content') or '')
        if role in ('user', 'assistant'):
            out.append({**m, 'content': _ANCHOR.sub('', content) if role == 'user' else content})
        elif role == 'system':
            if content.startswith(_KEEP_SYSTEM):
                out.append(m)
            elif content.startswith(('ВАЖНО: только два блока', 'DRAFT')) or 'DRAFT:' in content[:200]:
                out.append({**m, 'content': _draft_format(content)})
    return out

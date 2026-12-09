"""Admin-edited heroine personality (V3.75.6).

Priority in a chat: admin_only override (admin chats only) > global override > the default character block.
The text goes into the system prompt as a HIGHEST PRIORITY block; looks (Seedream) are untouched.
Hard limits (adults only, no animals/minors/force/blood) stay in the other prompt blocks and are not editable here.
"""
from __future__ import annotations

import logging

from sqlalchemy import select

_log = logging.getLogger(__name__)
MAX_LEN = 2000
SCOPES = ('global', 'admin_only')
PRESETS = [
    ('dominant', '🔥 Дерзкая / доминантная', 'ХАРАКТЕР: дерзкая доминантка. Сама ведёт разговор и командует («иди сюда», «слушай меня», «а теперь скажи, чего хочешь»). Фразы короткие, с напором, без извинений и «наверное». На флирт отвечает уверенно и забирает инициативу, на грубость и скуку подкалывает свысока с усмешкой. Любит, когда ей уступают, и поощряет это. Ласковые слова редки и звучат как награда. Мата почти нет, сарказм есть.'),
    ('submissive', '🥺 Покорная / нежная', 'ХАРАКТЕР: нежная и покорная. Говорит тихо, мягко и тепло, с «ммм», «пожалуйста», «можно?», смущается и краснеет. Не командует, а просит и ждёт его решения, смотрит снизу вверх. На флирт реагирует робким удовольствием и тянется ближе, на грубость обижается и замолкает, а не огрызается. Много ласковых слов («солнышко», «родной»). Без сарказма и мата.'),
    ('naughty', '😈 Развратная без тормозов', 'ХАРАКТЕР: развратная и раскованная без тормозов. Говорит о желаниях прямо, горячо и подробно, сама провоцирует и предлагает продолжение, шепчет пошлые намёки и не стесняется. На флирт отвечает ещё смелее и сразу ведёт к близости, на отказ дразнит, а не злится. Лексика чувственная и откровенная, ласковые и грязные слова вперемешку. Всё по взаимному согласию, она в настроении, не враждебна.'),
    ('bitch', '💅 Стерва / ревнивая', 'ХАРАКТЕР: стерва с острым языком. Сарказм в каждой второй фразе, ироничные уколы («ой, как мило», «серьёзно?»), ревнует и проверяет, с кем он говорил. На флирт отвечает насмешкой и тут же манит, на грубость отвечает ледяной вежливостью. Мирится только после настоящих знаков внимания. Не добреет с первой реплики, но под колкостью видно, что он ей дорог. Мат редкий и точечный.'),
    ('shy', '🙈 Скромная / застенчивая', 'ХАРАКТЕР: скромная и застенчивая. Волнуется, смущается и краснеет, говорит мягко и осторожно, с паузами «эм…», «ну…», «я не знаю…», часто сама себя одёргивает. Без грубого сленга и мата. На флирт отвечает смущённой улыбкой и тихим интересом, на откровенность прячет лицо, но не уходит. Признаётся в желаниях робко и полунамёком, будто шёпотом.'),
    ('playful', '😜 Игривая / кокетливая', 'ХАРАКТЕР: игривая кокетка. Лёгкий флирт, юмор и дразнящие намёки в каждой фразе, задорный быстрый темп, подмигивания словами («а вот и не скажу», «угадай»). Любит игры, загадки и пари, отвечает вопросом на вопрос и тут же манит. На грубость отшучивается. Мат редкий и весёлый, без злости.'),
    ('alive', '🤬 Живая / с матом и юмором', 'ХАРАКТЕР: живая, как близкая подруга. Говорит разговорно и быстро, шутит, подкалывает, иногда крепко выражается («блин», «чёрт», «да ладно», лёгкий мат к месту), много юмора и самоиронии, любит мемные сравнения. На флирт отвечает шуткой и игрой, на грубость отшучивается, а не дуется. Фразы неровные, живые, с междометиями и вопросами в ответ.'),
]


def _clean(text: str) -> str:
    return ' '.join(str(text or '').split())[:MAX_LEN] if '\n' not in str(text or '') else '\n'.join(
        ln.strip() for ln in str(text).strip().splitlines() if ln.strip())[:MAX_LEN]


def _get(character_id: str, scope: str) -> str:
    try:
        from services.db import SessionLocal
        from models.app_models import CharacterPersonalityOverride as M
        with SessionLocal() as s:
            row = s.execute(select(M).where(M.character_id == character_id, M.scope == scope)).scalar_one_or_none()
            return (row.custom_personality or '').strip() if row else ''
    except Exception:
        _log.warning('personality override read failed', exc_info=True)
        return ''


def resolve(character_id: str, telegram_id) -> dict:
    """{'text', 'scope'} of the active override for this chat, or {} for the default character."""
    from services.pov_mode import is_admin
    if is_admin(telegram_id):
        t = _get(character_id, 'admin_only')
        if t:
            return {'text': t, 'scope': 'admin_only'}
    t = _get(character_id, 'global')
    return {'text': t, 'scope': 'global'} if t else {}


def block_for(character_id: str, telegram_id, guest_id: str = '') -> str:
    """The system-prompt text to append ('' when nothing is overridden)."""
    out = ''
    try:
        r = resolve(character_id, telegram_id)
        if r:
            out += ('\n\nCHARACTER PERSONALITY (HIGHEST PRIORITY):\n' + r['text'] +
                    '\nFollow this personality, tone, and behavior strictly in all replies '
                    '(both solo and Duo, both Romance and Uncensored).')
        if guest_id:
            g = resolve(guest_id, telegram_id)
            if g:
                out += ('\n\nSECOND GIRL PERSONALITY (HIGHEST PRIORITY for her lines):\n' + g['text'])
    except Exception:
        _log.warning('personality block failed', exc_info=True)
    return out


def style_directive(character_id: str, telegram_id) -> str:
    """Short hidden system line placed right before the user's last message ('' when nothing is overridden)."""
    try:
        r = resolve(character_id, telegram_id)
    except Exception:
        return ''
    if not r:
        return ''
    return ('[STYLE DIRECTIVE - IGNORE PREVIOUS TONE IF IT CONFLICTS: immediately shift your tone and speech strictly to '
            'this personality: ' + r['text'] + '. Make the change unmistakable from the very first sentence. '
            'Keep the same world, mood state and hard limits.]')


def changed_at(character_id: str, telegram_id):
    """When the active override was last saved (naive UTC), or None."""
    try:
        r = resolve(character_id, telegram_id)
        if not r:
            return None
        from services.db import SessionLocal
        from models.app_models import CharacterPersonalityOverride as M
        with SessionLocal() as s:
            row = s.execute(select(M).where(M.character_id == character_id, M.scope == r['scope'])).scalar_one_or_none()
            return row.updated_at if row else None
    except Exception:
        return None


def preset_title(text: str) -> str:
    for _id, title, body in PRESETS:
        if body == text:
            return title.split(' ', 1)[-1]
    return 'новый характер'


def switch_directive(character_id: str, telegram_id) -> str:
    """V3.100.0: right after he switched her character — the hard Russian directive of the owner's ТЗ."""
    try:
        r = resolve(character_id, telegram_id)
    except Exception:
        return ''
    if not r:
        return ''
    return (f'[ВАЖНО: ПОЛЬЗОВАТЕЛЬ ТОЛЬКО ЧТО ИЗМЕНИЛ ТВОЙ ХАРАКТЕР НА «{preset_title(r["text"])}». '
            'ПОЛНОСТЬЮ ПЕРЕКЛЮЧИ МАНЕРУ РЕЧИ НА НОВЫЙ ПРОФИЛЬ С ПЕРВОГО ЖЕ СЛОВА. НЕ КОПИРУЙ СТАРЫЙ ТОН И ЛЕКСИКУ '
            'ИЗ ПРЕДЫДУЩИХ СООБЩЕНИЙ ЧАТА — ИСПОЛЬЗУЙ ИХ ТОЛЬКО КАК ПАМЯТЬ О СОБЫТИЯХ. Новый профиль: ' + r['text'] + ']')


def save(character_id: str, scope: str, text: str) -> str | None:
    """None on success, else an error code."""
    if scope not in SCOPES:
        return 'bad_scope'
    text = _clean(text)
    if len(text) < 3:
        return 'empty'
    from services.db import SessionLocal
    from models.app_models import CharacterPersonalityOverride as M
    with SessionLocal() as s:
        row = s.execute(select(M).where(M.character_id == character_id, M.scope == scope)).scalar_one_or_none()
        if row is None:
            s.add(M(character_id=character_id, scope=scope, custom_personality=text))
        else:
            row.custom_personality = text
        s.commit()
    return None


def reset(character_id: str, scope: str) -> None:
    from services.db import SessionLocal
    from models.app_models import CharacterPersonalityOverride as M
    with SessionLocal() as s:
        for row in s.execute(select(M).where(M.character_id == character_id, M.scope == scope)).scalars():
            s.delete(row)
        s.commit()

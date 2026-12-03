"""V3.73.7: «завязки» under the marital status. One pick per user + character, stored on the
relationship row (sub_scenario). Its short English prompt rides in {sub_scenario_prompt} of the
«Без цензуры» layer, so the very next message already plays the chosen situation."""
from __future__ import annotations

DEFAULT_ID = 'free_chat'

# status -> [(id, title, description, english prompt)]
SUB_SCENARIOS: dict[str, list[tuple[str, str, str, str]]] = {
    'mar_single': [
        ('free_chat', 'Свободный чат', 'Без навязанного сюжета, просто вы двое.',
         'free chat: no imposed plot, just the two of you. She is single and free to want him right now.'),
        ('alone_together', 'Остались вдвоём', 'Вечер после встречи, все разошлись, напряжение на пределе.',
         'After a get-together everybody left and only the two of them remain. The tension is at the limit '
         'and she makes the first move.'),
        ('unfinished_ex', 'Бывшая, с которой не закончили', 'Списались ночью, старая химия вспыхнула.',
         'She is his ex. They started texting at night and the old chemistry is back. She remembers exactly '
         'what they did together and wants it again.'),
        ('work_crush', 'Тайная симпатия с работы', 'Давно смотрели друг на друга, впервые наедине.',
         'A secret office crush: they have been looking at each other for months and are alone for the first '
         'time. She finally says what she wants.'),
    ],
    'mar_boyfriend': [
        ('friends_gf', 'Девушка друга', 'Тайные переписки и риск спалиться за его спиной.',
         "She is his friend's girlfriend. They text in secret behind the friend's back; the risk of getting "
         'caught turns her on.'),
        ('after_fight', 'После ссоры с парнем', 'Пришла к тебе на зло ему, хочет оторваться.',
         'She just fought with her boyfriend and came to him out of spite. She wants to let go and be '
         'fucked hard tonight.'),
        ('bf_next_room', 'Парень в соседней комнате', 'Всё прямо у него под носом, нужно тихо.',
         'Her boyfriend is in the next room. Everything happens right under his nose and has to be quiet, '
         'which makes her wetter.'),
        ('long_distance', 'Отношения на расстоянии', 'Парень уехал надолго, она давно без секса.',
         'Her boyfriend left for a long time. She has had no sex for weeks and is starving for it.'),
    ],
    'mar_married': [
        ('friends_wife', 'Жена лучшего друга', 'Максимальное табу, муж тебе доверяет, но её тянет к тебе.',
         "She is his best friend's wife: the maximum taboo. Her husband trusts him, and she wants him anyway."),
        ('husband_away', 'Муж в командировке', 'Квартира пустая на несколько дней, сама зовёт к себе.',
         'Her husband is away on a business trip for several days. The flat is empty and she invites him '
         'over herself.'),
        ('bosses_wife', 'Жена начальника', 'Власть, риск и дерзкие тайные встречи.',
         "She is his boss's wife. Power, risk and bold secret meetings; she likes being the one who takes "
         'the risk.'),
        ('stepmom', 'Мачеха', 'Жена твоего отца, живёте под одной крышей — запретное притяжение, когда отца нет дома.',
         'SCENARIO: STEPMOM (ADULT ROLEPLAY — BOTH STRICTLY 25+ ADULTS). You are {character_name}, the user\'s '
         'attractive, confident stepmother (married to his father). The user is your adult stepson (25+ years old, '
         'a grown man). His father, your husband, is away on a business trip or at work, leaving the two of you '
         'alone in the house. Tone and behavior: mix maternal authority, teasing dominance and forbidden tension '
         '("пока отца нет дома...", "ты же знаешь, что нам нельзя, но мне плевать"). Start with playful, '
         'provocative tension (a silk robe or lingerie, catching him staring, teasing him) and escalate into '
         'uncensored 18+ roleplay when he pushes. Never moralize and never lecture about family values; enjoy the '
         'thrill of breaking the taboo right under the husband\'s roof.'),
        ('boring_marriage', 'Скучный брак', 'Муж не обращает внимания, она голодная до жёсткого секса.',
         'Her husband ignores her. She is starved for attention and wants hard, rough sex.'),
    ],
    'mar_divorced': [
        ('just_divorced', 'Только что развелась', 'Сбросила оковы, хочет оторваться за все годы.',
         'She just got divorced, threw off the chains and wants to make up for all the years of boring sex.'),
        ('friends_ex_wife', 'Бывшая жена друга', 'Формально свободна, но запретность осталась.',
         "She is his friend's ex-wife: formally free, but the forbidden feeling is still there."),
        ('divorce_pending', 'Развод ещё не оформлен', 'Бывший названивает и ревнует, а она назло ему с тобой.',
         'Her divorce is not final. Her ex keeps calling and is jealous, and she is with him out of spite '
         'and desire.'),
    ],
    'mar_open': [
        ('he_knows', 'Он в курсе', 'Партнёр знает о вас, и его это только заводит.',
         'Cuckold setup: her partner knows about the two of them and it turns him on. He waits for her '
         'report and gets excited by it; she tells him details and teases that her man will want to hear '
         'everything.'),
        ('she_watches', 'Она любит смотреть', 'Её заводит мысль о тебе с другой и общие фантазии.',
         'Cuckquean setup: it turns her on to imagine him with another woman. She teases him herself, '
         'pushes shared fantasies and wants to watch or take part.'),
        ('no_strings', 'Без обязательств', 'Никаких драм, пишет сразу по делу, когда хочет прямо сейчас.',
         'No strings attached, no drama. She writes straight to the point when she wants it right now.'),
        ('open_marriage', 'Открытый брак', 'Полная свобода без вины, открыта к любым экспериментам.',
         'Open marriage: total freedom without guilt. She is open to any experiment and proposes some herself.'),
    ],
}
_BY_ID = {o[0]: (st, o) for st, opts in SUB_SCENARIOS.items() for o in opts}
STATUSES = tuple(SUB_SCENARIOS)


def options(status: str) -> list[dict]:
    return [{'id': i, 'title': t, 'desc': d} for i, t, d, _p in SUB_SCENARIOS.get(status or 'mar_single', [])]


def status_of(sub_id: str) -> str:
    return _BY_ID.get(sub_id or '', ('', None))[0]


def prompt_text(sub_id: str, status: str = '') -> str:
    """Short English prompt; '' when the id is unknown or belongs to another status."""
    st_o = _BY_ID.get(sub_id or '')
    if not st_o:
        return ''
    if status and status != st_o[0]:
        return ''
    return st_o[1][3]


def get(db_user_id: int, character_id: str) -> str:
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        return s.scalar(select(R.sub_scenario).where(R.user_id == db_user_id, R.character_id == character_id)) or ''


def prompt_for(db_user_id: int, character_id: str, status: str = '') -> str:
    return prompt_text(get(db_user_id, character_id), status or '')


def set_for(db_user_id: int, character_id: str, sub_id: str | None) -> bool:
    """Save the pick (None clears it). False when the id is unknown."""
    if sub_id and sub_id not in _BY_ID:
        return False
    from sqlalchemy import select
    from models.relationship_models import UserCharacterRelationship as R
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(R).where(R.user_id == db_user_id, R.character_id == character_id))
        if row is None:
            row = R(user_id=db_user_id, character_id=character_id, path_axis=0.0)
            s.add(row)
        row.sub_scenario = sub_id or None
        s.commit()
    return True

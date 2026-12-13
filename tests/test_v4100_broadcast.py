"""V3.110.0: /broadcast — admin-only, preview with the Mini App button, 1024 caption limit, safe loop."""
import asyncio
import pathlib
from types import SimpleNamespace

from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.methods import SendMessage

from services import broadcast as bc

MAIN = pathlib.Path(__file__).resolve().parents[1].joinpath('main.py').read_text(encoding='utf-8')
M = SendMessage(chat_id=1, text='x')


def test_handlers_are_admin_only_and_preview_has_the_webapp_button():
    seg = MAIN[MAIN.index('# ── V3.110.0: /broadcast'):MAIN.index("@dp.message(Command('revoke_all_premium'))")]
    assert seg.count('not in ADMIN_TELEGRAM_IDS') >= 2 and 'm.from_user.id in ADMIN_TELEGRAM_IDS' in seg
    assert "_broadcast_send(message.chat.id, draft)" in seg and "callback_data='bc:go'" in MAIN
    assert "web_app=types.WebAppInfo(url=f'{PUBLIC_BASE_URL}/webapp')" in MAIN and bc.BUTTON_TEXT == '✨ Открыть Амуру'
    assert '_bc._running = True' in seg and '_spawn_background(_job())' in seg


def test_draft_and_caption_limit():
    photo = SimpleNamespace(photo=[SimpleNamespace(file_id='s'), SimpleNamespace(file_id='big')],
                            caption='а' * 650, caption_entities=None)
    d = bc.draft_from(photo)
    assert d['kind'] == 'photo' and d['file_id'] == 'big' and bc.too_long(d) == ''
    d['text'] = 'а' * 1025
    assert '1024' in bc.too_long(d)
    t = bc.draft_from(SimpleNamespace(photo=None, text='новости', entities=None))
    assert t['kind'] == 'text' and bc.too_long(t) == ''
    assert bc.draft_from(SimpleNamespace(photo=None, text='/cancel', entities=None)) is None


def test_loop_survives_retry_after_forbidden_and_bad_request():
    calls, slept, blocked = [], [], []
    flood = {'n': 0}

    async def send(tid):
        calls.append(tid)
        if tid == 2 and flood['n'] == 0:
            flood['n'] += 1
            raise TelegramRetryAfter(M, 'flood', 5)
        if tid == 3:
            raise TelegramForbiddenError(M, 'bot was blocked by the user')
        if tid == 4:
            raise TelegramBadRequest(M, 'Bad Request: chat not found')
        if tid == 5:
            raise TelegramBadRequest(M, 'Bad Request: something else')
        if tid == 6:
            raise RuntimeError('boom')

    async def sleep(s):
        slept.append(s)

    stats = asyncio.run(bc.run(send, [1, 2, 3, 4, 5, 6, 7], sleep=sleep, on_blocked=blocked.append))
    assert stats['total'] == 7 and stats['sent'] == 3 and stats['blocked'] == 2 and stats['errors'] == 2
    assert stats['sent'] + stats['blocked'] + stats['errors'] == stats['total']
    assert calls.count(2) == 2 and 6 in slept and slept.count(bc.PAUSE) == 7
    assert blocked == [3, 4] and not bc.is_running()
    assert 'Доставлено: 3' in bc.report(stats) and 'Заблокировали бота: 2' in bc.report(stats)


def test_progress_only_for_a_big_base():
    seen = []

    async def send(tid):
        return None

    async def sleep(s):
        return None

    async def prog(n, total):
        seen.append((n, total))
    asyncio.run(bc.run(send, range(250), sleep=sleep, on_progress=prog))
    assert seen == [(100, 250), (200, 250)]
    seen.clear()
    asyncio.run(bc.run(send, range(150), sleep=sleep, on_progress=prog))
    assert seen == []


def test_audience_skips_blocked():
    from models.waifu_models import Base
    from services.db import engine, SessionLocal
    from models.app_models import User
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        s.add_all([User(telegram_id='9001'), User(telegram_id='9002', proactive_enabled=False), User(telegram_id='x')])
        s.commit()
    ids, skipped = bc.audience()
    assert 9001 in ids and 9002 not in ids and skipped >= 1

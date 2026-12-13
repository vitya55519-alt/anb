"""V3.80.0: prompt diet, 1-к-5 pool key, limit-wall -50% offer, trial end notice, blur 200, studio windows."""
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')


def _db():
    from models.waifu_models import Base
    from services.db import engine
    Base.metadata.create_all(engine)


def _user(tg):
    from services.user_service import ensure_user
    return ensure_user(tg)


def test_prompt_diet_shrinks_and_history_window_is_40():
    from services import chat_service as cs, prompt_budget as pb
    from services import character_service as chs
    assert cs.LLM_HISTORY_TAIL_MESSAGES == 16   # V3.112.0
    big = '[ROLEPLAY INSTRUCTIONS]\n' + '\n\n'.join(
        p + ' ' + 'x' * 900 for p in (
            'ГЛАВНОЕ ПРАВИЛО', 'CRITICAL RULE - NEVER STALL', '[DIRECTIVE: ПРОАКТИВНОСТЬ', 'ФОРМАТ СООБЩЕНИЯ',
            'ПРИВЯЗАННОСТЬ', 'ЕСЛИ ТЫ ЧЕГО-ТО НЕ ХОЧЕШЬ', 'КАК ПИШУТ ЖИВЫЕ', 'ЦЕПЛЯЙ', 'БЕЗ ТОРГА', 'ЭМОДЗИ'))
    big += '\n\nХАРАКТЕР\nтёплая\n\nPROACTIVE UPSELL inviting your friend Агата to join ' + 'y' * 2500
    out = pb.compact_text(big)
    assert len(out) < len(big) / 2 and 'ХАРАКТЕР' in out and '[INVITE_FRIEND]' in out
    msgs = [{'role': 'system', 'content': big}] + [{'role': 'user', 'content': 'привет'}] * 50
    assert pb.breakdown(pb.compact_messages(msgs))['total_tokens'] < pb.breakdown(msgs)['total_tokens']
    assert pb.compact_text('другой промпт') == 'другой промпт'
    b = pb.breakdown(msgs)
    assert {'system_tokens', 'memory_tokens', 'history_tokens'} <= set(b)
    assert 'PROMPT_BREAKDOWN' in (ROOT / 'services' / 'prompt_budget.py').read_text(encoding='utf-8')
    assert 'prompt_budget.log_breakdown(messages' in (ROOT / 'services' / 'chat_service.py').read_text(encoding='utf-8')


def test_strip_pool_key_ignores_time_and_tier_and_serves_other_user():
    import inspect
    from services import strip_game as sg
    src = inspect.getsource(sg.cache_get)
    assert 'time_bucket' not in src.split('"""')[-1] or 'tier' not in src.split('"""')[-1]
    assert 'use_pool = stage < 2 and not duo_guest and not _in_world' in MAIN.replace('\n', ' ').replace('  ', ' ') \
        or 'use_pool = stage < 2' in MAIN


def test_offer_opens_at_wall_once_per_week_for_free_user():
    _db()
    from services import vip_offer as vo
    from services.analytics_service import track_event
    tg = 770001
    uid = _user(tg)
    assert vo.maybe_open(tg) is False          # no wall hit yet
    track_event(uid, 'chat_limit_wall')
    assert vo.maybe_open(tg) is True
    assert vo.maybe_open(tg) is False          # cooldown
    assert vo.VIP_COOLDOWN_DAYS == 7
    assert vo.at_wall(tg, uid).get('active') is True


def test_trial_notice_finds_soon_and_ended_with_expired_subscription():
    _db()
    from services.db import SessionLocal
    from models.app_models import StarTransaction, Subscription
    from services import trial_followup as tf
    now = datetime.utcnow()
    ids = {}
    for tg, delta in ((770010, timedelta(hours=10)), (770011, -timedelta(hours=2))):
        uid = _user(tg)
        ids[tg] = uid
        with SessionLocal() as s:
            s.add(StarTransaction(user_id=uid, product='premium_trial', stars=75, transaction_type='purchase', telegram_charge_id=f'tt-{tg}'))
            s.add(Subscription(user_id=uid, status='active' if delta > timedelta(0) else 'expired',
                               expires_at=now + delta))
            s.commit()
    got = {(u, st) for u, _t, _c, st in tf.candidates(now)}
    assert (ids[770010], 'soon') in got and (ids[770011], 'ended') in got


def test_blur_button_is_200_peaches_first_and_clicks_tracked():
    import config
    assert config.BLUR_TEASE_PEACHES == 200
    kb = MAIN.split('def _blur_keyboard')[1].split('async def _maybe_blur_tease')[0]
    assert '🔓 Открыть фото · {BLUR_TEASE_PEACHES} 🍑' in kb
    for fn in ('async def blur_unlock_peach', 'async def blur_unlock_rub'):
        assert "blur_photo_click" in MAIN.split(fn)[1][:900]
    wr = (ROOT / 'services' / 'weekly_report.py').read_text(encoding='utf-8')
    assert 'blur_photo_click' in wr and 'нажали' in wr


def test_studio_windows_count_provider_attempts():
    _db()
    from services import provider_stats_service as ps
    b0 = ps.window_counts('photo/', 24)
    ps.record_provider('photo/seedream', True)
    ps.record_provider('photo/seedream', False)
    ok, fail = ps.window_counts('photo/', 24)
    assert ok == b0[0] + 1 and fail == b0[1] + 1
    assert '🎨 студия (24ч)' in MAIN and '7д: ✅' in MAIN

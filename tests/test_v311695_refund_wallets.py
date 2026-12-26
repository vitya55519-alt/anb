"""V3.116.95: a refund goes back to the wallet that paid — bonus stays bonus."""
import uuid
from pathlib import Path

from models.app_models import User
from services import payments as p
from services.db import SessionLocal, init_db

init_db()
MAIN = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')


def _user(paid: int, bonus: int) -> int:
    tid = uuid.uuid4().int % 10**12
    with SessionLocal() as s:
        s.add(User(telegram_id=str(tid), photo_credits=paid, bonus_peaches=bonus))
        s.commit()
    return tid


def _wallet(tid):
    w = p.peach_wallet(tid)
    return w['paid'], w['bonus']


def test_split_spend_takes_bonus_first_and_refunds_the_same_wallets():
    tid = _user(1000, 300)
    split = p.spend_peaches_split(tid, 500)
    assert split == (300, 200) and _wallet(tid) == (800, 0)
    assert p.refund_peaches(tid, split) == 500
    assert _wallet(tid) == (1000, 300)


def test_split_spend_refuses_when_short_and_free_is_nothing():
    tid = _user(100, 100)
    assert p.spend_peaches_split(tid, 201) is None and _wallet(tid) == (100, 100)
    assert p.spend_peaches_split(tid, 0) == (0, 0)
    assert p.refund_peaches(tid, (0, 0)) == 0 and _wallet(tid) == (100, 100)


def test_photo_part_never_turns_bonus_into_bought():
    # paid entirely with bonus -> the photo part comes back as bonus
    assert p.split_part((500, 0), 300) == (300, 0)
    # mixed: bought first, only up to what was bought
    assert p.split_part((400, 100), 300) == (200, 100)
    assert p.split_part((0, 500), 300) == (0, 300)
    assert p.split_part((0, 0), 300) == (0, 0)


def test_constructor_refund_reads_the_split_from_the_purchase():
    tid = _user(1000, 100)
    split = p.spend_peaches_split(tid, 300)
    p.record_payment(tid, 'constructor_peaches', 0, f'peaches:{tid}:1', provider='peaches',
                     provider_payload=f'bonus:{split[0]}')
    p.refund_constructor_peaches(tid, 300, f'constructor_refund:{tid}:1')
    assert _wallet(tid) == (1000, 100)
    # the same refund twice grants nothing more
    p.refund_constructor_peaches(tid, 300, f'constructor_refund:{tid}:1')
    assert _wallet(tid) == (1000, 100)


def test_constructor_refund_of_an_old_purchase_is_bought():
    tid = _user(0, 0)
    p.record_payment(tid, 'constructor_peaches', 0, f'peaches:{tid}:old', provider='peaches')
    p.refund_constructor_peaches(tid, 300, f'constructor_refund:{tid}:2')
    assert _wallet(tid) == (300, 0)


def test_no_bonus_first_spend_is_refunded_as_bought():
    # every «bonus first» purchase with a way back uses the split
    for gone in ('add_peaches(telegram_id, item.price)', 'add_peaches(telegram_id, gift.price)',
                 'add_peaches(telegram_id, refund)', 'add_peaches(telegram_id, back)',
                 'spend_peaches(telegram_id, CONSTRUCTOR_COST_PEACHES)'):
        assert gone not in MAIN, gone
    assert MAIN.count("provider_payload=f'bonus:{split[0]}'") == 2
    assert MAIN.count('refund_constructor_peaches(\n') == 3

"""V3.116.81: the weekly report counts real payers and every opened payment."""
from services import weekly_report as WR
from services.db import SessionLocal, init_db
from models.app_models import ProductEvent, StarTransaction, User


def test_gifts_are_not_payers_and_stars_invoices_count_as_opened():
    init_db()
    before = WR.collect()
    with SessionLocal() as s:
        u = User(telegram_id='81681001')
        s.add(u)
        s.flush()
        s.add(StarTransaction(user_id=u.id, transaction_type='purchase', product='free_date_grant', stars=0,
                              telegram_charge_id='v81-gift', provider='stars'))
        s.add(ProductEvent(user_id=u.id, event_name='webapp_invoice_created'))
        s.commit()
    after = WR.collect()
    assert after['payers'] == before['payers']
    assert 'free_date_grant' not in dict(after['by_product'])
    assert after['pay_open'][0] == before['pay_open'][0] + 1
    assert 'открыли оплату: ' + f"{after['pay_open'][0]} (" in WR.render(after)

    with SessionLocal() as s:
        s.add(StarTransaction(user_id=s.query(User).filter_by(telegram_id='81681001').one().id,
                              transaction_type='purchase', product='peach_pack_10', stars=50,
                              telegram_charge_id='v81-paid', provider='stars'))
        s.commit()
    assert WR.collect()['payers'] == before['payers'] + 1

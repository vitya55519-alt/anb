"""V3.116.53: Russian age words — «21 год», «23 года», «25 лет» (never «23 лет»)."""
from __future__ import annotations


def age_ru(n) -> str:
    try:
        a = int(str(n).strip())
    except (TypeError, ValueError):
        return f'{n} лет'
    m10, m100 = a % 10, a % 100
    if m10 == 1 and m100 != 11:
        word = 'год'
    elif 2 <= m10 <= 4 and not 12 <= m100 <= 14:
        word = 'года'
    else:
        word = 'лет'
    return f'{a} {word}'

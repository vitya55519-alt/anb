"""V3.72.9: the rare native video nudge under her bubble.

Replaces the permanent double plate «Кружочек / Тайное видео». One compact
button, alternating, at most once per 15-20 of his messages and at most once
a day per type, and only when she is aroused or has just sent a voice note.
Showing it costs nothing; the paid flow starts only on his tap.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone

from services.dialog_store import DialogStore

OFFERS = ('circle_400', 'secret_500')
MIN_GAP, MAX_GAP = 15, 20
_store = DialogStore('native_nudge')
_MSK = timezone(timedelta(hours=3))


def _today() -> str:
    return datetime.now(_MSK).strftime('%Y-%m-%d')


def _plain(v):
    from collections.abc import Mapping
    if isinstance(v, Mapping):
        return {k: _plain(v[k]) for k in v}
    return v


def kind_of(offer: str) -> str:
    return 'circle' if offer == 'circle_400' else 'hotcircle'


def check(telegram_id: int, *, aroused: bool, after_voice: bool, secret_ok: bool,
          rng: random.Random | None = None) -> str | None:
    """Count one of his messages; return the offer to attach, or None.

    The gap counter keeps growing while the condition (aroused / after voice) is
    not met, so the nudge appears at the first fitting moment after the gap."""
    rng = rng or random
    st = _plain(_store.get(telegram_id) or {})
    n = int(st.get('n', 0)) + 1
    gap = int(st.get('gap') or rng.randint(MIN_GAP, MAX_GAP))
    today = _today()
    shown = dict(st.get('shown') or {})
    offer = None
    if n >= gap and (aroused or after_voice):
        order = list(OFFERS)
        if st.get('last') == order[0]:
            order.reverse()                       # alternate with the previous one
        for cand in order:
            if shown.get(cand) == today:
                continue                          # once a day per type
            if cand == 'secret_500' and not secret_ok:
                continue
            offer = cand
            break
    if offer:
        shown[offer] = today
        st = {'n': 0, 'gap': rng.randint(MIN_GAP, MAX_GAP), 'last': offer, 'shown': shown}
    else:
        st = {'n': n, 'gap': gap, 'last': st.get('last'), 'shown': shown}
    _store[telegram_id] = st
    return offer

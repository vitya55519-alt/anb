"""V3.116.91: «💎 Украшения» — the jewellery and lipstick he gave her show on every new photo of her.

``body_fx.activate`` pins them for the photo this request renders; ``seedream_prompt.finalize`` calls
``apply_looks``. An edit of her own photo keeps what that photo shows; a joint frame of two women is left alone
(the line would dress both).
"""
from __future__ import annotations

import contextvars
import logging
import re

logger = logging.getLogger(__name__)

LOOKS_CTX: contextvars.ContextVar = contextvars.ContextVar('looks_fx', default=None)

_JEWEL_LINES = ('JEWELLERY AND ACCESSORIES', 'STYLING DETAILS:')   # the random set of the day
_LIP_WORD = re.compile(r'(?i)\b(?:lips?|lipstick|gloss|balm|lip stain)\b')


def activate(telegram_id, character_id) -> None:
    lk = None
    try:
        if telegram_id and character_id:
            from services import wardrobe_service as ws
            on = ws.looks(int(telegram_id), str(character_id))
            jewels = [ws.get(i).prompt for i in on['jewels']]
            lip = ws.get(on['lip']).prompt if on['lip'] else ''
            if jewels or lip:
                lk = {'jewels': jewels, 'lip': lip}
    except Exception:
        logger.debug('looks read failed user=%s', telegram_id, exc_info=True)
    LOOKS_CTX.set(lk)


def clear() -> None:
    LOOKS_CTX.set(None)


def _bare_lips(line: str) -> str:
    """The MAKEUP line without its own lip colour («a soft red lip and a thin winged liner» -> the liner)."""
    m = re.match(r'(MAKEUP: )(.*?)((?:\. | — ).*)$', line)
    if not m:
        return line
    parts = [p for p in re.split(r', | and ', m.group(2)) if not _LIP_WORD.search(p)]
    return m.group(1) + (', '.join(parts) or 'soft everyday makeup') + m.group(3)


def apply_looks(t: str) -> str:
    """The prompt with her jewellery and lipstick. Idempotent."""
    lk = LOOKS_CTX.get()
    if not lk or not t or t.lstrip().startswith('EDIT THE REFERENCE') or 'TWO WOMEN' in t:
        return t
    lines = t.split('\n')
    add = []
    if any(p not in t for p in lk['jewels']):   # a frame that rolled its own set: his pieces take its place
        keep = list(lk['jewels'])
        collar = next((l for l in lines if l.startswith(_JEWEL_LINES) and 'O-ring' in l), '')
        if collar:   # the «🎁» collar stays on her next to them
            keep.append('a slim black leather collar with a small steel O-ring')
        lines = [l for l in lines if not l.startswith(_JEWEL_LINES)]
        add.append('HIS JEWELLERY (she wears exactly these pieces he gave her, clearly visible where the frame shows '
                   'that part of her): ' + '; '.join(keep) + '. Small, realistic and well-fitted; the pose never '
                   'changes just to show them.')
    if lk['lip'] and 'LIPSTICK:' not in t:
        lines = [_bare_lips(l) if l.startswith('MAKEUP:') else l for l in lines]
        add.append(f"LIPSTICK: she wears {lk['lip']}, neatly applied on her natural lip line and clearly visible; "
                   'it replaces any other lip colour named above or seen in the reference images.')
    if not add:
        return t
    at = next((i + 1 for i, l in enumerate(lines) if l.startswith('MAKEUP:')), None)
    if at is None:
        at = next((i + 1 for i, l in enumerate(lines) if 'BODY IDENTITY:' in l), None)
    if at is None:
        at = next((i for i, l in enumerate(lines) if l.startswith(('Avoid', 'Also avoid'))), len(lines))
    lines[at:at] = add
    return '\n'.join(lines)

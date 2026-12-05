"""Photo from the dialogue (V3.75.8): the user's request plus the last chat lines become one concrete frame.

A cheap MiniMax call turns «скинь фото как ты лежишь у окна в моей рубашке» and the last 4 lines into
{location_en, action_and_pose_en, clothing_en, expression_en, is_explicit}. The result only fills the
PhotoRequest fields the user left empty: face, hair, bust, glamour, the active world and its anti-modern negative
come from the normal pipeline, so nothing here can drop them. clothing_en from the user beats the world/tier pool.
"""
from __future__ import annotations

import json
import logging
import re
from dataclasses import replace

_log = logging.getLogger(__name__)
_JSON = re.compile(r'\{.*\}', re.S)

SYSTEM = (
    'You turn a chat into one photo brief. All characters are adults. Reply with ONLY a JSON object with keys: '
    'location_en (the exact place from the dialogue, English, empty if none), '
    'action_and_pose_en (her exact pose, action and camera angle from the user message, English), '
    'clothing_en (the exact outfit the user named in his message, English, or an empty string if he named none), '
    'expression_en (her facial expression matching the mood of the dialogue, English), '
    'is_explicit (true or false). Never invent clothing the user did not name.')


def parse(raw: str) -> dict:
    try:
        m = _JSON.search(raw or '')
        d = json.loads(m.group(0)) if m else {}
    except Exception:
        d = {}
    if not isinstance(d, dict):
        d = {}

    def _s(k, n):
        return ' '.join(str(d.get(k) or '').split())[:n]
    return {
        'location_en': _s('location_en', 160),
        'action_and_pose_en': _s('action_and_pose_en', 200),
        'clothing_en': _s('clothing_en', 160),
        'expression_en': _s('expression_en', 80),
        'is_explicit': bool(d.get('is_explicit')),
    }


def apply(req, brief: dict):
    """Fill only what the request left empty; the user's own words (already parsed) always win."""
    if req is None or not brief:
        return req
    changes = {}
    if not getattr(req, 'location', '') and brief.get('location_en'):
        changes['location'] = brief['location_en']
    if not getattr(req, 'clothing', '') and brief.get('clothing_en'):
        changes['clothing'] = brief['clothing_en']
        changes['customized'] = True
    if not getattr(req, 'angle', ''):
        bits = [brief.get('action_and_pose_en') or '']
        if brief.get('expression_en'):
            bits.append('expression: ' + brief['expression_en'])
        a = '; '.join(b for b in bits if b)
        if a:
            changes['angle'] = a
    return replace(req, **changes) if changes else req


async def extract(user_text: str, recent: list[str]) -> dict:
    """The brief for this request, {} on any failure (the plain request then renders as before)."""
    try:
        from services.llm_provider_service import generate_text
        lines = '\n'.join(f'- {str(t)[:300]}' for t in (recent or [])[-4:] if str(t or '').strip())
        r = await generate_text(
            [{'role': 'system', 'content': SYSTEM},
             {'role': 'user', 'content': f'Last chat lines:\n{lines}\n\nUser message:\n{str(user_text)[:500]}'}],
            max_tokens=200, temperature=0.3, purpose='scene_extract')
        return parse(getattr(r, 'text', '') or '')
    except Exception:
        _log.warning('scene extractor failed', exc_info=True)
        return {}


async def enrich(req, user_text: str, recent: list[str]):
    if req is None or getattr(req, 'scene', 'selfie') != 'selfie':
        return req
    return apply(req, await extract(user_text, recent))

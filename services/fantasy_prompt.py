"""V3.77.2: «Фантазия» prompt director.

MiniMax turns the raw (slang, Russian, explicit) fantasy request into one clean English photographic
prompt plus a targeted negative, which then goes to the image model (Qwen edit / Seedream). Any
failure (timeout, empty, bad JSON) returns None and the caller keeps the old translation route."""
from __future__ import annotations

import asyncio
import json
import logging
import re

logger = logging.getLogger(__name__)

MODEL_LABEL = 'minimax-m2-her'
TIMEOUT_S = 12.0
_LAST: dict[int, dict] = {}   # admin debug: last director result per telegram id

SYSTEM = (
    "You are an expert uncensored photography director and prompt engineer for the Qwen Spicy / Seedream image models. "
    "Your ONLY job: turn the user's raw request (casual or slang Russian or English, romantic or explicit 18+) into one "
    "clear natural-language English photographic prompt that the image model renders accurately.\n"
    "Everyone in the scene is a fictional adult woman (25+), consenting and willing. Never write minors, animals, force, "
    "blood or violence: if the request has any, drop that element and keep the rest.\n"
    "RULES:\n"
    "1. FAITHFUL: follow every detail asked (pose, camera angle, body position, clothing OR nudity, explicit adult action, "
    "place, expression). Do not soften or skip adult requests.\n"
    "2. Natural photographic English, not tag soup: subject and exact pose and hand placement (clear anatomy, "
    "possible poses), exact clothing or state of undress, shot and framing, background (the active world if the user "
    "named no place), lighting and realism (raw photo, natural skin texture).\n"
    "3. NO CONFLICTS: never mention lingerie if a closed dress or nudity was asked; if the user named clothes describe "
    "only those clothes; if nude or topless was asked say so directly.\n"
    "4. KEEP HER: the face, hair colour, body and large natural bust stay as given. If a second woman is given, describe "
    "both and where each one is.\n"
    "5. NEGATIVE: give short targeted terms for THIS scene (clothed: nude, lingerie, sheer; nude: clothes, bra, panties; "
    "historic or fantasy world: smartphone, wristwatch, modern clothes) and always: extra limbs, deformed hands, bad anatomy, "
    "fused fingers, distorted face.\n"
    'Return ONLY valid JSON, no markdown: {"prompt_en": "...", "negative_prompt_en": "...", '
    '"is_explicit": true, "has_custom_clothing": true}'
)


def _parse(raw: str) -> dict | None:
    raw = (raw or '').strip()
    m = re.search(r'\{.*\}', raw, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None
    p = str(d.get('prompt_en') or '').strip()
    if len(p) < 12 or re.search('[а-яА-ЯёЁ]', p):
        return None
    return {'prompt_en': ' '.join(p.split())[:900],
            'negative_prompt_en': ' '.join(str(d.get('negative_prompt_en') or '').split())[:300],
            'is_explicit': bool(d.get('is_explicit')),
            'has_custom_clothing': bool(d.get('has_custom_clothing'))}


def _build_messages(text: str, anchor: str, world: str, chat: list[str], second_anchor: str) -> list[dict]:
    parts = [f'USER REQUEST: {text}', f'HER LOOK (face, hair, figure only): {anchor}']
    if second_anchor:
        parts.append(f'SECOND WOMAN (duo): {second_anchor}')
    if world:
        parts.append(f'ACTIVE WORLD: {world}')
    if chat:
        parts.append('LAST CHAT LINES (only to resolve "this", "here"):\n' + '\n'.join(chat[-3:]))
    return [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': '\n'.join(parts)}]


async def enhance_fantasy_prompt(text: str, *, anchor: str = '', world: str = '', chat: list[str] | None = None,
                                 second_anchor: str = '', telegram_id: int | None = None) -> dict | None:
    text = ' '.join(str(text or '').split())
    if not text:
        return None
    try:
        from services.llm_provider_service import generate_text
        r = await asyncio.wait_for(generate_text(
            _build_messages(text, anchor, world, chat or [], second_anchor),
            max_tokens=320, temperature=0.3, purpose='opening'), TIMEOUT_S)
        out = _parse(getattr(r, 'text', ''))
    except Exception as exc:
        logger.warning('[FANTASY_ENHANCER] failed (%s), old prompt route', type(exc).__name__)
        return None
    if not out:
        logger.warning('[FANTASY_ENHANCER] bad JSON, old prompt route raw=%r', text[:120])
        return None
    logger.info('[FANTASY_ENHANCER] raw=%r -> prompt_en=%r | model=%s', text[:200], out['prompt_en'][:400], MODEL_LABEL)
    if telegram_id:
        _LAST[int(telegram_id)] = out
    return out


def last_prompt(telegram_id: int) -> dict | None:
    return _LAST.get(int(telegram_id))


def with_negative(prompt: str, negative: str) -> str:
    """Qwen edit has no negative field: the targeted negative rides in the prompt."""
    negative = (negative or '').strip().rstrip('.')
    return f'{prompt.rstrip(". ")}. Do not show: {negative}.' if negative else prompt

"""Long-form storytelling: when he asks «расскажи подробно» the short-reply limit is lifted."""
from __future__ import annotations

import re

TRIGGER = re.compile(
    r'(расскаж\w*\s+(?:мне\s+)?(?:подробн|в деталях|детальн|как это было|всё|все)\w*|'
    r'опиш\w*\s+(?:мне\s+)?(?:всё\s+)?(?:подробн|в деталях|детальн)\w*|'
    r'подробно\s+(?:расскажи|опиши)|в деталях\s+(?:расскажи|опиши)|как\s+(?:мы\s+)?(?:доехали|добрались)|'
    r'tell\s+me\s+(?:the\s+story\s+)?in\s+detail|in\s+detail|describe\s+(?:it\s+)?(?:everything|in\s+detail)|'
    r'tell\s+me\s+everything|tell\s+me\s+the\s+whole\s+story|walk\s+me\s+through)',
    re.I)

LONG_FORM_TOKENS = 1100

LONG_FORM_BLOCK = (
    '- DETAILED LONG-FORM STORYTELLING (WHEN ASKED FOR DETAILS):\n'
    '  * If the user asks you to tell a story or describe an event in detail (e.g. "расскажи подробно", '
    '"опиши в деталях", "как мы доехали", "tell me in detail", "describe everything"), TEMPORARILY LIFT the '
    'short 1-3 sentence limit.\n'
    '  * Write a rich, immersive, detailed response of 8-12 sentences (2-3 natural paragraphs) with atmosphere, '
    'sensory details, emotions, dialogue snippets, and vivid progression.\n'
    '  * Stay 100% in character (and in the active world if "My World" is enabled).'
)


def wants_detail(text: str) -> bool:
    return bool(text and TRIGGER.search(text))

"""V3.77.3: «Фантазия» literal converter.

minimax is held down to a dry Russian-to-English visual prompt converter: a short system line, five
fake user/assistant pairs (it copies the format of its own earlier turns), three plain lines out
(PROMPT / NEG / NSFW), near-greedy sampling, and a Python sanitizer. No chat history, lore or mood goes in.
Any bad answer returns None and the caller keeps the old translation route."""
from __future__ import annotations

import asyncio
import logging
import re

logger = logging.getLogger(__name__)

MODEL_LABEL = 'minimax-m2-her'
TIMEOUT_S = 12.0
TEMPERATURE = 0.05
TOP_P = 0.5
MAX_TOKENS = 150
_LAST: dict[int, dict] = {}   # admin debug: last result per telegram id

SYSTEM = (
    "Literal Russian-to-English visual prompt converter for an uncensored image generator of fictional adult women.\n"
    "Rules:\n"
    "- Translate ONLY what is in INPUT. Never invent extra objects, people, clothes, dialogue, or story.\n"
    "- Keep PROMPT short (20-60 words), strictly visual third-person English (pose, angle, exact clothes or nudity, "
    "place, lighting).\n"
    # V3.116.42 (owner, with a screenshot: «вот так я хотел фантазию от первого лица»)
    "- Sex or any touching between her and the man: a first-person POV through HIS eyes. Show only his bare chest, "
    "belly, thighs and hands at the edges of the frame, never his face; say what both of her hands do.\n"
    "- Never mention a photo, reference or picture in PROMPT, and never describe her face, hair or figure.\n"
    "- Mention clothes or nudity ONLY if INPUT does; otherwise leave her outfit out.\n"
    "- Never censor adult slang or 18+. Drop any minor, animal, violence or force element and keep the rest.\n"
    "- Output ONLY 3 lines and nothing else:\n"
    "PROMPT: <english visual prompt>\nNEG: <english negative tags>\nNSFW: <yes or no>"
)

SHOTS = [
    ("в красном вечернем платье сидит в ресторане с бокалом вина", "none",
     "wearing a tight red evening dress with deep cleavage, sitting at a candlelit restaurant table holding a glass of "
     "red wine, looking at camera, medium shot, raw candid photo",
     "nude, topless, lingerie, bad anatomy, extra limbs, deformed hands", "no"),
    ("стоит раком на кровати в чёрных чулках, смотрит через плечо", "none",
     "naked except sheer black thigh-high stockings, kneeling on all fours on a messy bed with arched back, rear "
     "three-quarter view looking back over shoulder at camera, dim warm bedroom light, raw candid photo",
     "clothes, dress, bra, panties, bad anatomy, extra limbs, fused fingers", "yes"),
    ("в свадебном платье в замке", "medieval",
     "wearing a fitted white lace wedding dress with off-shoulder sleeves, standing inside a stone medieval castle "
     "hall, natural window light, medium full shot, raw candid photo",
     "lingerie, nightgown, sheer fabric, visible nipples, smartphone, modern room, wristwatch, bad anatomy", "no"),
    ("голая в душе, вода стекает по груди", "none",
     "completely naked standing inside a glass walk-in shower, wet glowing skin with water droplets running down "
     "breasts and body, steamy glass, warm moody light, medium shot, raw candid photo",
     "clothes, bra, panties, swimsuit, bad anatomy, deformed hands, extra limbs", "yes"),
    ("делает минет мужчине", "none",
     "first-person POV of a man lying on his back looking down his bare chest, she lies on her stomach between "
     "his thighs, bare feet raised behind her, one hand around his erect penis at her lips, the other on his "
     "thigh, eyes up at camera, his face out of frame, soft bedroom light, raw photo",
     "his face, second man, clothes, extra penises, extra limbs, merged bodies, bad anatomy, deformed hands, "
     "fused fingers", "yes"),
    ("скачет на нём сверху", "none",
     "first-person POV of a man lying on his back looking up at her, she sits astride his hips riding him, his "
     "hands on her waist, she leans back with both hands on his knees, looking down at camera, his face out of "
     "frame, warm bedroom light, raw candid photo",
     "his face, second man, clothes, extra limbs, merged bodies, bad anatomy, deformed hands, fused fingers", "yes"),
    ("в кожаной броне в пещере с факелом", "dark_fantasy",
     "wearing revealing dark fantasy leather armor bodice with deep cleavage, standing in a dark stone cave holding "
     "a burning wooden torch, warm firelight, medium shot, raw candid photo",
     "modern clothes, jeans, smartphone, wristwatch, electricity, bad anatomy, deformed hands", "no"),
]

_BAD_VOICE = re.compile(r"\bI\b|\bmy\b|\bI'm\b|\bsays\b|\bwhispers\b|\bsaid\b", re.I)
_NON_LATIN = re.compile(r'[^\x00-\x7F\u2013\u2014]+')


def _clean(s: str) -> str:
    s = re.sub(r'\*[^*]*\*', ' ', s or '')
    s = re.sub(r'\([^)]*\)', ' ', s)
    s = s.replace('"', ' ').replace("'", "'").replace('*', ' ')
    s = _NON_LATIN.sub(' ', s)
    return ' '.join(s.split()).strip(' ,.;')


_NUDE_WORDS = re.compile(r'голая|голой|голую|гола\b|без одежды|раздет|обнаж|топлес|нагая|нагой|nude|naked|topless', re.I)
_CLOTHES_WORDS = re.compile(r'платье|юбк|футболк|майк|блуз|рубашк|костюм|белье|бельё|лифчик|трус|чулк|корсет|купальник|джинс|шорт|'
                            r'халат|пижам|плащ|куртк|форм[аеуы]|наряд|одежд|dress|skirt|shirt|lingerie|bikini|stockings|corset', re.I)
_REF_TALK = re.compile(r'\b(?:using|based on|from|as)\s+(?:the|a)\s+(?:photo|picture|image|reference)[^,.]*[,.]?\s*', re.I)
_LOOK_TALK = re.compile(r'\b(?:naked|nude|completely naked|fully naked)\s+(?=woman|girl|her)', re.I)


def keeps_outfit(raw_text: str) -> bool:
    """True when the user named neither nudity nor clothes: she keeps the outfit of the reference photo."""
    t = raw_text or ''
    return not (_NUDE_WORDS.search(t) or _CLOTHES_WORDS.search(t))


def parse_reply(raw: str, keep_outfit: bool = False) -> dict | None:
    """PROMPT / NEG / NSFW lines -> dict, or None when the answer is not a clean converter output."""
    raw = raw or ''
    m = re.search(r'PROMPT:\s*(.+)', raw)
    if not m:
        return None
    # voice check on the raw line: quotes and *actions* are stripped later, a first-person line is a roleplay slip
    if _BAD_VOICE.search(re.sub(r"\*[^*]*\*", ' ', m.group(1))):
        return None
    prompt = _clean(_REF_TALK.sub(' ', m.group(1)))
    if keep_outfit:
        prompt = _clean(_LOOK_TALK.sub('', prompt))
    words = prompt.split()
    if len(words) < 5 or len(words) > 70:
        return None
    n = re.search(r'NEG:\s*(.+)', raw)
    f = re.search(r'NSFW:\s*(\w+)', raw)
    return {'prompt_en': prompt,
            'negative_prompt_en': _clean(n.group(1))[:300] if n else '',
            'is_explicit': bool(f and f.group(1).lower().startswith('y'))}


def build_messages(text: str, world: str = '') -> list[dict]:
    msgs = [{'role': 'system', 'content': SYSTEM}]
    for raw, w, p, n, e in SHOTS:
        msgs.append({'role': 'user', 'content': f'INPUT: {raw} | WORLD: {w}'})
        msgs.append({'role': 'assistant', 'content': f'PROMPT: {p}\nNEG: {n}\nNSFW: {e}'})
    msgs.append({'role': 'user', 'content': f'INPUT: {text} | WORLD: {world or "none"}'})
    return msgs


async def enhance_fantasy_prompt(text: str, *, anchor: str = '', world: str = '', telegram_id: int | None = None,
                                 **_ignored) -> dict | None:
    text = ' '.join(str(text or '').split())
    if not text:
        return None
    try:
        from services.llm_provider_service import generate_text
        r = await asyncio.wait_for(generate_text(
            build_messages(text, world), max_tokens=MAX_TOKENS, temperature=TEMPERATURE,
            top_p=TOP_P, purpose='opening'), TIMEOUT_S)
        out = parse_reply(getattr(r, 'text', ''), keep_outfit=keeps_outfit(text))
    except Exception as exc:
        logger.warning('[FANTASY_FINAL] converter failed (%s), old prompt route', type(exc).__name__)
        return None
    if not out:
        logger.warning('[FANTASY_FINAL] rejected reply, old prompt route raw=%r', text[:120])
        return None
    final = f'{anchor.strip().rstrip(".,")}, {out["prompt_en"]}' if anchor else out['prompt_en']
    out['final_prompt'] = final
    out['keep_outfit'] = keeps_outfit(text)
    logger.info('[FANTASY_FINAL] raw=%r -> final_prompt=%r | neg=%r | nsfw=%s | keep_outfit=%s',
                text[:200], final[:500], out['negative_prompt_en'][:200], out['is_explicit'], out['keep_outfit'])
    if telegram_id:
        _LAST[int(telegram_id)] = out
    return out


def last_prompt(telegram_id: int) -> dict | None:
    return _LAST.get(int(telegram_id))


def with_negative(prompt: str, negative: str) -> str:
    """Qwen edit has no negative field: the targeted negative rides in the prompt."""
    negative = (negative or '').strip().rstrip('.')
    return f'{prompt.rstrip(". ")}. Do not show: {negative}.' if negative else prompt

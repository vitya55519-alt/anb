"""V3.116.61: the «Аниме» tab — the same heroines, drawn as anime.

Owner: «аниме-версии нынешних девушек, ключ от нано гпт есть». Each official heroine's storefront card is
redrawn ONCE on NanoGPT (image-to-image from her card photo, the NanoGPT key the bot already has) and kept in
PostgreSQL (``anime_art``); the admin starts it with /anime_build. When he opens a heroine from the «Аниме»
tab, ``anime_mode`` remembers it and every photo of her for him is drawn as anime
(``photo_service.art_style`` asks ``is_on``). Same chat, same memory — only the drawing changes; opening her
from the usual tab turns it off again. Adults only: the prompt keeps her a grown woman with a mature face.
"""
from __future__ import annotations

import asyncio
import base64
import logging
import time
from pathlib import Path

from sqlalchemy import select

from config import ANIME_ART_MODEL, ANIME_ART_SIZE, ANIME_ART_URL
from services.db import SessionLocal

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / 'data' / 'anime_art'

# Owner's reference (2026-12-22): glossy anime game-CG look (Illustrious-style), crisp and detailed.
# V3.116.63: no «rim light» / «bokeh» — qwen-image drew a blue glow outline and a smeared background from them.
# V3.116.65: the owner picked prompt «A» from a side-by-side on qwen-image: a full 2D repaint (lineart, anime
# face and hair) that keeps her framing, pose and place. A style picture as a 2nd input leaked its black hair
# into every heroine, so the look is described in words only.
STYLE = (
    'semi-realistic 2.5D anime visual-novel CG: smooth airbrushed shading, glossy skin with a soft satin sheen, '
    'glossy fabric, warm golden lamp light, a crisp painted detailed background in focus'
)
PROMPT = (
    'Redraw this photo. Fully repaint it as a 2D anime illustration — nothing may stay photographic: every surface '
    'is repainted with smooth digital brushwork, clean thin lineart outlines the figure, face and hands, her facial '
    'features are anime-stylised (larger glossy eyes with bright catchlights, smaller nose and mouth, smooth flawless '
    'skin), her hair is painted as smooth glossy anime strands with bright highlight bands, the background is '
    'painted too. '
    'Same framing and composition as the photo: if she is shown full-length, draw her full-length from head to toe; '
    'do not zoom in, do not crop, do not turn it into a portrait, keep the same place and every object of the '
    'background. '
    'Redraw it as a frame from an adult visual novel, painted in this renderer: semi-realistic 2.5D anime, smooth '
    'airbrushed shading, glossy skin with a soft satin sheen and small highlights on the lips, nose tip, shoulders '
    'and thighs (no white blobs on the cheeks), glossy fabric, warm golden lamp light, natural true-to-photo colours '
    'outside the window (no cyan or teal tint), crisp painted detailed background in focus, no depth-of-field blur. '
    'Draw her face as polished anime game CG: slim V-shaped jaw, sultry half-lidded almond eyes with glossy '
    'blue-grey irises and a soft confident gaze, natural lashes, tiny nose with a highlight, full glossy lips with a '
    'wet shine, a faint natural blush only. '
    'Keep from the photo: her pose, camera angle, body shape, outfit, hair colour, length and style, and the same '
    'place and background. '
    'She is an adult woman about 27 years old with a mature adult face and adult body, never childlike. '
    'No text, no subtitles, no watermark, no outline glow, no freckles, no heavy blush, no clumpy doll eyelashes.'
)
# SDXL anime checkpoints (Illustrious) read tags; img2img keeps her colours, outfit and pose from the photo.
SDXL_PROMPT = (
    'masterpiece, best quality, amazing quality, very aesthetic, absurdres, anime coloring, game cg, 1girl, solo, '
    'mature female, adult woman, beautiful detailed face, beautiful detailed eyes, long eyelashes, glossy lips, '
    'shiny skin, soft shading, detailed hair, detailed background, looking at viewer'
)

# name -> how to draw. /anime_try shows them side by side, /anime_model picks the one /anime_build uses.
VARIANTS = {
    'wai': {'model': 'wai-illustrious-sdxl', 'sdxl': True, 'strength': 0.55, 'size': '768x1024', 'usd': 0.005},
    'wai2': {'model': 'wai-illustrious-sdxl', 'sdxl': True, 'strength': 0.7, 'size': '768x1024', 'usd': 0.005},
    'nova': {'model': 'persona:376130@2456367', 'sdxl': True, 'strength': 0.6, 'size': '768x1024', 'usd': 0.005},
    'seedream': {'model': 'bytedance/seedream-v5.5/edit', 'usd': 0.028},
    'qwen': {'model': 'qwen-image', 'size': '768x1024', 'seed': 2024, 'usd': 0.0},
    'gpt': {'model': 'gpt-image-2', 'size': '1024x1536', 'usd': 0.054},
    'banana': {'model': 'nano-banana-edit', 'usd': 0.039},
}
# qwen-image is in the NanoGPT subscription; the rest need a USD balance (402 at $0).
DEFAULT_ORDER = ['qwen']
VARIANT_SETTING = 'anime_art_variant'

_IDS: set[str] | None = None
_IDS_AT = 0.0
_MODE: dict[tuple[int, str], bool] = {}


def _models():
    from models.app_models import AnimeArt, AnimeMode
    return AnimeArt, AnimeMode


# ── the drawn cards ──────────────────────────────────────────────────────────

def ready_ids() -> set[str]:
    """Heroines whose anime card exists (one cheap query a minute)."""
    global _IDS, _IDS_AT
    if _IDS is not None and time.monotonic() - _IDS_AT < 60:
        return _IDS
    try:
        AnimeArt, _ = _models()
        with SessionLocal() as s:
            _IDS = set(s.scalars(select(AnimeArt.character_id)).all())
    except Exception:
        logger.debug('anime ids read failed', exc_info=True)
        _IDS = _IDS or set()
    _IDS_AT = time.monotonic()
    return _IDS


def card_path(character_id: str) -> Path | None:
    """The disk copy of her anime card; restored from PostgreSQL after a redeploy wiped the disk."""
    cid = str(character_id or '')[:64]
    if not cid or '/' in cid or '..' in cid:
        return None
    for ext in ('.jpg', '.png', '.webp'):
        p = CACHE_DIR / f'{cid}{ext}'
        if p.exists():
            return p
    try:
        AnimeArt, _ = _models()
        with SessionLocal() as s:
            row = s.scalar(select(AnimeArt).where(AnimeArt.character_id == cid))
            if not row:
                return None
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            p = CACHE_DIR / f'{cid}{row.ext or ".jpg"}'
            p.write_bytes(row.image_bytes)
            return p
    except Exception:
        logger.exception('anime card restore failed character=%s', cid)
        return None


def version(character_id: str) -> str:
    p = card_path(character_id)
    try:
        return str(int(p.stat().st_mtime)) if p else '0'
    except OSError:
        return '0'


def _sniff_ext(data: bytes) -> str:
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return '.png'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return '.webp'
    return '.jpg'


def save(character_id: str, data: bytes, model: str = '') -> None:
    global _IDS
    AnimeArt, _ = _models()
    ext = _sniff_ext(data)
    with SessionLocal() as s:
        row = s.scalar(select(AnimeArt).where(AnimeArt.character_id == character_id))
        if row is None:
            row = AnimeArt(character_id=character_id, ext=ext, image_bytes=data, model=model)
            s.add(row)
        else:
            row.ext, row.image_bytes, row.model = ext, data, model
        s.commit()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for old in CACHE_DIR.glob(f'{character_id}.*'):
        old.unlink(missing_ok=True)
    (CACHE_DIR / f'{character_id}{ext}').write_bytes(data)
    if _IDS is not None:
        _IDS.add(character_id)


def _source(character_id: str) -> tuple[bytes, str] | None:
    """Her storefront look (card photo), else the face shot."""
    from services import webapp_service
    for idx in (1, 0):
        try:
            got = webapp_service.character_photo(character_id, idx)
        except Exception:
            got = None
        if got and got[0]:
            return got
    return None


def chosen() -> str:
    try:
        from services import arliai_route
        v = (arliai_route._get(VARIANT_SETTING) or '').strip()
    except Exception:
        v = ''
    return v if v in VARIANTS else ''


def choose(name: str) -> None:
    from services import arliai_route
    arliai_route._set(VARIANT_SETTING, name)
    try:
        arliai_route._cache.pop(VARIANT_SETTING, None)
    except Exception:
        pass


def models() -> list[str]:
    """Variant names tried in order: the admin's pick first, then the defaults."""
    env = [m.strip() for m in (ANIME_ART_MODEL or '').split(',') if m.strip() in VARIANTS]
    order = ([chosen()] if chosen() else []) + (env or DEFAULT_ORDER)
    return list(dict.fromkeys(order))


def _payload(v: dict, src: bytes, content_type: str) -> dict:
    payload = {
        'model': v['model'],
        'prompt': SDXL_PROMPT if v.get('sdxl') else PROMPT,
        'n': 1,
        'response_format': 'b64_json',
        'imageDataUrl': f'data:{content_type or "image/jpeg"};base64,' + base64.b64encode(src).decode(),
    }
    if v.get('strength') is not None:
        payload['strength'] = v['strength']
    if v.get('seed') is not None:
        payload['seed'] = v['seed']
    size = ANIME_ART_SIZE or v.get('size')
    if size:
        payload['size'] = size
    return payload


async def _draw(src: bytes, content_type: str, key: str, variant: str) -> bytes:
    import httpx
    payload = _payload(VARIANTS[variant], src, content_type)
    async with httpx.AsyncClient(timeout=180) as client:
        r = await client.post(ANIME_ART_URL, json=payload,
                              headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
        if r.status_code >= 400:
            raise RuntimeError(f'{r.status_code} {r.text[:240]}')
        item = (r.json().get('data') or [{}])[0]
        if item.get('b64_json'):
            return base64.b64decode(item['b64_json'])
        if item.get('url'):
            img = await client.get(item['url'])
            img.raise_for_status()
            return img.content
    raise RuntimeError('no image in the answer')


def _key_and_source(character_id: str) -> tuple[str, tuple[bytes, str]]:
    from services import nanogpt_route
    key = nanogpt_route.api_key()
    if not key:
        raise RuntimeError('no NanoGPT key')
    src = _source(character_id)
    if not src:
        raise RuntimeError('no card photo to draw from')
    return key, src


async def try_variants(character_id: str, names: list[str] | None = None,
                       photo: bytes | None = None) -> list[tuple[str, bytes | None, str]]:
    """/anime_try: the same heroine in every variant, nothing saved. [(name, bytes|None, error)].
    V3.116.64: ``photo`` — the admin sent his own picture of her; draw from it instead of the card."""
    if photo:
        from services import nanogpt_route
        key = nanogpt_route.api_key()
        if not key:
            raise RuntimeError('no NanoGPT key')
        src = (photo, 'image/jpeg')
    else:
        key, src = await asyncio.to_thread(_key_and_source, character_id)
    names = [n for n in (names or list(VARIANTS)) if n in VARIANTS]

    async def one(n: str):
        try:
            return n, await _draw(src[0], src[1], key, n), ''
        except Exception as exc:
            return n, None, str(exc)[:300]

    return list(await asyncio.gather(*(one(n) for n in names)))


async def build_one(character_id: str) -> bool:
    """Draw her card: each variant in turn until one answers. Raises with every variant's reason."""
    key, src = await asyncio.to_thread(_key_and_source, character_id)
    errors = []
    for name in models():
        try:
            data = await _draw(src[0], src[1], key, name)
        except Exception as exc:
            logger.warning('anime draw failed character=%s variant=%s %s', character_id, name, exc)
            errors.append(f'{name}: {exc}')
            continue
        model = VARIANTS[name]['model']
        await asyncio.to_thread(save, character_id, data, model)
        logger.info('anime card drawn character=%s bytes=%d variant=%s', character_id, len(data), name)
        return True
    raise RuntimeError(' | '.join(errors))


_STOP_MARKERS = ('429', '402', 'quota', 'insufficient', 'balance')


async def backfill(limit: int | None = None) -> list[str]:
    """V3.116.68: draw the official heroines that still have no anime card (a new heroine, a failed one),
    one at a time, at most ``limit``; stop at the first quota or balance error so nothing is retried in a loop.
    Never redraws an existing card. Returns the ids drawn."""
    from config import ANIME_BACKFILL_ENABLED, ANIME_BACKFILL_PER_RUN
    from services import nanogpt_route
    if not ANIME_BACKFILL_ENABLED or not nanogpt_route.api_key():
        return []
    have = await asyncio.to_thread(ready_ids)
    todo = [i for i in await asyncio.to_thread(official_ids) if i not in have][: (limit or ANIME_BACKFILL_PER_RUN)]
    drawn: list[str] = []
    for cid in todo:
        try:
            if await build_one(cid):
                drawn.append(cid)
        except Exception as exc:
            logger.warning('anime backfill failed character=%s %s', cid, str(exc)[:300])
            if any(m in str(exc).lower() for m in _STOP_MARKERS):
                break
    return drawn


def official_ids() -> list[str]:
    """Visible built-in heroines (no constructor girls)."""
    from services.character_card_service import list_cards
    from services.custom_character_service import is_custom_character
    return [c.character_id for c in list_cards(visible_only=True) if not is_custom_character(c.character_id)]


async def build_all(ids: list[str] | None = None, *, redo: bool = False, parallel: int = 3) -> dict:
    """Draw every missing anime card (or ``redo`` them).
    Returns {'done': n, 'failed': [...], 'skipped': n, 'errors': {id: reason}}."""
    ids = ids if ids is not None else await asyncio.to_thread(official_ids)
    have = set() if redo else await asyncio.to_thread(ready_ids)
    todo = [i for i in ids if i not in have]
    sem = asyncio.Semaphore(max(1, parallel))
    done, failed, errors = 0, [], {}

    async def one(cid: str) -> None:
        nonlocal done
        async with sem:
            try:
                if await build_one(cid):
                    done += 1
                else:
                    failed.append(cid)
            except Exception as exc:
                logger.warning('anime build failed character=%s %s', cid, exc)
                failed.append(cid)
                errors[cid] = str(exc)[:400]

    await asyncio.gather(*(one(c) for c in todo))
    return {'done': done, 'failed': failed, 'skipped': len(ids) - len(todo), 'errors': errors}


# ── his choice: this heroine drawn as anime ──────────────────────────────────

def visible(telegram_id: int | None) -> bool:
    """V3.116.71: is the «Аниме» tab open to him? config.ANIME_TAB — 'admin' (default), 'all' or 'off'.
    Hidden means hidden everywhere: no tab, no anime cards in the list, his photos drawn as usual."""
    import config
    mode = str(getattr(config, 'ANIME_TAB', 'admin') or 'admin').strip().lower()
    if mode in ('all', 'on', 'true', '1', 'yes'):
        return True
    if mode in ('off', 'none', 'false', '0', 'no'):
        return False
    try:
        return int(telegram_id or 0) in config.ADMIN_TELEGRAM_IDS
    except (TypeError, ValueError):
        return False


def is_on(telegram_id: int | None, character_id: str | None) -> bool:
    try:
        tid = int(telegram_id or 0)
    except (TypeError, ValueError):
        return False
    if not tid or not character_id or not visible(tid):
        return False
    k = (tid, str(character_id))
    if k in _MODE:
        return _MODE[k]
    on = False
    try:
        _, AnimeMode = _models()
        with SessionLocal() as s:
            row = s.scalar(select(AnimeMode).where(AnimeMode.telegram_id == tid,
                                                   AnimeMode.character_id == str(character_id)))
            on = bool(row and row.on)
    except Exception:
        logger.debug('anime mode read failed', exc_info=True)
    _MODE[k] = on
    return on


def on_ids(telegram_id: int | None) -> set[str]:
    """Every heroine he keeps as anime (one query; warms the per-heroine cache)."""
    try:
        tid = int(telegram_id or 0)
    except (TypeError, ValueError):
        return set()
    if not tid or not visible(tid):
        return set()
    try:
        _, AnimeMode = _models()
        with SessionLocal() as s:
            ids = set(s.scalars(select(AnimeMode.character_id).where(AnimeMode.telegram_id == tid,
                                                                    AnimeMode.on.is_(True))).all())
    except Exception:
        logger.debug('anime modes read failed', exc_info=True)
        return set()
    for cid in ids:
        _MODE[(tid, cid)] = True
    return ids


def set_mode(telegram_id: int, character_id: str, on: bool) -> bool:
    from models.app_models import utcnow
    _, AnimeMode = _models()
    tid, cid = int(telegram_id), str(character_id)[:64]
    with SessionLocal() as s:
        row = s.scalar(select(AnimeMode).where(AnimeMode.telegram_id == tid, AnimeMode.character_id == cid))
        if row is None:
            if not on:
                _MODE[(tid, cid)] = False
                return False
            row = AnimeMode(telegram_id=tid, character_id=cid, on=True)
            s.add(row)
        else:
            row.on = bool(on)
            row.updated_at = utcnow()
        s.commit()
    _MODE[(tid, cid)] = bool(on)
    return bool(on)


def current_on(character_id: str | None) -> bool:
    """For the photo being built right now: is it for a user who picked her anime version?"""
    try:
        from services import spend_service
        return is_on(spend_service.spend_user(), character_id)
    except Exception:
        return False

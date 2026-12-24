"""V3.43.1 static pins: photo-engine fixes, the peach pack ladder, living tiles.

1. Studio pictures work again: Seedream t2i routes to the dedicated
   text-to-image endpoint (the edit endpoint 422s on empty ``image_urls``),
   and the Gemini image leg retries a 429 quota burst twice with backoff.
2. The peach pack ladder (10/30/100 credits, −10%/−25%) replaces the single
   photo-credit square in every payment chain: Stars pre_checkout /
   successful_payment, Platega callback, Wallet Pay webhook, the pay modal.
3. Storefront tiles: the Ken-Burns «гифка» re-renders from the CURRENT
   canonical references, and an admin job renders i2v living tiles
   (smile + air kiss) served as muted mp4 loops in the grid.
4. UI polish: a bigger channel-subscribe banner and like button, and the
   confusing «СЮЖЕТ» caption now reads «КАК ВЫ ПОЗНАКОМИТЕСЬ».
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = (ROOT / 'config.py').read_text(encoding='utf-8')
MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
PHOTO = (ROOT / 'services' / 'photo_service.py').read_text(encoding='utf-8')
PAYMENTS = (ROOT / 'services' / 'payments.py').read_text(encoding='utf-8')
WEBAPP_SVC = (ROOT / 'services' / 'webapp_service.py').read_text(encoding='utf-8')
INDEX = (ROOT / 'webapp' / 'index.html').read_text(encoding='utf-8')
VERSION = (ROOT / 'VERSION').read_text(encoding='utf-8').strip()


def test_version_bumped():
    assert VERSION in ('3.44.4', '3.44.3', '3.43.7', '3.43.6', '3.43.5', '3.43.4', '3.43.3', '3.43.2', '3.43.1')


# ── 1. photo engines: t2i endpoint + 429 backoff ────────────────────────────

def test_seedream_t2i_uses_the_text_to_image_endpoint():
    # the edit endpoint validates image_urls as a non-empty sequence and
    # answered HTTP 422 to every reference-free studio prompt.
    assert 'FAL_MODEL_T2I = os.getenv("FAL_MODEL_T2I", "fal-ai/bytedance/seedream/v4.5/text-to-image")' in CONFIG
    assert 'model=FAL_MODEL_T2I' in PHOTO
    # V3.44.3: retired routes fall back to known alternates on 404
    assert "endpoint = f\"https://fal.run/{candidate}\"" in PHOTO
    assert "if response.status_code == 404 and candidate != candidates[-1]:" in PHOTO
    # an empty reference list no longer ships in the payload at all
    assert "payload['image_urls'] = image_urls" in PHOTO
    assert "'image_urls': image_urls," not in PHOTO


def test_gemini_image_retries_quota_bursts_twice():
    fn = PHOTO[PHOTO.index('async def _gemini_image_one_frame'):PHOTO.index('async def _run_gemini_set')]
    assert 'for attempt in range(3):' in fn
    assert 'if response.status_code in retryable_statuses and attempt < 2:' in fn
    assert 'await asyncio.sleep(2.0 * (attempt + 1))' in fn


# ── 2. the peach pack ladder ────────────────────────────────────────────────

def test_pack_prices_and_grants():
    # V3.44.22: explicit round prices — the PHOTO_COST_STARS × N ladder that
    # priced 100 peaches above three months of Premium is retired.
    assert 'PEACH_PACK_10_STARS = int(os.getenv("PEACH_PACK_10_STARS", "50"))' in CONFIG
    assert 'PEACH_PACK_30_STARS = int(os.getenv("PEACH_PACK_30_STARS", "125"))' in CONFIG
    assert 'PEACH_PACK_100_STARS = int(os.getenv("PEACH_PACK_100_STARS", "350"))' in CONFIG
    assert 'PEACH_PACK_10_RUB = max(1, int(os.getenv("PEACH_PACK_10_RUB", "99")))' in CONFIG
    assert 'PEACH_PACK_30_RUB = max(1, int(os.getenv("PEACH_PACK_30_RUB", "249")))' in CONFIG
    assert 'PEACH_PACK_100_RUB = max(1, int(os.getenv("PEACH_PACK_100_RUB", "699")))' in CONFIG
    # V3.65.0: ×100 — 1000 / 3000 / 10000 🍑
    assert 'PEACH_PACK_CREDITS = {"peach_pack_10": 10 * PEACH_SCALE, "peach_pack_30": 30 * PEACH_SCALE, "peach_pack_100": 100 * PEACH_SCALE}' in CONFIG
    # payments: priced in PRODUCTS, granted in one go
    assert '"peach_pack_10":PEACH_PACK_10_STARS' in PAYMENTS
    assert 'user.photo_credits=_credits_plus(PEACH_PACK_CREDITS[product])' in PAYMENTS


def test_pack_stars_chain():
    pre = MAIN[MAIN.index('@dp.pre_checkout_query()'):MAIN.index('@dp.message(F.successful_payment)')]
    assert 'elif payload in PEACH_PACK_STARS:' in pre
    assert 'ok=amount==PEACH_PACK_STARS[payload]' in pre
    pay = MAIN[MAIN.index('@dp.message(F.successful_payment)'):]
    pack = pay[pay.index('if payload in PEACH_PACK_STARS:'):pay.index("if payload == 'photo_pack':")]
    assert 'record_payment(message.from_user.id, payload, payment.total_amount, charge)' in pack
    assert 'pack_n = PEACH_PACK_CREDITS[payload]' in pack


def test_pack_fiat_and_notify_chains():
    fk = MAIN[MAIN.index('def _platega_amount_for('):MAIN.index("@dp.callback_query(F.data.startswith('platega:'))")]
    # V3.44.22: the card charge is the pack's REAL rub price, not a ladder guess
    assert 'if product in PEACH_PACK_RUB:' in fk
    assert 'return PEACH_PACK_RUB[product]' in fk
    notify = MAIN[MAIN.index('async def _platega_callback'):]
    notify = notify[notify.index("elif product == 'photo':"):notify.index('else:')]
    assert 'elif product in PEACH_PACK_CREDITS:' in notify
    link = MAIN[MAIN.index('async def _webapp_api_pay_link('):MAIN.index('async def _webapp_api_select(')]
    assert 'if not order_product and product_id in PEACH_PACK_STARS:' in link


def test_pack_squares_and_badges():
    # V3.65.0: the bulk discount is told as a gift badge («+500 🎁»).
    assert "_peach_pack_item('peach_pack_30', PEACH_PACK_30_STARS, PEACH_PACK_30_RUB, en)" in WEBAPP_SVC
    assert "item['badge'] = f'+{peach_num(bonus)} 🎁'" in WEBAPP_SVC
    # frontend: the discount corner badge + the pay modal reuse the grid
    assert 'const packBadge = x => x.badge' in INDEX
    assert '.pack .bdg {' in INDEX
    assert '${packBadge(x)}' in INDEX


# ── 3. storefront tiles: fresh Ken-Burns + i2v living loops ─────────────────

def test_tiles_rebuild_from_current_canonicals():
    assert 'def rebuild_card_tile(character_id: str) -> Path | None:' in WEBAPP_SVC
    assert "sources = sorted(folder.glob('01_*look*.png')) or sorted(folder.glob('00_*face*.png'))" in WEBAPP_SVC
    assert 'width, height, frames = 300, 400, 16' in WEBAPP_SVC
    assert "@dp.message(Command('retiles'))" in MAIN


def test_living_tiles_job_and_route():
    assert 'LIVE_TILE_PROMPT = (' in MAIN
    assert 'blows a playful air kiss' in MAIN
    assert 'async def _run_live_tiles(admin_id: int) -> None:' in MAIN
    assert "@dp.message(Command('livetiles'))" in MAIN
    assert 'webapp_service.write_card_live(cid, video_bytes)' in MAIN
    assert 'def character_card_live(character_id: str) -> Path | None:' in WEBAPP_SVC
    assert 'def canonical_face_bytes(character_id: str, max_side: int = 768) -> bytes | None:' in WEBAPP_SVC
    assert 'def write_card_live(character_id: str, video_bytes: bytes) -> Path | None:' in WEBAPP_SVC
    assert 'def builtin_character_ids() -> tuple[str, ...]:' in WEBAPP_SVC
    assert "add_get('/webapp/live/{character_id}', _webapp_live)" in MAIN
    # V3.57.9: streamed via web.FileResponse with an explicit mp4 type
    assert "content_type='video/mp4'" in MAIN or "'Content-Type': 'video/mp4'" in MAIN
    # the grid plays the loop when rendered, else the Ken-Burns webp
    assert "'live': (f'/webapp/card/{card.character_id}?v={ver}'" in WEBAPP_SVC
    assert 'const cardMedia = c => ' in INDEX and ': c.live\n      ? `<video src="${esc(c.live)}"' in INDEX
    assert '.card .photo video {' in INDEX


# ── 4. UI polish ────────────────────────────────────────────────────────────

def test_ui_polish_pins():
    # the channel-subscribe banner grew (owner: «кнопку за подписку больше»)
    assert 'margin: 12px 4px 4px; padding: 15px 16px; border: 0; border-radius: 16px;' in INDEX
    assert 'width: 46px; height: 46px; border-radius: 50%; flex: 0 0 auto;' in INDEX
    # the like button is thumb-sized now (V3.48.0: it moved into the hero
    # header row and shrank a bit so it no longer covers the carousel)
    assert 'background: rgba(8,7,6,.7); color: #fff; font-size: 15px; font-weight: 700; padding: 8px 14px; cursor: pointer;' in INDEX
    assert 'backdrop-filter: blur(6px); box-shadow: 0 2px 12px rgba(0,0,0,.35);' in INDEX
    # the plot block speaks human
    assert "plot: 'ОНА ПИШЕТ ТЕБЕ ПЕРВОЙ'" in INDEX
    assert "plot: 'SHE MESSAGES YOU FIRST'" in INDEX

# V3.116.43: Стася — the owner's own AI model as a new heroine

Owner: «Добавь мою ии модель как героиню … нет, именно она по внешности, я её согласовывал 3 часа, характер смелая,
дальше сам придумай». The picture is his own generation on mage.space (model «Mango 4», gallery screenshot from
20 Dec 2026), so it is used as-is for her references.

## 🎮 Стася Волкова, 25
- **Who she is:** a bold, playful streamer and blogger.
  - Night: live streams under a purple LED strip. Day: reels and skateboarding.
  - She makes the first move, bets on wishes and always pays her debts.
  - The hook: you won a bet against her in her stream chat, so she writes first.
- **Tone:** fast, cheeky, short lines; calls him «игрок» / «мой чемпион»; 😏🎮🔥.
- **Pace:** 1.3. She leads, and it is always her own choice.
- **Voice:**
  - Gemini TTS «Pulcherrima» (forward): bright, bold, playful, a cheeky laugh;
  - Grok: «eve» (young and playful), not the mature «ara».
- **NPC partner name:** Денис (for the «Семейное положение» branches).
- **Content:** 7 «🎬 Сюжеты» (Долг за спор, После эфира, Реванш, Скейт-парк, Ролик вдвоём, Спор в зале, Утро после
  стрима), 6 daily-routine slots, 9 retention pools, 2 voice samples.
- **Catalog:** first in `NEW_HEROINE_IDS`, so she gets the NEW badge. On the local preview she was also today's «Девушка
  дня».

## Look and references
- `data/references/stasya/01_stasya_canonical_look.png` = his full picture (896×1152).
- `00_stasya_canonical_face.png` = a tight face crop (1024×1280, as for Жанна).
- **Passport:**
  - soft rounded face, light freckles, soft grey-blue eyes with a thin brown liner, full pink-nude lips;
  - very long straight golden honey-blonde hair with a soft center part;
  - thin gold hoops, a small navel piercing;
  - slim waist, very large natural F-cup bust, wide soft hips.
- **Wardrobe** (`photo_style.wardrobe`, mixed with the shared pools — not exclusive): her signature pink cropped tank
  with cream trim + baggy sweatpants, baby tees with pleated minis, off-shoulder hoodies, bike shorts, satin slip dresses,
  a pink gym set. Daytime outfits are opaque.
- **Favourites** (`CHARACTER_PREFERENCES`):
  - soft glowy makeup with long fluffy lash extensions;
  - white over-the-knee socks, chunky sneakers, gold hoops;
  - the 10-step private outfit ladder.
- **QA** (`/stasya43.jpg`): his picture next to 3 test frames (qwen-image edit with her two refs: cafe, rooftop bar, her
  room with the LED strip). The face and figure hold.

## How
- `_install_v311643_stasya.py` (the V3.76/V3.79 machinery, idempotent).
- It writes:
  - `data/characters/stasya_01.json`;
  - card + hook + opening;
  - `_FACE_REFERENCES`, `BODY_SPECS`, `CHARACTER_PACE` / `PACE_HINTS`;
  - Gemini voice + manner, partner, voice samples, routines, retention pools, storylines.
- By hand: JSON wardrobe, `CHARACTER_PREFERENCES`, `config.NEW_HEROINE_IDS`.

## Tests
- NEW `tests/test_v311643_stasya.py` (7 tests):
  - adult persona, refs are real PNGs of the right size;
  - opaque day wardrobe, card/hook/opening/NEW;
  - wired once everywhere, installer plots have no devices;
  - soft favourite makeup.

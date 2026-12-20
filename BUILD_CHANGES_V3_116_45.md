# V3.116.45: Мирра — the owner's own AI model as a new heroine (warm 27-year-old sommelier)

Owner: «еще новый персонаж, главное фигура и лицо». The picture is his own generation (20 Dec 2026), so it is used
as-is for her references; the character, voice and plots are invented around the look.

## 🍷 Мирра Ланская, 27
- **Who she is:** a sommelier and the owner of a small wine bar in an old house (oak panels, candles, quiet jazz).
  - Warm, unhurried and confident; a velvety voice, a soft smile, picks wine to match the guest's mood.
  - The hook: you came in five minutes before closing — and she locked the door from the inside.
- **Tone:** warm, velvety and slow; soft lines with a smile, pauses and hints; calls him «дорогой»; 🍷🕯🖤.
- **Pace:** 0.9. She leads, but slowly and with taste; it is always her own choice.
- **Voice:**
  - Gemini TTS «Sulafat»: warm, low and velvety, unhurried, with a soft smile in the voice;
  - Grok: «ara» (calm, low, mature) — added to `GROK_ARA_CHARACTERS` by hand (the old installer anchor is stale).
- **NPC partner name:** Марк (for the «Семейное положение» branches).
- **Content:** 7 «🎬 Сюжеты» (После закрытия, Дегустация вслепую, Винный погреб, Чёрное платье, Джазовый вечер,
  Дождь на террасе, Утро с корицей), 6 daily-routine slots, 9 retention pools, 2 voice samples.
- **Catalog:** first in `NEW_HEROINE_IDS`, so she gets the NEW badge next to Стася, Жанна, Есения, Дилара, Олеся.

## Look and references — face and figure first
- `data/references/mirra/01_mirra_canonical_look.png` = his picture, framed head-to-thighs (896×1152) and lifted a
  little in brightness (the original is very dark), so the card shows her face and the hourglass.
- `00_mirra_canonical_face.png` = a tight face crop (1024×1280, as for Жанна/Стася).
- **Passport:**
  - soft oval face with a gentle rounded chin, warm olive-tan skin;
  - warm hazel-brown almond eyes with a soft brown winged liner and long dark lashes, thick dark-brown arched brows;
  - a straight refined nose, full soft dusty-rose lips with a warm closed-mouth smile;
  - very long voluminous wavy-curly hair, dark-brown roots melting into honey-caramel lengths, to the waist;
  - often a black double-strap choker.
- **Figure** (`BODY_SPECS`): a voluptuous hourglass — a very large, heavy, round natural bust (Russian size 6, F cup),
  a narrow cinched waist, wide round hips and a full round butt.
- Makeup lessons kept: positive wording only, no cheeks/blush words; the word «nude» is not used for colours
  (dusty-rose lips, beige pumps).
- **Wardrobe** (`photo_style.wardrobe`, mixed with the shared pools — not exclusive): her signature black long-sleeve
  deep-V maxi dress with a lace waistband and a mermaid hem, wrap dresses (burgundy velvet, emerald satin), a wine-red
  silk slip gown, pencil skirt + bodysuit, knit dresses, a black silk robe at home, a black/burgundy gym set. Daytime
  outfits are opaque.
- **Favourites** (`CHARACTER_PREFERENCES`):
  - soft glowy skin, long fluffy lash extensions, a soft brown winged liner and a dusty-rose gloss;
  - a black double-strap choker, thin gold rings, black heeled pumps, sheer black stockings with lace tops;
  - the 10-step private outfit ladder.
- **QA** (`/heroine45.jpg`): his picture next to 4 test frames (qwen-image edit with her two refs: wine bar, candle-lit
  cellar, old-town street by day, morning kitchen). Face and hourglass figure hold.

## How
- `_install_v311645_mirra.py` (the V3.76/V3.79 machinery, idempotent).
- It writes:
  - `data/characters/mirra_01.json`;
  - card + hook + opening;
  - `_FACE_REFERENCES`, `BODY_SPECS`, `CHARACTER_PACE` / `PACE_HINTS`;
  - Gemini voice + manner, partner, voice samples, routines, retention pools, storylines.
- By hand: JSON wardrobe, `CHARACTER_PREFERENCES`, `config.NEW_HEROINE_IDS`, `GROK_ARA_CHARACTERS`.

## Tests
- NEW `tests/test_v311645_mirra.py` (8 tests):
  - adult persona, refs are real PNGs of the right size;
  - opaque day wardrobe with her signature dress, card/hook/opening/NEW;
  - wired once everywhere (Sulafat + «ara»), installer plots have no devices;
  - soft favourite makeup with lash extensions;
  - face and figure locked in the passport, no cheek/blush words anywhere in her JSON.

# V3.116.21: Жанна — лицо с выбранного фото, 35 лет, взрослый гардероб

Owner: «Какая получилась, а какую я скинул, милфа старовата вышла… И одежда молодёжная на милфу».

## Was
- Refs were a new 40-year-old face made from a text passport, not the mirror selfie the owner sent → her photos
  looked older than the picked woman.
- No wardrobe of her own → the shared public pool (crop tops, denim shorts, jeans) + random fishnet / striped
  tights + shared playful hairstyles (low ponytail, space buns). The first chat photo: black top + denim mini.

## Now
- `data/references/zhanna/01_zhanna_canonical_look.png` = the exact mirror selfie the owner picked (Z-Image,
  beige ribbed dress); `00_zhanna_canonical_face.png` = a face crop of the same photo without the phone
  (SFace face↔look 0.96; closest other heroine 0.58 — a distinct face). Catalog card follows the face ref.
- Age 35 (card, bio, JSON); identity text: smooth flawless skin, light blue-grey eyes, nude-mauve lips,
  «never age her up: no wrinkles, no smile lines, no matronly look»; `identity_version` → v2.
- `photo_style.wardrobe` for day / summer / home / fashion / evening / gym, `wardrobe_exclusive`: ribbed knit
  dresses, pencil skirt + silk blouse, wrap dresses, satin slips, blazer dress, trouser suit, stockings and
  stilettos. Explicit ban list in `wardrobe_style`: denim, crop tops, T-shirts, hoodies, sneakers, ponytails.
- New `photo_style.hairstyles_exclusive` (photo_service, both hair paths): she keeps only her 5 hairstyles —
  long straight hair down / over one shoulder / Hollywood waves / tucked behind an ear / sleek low bun.
  Other heroines unchanged (shared pool still joins).
- `character_preferences`: nude stiletto pumps, sheer black stockings, smoky brown eyes + glossy nude lips, gold.

## Tests
- `tests/test_v311621_zhanna_look.py` (6) + `test_v311620_one_model.py` age 35. Related photo/character
  suites: 242 passed; the only failure (`test_photo_style_continuity …[pack]`) fails on main as well.

## V3.116.22 follow-up: the catalog still said «40 лет»
- The storefront reads age/bio from the `character_cards` row created by V3.116.20; `ensure_default_cards()` only
  fills NULLs. One-time sync on start: `zhanna_01` with age 40 and the old default bio → 35 + the new bio.
  An admin-edited bio is never touched (test).

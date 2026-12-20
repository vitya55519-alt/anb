# V3.116.42 — admin-only worlds 🦴 «Гоблины» and ☣️ «Вирус желания», his role chips

Owner: «этот мир с гоблинами, только для меня пока, как для админа, проработай его одежда и т.д., а кем играть я буду
сам выбирать»; «щупальцы и монстры секс с ними все добровольно, только для меня»; «щупальце Мартин».

## Who sees them
- `my_world.ADMIN_ONLY_WORLDS = ('goblins', 'virus')`, `is_admin(telegram_id)` (reads `config.ADMIN_TELEGRAM_IDS` at
  call time), `world_allowed(world_id, telegram_id)`.
- Gated in 3 places: `catalog(lang, admin=False)` hides them; `POST /webapp/api/world` → 403 `admin_only`;
  `set_world` refuses too.
- In the admin list they sit right after «Тёмное фэнтези» with an `ADMIN` badge.

## He picks his own role
- World key `his_roles` (ru/en title + first-person line). The catalog sends `roles: [{t, v}]`.
- Sheet: «Кем играешь ты — выбери или впиши своё» chips under the list; a chip fills the roles field, free text still
  works.
- Prompts: her role stays `roles_ru`; his goes as «HIS ROLE (he picked it himself…)» / «Его роль (он выбрал её сам)».
  If he left it empty, she asks once in character.

## 🦴 Гоблины (`goblins`, prefix `gb_`)
- Knight of the Order of the Silver Rose at a truce with the clan Чёрный Клык; goblins are adult, man-sized,
  sapient warriors.
- 8 places: camp, chief's tent, arena, frontier fort, tavern, hot spring, ruins, forest.
- 6 chapters: Перемирие → Поединок → Ставка → Шатёр → Инквизитор → Выбор.
- Roles: Вождь клана / Гоблин-воин / Рыцарь-напарник / Трактирщик / Шаман клана.
- Rule line «CLAN LAW»: everything is by her own choice (bet, duel, her wish); «стоп» ends it.
- Body pack: trader Шаман Урзаг (moss, boar fat, berries, belt, antidote).

## ☣️ Вирус желания (`virus`, prefix `vr_`)
- Post-apocalypse after the Эрос-9 leak; spores make her bolder, but never take her will.
- 8 places: base, lab, greenhouse, bar, bandit camp, forest, village, «Странный дом».
- Spore level 1–3 per place goes into the «SPORE LUST похоть N/3» line; antidote VirusClean IX.
- Roles: Напарник-выживший / Учёный «Эрос-9» / Командир базы / Торговец жетонами / Образец Т-7 «Мартин» /
  Мутант Громила.
- Мартин (sentient tentacle being) answers only her invitation and stops on «стоп». Громила is a sentient ex-soldier.
  Zombies are mindless: off-screen threat only, never sexual.
- Body pack: Торговый автомат (booster, peach, gloss, belly, VirusClean IX).

## Rules for both worlds
- Adult 25+, consent always. No force, captivity, cages, slaves, gore, or real animals.
- Nude only on the paid 18+ path.
- Photos: `photo_setting` has no creatures. Every place, scene and outfit is creature-free, so the frame shows only her.

## Files
- NEW `services/extra_worlds3.py`.
- `extra_worlds2._add(into=)`.
- `extra_worlds` merges x3 and adds the `mech_line` wrapper.
- `my_world` (gating, his_roles, photo_setting).
- `main._webapp_api_world`.
- `body_fx` packs.
- `webapp/index.html` (chips, badge, shop tabs).

## Tests
- NEW `tests/test_v311642_admin_worlds.py` (10 tests).
- Pins updated: v311626 (12 worlds), v3750 (PRESET_ORDER), v311617 (places).

# Part 2 — gold outline, wardrobe up front, soft makeup

## Gold outline on every button in the sheets
Owner: «кнопки вот где фото обведи золотой линией все».
- One late CSS block in `webapp/index.html` (just before the first `</style>`), so it wins over `.featitem`.
- `1px solid rgba(201,164,92,.5)` on: ✨ sheet tabs, duo row, wardrobe tabs, scene chips, shop chips, wardrobe items,
  scene cards, feature tiles, sheet close, hair grid.
- Selected state uses `--gold-hi`. Palette stays noir-gold.

## Wardrobe you can find
Owner: «этот гардероб вообще не найти» — it sat at the very bottom of «📸 Какое фото?», after 20 scenes.
- ✨ → «📸 Фото»: new tile `#phWardrobe` «👗 Гардероб — купленное — надеть, новое — купить», paired with
  «🧩 Собрать своё» (both `hot`).
- «📸 Какое фото?»: a top row `.ps-top` right under «💇 Выбрать причёску»: «👗 Гардероб | 🧩 Собрать своё фото».
  The duplicate buttons at the bottom were removed.
- «🛍 Магазин → 👗 Одежда» and 🎒 stay as they were.

## Makeup: soft, not «как клоун»
Owner: «макияж надо проработать а то как клоун». The owner's private photo at 16:47 stacked salon «dramatic voluminous
lash extensions + smoky shimmer + contoured cheekbones + glossy plump lips — clearly visible» plus lips «plumper and
more defined». The result was heavy filler-style lips and thick lashes.
- `photo_service`:
  - `MAKEUP_POOL`, `MAKEUP_POOL_EXTENDED` and `MAKEUP_EVENING` were rewritten with one soft accent on a blended base;
    no glitter, false lashes, cherry/wine-red, or sculpted contour.
  - New `MAKEUP_REAL` («Soft, blended, true-to-life makeup: her skin texture shows, her lips keep their natural line.»)
    is appended to the MAKEUP line.
- `character_preferences`: favourite makeup softened (soft red lip + thin liner, smoky eyes blended to a haze, gold wash
  + berry lip, a little shimmer).
- `body_fx`:
  - The salon is still visible but soft: «long, fluffy, natural-looking eyelash extensions» and «fresh salon makeup,
    soft and expertly blended…».
  - The suffix reads «visible, yet soft like a real woman's makeup: her skin texture shows through».
  - Lips steps keep the size, on her natural lip line; «overlined» and «juicy» are gone.
- QA (Z-Image, same seed): before vs after; the after images are noticeably softer.

## Tests (part 2)
- `test_v311642_admin_worlds`: +3 (gold line on every sheet button, wardrobe easy to find, makeup soft and blended).
- `test_v316611_photo_row`: `#photoList` now includes `phWardrobe`.
- `test_v311631_hair_makeup`: salon MAKEUP wording.

# Part 3 — POV through his eyes (owner's screenshot: «вот так я хотел фантазию от первого лица»)

## 👁 «Кадр от 1-го лица (POV)» in «Без цензуры 18+»
- Before: every POV frame was solo (her alone, «NO MAN IN FRAME»); in a blowjob scene she just knelt with her hands on
  her thighs.
- Now `scene_photo.extract_act` reads the act from the chat (newest line first): `oral` / `ride` / `behind` /
  `missionary`. The frame shows the act through his eyes:
  - his bare chest, belly, thighs and hands are at the edges of the frame;
  - his face is never shown;
  - exactly one man (the viewer) and one woman are in the frame.
- 3 compositions per act, one picked at random each frame. Oral #1 is the owner's screenshot: he lies on his back, she
  lies on her stomach between his thighs with her feet in the air. Her two hands and his two hands are always placed.
- `pov_photo.build_act_prompt`:
  - head lines: «POV CAMERA (his eyes …)», `HIS_BODY`, `HER_ARMS` with its own ANATOMY line;
  - the solo lines «completely alone / nobody else / two hands total» are removed;
  - negative `ACT_NEGATIVE` = his face, a second man, extra penises, merged bodies, …
- Act frames only on the 18+ nude path (the same private gate and price). A dressed frame keeps the old solo POV.
- Rollout: env `POV_WITH_HIM` = `admin` (default: the owner checks the frames first) / `all` / `off`. Prod log line
  `[POV_ACT] user=… act=…`.

## ✨ Фантазия (typed)
- Converter rule: sex or touching with him is a first-person POV through his eyes, never his face, and both of her
  hands are placed.
- The «делает минет» example is now the screenshot composition (not «a standing man, side view»), plus a new riding
  example. The word limit is 20–60, under the 70-word parser cap.

## Tests (part 3)
- NEW `tests/test_v311642_pov_with_him.py` (8 tests).
- `test_v3762_fantasy_director`: now 7 few-shot pairs.

# Part 4 — lashes and red cheeks (owner: «ресницы надо сделать красивыми, что сделанные, а макияж — щёки красные»)
- The «clown» part was red cheeks. Blush and «flushed cheeks» came from these sources:
  - the makeup pools: «peachy blush», «light blush», «flushed cheeks», «warmed cheekbones»;
  - 10 heroines' favourite makeup «pink lips, light blush»;
  - the salon effect: «a light sweep of blush»;
  - every face/expression line: aroused, shy, offended, POV, act frames, strip game, scene photo, private «Заведённое».
  All of them are now «dewy glowing skin» / «an even matte complexion», with no cheek colour.
- Lashes, on every photo: `MAKEUP_REAL` now asks for «beautiful long, fluffy, neatly separated lash extensions; an even,
  matte, natural complexion».
  - Salon effect: «beautiful salon-done eyelash extensions: long, full and fluffy, neatly separated, curled up …,
    clearly visible».
  - Favourites «pink lips, light blush» → «pink lips, long fluffy lash extensions».
- Positive words only: in the Z-Image check, «Avoid: red cheeks, heavy blush» in the prompt text *drew* red cheeks.
  Nothing about cheeks or blush is named anywhere now.
- QA: /makeup42b.jpg (Z-Image, same seeds, БЫЛО/СТАЛО for salon and everyday).
- Tests:
  - `test_v311642_admin_worlds::test_lash_extensions_and_no_red_cheeks`;
  - pins updated: `test_v3730` and `test_v3728`, aroused now gives «dewy glowing skin».

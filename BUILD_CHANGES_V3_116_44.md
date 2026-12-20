# V3.116.44: 💍 Mode: Life — admin-only world, NTR | NTS, meters and «📱 Её телефон»

Owner: «её телефон проверить как типо нажимаешь на кнопку, а там переписки, фото можно из готовых взять, давай
попробуем реализовать». This build follows the approved mockup (`phone.html`). **Admin-only** for now, like the
V3.116.42 worlds.

## The world (`services/extra_worlds4.py`, id `life`, prefix `lf`)
- **Setting:** today's big city. He is her husband and she is his wife (25+); they have been married for three years.
  - She works in the accounting department of a big company.
  - Роберт is a new colleague and a charmer. In her phone he is saved as «Бухгалтерия Р.».
  - Катя is her best friend and eggs her on.
  - Айви is his colleague and flirts with him.
- **Chapters:** Обычная жизнь → Задержки на работе → Корпоратив → Командировка → Секреты → Выбор.
  - In «Выбор» she chooses by her heart (NTR), or she asks his permission for the agreed night (NTS).
- **Content:** places (flat, bedroom, her office, café, cinema, park, party, hotel), modern wardrobe and tiers, hair,
  scenes and massage.
  - The body-effects pack is «🧴 Косметичка».
- **Photos:** only she is in the frame. Роберт, Катя and Айви are text-only and never appear in photos
  (`photo_setting` lists only places).
- **Merge:** `extra_worlds.py` merges x2 + x3 + x4.
  - `ADMIN_ONLY` = the 2 worlds of V3.116.42 + `life`.
  - `EVERYDAY` and `MODERN_OUTFIT` include `life`.

## Engine (`services/mode_life.py`)
State lives in `custom_config_json['life']` of the pair's world.

- **Meters:**
  - ❤️ love starts at 6, 😈 temptation at 2, 🔥 lust at 3.
  - They drift with the chat. Every 12 messages temptation goes +1 (or −1 while love is high). Every 10 messages lust
    goes +1.
- **Modes (pill in the world bar):**
  - **NTR:** it happens behind his back, and he looks for clues in her phone.
  - **NTS:** she tells him everything herself and asks his permission («можно?»).
- **Phone window:** when her reply says she is going to the shower or to sleep, the phone is free for **8 real
  minutes**. The chat shows a note and a «📱 Взять её телефон» button.
  - **PIN:** the wedding day DDMM.
    - A wrong PIN costs −30 s.
    - Every 3rd wrong PIN adds suspicion +1.
    - Hints come in 3 levels. The 3rd one (the date) costs 45 s.
    - «🔑 Попросить пароль» saves his question and her answer in the chat. NTR: she refuses (suspicion +1). NTS: she
      tells him.
  - **Suspicion 3:** she changes the PIN, the phone stays closed for 12 h, and love −1.
  - **Timer expiry while he holds the phone = caught.** Love −1, suspicion +1, once per window. Her «Это что сейчас
    было?.. Ты лазил в моём телефоне? 🤨» lands in the chat. The server only accepts it once the window is really
    over.
- **Her phone:**
  - **Chats:** Бухгалтерия Р., Катя, Любимый (his real chat with her), Офис · общий, Салон «Лиса», Фитнес.
  - **Галерея:** her real photos from this chat, with tags (→ Бухгалтерия Р. / → Катя / Looper).
  - **🔒 Скрытое:** her nude photos. The code is her birthday DDMM, and the clue is Катя's birthday message. The URLs
    are sent only when the album is open.
  - **🌀 Looper:** Роберт's posts.
  - **📹 Камера офиса:** the CCTV log.
  - **Content:** one day per date, chapter, mode and temptation band.
    - It is built from fixed seed lines, and the model (`purpose='life_phone'`) adds the day's story. If the model
      is silent, the seed lines are used.
    - Times use Moscow time and are never in the future. A mode switch never repeats the day's lines, and later
      batches are stamped after the last message.
- **Tools in an open chat:**
  - NTR: 📋 Запомнить, 💬 Спросить её (❤️ −1 · подозрение +1), 📵 Положить на место.
  - NTS: ✅ Разрешаю (😈 +1), ✋ Не сейчас (❤️ +1), 💬 Обсудить с ней, 📋 Запомнить.
  - What he remembered or asked goes into the prompt as «HE KNOWS».
- **Acts** (once per 6 h; the text is sent as his chat message):
  - 🎬 Кино and 🕯 Свидание: love +1, and temptation −1 while love > temptation.
  - 💆 Массаж: love +1, lust +1.
- **Prompt:** `my_world.mech_line` adds `mode_life.prompt_line(world)`: the mode, the meters, suspicion and «HE KNOWS».
- **Chat hook:** `chat_service.reply()` calls `after_turn` on her answer (this opens the window). `_world` is
  initialised before the my_world block.

## API (`main.py`): `/webapp/api/life`
- **GET** returns the life state, her name and the chapter.
- **POST actions:** `mode`, `open`, `unlock`, `ask_pin`, `hint`, `content`, `cctv`, `tool`, `act`, `album`, `caught`.
- **Errors:** 401 (no auth), 403 `admin_only`, 400 (bad request), 409 `not_life`.

## Mini App (`webapp/index.html`)
- **`#lifeBar`** sits under the world bar:
  - the meters, the NTR | NTS pill;
  - chips: 📱 Её телефон, 📹 Камера офиса, 🎬 Кино, 🕯 Свидание, 💆 Массаж, 📸 Фото.
- **`#phoneSheet`** is the phone:
  - lock screen (wallpaper = her photo, clock, blurred notifications, PIN pad, hints, timer, suspicion);
  - tabs Чаты / Галерея / Looper, a chat view with the tools, and the CCTV view.
  - Toasts inside the sheet go to `#lfpMsg`.
- **Refresh after her reply:** `lifeAfterReply(chatId)` runs after `sendChat` and the voice reply. It is not inside
  `renderChatReply`, so that function stays timer-free for the older pins.
- **Busy guard:** hint and ask-PIN clicks wait for the previous request, so a late answer cannot repaint an older
  hint.
- **Palette:** noir-gold only (no pink or purple, checked by tests).

## Tests
- **NEW `tests/test_v311644_mode_life.py`** (22 tests):
  - world data, admin-only, consent wording;
  - state, tick, window, PIN, hints, ask, caught (refused while the window is open);
  - tools, acts, prompt line;
  - seed / merge / phone view, Moscow times, no repeats after a mode switch;
  - after_turn hook, API flow, HTML.
- **Pins updated:**
  - test_v311642 L40: the admin worlds are a subset;
  - test_v3750: PRESET_ORDER + `life`;
  - test_v311626: 13 worlds;
  - test_v311617: + `life` and +8 places.
- **Full suite:** only the baseline failures (+ the known flaky one).

## QA
Local preview with the real backend, admin, Жанна in Mode: Life: life bar and the shower note, lock screen and PIN,
chat list, Роберт's chat in NTR and NTS, gallery with the hidden album (code works, 3 photos load), Looper, office
camera. The grid is `life44.jpg`.

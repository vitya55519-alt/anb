# V3.116.6 — «Средневековье»: 6 мест, фон фото = выбранное место, 5 образов по уровню, адаптер «Мачеха + Отец»

Owner ТЗ «мир Средневековье — локации, привязка фона фото к месту, гардероб и логика Мачеха + Отец».

## Места (верхняя панель мира)
- `my_world.MEDIEVAL_LOCATION_BACKGROUNDS`: 🍺 Таверна у тракта (`tavern`), 🌾 Сеновал в конюшне (`hayloft`),
  🛁 Деревянная купальня (`bathhouse`), 🛏️ Спальня за очагом (`hearth_bedroom`), 🌲 Ручей в лесу (`forest_stream`),
  🏰 Поместье на холме (`manor`). `location_buttons` отдаёт все 6 с `key`/`active`.
- Выбор сохраняется для пары (Duo — для обеих) в `user_worlds.custom_config_json['current_location']`
  (`my_world.set_location`, без миграции), по умолчанию `tavern`. API: `POST /webapp/api/world {action:'location'}`.
- Mini App: выбранная кнопка подсвечена, клик сохраняет место и пишет «Пойдём сюда: …» в чат.
- Чат: `my_world.prompt_block` — строка `CURRENT PLACE`.

## Фото
- `photo_tags`: место из панели — `LOCATION` для всех фото мира (быстрые, приват, гардероб); явная сцена/«хочу тебя
  увидеть на …» по-прежнему главнее. `seedream_prompt.finalize` ставит его первой строкой `WORLD PLACE`.
- Negative для Средневековья: `MEDIEVAL_MODERN_NEGATIVE` (modern apartment, sofa, TV, electric lamps, plumbing…).
- `forest_stream`: `strip_indoor` убирает bedroom / indoor / ceiling из шаблона; в negative — indoor room, ceiling.
  Примерка наряда пишет «in the WORLD PLACE» вместо «indoors at her place».
- Раздеть (edit по фото) оставляет фон исходного фото — он уже был в этом месте.

## Образы по уровню
`MEDIEVAL_LEVEL_OUTFITS` (5): хозяйка таверны → корсет и сорочка → ночная рубаха → мокрая сорочка → только шнуровка
и медальон. Уровень отношений 1–10, шаг на два уровня. 5-й (обнажённый) — только в приватном кадре 18+
(`PRIVATE_SCENE`), в обычных сценах максимум 4-й.

## Мачеха + Отец
`npc_partner.relationship_adapter` → `[WORLD + RELATIONSHIP ADAPTER]` (в блоке партнёра, вкл. и выкл.): живут под одной
крышей таверны/усадьбы/поместья, Отец — глава дома рядом по выбранному месту (эль в общем зале, лошади во дворе,
за перегородкой…), без анахронизмов в репликах героини и [NPC: Отец]. Для других статусов в Средневековье — общий вариант.

## Тесты
`tests/test_v31166_medieval_locations.py`; `test_v3757_outfit_tiers` — Средневековье проверяется по своей лестнице.

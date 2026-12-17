# V3.116.17: worlds hotfix — gender guard, world photo without her room, places in every world, anti-repeat, massage

Owner: «Начинай делать, так исправляй ошибки и вводи новое» (after the MiniMax-M4 screenshots and the world audit).

## Fixes
- **Gender guard** (`services/text_sanitizer.fix_her_anatomy`, `chat_service` ~L2037, `deepseek_prompt` SCENE GRAMMAR):
  M4 sometimes wrote her lines as if she had male anatomy («мой член», «у меня встал от тебя»). The reply and the
  draft now swap them to his («твой член», «у тебя встал на меня»); idioms («встал ком в горле») and `[NPC: …]`
  lines (a man speaking) are untouched. Skipped when the model plays the man (`_as_girl`) and in foreign languages.
  Logged as `gender guard user=… character=… swaps=N`. The prompt also says «YOU ARE A WOMAN … never «мой член»».
- **Barrel / her room in a world photo** (`photo_service._world_active`, `my_world.scrub_home`, `seedream_prompt`):
  a zombie «В бочке» frame came out in her flat with a wedding ring. Inside a world the wardrobe room override and
  the marital photo detail are skipped; the STORY DETAIL line loses «her room: …», rings and his shirt; the private
  framing «natural bedroom setting» becomes «set in the WORLD PLACE above», the light is the place's own.
- **Anti-repeat** (`live_psyche.repeat_note`): besides the openings, the one-turn note now names a repeated pet name
  («мой корсар»), repeated 2–3-word images from her last replies («открытом море», «ромом и солью») and the same
  trailing emoji («😈🔥»). The Arli/compact route also runs `diversify_emoji` after `cap_emoji`.

## New
- **Places in every world** (new `services/world_places.py`): Тёмное фэнтези, Космос, Киберпанк, Пираты, Зомби,
  Япония, Османская империя get 6–8 fixed places each (44 in total) — chips in the world bar, the picked one is saved
  per pair (Duo shares it), goes into the chat prompt as CURRENT PLACE and is the background of every world photo;
  outdoor places get a «no room» negative. A tapped world scene still wins over the saved place.
- **«💆 Массаж»** chip in every world: sends his line with the world's oil and place (rose oil on the hammam marble,
  camellia oil on the futon, coconut oil in the cabin…).
- **«📸 Фото отсюда»** chip: an ordinary photo at the saved place (the usual photo price and gates).
- **Hot moment in the first chapter**: for the first 20 messages of any world the prompt asks for one hot, close
  moment in the world's own way (one bed at the inn, one blanket for two, the empty mixed onsen…); how explicit it
  gets follows the usual 18+ rules.

## Tests
- `tests/test_v311617_worlds_hotfix.py` (17): gender guard cases (idiom, NPC skip), wiring; repeat note on the
  screenshot texts; zombie barrel private frame clean; `_world_active`; `scrub_home`; **scene QA** — all 161 world
  scenes and all 44 saved places build a prompt that starts with WORLD PLACE and has no her room / ring / bedroom
  framing; places unique, chips, prompt, outdoor negative, saved per pair; actions in every world; first-chapter heat.

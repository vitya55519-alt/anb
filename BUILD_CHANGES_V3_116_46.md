# V3.116.46: 📖 Память мира — события, персонажи, главы (забег) + причёски в мирах

Owner ТЗ, release ① of the world-story plan: a world run remembers what happened, who the side characters are and
what they know, and retells every closed chapter. She reads this memory every turn, and he sees it in a 📖 sheet in
the chat. The same PR fixes his bug report «причёски на Мирру другие не подставляются в режиме Life».

## 📖 What a run remembers
- **Run (забег):** every pick of a world opens a new run (#1, #2, …) with a clean memory; the old runs stay in the DB.
- **Event log** (`world_events`), one line per event: start, chapter, place (first visit), outfit (unlocked), photo
  moment, promise, secret, gift, choice, bribe, crisis, meeting.
  - Pinned kinds — start / chapter / choice / bribe / crisis — can never be deleted; he can delete any other line (✕).
  - Lines are deduplicated, capped (the oldest unpinned lines go first) and pass the adult-rules filter.
- **Side characters** (`npc_memory`): name, role, status (не знает / подозревает / знает тайну), suspicion % and
  their last line.
  - NPC lines from the chat (`[NPC: …]`) join the cast automatically.
- **Chapter retellings** (`chapter_summaries`): when a chapter ends, a short 2-sentence retelling and a mood word
  are written by the LLM (`world_story_chapter`).
- **Digest:** every 18 messages the LLM (`world_story_digest`) adds facts from the chat (promises, secrets, gifts,
  people) and the latest photo as a «moment».
  - An LLM failure never breaks the chat; the memory just skips that turn.

## 🧠 What she reads
- `my_world.top_block` gets a compact English block «STORY MEMORY of this run (#N)», capped at 900 characters:
  - the last 2 chapter retellings;
  - up to 3 people with status, suspicion and their quote;
  - key moments filling the room that is left (newest first; each line whole, emoji removed).
- `_PARA_CAP` for «[АКТИВНЫЙ МИР И СЦЕНАРИЙ]» goes 2600 → 3600, so the world block with memory (≈2.5k) is never cut.

## 📱 The 📖 sheet in the Mini App
- A 📖 button in the world bar of the chat (shown only while a world is active) and a «📖 Память» button in the world
  remote.
- One sheet, three underline tabs in the noir-gold palette:
  - **События:** chapter · kind, the text, a photo thumbnail for moments, a «из чата» badge, ✕ for unpinned lines;
  - **Персонажи:** name, role, status colour, suspicion bar, bribes, their last quote;
  - **Главы:** the current chapter («идёт сейчас») and the retellings of the closed ones.
- API:
  - `GET /webapp/api/world/story?character_id=` returns the view (also tracks `world_story_open`);
  - `DELETE /webapp/api/world/story/{event_id}` deletes an unpinned line.

## 💇 Fix: the hair pick and the world outfit were cut off world photos
- **Symptom:** on Мирра in the Life world, his «💇 Причёска» (e.g. «Вечерний пучок») never reached the photo. In prod
  the world photo prompts had neither the hairstyle nor the world outfit.
- **Cause:**
  - Inside a world the real-world `HAIRSTYLE:` / `WARDROBE:` lines are replaced by `my_world.photo_tags`.
  - That function returns ONE long line: `SETTING: … OUTFIT (fits this world): … HAIRSTYLE (…): … LOCATION: …`.
  - The SpicyAPI length cap (4900 characters) shortens the longest line from its tail. On a long prompt the location,
    the hairstyle and the outfit were the first sentences to go.
  - So every long world photo lost the world outfit and the hair pick, not only Мирра's.
- **Fix:**
  - `seedream_prompt.split_world_tags` puts each piece of the world tags on its own line in `finalize`.
    - The one-line format of `photo_tags` stays, for the strip game, duo and the world caption.
  - `_SPICY_NEVER_TRIM` now protects the `HAIRSTYLE (` and `OUTFIT (` lines.
  - The builder's own hair choice drops the world hair line, and a wardrobe try-on drops the world outfit line, so there
    is still one hairstyle and one outfit per prompt.
  - The solo world hair line now ends with «This is her one and only hairstyle in the frame.»
- **Check:**
  - Мирра + Life + «Вечерний пучок»: the prompt is 11.5k characters before the cap and 4.8k after.
  - Before the fix, both lines were gone after the cap. After the fix, `HAIRSTYLE (hair colour unchanged): an elegant
    low chignon. …` and `OUTFIT (fits this world): …` are kept.

## Tests
- `tests/test_v311646_world_story.py` — 17 tests:
  - runs, the event log, NPCs, chapters, digest, the LLM-failure path, the prompt block, chat wiring, API routes,
    the compact route and the sheet UI;
  - the hair fix: the split, the cap keeping both lines, and the Мирра + Life repro (it fails on the old code).
- Related suites (hair, worlds, Life, Mirra, wardrobe, the SpicyAPI cap, identity trim): 167 passed.
- Full suite: no new failures against the baseline.

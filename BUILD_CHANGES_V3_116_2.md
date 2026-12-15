# V3.116.2 — hotfix: Cyrillic tags, the husband answers when asked, world lock, text finish, «Фогель»

- `services/npc_lines.py`: `[GIRL]` / `[NPC]` match Cyrillic look-alikes (`[ГIRL]`, `[GІRL]`, `[НPC: Муж]`, `[НРС]`);
  any leftover marker is cut before the bubble, the DB and the voice (`_clean`, `message_block`,
  `voice_service.synthesize_bytes`); `_clean` also drops whole `[NPC]` blocks, so his words never stay in hers.
- `services/npc_partner.py`:
  - `addressed_partner()` — «Артём, как спалось?», «муж, ты где?», «эй, начальник» → a system note that
    makes the `[NPC: Муж]` answer mandatory this turn (`direct_note`);
  - `[ACTIVE NPC PARTNER]` now names him (stable partner name), carries WORLD LOCK (world title + setting; zombie /
    ottoman / historical worlds ban bath, TV, office, …), WATCHING (awake, reacts) and ONE TIMELINE
    (+ «RIGHT NOW he is AWAKE» when his bubble is among the last 3 lines); tags must be Latin;
  - `filter_npcs` maps a bubble signed with his name («Артём») to the tag.
- `services/text_sanitizer.py`: `finish_bubble` / `finish_message` — capital first letter, a closed «…», a full stop
  on a bare ending; applied to her bubbles and to `[NPC]` bubbles.
- `services/long_memory.py`: a name / surname fact is saved only when the name was typed by HIM;
  `[NPC]` bubbles and her drafts are not fed to the extractor.
- `services/db.py`: one-off `user_memories_drop_fogel_v1` — deletes the hallucinated «Фогель» facts.
- Tests: `tests/test_v31162_hotfix.py`.

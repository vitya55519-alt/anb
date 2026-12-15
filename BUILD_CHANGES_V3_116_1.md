# V3.116.1 — «🎭 Партнёр участвует в диалоге» for every marital status

- `services/npc_partner.py`: `NPC_PARTNER_CONFIG` (status + «завязка» → caption, `[NPC: …]` tag, `secret` /
  `watching` scene). Парень / Муж (друг, скучный брак, командировка) / Начальник / Отец (Мачеха) / Бывший /
  Партнёр; «Свободна», «С тобой», «Твоя жена» — block hidden.
- DB: `user_character_relationships.npc_partner_enabled` (default false), `npc_partner_mode` (default `secret`) —
  auto-migrated.
- Chat (`services/chat_service.py`, GLM/Qwen route): ON → `[ACTIVE NPC PARTNER]` block (role, scene, a line every
  2–4 messages, adapted to the active world); OFF → hard ban on `[NPC: …]` (in a world only the partner is
  silenced). Server-side guard drops/renames partner NPC bubbles.
- TTS: `message_block` cuts whole `[NPC: …]…[/NPC]` blocks; `message_voice_service.reserve` refuses NPC messages.
- Photos: solo negative (`no man … in the frame`) on every non-duo prompt.
- API: `GET /webapp/api/subscenarios` returns `npc_partner`; `POST /webapp/api/chat/npc_partner`
  `{character_id, enabled?, mode?}`.
- Mini App: switch + subtitle «Будет отвечать текстом в чате (без голоса и фото)» + pills under the «завязки»;
  caption follows status / «завязка» changes. «Муж в командировке» pills: «📞 Звонки / внезапный приезд»,
  «📹 Смотрит по видеосвязи».
- Tests: `tests/test_v31161_npc_partner.py`.

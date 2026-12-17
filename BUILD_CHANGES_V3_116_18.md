# V3.116.18: «🎭 Роль» — fifteen new characters and a soft live voice for every character

Owner: «идеи нравятся» (Роль) and «голоса берутся со спайси, выбери голоса мягкие сексуальные и живые».

## New characters (`services/char_voice.py`, 62 → 77)
- 13 in the sexy block: 🧹 Горничная, 🚕 Таксистка, 🪖 Сержант-контрактница, 🛂 Сотрудница досмотра, 🏠 Риелторша,
  🖋 Татуировщица, 🌊 В тихом омуте, 🧺 Настоящая, 🥧 Жена из 50-х, 🎭 Косплеерша, 🔁 Переменчивая, 👀 Вуайеристка,
  💌 Тайная поклонница.
- 2 in the dirty block: 🦶 Королева ножек, 🍑 Любительница анала (mat only in «Без цензуры», as the other dirty ones).
- Adults 25+, consent written into the power / watching ones; no school, no relatives.
- Every new id has an archetype in `personality_engine.VOICE_ARCH` (the [ACTIVE PERSONALITY] matrix + examples).

## Her voice follows the role (`services/role_voice.py`, `voice_service._tts_spicy_gemini`)
- Ten soft voice families on SpicyAPI Gemini 3.8 (the engine the owner picked in V3.106.0), each a female voice and a
  delivery manner: whisper (Achernar), velvet (Despina), warm (Sulafat), gentle (Vindemiatrix), mature (Gacrux),
  playful (Aoede), husky (Callirrhoe), command (Kore — calm and low, never shouting), bright (Laomedeia), shy (Leda).
- All 77 characters map to a family (Горничная — whisper, Мачеха — mature, Госпожа — command, Таксистка — husky…).
- When he picked a character for a girl, her voice notes use that family's voice and manner; without a pick she keeps
  her own voice. The pair is found by the turn's user (`spend_service.spend_user`); log `tts ok … role=<id>`.
- «🔊» in every chip of «🎭 Характер в общении» plays a short sample (`GET /webapp/api/chat/voice_sample?vid=`);
  samples are cached per family and language (≤ 20 syntheses per process, ~$0.003 each), one at a time.

## Tests
- `tests/test_v311618_role_voices.py` (7): new cards, adult/consent, every character → archetype + soft family,
  pick → voice lookup and forced sample, the TTS block uses the role voice (Мачеха → Gacrux) and her own otherwise,
  sample cache per family, endpoint + picker button.
- Pins: `test_v4080_sexy_voices` 62 → 77; `test_v3106_voice_and_pay` reads `voice_id = gemini_voice_for(...)`.

## Next (V3.116.19)
New sub-scenarios, NPC «🤝 Присоединяется» / «👯 Подруга» / «Застукал», settings (age, 🌿 Естественная, who leads, pace).

# V3.116.8 — «Без цензуры 18+»: стиль страсти по характеру, темп без штампов, речь под озвучку

Owner ТЗ «максимальная выразительность 18+-сцен».

- `services/intimacy_style.py`: `INTIMACY_ARCHETYPE_STYLES` — 5 стилей (gentle_sensual, bold_dirty_talk,
  dominant_mistress, shy_teasing, taboo_adrenaline). Все характеры шторки «🎭 Роль» маппятся: списки владельца
  явно, остальные по архетипу голоса (gentle → нежная, playful/sassy → дерзкая, dominant → властная, shy → скромная).
  Без выбранного характера: статус «Замужем»/«Есть парень» → табу, иначе дерзкая.
- В «Без цензуры» перед его сообщением: стиль + `[INTIMACY_PACING_AND_FRESHNESS]` (PACING RULE, ANTI-CLICHE RULE,
  «не начинай с того же действия», с первыми словами её прошлого ответа) + `[VOICE_PROSODY_MAXIMIZER]`
  (1–2 реплики «…», 6–12 слов на пике, «...» для дыхания).
- TTS: `tts_prep` в `_tts_text` — без `*`, обрывков тегов `[SCENE…]`/`[MOOD…]`/`<think>`, двойных пробелов;
  эмодзи, которое не превращается в смех/вздох, становится паузой; непарная «кавычка» убирается.
- Arli DarkIdol (`uncensored`): temperature 0.82, top_p 0.90, frequency_penalty 0.30, presence 0.15;
  min_p 0.06 и repetition_penalty 1.10 идут через extra_body (vLLM).
- Тесты: `tests/test_v31168_intimacy_styles.py`; обновлены ожидания сэмплинга в test_v4130 / test_v4152.

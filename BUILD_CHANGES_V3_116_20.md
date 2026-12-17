# V3.116.20: Жанна (милфа) + весь текст на NanoGPT DeepSeek, Arli/MiniMax выключены

Owner: «Новый персонаж милфа, общение дипсик, остальное убери» (earlier: «мне нужна одна подписка и одна модель»).

## 1. New heroine — Жанна, 40 🍸
- `zhanna_01`, folder `zhanna`: divorced owner of a beauty salon, lives one floor up. Confident, ironic, takes
  the lead herself; calls him «дорогой» / «малыш». Partner for the «🎭 Партнёр» toggle: Олег (ex-husband).
- Canonical refs `data/references/zhanna/00_zhanna_canonical_face.png` (face) and `01_zhanna_canonical_look.png`
  (beige knit mini dress mirror selfie — the look the owner picked). Made on the NanoGPT subscription's Z-Image
  Turbo from one appearance passport + fixed seed; her photos in the bot keep going through the usual Seedream
  pipeline with these refs (face lock, 18+ behind the gate as for everyone).
- Voice Sulafat (SpicyAPI, soft and low), Grok «ara» manner list; 7 plots: Соль у соседки, После закрытия салона,
  Мастер на час, Дегустация у соседки, Звонит бывший, Молния на платье, Утро у неё. First in `NEW_HEROINE_IDS` («Новая» badge).
- Installer `_install_v311620_zhanna.py` (same machinery as V3.116.0 trio): card, hooks, opening scenes, pace,
  BODY_SPECS, voice + manner + sample, partner, daily routine, retention pools, plots, face refs.
- Adult rules: 40 y.o., consent, no relatives/school words.

## 2. One subscription, one model — `services/nanogpt_route.py`
- Engine `nanogpt` (env `DIALOGUE_ENGINE=nanogpt`, or the owner's `/testmode engine nanogpt` — also accepts
  `nano / deepseek / дипсик / нано`). With a key (`NANOGPT_API_KEY` env or DB setting) **every** text call goes
  to NanoGPT: her replies, proactive messages, memory extraction, summaries, pulse, rewrite, the eyes on his photo
  (`photo_reaction`, `evening_photo_qc`), and the direct Arli callers (long memory, world captions, /testmode
  compare) through `arliai_route.complete()`.
- Model `deepseek/deepseek-v4.1-flash-1214-uncensored` (`NANOGPT_MODEL`), thinking off, dialogue params
  t=0.85 / top_p 0.92 / freq 0.25 / pres 0.15, 550–650 tokens (scene mode cap respected).
- Her reply has one fallback on the same subscription: `qwen/qwen3.8-27b-queen` (`NANOGPT_FALLBACK_MODEL`) —
  DeepSeek answers 502 now and then. Photo eyes and helpers stay on DeepSeek only.
- Subscription limits 16 at once / 60 a minute (`NANOGPT_CONCURRENCY`, `NANOGPT_RPM`): a limiter keeps us under
  both; her reply and photo reaction may take every slot, helpers leave 4 slots and 10/min free and wait ≤4 s.
- DeepSeek sometimes answered a Russian photo prompt in Chinese → one retry with «Пиши только по-русски»,
  then hieroglyphs are cut out.
- Every chat user gets the short clean prompt (`deepseek_prompt`, the Arli-route prompt) while the engine is on.
- «Остальное убери»: when NanoGPT fails nobody else answers (`LLM SILENT`, vision returns empty).
  `NANOGPT_PROD_FALLBACK=1` lets the old Arli → MiniMax → Gemini chain catch failures again.
- Spend ledger rows `provider=nanogpt` at $0 (subscription; `NANOGPT_USD_PER_M_*` if ever paid per token), so
  the daily money brake is not tripped by fake spend.
- `/testmode engine` shows NanoGPT status: ok / failures / fallback / waited / busy, slots now and per minute.
- Rollback: `/testmode engine arli` (or `minimax`) — Arli/MiniMax code is untouched.

## Live check (real key, before the PR)
- dialogue (Жанна, «соли не найдётся?»): DeepSeek 1.4 s — «Ой, милый, соль-то есть, но я сейчас в халатике —
  может, сам поднимешься, заодно и кофе выпьем? 😏»; a 502 went to Queen in 2.5 s.
- memory_extraction: valid JSON in 2.1 s. photo_reaction ×3: Russian, 1.8–3.0 s.

## Tests
- `tests/test_v311620_one_model.py` (30): engine names, key/engine gate, short prompt for everyone, every purpose
  routed (8), silent failure / empty vision / PROD_FALLBACK, dialogue fallback model, no fallback for vision and
  helpers, Chinese retry and cut, empty answer, helper slot reserve, per-minute cap, $0 spend, direct Arli callers,
  /testmode wiring, Жанна card/json/refs/voice/plots.

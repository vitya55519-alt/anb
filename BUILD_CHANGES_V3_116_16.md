# V3.116.16: dialogue engine switch — MiniMax-M4 on the compact chat prompt

Owner: «Пусть общается сейчас минимакс м4 с оф сайта».

## What changed
- **Dialogue engine** (`services/arliai_route.py`): `engine()` = `arli` (Arli first, MiniMax on overflow — as before)
  or `minimax`. With `minimax` a routed turn keeps the compact Arli-route prompt (NPC partner, roles, NPC lines,
  style anchor) but `llm_provider_service.generate_text` skips the Arli HTTP call, so the reply comes straight
  from the official MiniMax API. Turning Arli off with `/testmode prod off` would instead send MiniMax the legacy
  long prompt without those blocks.
  - env `DIALOGUE_ENGINE` (default `arli`); the owner's `/testmode engine minimax | arli | reset` (DB) beats it.
  - `/testmode` status shows «Движок диалогов: MiniMax…» when Arli is not called.
- **M4 without a DB edit** (`config.MINIMAX_DIALOGUE_PREFERRED`, `minimax_style.dialogue_model()`): when the owner
  never picked a model with `/testmode mm`, the env value is used. `MINIMAX_DIALOGUE_MODEL` stays M3, so a failed
  M4 attempt is retried on M3. An explicit `/testmode mm …` still wins; `/testmode mm reset` = the config model.
- Aux paths untouched: long memory and world captions still call Arli directly (one slot, background only).

## Production variables (service `web`)
- `DIALOGUE_ENGINE=minimax`
- `MINIMAX_DIALOGUE_PREFERRED=MiniMax-M4`

Rollback without a deploy: `/testmode engine arli` (and/or `/testmode mm m3`).

## Tests
- `tests/test_v311616_engine.py`: engine env/DB precedence, reset, unknown name refused, M4 pick from env only when
  never chosen, a routed turn on `minimax` never calls Arli and asks M4 then retries M3, `arli` engine unchanged,
  `/testmode engine` handled before the Arli key save.

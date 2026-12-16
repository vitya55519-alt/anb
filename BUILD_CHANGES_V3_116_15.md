# V3.116.15: MiniMax in the Arli manner — style anchor, anti-канцелярит, model switch, /testmode compare

Owner: «Подтянуть стиль MiniMax под ArliAI… короткие живые фразы, действия, инициатива героини, без канцеляритов.
Выжми максимум из минимакса» + «Может и новая модель минимакса будет лучше?».

## Style anchor (`services/minimax_style.py`)
- `[STYLE ANCHOR — LIVE CHAT MANNER]`: the Arli manner as rules (first-person action in the present, one concrete
  detail of her moment, playing on his words, her initiative, a hook at the end, 1–4 short sentences) + a banned
  list of stock/канцелярит phrases («Я понимаю…», «Конечно!», «Давай обсудим», «в целом», «является»…).
- 20 examples distilled from real ArliAI replies (Dark-Scarlett / DarkIdol on our own prompts), trimmed of
  Arli's weak spots (length, repeating «угадай что на мне»). Modes `talk` / `romance` / `hot`, 3 rotated per turn
  so MiniMax does not copy one line forever. Husband-nearby lines only when her status has a husband
  (`intimacy_style.TABOO_STATUSES`); no modern props inside a fantasy world. Hot examples: no emoji, «» speech.
- Inserted right before his last message, only on the MiniMax branch of `llm_provider_service.generate_text`
  (`purpose='dialogue'`), so it covers both "Arli prod off" and the Arli overflow fallback. Arli's own replies,
  duo chat, foreign-language turns, "as a girl", scene turns and task turns are untouched.
- `clean()`: cuts stock assistant sentences/openers from a MiniMax reply (lossless sentence split, ends also at an
  emoji run; never touches a line with a `[...]` tag; never returns empty).
- `chat_service` passes the turn's mode through a ContextVar (`set_turn`), per update task, no leaks.

## MiniMax models (`/testmode mm`)
- DB setting `minimax_dialogue_model` (no deploy): `MiniMax-M3` (config default), `MiniMax-M4`,
  `MiniMax-M4-Highspeed`, `MiniMax-M3.1-Flash`, `DeepSeek-Flash`; aliases m3/m4/m4hs/flash/deepseek; `reset`.
- Each model gets only the fields it takes: thinking off for M3 / DeepSeek-Flash; `reasoning_effort` for
  M4 / M4-Highspeed / M3.1-Flash (+reasoning headroom); no `top_p` / `frequency_penalty` for M4 / DeepSeek-Flash.
- A failed pick never kills the turn: the retry goes to the config model (M3).
- Background calls (life events, memory, etc.) keep their model.

## /testmode
- `/testmode mm [name|reset]` — show / switch the dialogue model.
- `/testmode style` — style anchor on/off (DB setting `minimax_style`, on by default).
- `/testmode compare` — the owner's last real dialogue prompt (kept in memory 3 h) through M3 without the anchor
  (production before), M3 / M4 / M3.1-Flash / DeepSeek-Flash with it, in parallel, + Arli for reference; each with
  seconds, tokens, thinking tokens, ≈$ cost. `llm_provider_service.minimax_probe` = one bare call, no fallback.

## Tests
- `tests/test_v311615_minimax_style.py`.

# V3.116.70 — «доделывай перевод»: тексты сервера на языке приложения

Owner: «доделывай перевод» (after «пока без аниме … по мирам я думаю все»).

## Problem
The Mini App chrome already spoke 8 languages (V3.116.57+), but everything the **server** sends — heroine cards
(name, bio, hook), worlds (places, chapters, forks, endings, album, risk cards), wardrobe, scenes, photo builder,
missions, achievements, stories, storylines, the constructor, partner FAQ… — came in Russian (some in English).
A crawl of the app API as an English user found Russian in 25 endpoints (≈1 600 strings); es/it/fr/zh/ja/bn users
got the same Russian.

## What changed
* **The app says its language.** `webapp/index.html` wraps `fetch`: every `/webapp/api/…` call carries
  `X-App-Lang: <LANG>` (the language picked in Settings, else Telegram's).
* **`services/content_i18n.py`** (new):
  * `REQ_LANG`/`REQ_USER` context for the request (and everything it starts); `content_lang()` → `'ru'` for a
    Russian app, `'en'` for every other language — so handlers that know RU+EN pick English as the base.
  * `translate_payload()` walks the JSON and translates display strings only (ids, urls, codes, prompts, chat
    lines, the user's own texts are left alone): exact text → without its leading emoji → numbers as `#` →
    «A · B · C» part by part → templates with `{her}` / `⟦{r1}⟧`.
  * Shipped dictionaries **`data/i18n/{en,es,it,fr,zh,ja,bn}.json`** — pre-translated with the prod NanoGPT
    model from a harvest of every heroine (81 cards × 20 endpoints), every story world (fork / crisis / ending
    states) and the story specs (1 704 ru↔en twins). Placeholders, `⟦…⟧`, `#` and emoji checked on every entry.
  * Runtime fallback: a text nobody translated yet goes out as it is once, then a background job translates it
    (NanoGPT, purpose `i18n`, helper slots only, ≤360 calls/h, JSON-checked) into the new
    `content_translations` table — the next open is translated. Custom (user-made) heroines get translated this way.
* **`main.py`**: middleware `_webapp_i18n` (innermost, before gzip) — sets the language for the request and
  translates the JSON of the display endpoints (`characters`, `world*`, `life`, `wardrobe*`, `photo-builder`,
  `photo/scenes`, `story*`, `storylines`, `missions`, `achievements`, `trophies`, `gifts`, `shop`, `constructor/options`,
  `partner`, `marital/*`, `body/*`, `me`, `chats`…). Not touched: chat history and replies, the user's edit forms
  (`creator/*`, memory), Russian users, an old cached app without the header.
  `_world_lang`, the plot / risk / story language and the call greeting follow the app language.
* **`services/ui_lang.py`**: `user_lang()` / `full_user_lang()` follow the app's language inside that same user's
  request (a push to somebody else keeps his own).

* **The app's own Russian lines** (V3.116.70 b): 215 places in `webapp/index.html` that showed a Russian literal
  to every language (mood sheet, level sheet, photo builder steps, toasts, hints) now go through `R('…')` —
  179 text fragments embedded for 7 languages (`RUK`/`RUV`, same pattern as `TXK`/`TXV`); Russian app unchanged.
* **Her mood and the mode line**: the chat header mood («спокойна» → «tranquila» / «平静» / «穏やか» / «শান্ত»), the
  mood-change notice and «режим изменён · …» come in the app language (`content_i18n.tr()`; gendered languages take
  the Russian source so she stays feminine). `chat/level` and `backpack/count` added to the translated endpoints;
  the "arrived" banner name and the gift-note title come from the already-translated cards/gifts.
* **Script guard**: a model answer in a neighbour's script is dropped (Chinese inside Japanese, Hangul/Chinese words
  inside Bengali, CJK inside Latin languages) — both for the shipped dictionaries and the runtime translator; the
  text stays English until a clean answer comes. Dictionaries: ~7 900 entries per language.

## Not in this build
* Bot (Telegram chat) messages stay RU/EN as before; the heroine already answers in his language (lang_guard).
* Anime — as asked («пока без аниме»).

## Tests
`tests/test_v311670_i18n.py` — dictionaries (size, placeholders, no Cyrillic), every story world and every
storefront heroine covered in all languages, payload walk, lookup rules, LLM answer validation, background cache,
middleware paths, handler language, client header, client `R()` fragments in every language, her mood label /
mode line per language, neighbour-script guard. Static tests that pinned a Russian literal now pin its `R('…')`
form (mood modal, backpack labels, persuade toast, hot-pose steps).

Full suite: 40 failed = the 34 known on `main` + 6 static literal checks → updated; nothing else new.

QA (local copy of the app with the real backend, es / zh / ja / bn): catalog, chat header, mode line, story fork
card, bottom bar — no Russian and no foreign script left; chat history stays as written (by design).

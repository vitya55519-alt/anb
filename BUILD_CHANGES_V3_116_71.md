# V3.116.71 — «пока скрой от всех аниме»

Owner: «пока скрой от всех аниме».

## What changed
* **New setting `ANIME_TAB`** (`config.py`): `admin` (default) — only the admins see the «🌸 Аниме» tab;
  `all` — everyone (as before); `off` — nobody. Nothing is deleted: the drawn cards, the hourly backfill and the
  admin commands (`/anime_try`, `/anime_model`, `/anime_build`) keep working, so the tab can come back with one variable.
* **Hidden means hidden everywhere** (`services/anime_art.visible()`):
  * the heroine list sends no anime cards to a user who can't see the tab → the client hides the tab button
    (it is hidden in the HTML until the list says otherwise, so it never flashes);
  * `POST /webapp/api/anime_mode` refuses to switch it on (`403 hidden`);
  * a user who had opened a heroine from the tab earlier gets her usual photos again (`is_on` / `on_ids` are off
    for him); his choice stays in the table and comes back if the tab is shown again.
* Not touched: the «Аниме» style tile in «Картинки» (the old picture studio) and anime custom heroines from the
  constructor — they are not the tab.

## Tests
`tests/test_v311671_anime_hidden.py` — default `admin`, the three modes, photos back to usual for a hidden user,
no anime cards in his list (admin still has them), the API refusal and the client hiding the button.
`tests/test_v311661_anime_tab.py` runs with the tab open (`ANIME_TAB=all`).

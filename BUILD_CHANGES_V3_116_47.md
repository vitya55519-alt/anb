# V3.116.47: 👁 Риск разоблачения и кризис 100% в «Новом Свете»

Owner ТЗ, release ② of the world-story plan (after ① «📖 Память», V3.116.46). In «Новый Свет» a thin thread under
the world bar shows how close they are to being caught. At 60 % a short fork opens (once a chapter). At 100 % the
crisis card «Вас почти поймали!» offers three exits. Every exit lands in «📖 Память», and her next reply reacts to it.
The other five story worlds follow in ④; this PR touches only «Новый Свет».

## 👁 The thread
- The state lives in the run's world config (`custom_config_json['risk']`), so a new pick of the world starts at 10 %.
- **Who can catch them:** the side character of the current place. Examples: the commandant in the Havana tavern,
  the boatswain on deck, the captain at his cabin, the marquis in the French mansion. Every place has its own fork
  question, two fork exits and a crisis question.
- **How the thread moves** with each of his messages:
  - each place has its own pace (`PLACE_HEAT`): the tavern and the hacienda are crowded, the cabin is quiet, and
    nobody comes to the wild lagoon;
  - closeness (a kiss, a hug, undressing…) moves it twice as fast;
  - caution words («тише», «погаси свечу», «спрячься», «запри дверь»…) bring it down;
  - an empty shore lets the tension melt away;
  - 🛡 quiet turns hold it still.
- **Levels:** Тихо < 30, Настороженно < 60, На грани < 90, Сейчас зайдут < 100, Разоблачение at 100.
  Each level has its own colour (green / amber / orange / red).

## 🎯 The fork at 60 % (once a chapter)
- Two exits, written for the place:
  - a free one (e.g. «🤫 Погасить свечу»): risk −15;
  - a paid one, **20 🍑** (e.g. «🪙 Отвлечь трактирщика»): risk −30 and 🛡 2 quiet turns.

## 🚨 The crisis at 100 %
- The card «Вас почти поймали!» shows the place's question (e.g. «Комендант на пороге. Что делаешь?») and three exits:
  - 🤫 Спрятаться и замереть: risk → 35 %;
  - 🪙 Откупиться / отвлечь, **25 🍑**: risk → 20 % and 🛡 3 quiet turns;
  - 🔥 Рискнуть и остаться: risk → 55 %, a razor's edge.
- The Mini App input is locked until he picks an exit: the placeholder and the toast read «🚨 Сначала выбери выход» (the toast says «🚨 Сначала выбери, как выкрутиться»).
- The bot chat has no buttons, so a card left open for 3 messages resolves itself: the crisis → «спрятались», and
  the fork is dropped.
- **Peaches:**
  - bonus peaches are spent first, then bought ones (`spend_peaches`, one atomic UPDATE);
  - with too few: the toast «Нужно 25 🍑, у тебя 12», the top-up opens, and the card stays;
  - the owner's admin ids play free;
  - a double tap never pays twice: the card is claimed under a row lock, so the second tap gets «busy» / «gone»;
  - prices can be changed in the env: `WORLD_RISK_FORK_PEACHES`, `WORLD_RISK_BRIBE_PEACHES` (new peach unit).

## After his exit
- The card stays in the chat as a record: the picked exit gets ✓ and the others are dimmed. System lines follow:
  «🪙 −20 🍑 · 🛡 2 хода под защитой» and «📖 В памяти: «…»».
- His exit is sent to her as his message. Her reply gets a one-time «JUST HAPPENED: …» line, so she reacts to the
  close call in her own words. The thread holds still on that turn.
- **📖 Память:**
  - a pinned line is written: 🚨 crisis, 🪙 bribe (a paid exit) or 🎯 choice (a free fork exit), with the place;
  - the threat joins «Персонажи» with the status «Подозревает»; his suspicion only grows, and a paid exit adds a
    bribe.

## 🧠 What she reads
- `world_risk.prompt_line` sits in the world block right after the «Новый Свет» lore. It names the risk %, who could
  see them and where he is right now (`NPC_WHERE`), plus guidance for the level:
  - calm: a light hint at most;
  - alert: glances at the door and one sound cue in brackets;
  - on the edge: steps or voices, she whispers and hurries;
  - critical: steps right at the door, she freezes and still stays with him;
  - crisis: she freezes and waits for his choice.
- It also names the 🛡 quiet turns and the «JUST HAPPENED» note.
- The line always ends with: being seen is a thrill and a close call, never a punishment, and everything stays
  their free choice.
- `chat_service` moves the thread before it builds the world block, so the reply already hears the steps.

## 📱 Mini App (noir-gold)
- **«👁 72%» chip** in the world bar, in the level colour. It shows a «+18%» flash after her reply and «· 🛡2» while
  a shield lasts. The 2 px thread under the bar has the same colour and glow.
- **Tap on 👁** opens a tip card: Риск разоблачения · level · %, 👁 Угроза, Подозревает тебя (from «📖 Персонажи»),
  Где вы, Место (людно / есть глаза / тихо / никого), 🛡 Защита, and a one-line explanation.
- **Fork / crisis card** docks above the input. The crisis card is dark red with a pulse; prices are shown as
  «20 🍑», or «бесплатно» for free exits.
- API: `GET /webapp/api/world/risk?character_id=` returns the view (`{on: false}` in other worlds).
  `POST {character_id, card_id, option}` makes the exit and answers 200 / 402 (peaches) / 409 (gone / busy) /
  400 (bad option).

## Safety
- All characters are adults, and everything is by choice.
- Being seen is a thrill, never a punishment, a threat or force.
- A bribe is a coin for a distraction, not blackmail.
- A test checks every threat text against these words.

## Tests
- `tests/test_v311647_world_risk.py` (17 tests) covers:
  - the thread's pace, caution, shield, levels;
  - the fork once a chapter, the crisis at 100, the auto-resolve after 3 messages;
  - free / paid / not enough / double tap / admin free;
  - memory lines and the NPC;
  - the prompt line and block, the `chat_service` order;
  - the API flow and status codes;
  - Mini App statics.
- `test_v311644_mode_life`: the `lifeApply(null); return; }` pin is kept (`riskApply(null)` goes before it).

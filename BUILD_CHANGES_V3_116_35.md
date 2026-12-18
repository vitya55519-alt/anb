# V3.116.35 — эмоции, клиника +3, одна фигура, спорткостюм, характер «🧲 Все к ней пристают»

Owner asks (18.12): «эмоция с губами одна и та же — эмоций больше; операция увеличение губ попы груди не +1, а +3;
фото фигуры прыгает», «этот дом убери» (screenshot: pink velour zip suit, one leg in joggers, the other thigh bare,
kitchen stool, offended mood with a smile), «характер общения: все пристают/лапают, она терпит или отталкивает, потом
рассказывает».

## Emotions (services/mood_visual.py + callers)
- MOOD_VISUAL_MODIFIERS keep only pose/body per mood; the face comes from `FACES[mood]` (6–8 different faces each:
  open laugh, closed-lip smirk, tongue tip, lip bite, pout, air kiss, gasp, smoulder…) via `face(mood, rng)`.
- `layer(mood, kind, face_text=None)`, `face_base`, `face_only`, `photo_line(face_text=)`.
- One face per prompt: when the builder/scene head already has a pose or the EXPRESSION line exists, the mood line
  carries no face (`photo_service`, `private_photo_service` POSE AND EMOTION).
- `mood_pose(pose, mood)`: sulky moods (offended/angry) drop smile/grin/laugh/wink/playful parts from the pose —
  no more «обиделась» with a soft smile. Used in `wardrobe180.prompt_head` and `photo_builder`.
- POV faces come from the same pools.

## Clinic +3 (services/body_fx.py)
- `CAP = 4`; STEP_EN/STEP_RU levels 1–4 for bust/butt/waist/lips; clinic_lips/bust/butt give +3.
- Cup bump goes up to J; the chat line names the real step.

## «Фигура прыгает»
- Root cause: Жанна's passport says «F-cup» (hyphen) — `_unlock` only bumped «F cup», and «Russian size 6» stayed,
  so one prompt said F and I at once. `_CUP_RE` now takes «F-cup»/«F cup», `_RU_SIZE_RE` bumps the Russian size.
- `body_fx.ensure(tid, cid)` (+ `_ACTIVE` ContextVar): loads her figure once per request on paths that skipped
  `my_world.activate` — `photo_service.generate_photo_set`, live situations, bot «Наедине» menu + cosplay, blur
  unlock, the picture studio.

## «Дом» / outfit glitch
- base_29 «👟 Спортивный костюм» is a black sporty track suit with white stripes (was pink velour = homewear).
- `photo_builder.legs_clause`: full-length bottoms → «LEGS: both of her legs are fully covered … dressed exactly
  alike» (positive wording only: «from the waist» triggers the waist-up crop, «bare» gets scrubbed). In builder and
  scene heads.
- `seedream_prompt.finalize` drops the pool POSE NOTE (e.g. «sitting on the floor against a sofa») when a builder or
  scene frame sets the pose.
- SPICY_FIGURE_LOCK: «her outfit and her pose never change her body» (no more «the revealing outfit»).

## Chat style «🧲 Все к ней пристают» (services/char_voice.py)
- First in the dirty list of 🎭 Роль. Everyone hits on her; she decides: lets a cute one go a little, slaps a pushy
  one's hands; then tells HIM every story in detail to tease / make him jealous. «Против её воли — никогда».
  Romance: teasing + jealousy; «Без цензуры»: detailed, dirty, with мат.
- personality_engine VOICE_ARCH sassy, role_voice VOICE_FAMILY playful.

## Tests
- New `tests/test_v311635_emotions_body.py`; updated v311618, v4080 (78 voices), v311625, v311628 (RU size follows),
  v311630, v4140, v3728, v31169.

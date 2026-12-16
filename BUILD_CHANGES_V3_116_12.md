# V3.116.12: photo of the current chat scene (dynamic POV + anti-repeat)

- `services/scene_photo.py` (new): `build_dynamic_scene_image_prompt` — last 3 messages + `active_scene_state`
  + world place background + outfit + mood → POV pose tags (map: на коленях/минет, сверху, сзади/на четвереньках,
  лёжа; otherwise a ≤25-word LLM extractor, purpose `scene_pose`). «Без цензуры 18+» → nude tags unless the scene
  names a garment («задрала платье» → lifted dress…); «Романтика» keeps the outfit. Negative without a second person.
- Anti-repeat: every scene/POV frame gets `SCENE_SEED = random.randint(1, 2_147_483_647)`;
  fal Seedream payload gets `seed`; SpicyAPI idempotency key includes the seed (new task per take), the `seed`
  field itself is sent only with env `SPICYAPI_SEND_SEED=1` (not in the documented schema, unknown field = 400).
  Cache (`cache_get`) and stockpiles (`pool_get`, chat free pool) are skipped for such frames.
- Auto-trigger: in «Без цензуры 18+» «покажи / скинь фото / хочу увидеть / сфоткай / покажи как ты это делаешь»
  becomes a POV frame of this scene. Nude stays behind the private 18+ gate.
- `pov_photo.build_pov_image_prompt(scene=…)` uses the scene pose/body/place instead of the static template.
- Tests: `tests/test_v311612_scene_photo.py`.

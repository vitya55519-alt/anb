# V3.116.13: audit fixes

- `services/interrupt_service.status_group`: the marital status was read with the Telegram id as
  `user_character_relationships.user_id` (an internal id). On Postgres every chat turn of a user with a
  Telegram id above 2^31 logged `integer out of range`, and for smaller ids it could read another user's row.
  Now it joins `users` on `telegram_id`.
- `main.py handle_card_photo`: undefined `ROOT` (admin photo upload to a character card crashed) → repo path.
- `main.py _schedule_sleep_hook_push`: undefined `datetime` made the 10-minute push silently never fire → `dt.datetime`.
- Tests: `tests/test_v311613_audit_fixes.py`.

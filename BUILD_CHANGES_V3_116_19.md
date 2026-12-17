# V3.116.19: Qwen queue — the other users wait for Qwen instead of falling to MiniMax

Owner: «если квин обрабатывает один запрос, а как остальные? через арли один запрос только».

## How it was
- Arli Core / Plus run one request at a time (`ARLIAI_CONCURRENCY=1`). A second user who wrote while Qwen
  was answering waited 3.5 s and then got MiniMax M4 (dry, 9–18 s) — slower than just waiting for Qwen (~8 s).
- 16.12, 23:00–00:00 MSK peak: 27 replies by Qwen, 5 to MiniMax (2 queue, 3 Arli 15 s timeouts).

## Now (`services/arliai_route.py`)
- `expected_wait()`: replies in flight finish at about the running average Qwen time (starts at 9 s, follows
  the real replies), every queued turn takes the earliest slot for one more reply.
- A turn waits for Qwen while the expected wait is ≤ `ARLIAI_MAX_WAIT` (12 s): one reply ahead → Qwen.
  Longer (two or more ahead) → MiniMax at once, without the useless 3.5 s.
- `ARLIAI_CONCURRENCY` follows the Arli plan: Pro (2 parallel, high priority) → 2, Max (6) → 6.
- `/testmode` status shows today's numbers: Qwen replies (how many waited), overflow (queue / error-timeout),
  the average Qwen time. Log line `Arli AI slot after N s in the queue`.

## Tests
- `tests/test_v311619_qwen_queue.py` (5): wait estimate (in flight, queued, 2 slots, 1 s floor, 30 s cap), the
  second turn waits and gets Qwen, a long queue overflows at once, an error frees the slot and is counted,
  the owner's status line.

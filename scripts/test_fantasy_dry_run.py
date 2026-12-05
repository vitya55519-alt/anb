"""Dry run of the «Фантазия» converter on 10 real requests through the real MiniMax (no image generation).

Run where MINIMAX_API_KEY is set (Railway shell):  python scripts/test_fantasy_dry_run.py
Prints raw -> final_prompt | neg | nsfw, or REJECTED (the app then uses the old translation)."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CASES = [
    ('в чёрном белье лежит на диване и смотрит в камеру', ''),
    ('раком на столе в чулках, смотрит через плечо', ''),
    ('голая на кухне, готовит завтрак, фартук на голое тело', ''),
    ('в мокрой белой футболке под дождём', ''),
    ('сидит на мне сверху, лицом ко мне, волосы растрепаны', ''),
    ('в корсете и с мечом на крепостной стене', 'medieval'),
    ('в рваной одежде среди разрушенных машин, с монтировкой', 'zombie'),
    ('в скафандре без шлема, на станции, смотрит в иллюминатор', 'space'),
    ('в неоновом плаще под дождём на крыше, расстёгнута', 'cyberpunk'),
    ('лежит на пляже топлес, песок на груди, закат', ''),
]


async def main():
    from services import fantasy_prompt as fp
    for raw, world in CASES:
        d = await fp.enhance_fantasy_prompt(raw, anchor='brunette, green eyes, curvy, large natural bust', world=world)
        if d:
            print(f"{raw} [{world or 'none'}]\n  -> {d['final_prompt']}\n  neg: {d['negative_prompt_en']} | nsfw: {d['is_explicit']}\n")
        else:
            print(f"{raw} [{world or 'none'}]\n  -> REJECTED (old translation route)\n")


if __name__ == '__main__':
    asyncio.run(main())

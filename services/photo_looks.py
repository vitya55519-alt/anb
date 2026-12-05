"""«Какое фото?» — extra looks (adult fictional characters, consensual boudoir/fashion).

Each look rides on an existing base scene so every gate (level, Premium,
adult confirmation, price) stays exactly the same: regular looks use 'outfit',
private looks use 'lingerie'. `prompt` is the English Seedream text; names are
shown in the app. The look overrides the base scene's outfit and place.
"""
import contextvars

LOOK_CTX: contextvars.ContextVar = contextvars.ContextVar('photo_look', default=None)

LOOKS = [
    {'id': 'bikini', 'group': 'fashion', 'ru': '👙 На пляже в бикини', 'en': '👙 Beach Bikini',
     'prompt': 'wearing tiny revealing bikini on a sunny beach, glowing tanned skin'},
    {'id': 'workout', 'group': 'fashion', 'ru': '🏋️‍♀️ После тренировки', 'en': '🏋️‍♀️ Post-Workout',
     'prompt': 'in tight gym crop top and leggings, light sweat glow, gym mirror'},
    {'id': 'incar', 'group': 'fashion', 'ru': '🚗 В машине', 'en': '🚗 In the Car',
     'prompt': 'sitting in the front seat of a luxury car, wearing tight outfit, teasing glance'},
    {'id': 'wokeup', 'group': 'fashion', 'ru': '🛏 Только проснулась', 'en': '🛏 Just Woke Up',
     'prompt': 'lying in messy white bedsheets in the morning, oversized unbuttoned shirt, sleepy sexy smile'},
    {'id': 'eveningdress', 'group': 'fashion', 'ru': '👗 Вечернее платье', 'en': '👗 Evening Dress',
     'prompt': 'tight revealing evening dress with deep slit and cleavage, luxury restaurant or hotel lobby'},
    {'id': 'behind', 'group': 'private', 'ru': '🍑 Вид сзади', 'en': '🍑 From Behind',
     'prompt': 'posing from behind looking over shoulder, arching back, wearing sheer thong or lace panties'},
    {'id': 'corset', 'group': 'private', 'ru': '🎀 Корсет и чулки', 'en': '🎀 Corset & Stockings',
     'prompt': 'wearing satin lace-up corset, garter belt and thigh-high stockings, seductive pose on bed'},
    {'id': 'wettee', 'group': 'private', 'ru': '💦 Мокрая майка', 'en': '💦 Wet T-Shirt',
     'prompt': 'wearing thin wet white t-shirt clinging to body, no bra, shower or pool background'},
    {'id': 'toplesstease', 'group': 'private', 'ru': '🔥 Топлес-тизер', 'en': '🔥 Topless Tease',
     'prompt': 'lifting up her top, covering bare breasts playfully with her hands or hair, intense eye contact'},
    {'id': 'showernude', 'group': 'private', 'ru': '🚿 В душе (18+)', 'en': '🚿 In the Shower (18+)',
     'prompt': 'topless silhouette behind steamy glass shower, water droplets running down body, artistic sensual lighting'},
]
BASE_SCENE = {'fashion': 'outfit', 'private': 'lingerie'}
_BY_ID = {x['id']: x for x in LOOKS}


def get_look(look_id: str):
    return _BY_ID.get(str(look_id or ''))


def catalog(lang: str = 'ru') -> list:
    key = 'en' if lang == 'en' else 'ru'
    return [{'id': x['id'], 'group': x['group'], 'name': x[key], 'base': BASE_SCENE[x['group']]} for x in LOOKS]

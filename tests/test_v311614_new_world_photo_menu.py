"""V3.116.14: «🌎 Новый Свет» has its own «Какое фото?» places, no «🏠 Дом» tab inside a world, no watch in era frames."""
import re
from pathlib import Path

from services import my_world_wear, new_world

HTML = Path(__file__).resolve().parents[1].joinpath('webapp', 'index.html').read_text(encoding='utf-8')
MODERN = re.compile(r'машин|бикини|трениров|\b(?:car|bikini|gym|office)\b')


def test_new_world_has_its_own_photo_scenes():
    sc = my_world_wear.scene_items({'world_id': new_world.WORLD_ID}, 'ru')
    assert len(sc) >= 8
    assert sum(1 for s in sc if s['private']) >= 3 and sum(1 for s in sc if not s['private']) >= 3
    assert all(s['name'].endswith('(18+)') == s['private'] for s in sc)
    text = ' '.join(s['name'].lower() + ' ' + s['prompt'].lower() for s in sc)
    assert not MODERN.search(text)
    assert 'havana' in text and 'galleon' in text
    en = my_world_wear.scene_items({'world_id': new_world.WORLD_ID}, 'en')
    assert en[0]['name'] == 'In a Havana tavern'


def test_watch_phrases_are_scrubbed_in_worlds():
    t = ('JEWELLERY AND ACCESSORIES: a thin gold ring on her finger, an elegant watch, pearl earrings. '
         'Earrings at the ears, the watch or bracelet on a wrist\n'
         'a slim silver watch with a leather strap, a thin gold bracelet\nan elegant gold wristwatch, a smartwatch')
    out = my_world_wear.scrub_modern(t).lower()
    assert 'watch' not in out
    assert 'gold ring' in out and 'pearl earrings' in out and 'thin gold bracelet' in out
    assert 'the bracelet on a wrist' in out
    # the verb stays
    assert 'to watch him' in my_world_wear.scrub_modern('she likes to watch him')
    assert 'smartwatch' in new_world.NEGATIVE and 'watch,' in new_world.NEGATIVE


def test_home_tab_hidden_inside_a_world():
    i = HTML.index('function renderWardrobe() {')
    body = HTML[i:i + 600]
    assert "_rt.style.display = worldOn() ? 'none' : ''" in body
    assert "if (worldOn() && WD_TAB === 'room') WD_TAB = 'wear';" in body
    assert body.index("WD_TAB = 'wear'") < body.index('renderHome()')


def test_pov_frame_is_not_a_selfie():
    from services import pov_photo
    base = ('NO BEDDING: no pillow anywhere; her hands are busy with a cup, her bag or rest on the table.\n'
            'POSE AND EMOTION (mood): leaning toward camera\n'
            'HANDS: both hands are fully inside the frame; when one arm is raised, leave space')
    out = pov_photo.build_pov_image_prompt(base, world_place='x')
    assert 'NOT a selfie' in out and 'neither arm reaches toward the camera' in out
    assert 'hands are busy' not in out and 'POSE AND EMOTION' not in out and 'one arm is raised' not in out
    assert 'selfie arm' in pov_photo.POV_NEGATIVE and 'three hands' in pov_photo.POV_NEGATIVE


def test_live_photo_costs_200_and_is_off_inside_a_world(monkeypatch):
    from config import LIVE_SITUATION_PEACH_COST
    from services import live_situation_service as lss, my_world
    assert LIVE_SITUATION_PEACH_COST == 200 and lss.price() == 200
    monkeypatch.setattr(my_world, 'get_world', lambda *a, **k: {'world_id': new_world.WORLD_ID})
    assert lss.can_fire(1, 'dilara_01', 'evening') is False
    assert lss.directive_for(1, 'dilara_01') == ''

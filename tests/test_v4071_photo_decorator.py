"""V3.107.1: the app-ping decorator sat on _romance_restricted_photo — every chat photo request crashed."""
import pathlib
from services.photo_service import parse_photo_request

MAIN = pathlib.Path(__file__).resolve().parents[1].joinpath('main.py').read_text(encoding='utf-8')


def test_decorator_wraps_the_chat_turn_not_the_photo_check():
    assert '@_pings_app_reply\ndef _romance_restricted_photo' not in MAIN
    assert '@_pings_app_reply\nasync def _webapp_chat_turn(' in MAIN


def test_romance_check_is_plain_bool():
    import main
    assert main._romance_restricted_photo(1, 'snezhana_01', 'покажи фото') in (True, False)


def test_cave_is_a_place():
    r = parse_photo_request('Покажи фото где ты в пещере')
    assert r and 'cave' in r.location

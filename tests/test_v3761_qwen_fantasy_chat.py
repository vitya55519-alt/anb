import pathlib

MAIN = (pathlib.Path(__file__).resolve().parent.parent / 'main.py').read_text()


def test_fantasy_photo_tries_qwen_then_seedream():
    i = MAIN.index('_q = await _qwen_scene_photo(telegram_id, character_id,\n                                             await fantasy_service.translate_prompt(text, character_id), frame_name)')
    j = MAIN.index("_webapp_media_hot(telegram_id, character_id, 'fetish:custom',\n                                                              theme_text=text, wish=True)", i)
    assert i < j and "_HOT_MEDIA_HINT[telegram_id] = ('spicyapi', SPICYAPI_QWEN_EDIT_COST_USD)" in MAIN[i:j]


def test_chat_photo_by_words_tries_qwen_then_pipeline():
    i = MAIN.index('_qwen_scene_photo(telegram_id, character_id, _change_from_request(req))')
    j = MAIN.index('_webapp_pipeline_photo(telegram_id, character_id, req)', i)
    assert 0 < j - i < 400


def test_qwen_scene_helper_contract():
    h = MAIN[MAIN.index('async def _qwen_source_url'):MAIN.index('async def _webapp_api_chat_fantasy')]
    # source: picked frame (must be hers) > her newest chat photo > canonical photo; only public signed/own URLs
    assert h.index('frame_is_hers') < h.index('her_photos') < h.index('/webapp/photo/{character_id}?i=0')
    assert "prompt = ('EDIT THE REFERENCE PHOTO:" in h and 'identical face, hair colour, body' in h
    assert '_spicyapi_render(SPICYAPI_EDIT_MODEL, prompt, [src]' in h and 'return None' in h
    assert 'if not SPICYAPI_EDIT_MODEL or not change_en:' in h

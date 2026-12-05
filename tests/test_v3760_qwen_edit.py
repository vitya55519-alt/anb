import asyncio
import pathlib

import config
from services import private_photo_service as pps

MAIN = (pathlib.Path(__file__).resolve().parent.parent / 'main.py').read_text()
QWEN = 'alibaba/qwen-image-spicy-edit/edit'


def _run(model, refs, monkeypatch):
    sent = {}

    async def fake_call(method, path, **kw):
        if method == 'POST':
            sent['body'] = kw['json']
            return {'taskId': 't1'}
        return {'state': 'failed', 'errorMessage': 'x'}
    monkeypatch.setattr(pps, '_spicyapi_call', fake_call)
    monkeypatch.setattr(pps, 'SPICYAPI_KEY', 'k')
    monkeypatch.setattr(pps, '_free_source_blocked', lambda: False)
    asyncio.run(pps._spicyapi_render_once(model, 'EDIT THE REFERENCE PHOTO, keep everything.\ncompletely nude', refs, scene='undress'))
    return sent.get('body')


def test_qwen_payload_has_only_documented_fields(monkeypatch):
    body = _run(QWEN, ['https://x/y.jpg', 'https://x/face.jpg'], monkeypatch)
    assert body['model'] == QWEN
    assert set(body['input']) == {'prompt', 'image_url'} and body['input']['image_url'] == 'https://x/y.jpg'


def test_qwen_without_source_image_sends_nothing(monkeypatch):
    assert _run(QWEN, None, monkeypatch) is None


def test_seedream_payload_unchanged(monkeypatch):
    body = _run('bytedance/seedream-5.5/edit', ['https://x/y.jpg'], monkeypatch)
    assert body['input']['image_urls'] == ['https://x/y.jpg'] and 'aspect_ratio' in body['input']


def test_undress_tries_qwen_then_falls_back_to_seedream():
    assert config.SPICYAPI_EDIT_MODEL == QWEN or config.SPICYAPI_EDIT_MODEL == ''
    i = MAIN.index('_spicyapi_render(SPICYAPI_EDIT_MODEL, prompt, refs[:1]')
    j = MAIN.index("_spicyapi_render(SPICYAPI_IMAGE_MODEL, prompt, refs, scene='undress'")
    assert i < j and 'if SPICYAPI_EDIT_MODEL:' in MAIN
    assert pps._is_qwen_edit(QWEN) and not pps._is_qwen_edit('bytedance/seedream-5.5/edit')
    assert config.SPICYAPI_QWEN_EDIT_COST_USD == 0.038

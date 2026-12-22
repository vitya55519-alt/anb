"""V3.116.70 (owner: «доделывай перевод»): the server's own texts in the app language.

The Mini App chrome already spoke eight languages, but heroine cards, worlds, plots, wardrobe, scenes, missions and
the constructor came from the server in Russian (some in English) — a Madrid or Tokyo user read Russian bios.
Now the app sends X-App-Lang, handlers pick English for every non-Russian language, and a middleware translates the
display JSON into es/it/fr/zh/ja/bn (and Russian leftovers into English) from data/i18n + a runtime cache."""
import asyncio
import json
import re
import uuid
from pathlib import Path

from aiohttp import web
from aiohttp.test_utils import make_mocked_request

import main
from services import character_card_service as ccs
from services import content_i18n as ci
from services import story_worlds as sw
from services import ui_lang

HTML = Path('webapp/index.html').read_text(encoding='utf-8')
MAIN = Path('main.py').read_text(encoding='utf-8')
CY = re.compile('[А-Яа-яЁё]')
LANGS = ('en', 'es', 'it', 'fr', 'zh', 'ja', 'bn')
SIX = LANGS[1:]


def _dict(lang):
    return json.loads(Path(f'data/i18n/{lang}.json').read_text(encoding='utf-8'))


def _visible_cards():
    return [(cid, c) for cid, c in ccs.DEFAULT_CARDS.items()
            if c.get('status') in ('active', 'premium') and c.get('short_bio')]


def test_dictionaries_ship_for_every_language_and_keep_placeholders():
    for lang in LANGS:
        d = _dict(lang)
        assert len(d) > (2500 if lang == 'en' else 5000), (lang, len(d))
        bad = [k for k, v in d.items() if not ci.valid(k, v, lang)]
        assert not bad, (lang, bad[:3])
        assert not any(CY.search(v) for v in d.values()), lang


def test_every_story_world_reads_in_all_six_languages():
    for lang in SIX:
        for wid in sw.IDS:
            sp = sw.get(wid)
            texts = [sp.name[1]]
            for node in sp.nodes.values():
                texts.append(node['q'][1])
                texts += [o[2] for o in node['opts']] + [o[9] for o in node['opts']]
            for e in sp.endings.values():
                texts += [e[2], e[4], e[7], e[9]]
            missing = [t for t in texts if ci.lookup(t, lang) is None]
            assert not missing, (lang, wid, missing[:3])


def test_heroine_cards_are_translated_for_everyone_but_russians():
    cards = _visible_cards()
    assert len(cards) > 20
    for lang in LANGS:
        for cid, c in cards:
            for text in (c['display_name'], c['short_bio'], ccs.SCENARIO_HOOKS.get(cid) or ''):
                if not text or (lang == 'en' and not CY.search(text)):
                    continue
                got = ci.lookup(text, lang)
                assert got is not None and not CY.search(got), (lang, cid, text[:40])


def test_payload_walk_translates_display_text_and_leaves_ids_urls_codes_and_prompts():
    cid, c = _visible_cards()[0]
    payload = {'ok': True, 'characters': [{'id': cid, 'name': c['display_name'], 'bio': c['short_bio'],
                                           'photo': f'/webapp/photo/{cid}?v=1', 'status': 'active',
                                           'prompt': 'на нём строгий костюм', 'last_message': 'привет 😘',
                                           'tags': [], 'path': 'rom'}]}
    for lang in SIX:
        new, misses = ci.translate_payload(payload, lang)
        card = new['characters'][0]
        assert not CY.search(card['name'] + card['bio']), lang
        assert card['id'] == cid and card['photo'] == payload['characters'][0]['photo']
        assert card['prompt'] == 'на нём строгий костюм' and card['last_message'] == 'привет 😘'
        assert card['status'] == 'active' and card['path'] == 'rom'
        assert not misses
    same, misses = ci.translate_payload(payload, 'ru')
    assert same is payload and misses == []
    assert payload['characters'][0]['name'] == c['display_name']   # the input is never changed


def test_lookup_handles_emoji_numbers_parts_and_templates(monkeypatch):
    d = {"Captain's cabin": 'Camarote del capitán', 'stay: {p}': 'nos quedamos: {p}', 'risk ↑': 'riesgo ↑',
         'Chapter #': 'Capítulo #', 'choice': 'elección', 'Боцман': 'El contramaestre',
         '{her} squeezes your hand: "Do you remember ⟦{r1}⟧?"': '{her} te aprieta la mano: «¿Recuerdas ⟦{r1}⟧?»',
         'Anna': 'Ana', '# сообщений': '# mensajes', 'we leaned over the map': 'nos inclinamos sobre el mapa'}
    monkeypatch.setitem(ci._dicts, 'xx', d)
    tpls = []
    for k, v in d.items():
        pat = ci._tpl_pattern(k)
        if pat:
            tpls.append((pat[2], pat[0], pat[1], v))
    monkeypatch.setitem(ci._tpls, 'xx', tpls)
    monkeypatch.setitem(ci._neg, 'xx', {})
    monkeypatch.setattr(ci, 'APP_LANGS', ci.APP_LANGS + ('xx',))
    assert ci.lookup("⚓ Captain's cabin", 'xx') == '⚓ Camarote del capitán'
    assert ci.lookup("stay: ⚓ Captain's cabin · risk ↑", 'xx') == 'nos quedamos: ⚓ Camarote del capitán · riesgo ↑'
    assert ci.lookup('Chapter 3 · choice', 'xx') == 'Capítulo 3 · elección'
    assert ci.lookup("Боцман · ⚓ Captain's cabin", 'xx') == 'El contramaestre · ⚓ Camarote del capitán'
    assert ci.lookup('Anna squeezes your hand: "Do you remember ⟦we leaned over the map⟧?"', 'xx') == \
        'Ana te aprieta la mano: «¿Recuerdas ⟦nos inclinamos sobre el mapa⟧?»'
    assert ci.lookup('100 сообщений', 'xx') == '100 mensajes'
    assert ci.resolve('Unknown thing · risk ↑', 'xx') == (None, ['Unknown thing'])
    assert ci.resolve('Level 7 unlocked', 'xx') == (None, ['Level # unlocked'])


def test_what_counts_as_display_text():
    assert ci.wants('Привет', 'en') and ci.wants('Привет', 'es') and not ci.wants('Привет', 'ru')
    assert not ci.wants('The Boatswain', 'en') and ci.wants('The Boatswain', 'es')
    for code in ('rom', 'new_world_colonies', 'premium_month', '/webapp/art/pr_end_rom.jpg', 'https://x.y/z', '+15 🍑', '24'):
        assert not ci.wants(code, 'es'), code


def test_the_llm_answer_is_checked_before_it_is_kept(monkeypatch):
    from services import nanogpt_route
    batch = ['{her} smiles', 'Chapter #', 'Hello', 'Bye']

    async def fake(msgs, **kw):
        assert '日本語' in msgs[0]['content']          # CJK in the prompt: complete() keeps a CJK answer
        return '```json\n["{her}は微笑む", "第#章", "Привет", ""]\n```', True, None, 'm'
    monkeypatch.setattr(nanogpt_route, 'complete', fake)
    got = asyncio.run(ci.translate_batch('ja', batch))
    assert got == {'{her} smiles': '{her}は微笑む', 'Chapter #': '第#章'}
    assert ci.parse_answer('["a"]', 2) is None and ci.parse_answer('nope', 1) is None
    assert not ci.valid('{her} smiles', 'sonríe', 'es') and not ci.valid('⟦{r1}⟧ ok', '{r1} ok', 'es')


def test_a_missing_text_is_translated_in_the_background_and_cached(monkeypatch):
    src = f'Tarjeta de prueba {uuid.uuid4().hex[:8]} · única'      # unique: a reused test DB may hold an old row
    seen = []

    async def fake_batch(lang, batch):
        seen.append((lang, list(batch)))
        return {s: s + ' (it)' for s in batch}
    monkeypatch.setattr(ci, 'translate_batch', fake_batch)
    ci._pending['it'] = {src: None}
    asyncio.run(ci._drain('it'))
    assert seen == [('it', [src])]
    assert ci.lookup(src, 'it') == src + ' (it)'
    from sqlalchemy import select
    from models.app_models import ContentTranslation
    from services.db import SessionLocal
    with SessionLocal() as s:
        row = s.scalar(select(ContentTranslation).where(ContentTranslation.lang == 'it', ContentTranslation.src == src))
    assert row is not None and row.dst == src + ' (it)'
    assert not ci.llm_enabled()     # never a real call from the test run


def _run_mw(path, lang, payload, seen=None):
    headers = {'X-App-Lang': lang} if lang else {}
    req = make_mocked_request('GET', path + '?init_data=x', headers=headers)

    async def handler(request):
        if seen is not None:
            seen.append(ci.content_lang('none'))
        return web.json_response(payload, headers={'Cache-Control': 'no-store'})
    resp = asyncio.run(main._webapp_i18n(req, handler))
    return json.loads(resp.body), resp


def test_middleware_translates_display_paths_only_and_only_for_other_languages():
    cid, c = _visible_cards()[0]
    payload = {'ok': True, 'characters': [{'id': cid, 'name': c['display_name'], 'bio': c['short_bio']}]}
    seen = []
    body, resp = _run_mw('/webapp/api/characters', 'zh', payload, seen)
    assert not CY.search(json.dumps(body, ensure_ascii=False)) and body['characters'][0]['id'] == cid
    assert resp.headers.get('Cache-Control') == 'no-store' and seen == ['en']
    body, _ = _run_mw('/webapp/api/characters', 'ru', payload, seen)
    assert body == payload and seen[-1] == 'ru'
    body, _ = _run_mw('/webapp/api/characters', '', payload, seen)
    assert body == payload and seen[-1] == 'none'          # an old cached app: nothing changes
    body, _ = _run_mw('/webapp/api/chat', 'es', {'history': [{'content': c['short_bio']}], 'name': c['display_name']})
    assert body['history'][0]['content'] == c['short_bio'] and body['name'] == c['display_name']
    for p in ('/webapp/api/world', '/webapp/api/world/plot', '/webapp/api/wardrobe2', '/webapp/api/missions',
              '/webapp/api/photo-builder', '/webapp/api/story', '/webapp/api/life'):
        assert main._i18n_path(p), p
    for p in ('/webapp/api/chat', '/webapp/api/creator/edit', '/webapp/api/characters/anna_01/memory',
              '/webapp/api/lang', '/webapp/api/comments'):
        assert not main._i18n_path(p), p


def test_handlers_pick_english_for_every_non_russian_app_language():
    tokens = ci.set_request('bn', 555001)
    try:
        assert ci.content_lang('ru') == 'en' and main._world_lang(555001) == 'en'
        assert ui_lang.user_lang(555001) == 'en'
        assert ci.content_lang('ru', 999) == 'ru'        # a push to somebody else keeps his language
    finally:
        ci.reset_request(tokens)
    tokens = ci.set_request('ru', 555001)
    try:
        assert ci.content_lang('en') == 'ru' and main._world_lang(555001) == 'ru'
    finally:
        ci.reset_request(tokens)
    assert ci.content_lang('ru') == 'ru' and ci.request_lang() == ''
    for site in ("lang = _app_content_lang('en' if (webapp_service.init_data_user(pairs).get('language_code')",):
        assert MAIN.count(site) == 3


def test_app_sends_its_language_and_the_middleware_is_innermost():
    i = HTML.index('const LANG = APP_LANGS.includes(_savedLang)')
    j = HTML.index("h.set('X-App-Lang', LANG)")
    assert i < j < i + 1500 and "indexOf('/webapp/api/')" in HTML[i:j]
    a = MAIN.index('app.middlewares.append(_webapp_gzip)')
    b = MAIN.index('app.middlewares.append(_webapp_spend_owner)')
    c = MAIN.index('app.middlewares.append(_webapp_i18n)')
    assert a < b < c


def _runs(s):
    """Text between tags, as the app's R() sees it."""
    gt, lt = s.find('>'), s.find('<')
    in_tag = gt != -1 and (lt == -1 or gt < lt)
    out = []
    for part in re.split(r'([<>])', s):
        if part == '<':
            in_tag = True
        elif part == '>':
            in_tag = False
        elif not in_tag and CY.search(part):
            out.append(part.strip())
    return out


def test_the_apps_own_russian_lines_read_in_every_language():
    # V3.116.70: mood / level sheets, photo builder, toasts… — the Russian literals every language used to see
    i = HTML.index('const RUK = ')
    keys = json.loads(HTML[i + len('const RUK = '):HTML.index(';\n', i)])
    j = HTML.index('const RUV = ')
    vals = json.loads(HTML[j + len('const RUV = '):HTML.index(';\n', j)])
    assert len(keys) > 150 and set(vals) == set(LANGS)
    for lang in LANGS:
        assert len(vals[lang]) == len(keys) and all(vals[lang]), lang
        assert not any(CY.search(v) for v in vals[lang]), lang
    wrapped = re.findall(r"\bR\('((?:[^'\\]|\\.)*)'\)", HTML)
    assert len(wrapped) > 200
    known = set(keys)
    for lit in wrapped:
        for run in _runs(lit):
            assert run in known, run
    for txt in ('Настроение и подарки', 'Закрыть', 'Скинь фото этой сцены'):
        assert txt in known
    assert 'function R(s, ...a)' in HTML and HTML.index('const RUV = ') < HTML.index('function R(s, ...a)')


def test_her_mood_label_follows_the_app_language():
    from services import mood_service
    assert set(mood_service.LABEL_EN) == set(mood_service.LABEL)
    tok = ci.set_request('en', None)
    try:
        assert mood_service._tr(mood_service.LABEL['happy'], mood_service.LABEL_EN['happy']) == 'happy to see you'
    finally:
        ci.reset_request(tok)
    tok = ci.set_request('ru', None)
    try:
        assert mood_service._tr('рада тебе', 'happy to see you') == 'рада тебе'
    finally:
        ci.reset_request(tok)
    assert mood_service._tr('рада тебе', 'happy to see you') == 'рада тебе'     # no app language: as before
    for lang in SIX:     # a one-word label is still translated when the caller says it is a display line
        got = ci.tr('спокойна', 'calm', lang)
        assert got != 'calm' and not CY.search(got), lang
    from services import explicit_mode
    assert explicit_mode.MODE_NAME_EN and ci.lookup('mode changed · ordinary mode — from her next reply in this chat', 'es')
    assert "'/webapp/api/chat/level'" in MAIN and "'/webapp/api/send-gift'" not in MAIN[MAIN.index('_I18N_EXACT'):MAIN.index('_I18N_PREFIX')]


def test_an_answer_in_a_neighbour_script_is_dropped():
    """The model sometimes answers Japanese in Chinese or drops a Hangul word into Bengali."""
    assert ci.valid('Игра, в которой она выбирает правду', 'ゲーム、彼女が真実を選ぶ', 'ja')
    assert ci.valid('Запретная зона', '立入禁止区域', 'ja')
    assert ci.valid('Характер', '性格', 'ja')
    assert not ci.valid('Игра, в которой она выбирает правду', '她选择说真话的游戏', 'ja')
    assert not ci.valid('Камила', '卡米拉', 'ja')
    assert not ci.valid('Первый день', 'প্রথম দিন 점점', 'bn')
    assert not ci.valid('Переждали в баре', 'আমরা ক্লিনিকের对面的 বারে', 'bn')
    assert not ci.valid('Первый день', 'Primer día 第', 'es')
    assert not ci.valid('Первый день', '第一天です', 'zh')
    for lang in SIX:     # and none slipped into the shipped dictionaries
        d = _dict(lang)
        bad = [k for k, v in d.items() if not ci.valid(k, v, lang)]
        assert not bad, (lang, bad[:5])

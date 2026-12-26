"""V3.116.25: «✨ Фигура» and «🎒 Рюкзак» — body items, the effects they put on her figure and the free daily
«🔦 Вылазка» inside a world.

Rules (owner, 17.12):
  * every item is sold at a FIXED price for PAID peaches only (``users.photo_credits``); bonus peaches never pay;
  * random finds are FREE only (one «🔦 Вылазка» a day per world, ~40 %, plus one guaranteed find per new chapter);
    nothing random is ever sold;
  * the figure never floats: an effect is a STEP (+1 / +2) of one body part (bust, butt, waist, lips); every step has
    one fixed English phrase, word for word, and the sum per part is capped at +4 whatever he buys (V3.116.35: a clinic operation is +3);
  * the photo prompt never names the push-up bra, the corset or the shaping shorts — it describes the RESULT on her
    body and forbids visible straps / corset / underwear lines / see-through fabric (``apply_prompt``);
  * ordinary-world underwear and the salon act only in the ordinary world; the fitness result and the clinic are her
    body and act everywhere; a world's items act only inside that world.

Kinds: ``worn`` (underwear: on while «надето»), ``temp`` (a world item, 24 h), ``course`` (7 days, then for good),
``salon`` (7 days), ``perm`` (clinic, until «вернуть как было»), ``antidote`` (free, clears the world's 24 h effects).
"""
from __future__ import annotations

import contextvars
import logging
import random
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from models.app_models import BodyEffect, BodyRaid, BodyShot, User, UserBodyItem, utcnow
from services import looks_fx
from services.db import SessionLocal

logger = logging.getLogger(__name__)

MSK = timezone(timedelta(hours=3))
PARTS = ('bust', 'butt', 'waist', 'lips')
CAP = 4                 # max step per body part, whatever he buys (V3.116.35: a clinic gives +3, worn +1 on top)
MAX_TEMP = 2            # world items active at once
TEMP_HOURS = 24
SALON_DAYS = 7
COURSE_DAYS = 7
RAID_CHANCE = 0.4
ONE_TIME_KINDS = ('worn', 'course', 'perm')

# One fixed phrase per step — the same words every photo, so the figure never floats.
# V3.116.28 (owner: «после применений эффекта нет, что больше стали»): the change is measured against the
# reference images — edit refs carry her old figure, so «fuller than usual» drew the same body.
STEP_EN = {
    'bust': {1: 'her breasts are clearly BIGGER than in the reference images — one full cup size larger, fuller, '
                'heavier and higher, with a deeper cleavage',
             2: 'her breasts are dramatically BIGGER than in the reference images — two cup sizes larger, very full, '
                'heavy, round and lifted, with a deep cleavage',
             # V3.116.35 (owner: «операция не плюс 1, а плюс 3»)
             3: 'her breasts are hugely BIGGER than in the reference images — three cup sizes larger after a breast '
                'augmentation: very large, full, heavy and round, high and firm, with a deep cleavage',
             4: 'her breasts are enormously BIGGER than in the reference images — four cup sizes larger: huge, heavy, '
                'round augmented breasts, high and firm, with a very deep cleavage'},
    # V3.116.38 (owner's reference screenshot, 20.12): 1–2 «чуть круглее», 3 (clinic) = the screenshot — a full,
    # round, high, firm «gym» bubble butt with a sharp waist-to-hip curve; 4 a little bigger, just as natural.
    # «huge / enormously» drew a cartoon; the wording stays positive (a «not inflated» pulled it back, V3.116.28).
    'butt': {1: 'her butt is a little rounder and higher than in the reference images — firmer, lifted, toned glutes',
             2: 'her butt is rounder and higher than in the reference images — firm, lifted, toned glutes and '
                'slightly curvier hips',
             3: 'her butt is clearly BIGGER than in the reference images — after a butt augmentation: a full, '
                'perfectly round, high, lifted bubble butt, firm and athletic like a fitness model\'s, with a sharp '
                'curve from her narrow waist into wide hips and full thighs; natural, real and believable',
             4: 'her butt is clearly BIGGER than in the reference images, a little bigger still than after a butt '
                'augmentation — a large, perfectly round, high, lifted bubble butt, firm and athletic, with a sharp '
                'curve from her narrow waist into wide hips and thick thighs; natural, real and believable'},
    'waist': {1: 'her waist is clearly NARROWER than in the reference images — a tighter, more defined hourglass',
              2: 'her waist is dramatically NARROWER than in the reference images — a tiny cinched waist and a strong '
                 'hourglass silhouette',
              3: 'her waist is much NARROWER than in the reference images — a very tiny cinched waist and a deep '
                 'hourglass silhouette',
              4: 'her waist is extremely NARROW compared with the reference images — a tiny wasp waist and an extreme '
                 'hourglass silhouette'},
    'lips': {1: 'her lips are clearly FULLER than in the reference images — plumper, on their natural lip line',
             2: 'her lips are dramatically FULLER than in the reference images — very full, plump lips with their natural '
                'shape and a soft gloss',
             3: 'her lips are hugely FULLER than in the reference images — after lip filler: big, plump, soft lips '
                'with a smooth natural outline',
             4: 'her lips are enormously FULLER than in the reference images — very big, plump filler lips with a '
                'smooth natural outline'},
}
STEP_RU = {
    'bust': {1: 'грудь пышнее и выше', 2: 'грудь заметно пышнее, высокая и округлая',
             3: 'грудь больше на три размера, высокая и упругая', 4: 'грудь больше на четыре размера'},
    'butt': {1: 'попа чуть круглее и выше', 2: 'попа круглее и подтянутее',
             3: 'попа как после клиники: круглая, высокая, упругая', 4: 'попа ещё чуть больше — круглая, высокая, упругая'},
    'waist': {1: 'талия тоньше', 2: 'очень тонкая талия, фигура «песочные часы»',
              3: 'осиная талия', 4: 'очень узкая осиная талия'},
    'lips': {1: 'губы пухлее', 2: 'губы заметно пухлее', 3: 'губы намного пухлее, как после филлера',
             4: 'очень пухлые губы'},
}
PART_SHORT = {'bust': 'грудь', 'butt': 'попа', 'waist': 'талия', 'lips': 'губы'}

# V3.116.28: «never inflated or exaggerated» + «balloon breasts, inflated buttocks, duck lips» in the Avoid tail
# (Seedream reads it as plain prompt text) pulled every change back to the reference body
NATURAL_LINE = ('The change must be clearly visible at first glance, on a real, believable body (not a cartoon); '
                'everything else — her face, height and skin — stays the same.')
PROPORTION_NEGATIVE = 'cartoonish proportions, plastic doll body'
CUPS = 'ABCDEFGHIJ'
# V3.116.35: «F-cup» (Жанна's passport) too — one line said F, the next I, and the figure jumped between photos
_CUP_RE = re.compile(r'\b([A-J])([- ])cup\b')
_RU_SIZE_RE = re.compile(r'\bRussian size (\d{1,2})\b')
# the identity locks that pin the OLD figure: sentence -> replacement when that part changed
_LOCK_FIX = {
    'bust': (
        ('The same size and shape as in every other photo of her: not bigger, not smaller. ', ''),
        ('Clothing, bra cut, pose, hands or camera angle never change it — no push-up or padding effect, '
         'no squeezed or enlarged look; if a reference image shows another size, ignore it. ',
         'If a reference image shows a smaller bust, ignore it and draw the bigger one. '),
        ('exactly this size in every single photo, whatever the pose, outfit or angle', 'the size the BODY CHANGE line states'),
        ('never flatten, reduce or enlarge the bust', 'never flatten or reduce the bust'),
        ('neither larger nor smaller', 'exactly as the BODY CHANGE line states'),
        ('never draw her bigger, slimmer, flatter or smaller-chested than declared', 'draw the figure the BODY CHANGE line states'),
        ('same bust size and shape, same waist width, same hip and rear proportions', 'the figure the BODY CHANGE line states'),
    ),
    'butt': (
        ('the same wow shape in every photo where her hips or butt are visible',
         'now visibly bigger and rounder than in the reference images, as the BODY CHANGE line states, wherever her hips or butt are visible'),
    ),
    'lips': (
        ('(same eyes, nose, lips, jaw, brows and skin tone)', '(same eyes, nose, jaw, brows and skin tone; only the lips are fuller)'),
    ),
}
_UNDER_NEG = {
    'bust': 'visible bra under clothing, bra straps showing, bra outline, padded bra visible',
    'waist': 'corset over the outfit, visible corset, visible shapewear, waist trainer',
    'butt': 'visible shapewear shorts, underwear lines, panty lines',
}
# Positive wording only: the prompt never names what is under the clothes (image models ignore «no …» and
# draw the noun) — the nouns live in the negatives above.
_UNDER_POS = {
    'bust': 'the top lies smoothly over her chest — one clean layer of fabric, no seams, edges or lines beneath it',
    'waist': 'the slimmer waist is her own silhouette inside the outfit — one smooth layer at the waist, nothing on top of the outfit',
    'butt': 'the fabric lies smoothly over her hips and bottom with clean, seamless lines',
}

FX_CTX: contextvars.ContextVar = contextvars.ContextVar('body_fx', default=None)
# V3.116.35: whose figure FX_CTX holds — ``ensure`` loads it on photo paths that skip ``my_world.activate``
_ACTIVE: contextvars.ContextVar = contextvars.ContextVar('body_fx_for', default=None)


def _it(iid, world, emoji, name, price, kind, fx, *, find=True, min_ch=0, extra_en='', extra_ru='', note='',
        makeup_en=''):
    return {'id': iid, 'world': world, 'emoji': emoji, 'name': name, 'price': int(price), 'kind': kind,
            'fx': dict(fx), 'find': bool(find) and kind == 'temp', 'min_ch': int(min_ch),
            'extra_en': extra_en, 'extra_ru': extra_ru, 'note': note, 'makeup_en': makeup_en}


ORDINARY = [
    _it('push_bra', '', '👙', 'Пуш-ап бра', 250, 'worn', {'bust': 1}, note='под одеждой · бретелек не видно'),
    _it('corset', '', '⏳', 'Корсет под одежду', 300, 'worn', {'waist': 1}, note='под одеждой · не видно'),
    _it('push_shorts', '', '🍑', 'Моделирующие шортики', 200, 'worn', {'butt': 1}, note='под любой одеждой · не видно'),
    _it('fitness', '', '🏋️', 'Фитнес-марафон 7 дней', 400, 'course', {'butt': 1, 'waist': 1},
        note='результат на 7-й день · навсегда'),
    # V3.116.31 (owner: «ресницы и макияж не меняются»): «long full lashes» was too weak to show and the makeup never
    # changed — now visible lash extensions and a salon makeup that replaces her MAKEUP line for 7 days
    # V3.116.42 (owner: «макияж … как клоун»): thick dark lashes + smoky shimmer + contour + glossy plump lips stacked
    # into stage makeup — now the salon look is fresh and visible, but soft and blended like a real salon job
    _it('salon', '', '💄', 'Салон: ресницы, макияж, губы', 200, 'salon', {'lips': 1},
        # owner: «ресницы надо сделать красивыми, что сделанные» — salon-done lashes, clearly visible
        extra_en=('beautiful salon-done eyelash extensions: long, full and fluffy, neatly separated, curled up and '
                  'framing her eyes, clearly visible; a light golden tan'),
        extra_ru='наращённые ресницы, салонный макияж и лёгкий загар', note='7 дней',
        makeup_en=('fresh salon makeup, soft and expertly blended: groomed brows, a warm brown haze on the lids, '
                   'beautiful long fluffy lash extensions, an even matte complexion and a sheer nude gloss on her natural lip line')),
    _it('clinic_lips', '', '💋', 'Клиника: губы', 800, 'perm', {'lips': 3}, note='её решение · навсегда, можно вернуть'),
    # V3.116.30 (owner: «Клиника грудь»)
    _it('clinic_bust', '', '🩺', 'Клиника: грудь', 1200, 'perm', {'bust': 3}, note='её решение · навсегда, можно вернуть'),
    _it('clinic_butt', '', '🏥', 'Клиника: попа', 1500, 'perm', {'butt': 3}, note='её решение · навсегда, можно вернуть'),
]

# world id -> bag, trader, antidote, raid text, 4+ items (prefix keeps ids <= 32 chars)
_W = {
    'medieval': ('md', '👝 Сумка', 'Травница Агата', 'лавка на рыночной площади', ('💧', 'Святая вода'),
                 'она сходит на рынок и в лес за травами',
                 [('venus', '🧪', 'Зелье Венеры', 200, {'bust': 1}), ('honey', '🍯', 'Медовый эликсир', 200, {'butt': 1}),
                  ('rose', '🌹', 'Настой розы', 150, {'lips': 1}), ('wasp', '🪢', 'Зелье осиной талии', 200, {'waist': 1})]),
    'dark_fantasy': ('df', '🪄 Шкатулка', 'Ведьма Морра', 'хижина на болотах', ('🌿', 'Полынь'),
                     'она обыщет руины и болота',
                     [('moon', '🌙', 'Лунное зелье', 200, {'bust': 1}), ('black', '🖤', 'Чёрный эликсир', 200, {'butt': 1}),
                      ('crimson', '💋', 'Багровая помада', 150, {'lips': 1}), ('candle', '🕯', 'Свеча песочных часов', 250, {'waist': 1})]),
    # V3.116.42: the two admin-only worlds
    'goblins': ('gb', '👝 Поясная сумка', 'Шаман Урзаг', 'хижина шамана в лагере клана', ('🌿', 'Отвар полыни'),
                'она пройдётся по лагерю и лесу',
                [('moss', '🍄', 'Лунный мох', 200, {'bust': 1}), ('boar', '🍖', 'Жаркое из вепря', 200, {'butt': 1}),
                 ('berry', '🫐', 'Ягодная мазь', 150, {'lips': 1}), ('belt', '🪢', 'Пояс воительницы', 200, {'waist': 1})]),
    'virus': ('vr', '🎒 Рюкзак', 'Торговый автомат', 'база выживших, автомат на жетонах', ('💉', 'VirusClean IX'),
              'она обшарит лабораторию и пустую деревню',
              [('booster', '🧪', 'Сыворотка «Бюст-9»', 200, {'bust': 1}), ('peach', '🍑', 'Сыворотка «Персик»', 200, {'butt': 1}),
               ('gloss', '💋', 'Споровый блеск', 150, {'lips': 1}), ('belly', '⏳', 'Сыворотка «Анти-живот»', 200, {'waist': 1})]),
    'space': ('sp', '🧳 Медкейс', 'Интендант Рокс', 'склад на нижней палубе', ('💊', 'Детокс-капсула'),
              'она проверит грузовой отсек и медотсек',
              [('nanogel', '💉', 'Нано-гель B', 200, {'bust': 1}), ('genmod', '🧬', 'Генмод G', 200, {'butt': 1}),
               ('filler', '💠', 'Микро-филлер', 150, {'lips': 1}), ('grav', '🛰', 'Грави-тренажёр', 250, {'waist': 1})]),
    'cyberpunk': ('cp', '💾 Имплант-кейс', 'Риппердок Сэм', 'клиника под эстакадой', ('🔄', 'Перезагрузка'),
                  'она пройдётся по ночному рынку и свалке',
                  [('aphro', '🔩', 'Имплант «Афродита»', 250, {'bust': 1}), ('peach', '⚙️', 'Имплант «Персик»', 250, {'butt': 1}),
                   ('nanolip', '💋', 'Нанопомада', 150, {'lips': 1}), ('chip', '🧷', 'Чип «Талия»', 200, {'waist': 1})]),
    'pirates': ('pr', '🧰 Сундучок', 'Боцман Флинт', 'трюм у причала', ('💧', 'Пресная вода'),
                'она обшарит трюм и берег',
                [('coconut', '🥥', 'Кокосовое молоко с Ямайки', 200, {'bust': 1}), ('rum', '🥃', 'Ром с пряностями', 200, {'butt': 1}),
                 ('pearl', '🐚', 'Жемчужный бальзам', 150, {'lips': 1}), ('siren', '🧜‍♀️', 'Эликсир сирены', 250, {'waist': 1})]),
    'new_world_colonies': ('nw', '👜 Котомка', 'Торговка с рынка Гаваны', 'рынок у порта', ('🥥', 'Кокосовая вода'),
                           'она пройдётся по рынку и берегу',
                           [('cocoa', '🍫', 'Какао ацтеков', 200, {'bust': 1}), ('mango', '🥭', 'Манго из Кюрасао', 200, {'butt': 1}),
                            ('hibiscus', '🌺', 'Бальзам гибискуса', 150, {'lips': 1}), ('shaman', '🌿', 'Отвар шамана', 250, {'waist': 1})]),
    'zombie': ('zb', '🎒 Рюкзак', 'Палыч', 'старик-меняла с тележкой, с главы «Дорога» — лавка в метро', ('💧', 'Вода и уголь'),
               'она обшарит аптеку, ТЦ и заправку',
               [('peach', '🍑', 'Банка персиков', 200, {'butt': 1}), ('venus', '💊', 'Бад «Венера»', 200, {'bust': 1}),
                ('makeup', '💄', 'Косметичка из ТЦ', 150, {'lips': 1}),
                ('phoenix', '💉', 'Сыворотка «Феникс»', 250, {'bust': 1, 'waist': 1}, 3)]),
    'stalker': ('st', '🎒 Рюкзак', 'Сыч', 'бар «Сотка»', ('🧪', 'Антирад'),
                'она пройдётся по аномалиям у Кордона',
                [('liquor', '🍈', 'Наливка', 200, {'bust': 1}), ('peach', '🍑', 'Персик', 200, {'butt': 1}),
                 ('hourglass', '⏳', 'Песочные часы', 250, {'waist': 1}), ('firefly', '✨', 'Светлячок', 150, {'lips': 1})]),
    'arctic': ('ar', '🎒 Рюкзак', 'Завхоз Михалыч', 'склад станции', ('🍵', 'Горячий чай'),
               'она проверит склад и старый ангар',
               [('milk', '🥛', 'Сгущёнка', 200, {'bust': 1}), ('cloud', '🫐', 'Морошка', 200, {'butt': 1}),
                ('balm', '🧴', 'Бальзам «Полярный»', 150, {'lips': 1}), ('ice', '❄️', 'Ледяная купель', 250, {'waist': 1})]),
    'heatwave': ('hw', '🎒 Рюкзак', 'Тётя Зара', 'ночной рынок', ('🚿', 'Холодный душ'),
                 'она сходит на ночной рынок',
                 [('melon', '🍉', 'Арбуз со льдом', 200, {'bust': 1}), ('lassi', '🥭', 'Манго-ласси', 200, {'butt': 1}),
                  ('icelip', '🧊', 'Лёд для губ', 150, {'lips': 1}), ('chai', '🌶', 'Острый чай', 200, {'waist': 1})]),
    'japan': ('jp', '👘 Мешочек', 'Травник из Киото', 'лавка у храма', ('♨️', 'Онсэн'),
              'она пройдётся по рынку у храма',
              [('sakura', '🍵', 'Чай сакуры', 200, {'bust': 1}), ('mochi', '🍡', 'Моти с бобами', 200, {'butt': 1}),
               ('geisha', '🌸', 'Помада гейши', 150, {'lips': 1}), ('bamboo', '🎋', 'Отвар бамбука', 200, {'waist': 1})]),
    'ottoman': ('ot', '💎 Ларец', 'Лавка на Гранд-базаре', 'Гранд-базар', ('🍹', 'Шербет'),
                'она пройдётся по базару',
                [('roseoil', '🌹', 'Розовое масло', 200, {'bust': 1}), ('lokum', '🍯', 'Лукум с мёдом', 200, {'butt': 1}),
                 ('carmine', '💄', 'Кармин из Дамаска', 150, {'lips': 1}), ('healer', '🪔', 'Эликсир лекаря', 250, {'waist': 1})]),
    # V3.116.26: the seven approved worlds
    'island': ('il', '🧺 Плетёная корзинка', 'Сундук с затонувшей яхты', 'риф у берега', ('💧', 'Пресный ручей'),
               'она обойдёт берег и джунгли',
               [('coco', '🥥', 'Кокосовое молоко', 200, {'bust': 1}), ('papaya', '🥭', 'Спелая папайя', 200, {'butt': 1}),
                ('aloe', '🌵', 'Сок алоэ', 150, {'lips': 1}), ('swim', '🌊', 'Заплыв до рифа', 200, {'waist': 1})]),
    'pompeii': ('pm', '🏺 Шкатулка', 'Аптекарь Луций', 'лавка у форума', ('🍇', 'Разбавленное вино'),
                'она пройдётся по форуму и термам',
                [('venus', '🏺', 'Масло Венеры', 200, {'bust': 1}), ('figs', '🍯', 'Инжир в мёде', 200, {'butt': 1}),
                 ('cinnabar', '💄', 'Киноварь для губ', 150, {'lips': 1}), ('strigil', '🛁', 'Термы и стригиль', 200, {'waist': 1})]),
    'invisible': ('iv', '👜 Сумочка', 'Аптека у метро', 'аптека у метро', ('☕', 'Двойной эспрессо'),
                  'она забежит в аптеку и ТЦ',
                  [('ghost', '👻', 'Крем «Призрак»', 200, {'bust': 1}), ('squat', '🏋️', 'Протеиновый батончик', 200, {'butt': 1}),
                   ('gloss', '💋', 'Блеск-плампер', 150, {'lips': 1}), ('corsetbelt', '⏳', 'Фитнес-пояс', 200, {'waist': 1})]),
    # V3.116.44: 💍 «Mode: Life» — an ordinary city, a mall pharmacy and her gym
    'life': ('lf', '👜 Сумочка', 'Аптека в ТЦ', 'торговый центр у дома', ('🍵', 'Вечер без телефона'),
             'она пройдётся по торговому центру и фитнесу',
             [('silk', '🧴', 'Крем «Шёлк» для бюста', 200, {'bust': 1}), ('squat', '🍑', 'Абонемент «Ягодицы»', 200, {'butt': 1}),
              ('gloss', '💋', 'Плампер для губ', 150, {'lips': 1}), ('corset', '⏳', 'Фитнес-корсет', 200, {'waist': 1})]),
    'wrong_number': ('wn', '👜 Сумочка', 'Маркетплейс', 'постамат у дома', ('🧘', 'Вечер без телефона'),
                     'она заберёт посылки из постамата',
                     [('selfie', '📸', 'Крем «Селфи»', 200, {'bust': 1}), ('booty', '🍑', 'Резинки для ягодиц', 200, {'butt': 1}),
                      ('plump', '💋', 'Сыворотка для губ', 150, {'lips': 1}), ('detox', '🍵', 'Детокс-чай', 200, {'waist': 1})]),
    'closet': ('cl', '🎭 Шляпная коробка', 'Костюмерша Белла', 'дверца в глубине шкафа', ('🪞', 'Старое зеркало'),
               'она пороется в глубине шкафа',
               [('mirror', '🪞', 'Зеркало «Дива»', 200, {'bust': 1}), ('ribbon', '🎀', 'Лента костюмерши', 200, {'butt': 1}),
                ('powder', '💄', 'Театральная помада', 150, {'lips': 1}), ('heels', '👠', 'Волшебные шпильки', 200, {'waist': 1})]),
    'lottery': ('lt', '💼 Портфель', 'Буфетчица Люба', 'буфет на 12-м этаже', ('☕', 'Кофе из автомата'),
                'она пройдётся по этажам башни',
                [('bonus', '🏆', 'Квартальная премия', 200, {'bust': 1}), ('stairs', '🪜', 'Лестница на 12-й', 200, {'butt': 1}),
                 ('lipstick', '💄', 'Помада «Босс»', 150, {'lips': 1}), ('salad', '🥗', 'Салат «Дедлайн»', 200, {'waist': 1})]),
    'no_rules': ('nr', '👛 Клатч', 'Бармен Тони', 'бар на крыше', ('💧', 'Утро понедельника'),
                 'она заглянет в бар на крыше',
                 [('cocktail', '🍸', 'Коктейль «Всё можно»', 200, {'bust': 1}), ('dance', '💃', 'Танцы до утра', 200, {'butt': 1}),
                  ('red', '💋', 'Красная помада Ночи', 150, {'lips': 1}), ('silk', '🌙', 'Шёлковая лента', 200, {'waist': 1})]),
    # V3.116.79: 🎩 «Викторианская эпоха», 🛶 «Викинги»
    'victorian': ('vc', '👜 Ридикюль', 'Аптекарь мистер Хоуп', 'аптека на Бонд-стрит', ('🫖', 'Чай с чабрецом'),
                  'она пройдётся по лавкам Бонд-стрит',
                  [('rosewater', '🌹', 'Розовая вода', 200, {'bust': 1}), ('cream', '🍓', 'Клубника со сливками', 200, {'butt': 1}),
                   ('rouge', '💄', 'Помада из Парижа', 150, {'lips': 1}), ('laces', '🎀', 'Новая шнуровка корсета', 200, {'waist': 1})]),
    'vikings': ('vk', '🧺 Торбочка', 'Торговка Гудрун', 'торжище у воды', ('🍯', 'Рог мёда'),
                'она обойдёт торжище и лес',
                [('milk', '🥛', 'Топлёное молоко', 200, {'bust': 1}), ('honey', '🍯', 'Мёд диких пчёл', 200, {'butt': 1}),
                 ('berry', '🫐', 'Брусничный бальзам', 150, {'lips': 1}), ('herbs', '🌿', 'Отвар вёльвы', 250, {'waist': 1})]),
    'custom': ('cu', '🎒 Сумка', 'Торговец', 'лавка этого мира', ('💧', 'Чистый лист'),
               'она осмотрится вокруг',
               [('lush', '🧪', 'Эликсир «Пышность»', 200, {'bust': 1}), ('curve', '🍑', 'Эликсир «Изгиб»', 200, {'butt': 1}),
                ('kiss', '💋', 'Эликсир «Поцелуй»', 150, {'lips': 1}), ('hour', '⏳', 'Эликсир «Песочные часы»', 200, {'waist': 1})]),
}

PACKS: dict[str, dict] = {}
ITEMS: dict[str, dict] = {it['id']: it for it in ORDINARY}
for _wid, (_px, _bag, _trader, _where, _anti, _raid, _rows) in _W.items():
    _items = []
    for _row in _rows:
        _sfx, _em, _nm, _pr, _fx = _row[:5]
        _items.append(_it(f'{_px}_{_sfx}', _wid, _em, _nm, _pr, 'temp', _fx, min_ch=(_row[5] if len(_row) > 5 else 0),
                          note=f'{TEMP_HOURS} ч'))
    if _wid == 'zombie':   # the world's own «фитнес»: survival training on the roof, for good inside this world
        _items.append(_it('zb_roof', _wid, '🏋️', 'Тренировки на крыше, 7 дней', 300, 'course', {'butt': 1, 'waist': 1},
                          note='результат на 7-й день · навсегда в этом мире'))
    _items.append(_it(f'{_px}_antidote', _wid, _anti[0], _anti[1], 0, 'antidote', {}, find=False,
                      note='снимает все эффекты мира · бесплатно'))
    PACKS[_wid] = {'bag': _bag, 'trader': _trader, 'where': _where, 'raid': _raid,
                   'items': [i['id'] for i in _items], 'antidote': f'{_px}_antidote'}
    for _i in _items:
        ITEMS[_i['id']] = _i

DEFAULT_PACK = {'bag': '🎒 Инвентарь', 'trader': '', 'where': '', 'raid': '', 'items': [i['id'] for i in ORDINARY],
                'antidote': ''}


# ── helpers ───────────────────────────────────────────────────────────────

def world_key(world: dict | str | None) -> str:
    """'' for the ordinary world, else the world id ('custom' for a custom world)."""
    wid = world.get('world_id') if isinstance(world, dict) else world
    wid = str(wid or '')
    return '' if wid in ('', 'default') else wid


def pack(world: dict | str | None) -> dict:
    return PACKS.get(world_key(world), DEFAULT_PACK) if world_key(world) else DEFAULT_PACK


def item(iid: str | None) -> dict | None:
    return ITEMS.get(str(iid or ''))


def _chapter(world: dict | None) -> int:
    try:
        from services import my_world as _mw
        if not isinstance(world, dict):
            return 0
        # V3.116.74: free-play messages count too, so free play opens these items at the same pace
        return _mw.chapter_of({**world, 'msg_count': _mw.total_msgs(world)}) + 1
    except Exception:
        return 0


def _today() -> str:
    return datetime.now(MSK).date().isoformat()


def _now() -> datetime:
    return utcnow()   # naive UTC, like every DateTime column here


def _paid(s, tid: int) -> int:
    v = s.scalar(select(User.photo_credits).where(User.telegram_id == str(int(tid))))
    return int(v or 0)


def fx_text(it: dict) -> str:
    parts = [('талия тоньше' if p == 'waist' else f'{PART_SHORT[p]} +{n}') for p, n in it['fx'].items()]
    if it.get('extra_ru'):
        parts.append(it['extra_ru'])
    return ', '.join(parts)


def _course_day(e: BodyEffect, now: datetime) -> int:
    return min(COURSE_DAYS, int((now - e.started_at).total_seconds() // 86400) + 1)


def _live(e: BodyEffect, now: datetime) -> bool:
    return e.expires_at is None or e.expires_at > now


def _applies(e: BodyEffect, wk: str, now: datetime) -> bool:
    """Does this effect shape her figure in world ``wk`` right now?"""
    if not _live(e, now):
        return False
    if e.kind == 'course' and _course_day(e, now) < COURSE_DAYS:
        return False
    if not e.world_id:   # ordinary items
        return e.kind in ('course', 'perm') or wk == ''
    return e.world_id == wk


def _effects(telegram_id: int, character_id: str) -> list[BodyEffect]:
    try:
        with SessionLocal() as s:
            rows = s.scalars(select(BodyEffect).where(BodyEffect.telegram_id == int(telegram_id),
                                                      BodyEffect.character_id == str(character_id))).all()
            s.expunge_all()
            return list(rows)
    except Exception:
        logger.exception('body_fx effects read failed user=%s', telegram_id)
        return []


def steps_of(effects, wk: str, now: datetime | None = None) -> tuple[dict, list[str], set[str]]:
    """(part -> capped step, extra phrases, parts whose change comes from worn underwear)."""
    now = now or _now()
    raw = {p: 0 for p in PARTS}
    extra: list[str] = []
    worn_parts: set[str] = set()
    for e in effects:
        it = item(e.item_id)
        if not it or not _applies(e, wk, now):
            continue
        for p, n in it['fx'].items():
            raw[p] += int(n)
            if e.kind == 'worn':
                worn_parts.add(p)
        if it.get('extra_en') and it['extra_en'] not in extra:
            extra.append(it['extra_en'])
    return {p: min(CAP, v) for p, v in raw.items() if v > 0}, extra, worn_parts


def makeup_of(effects, wk: str, now: datetime | None = None) -> str:
    """V3.116.31: the salon makeup while it lasts ('' = her own makeup of the day)."""
    now = now or _now()
    for e in effects:
        it = item(e.item_id)
        if it and it.get('makeup_en') and _applies(e, wk, now):
            return it['makeup_en']
    return ''


def current(telegram_id: int, character_id: str, world: dict | str | None = None) -> dict:
    effs, wk = _effects(telegram_id, character_id), world_key(world)
    steps, extra, worn = steps_of(effs, wk)
    return {'steps': steps, 'extra': extra, 'worn_parts': worn, 'makeup': makeup_of(effs, wk)}


# ── money ─────────────────────────────────────────────────────────────────

def buy(telegram_id: int, item_id: str, world: dict | None = None) -> dict:
    """Buy one item for PAID peaches only — one transaction: the inventory row and a conditional UPDATE of
    ``photo_credits``. One-time items (underwear, course, clinic) refuse a second purchase via the PK.
    status: bought | already_owned | no_paid | not_here | locked | unknown | error"""
    it = item(item_id)
    if not it or it['kind'] == 'antidote' or it['price'] <= 0:
        return {'ok': False, 'status': 'unknown', 'http': 400}
    if it['world'] != world_key(world):
        return {'ok': False, 'status': 'not_here', 'http': 400}
    if it['min_ch'] and _chapter(world) < it['min_ch']:
        return {'ok': False, 'status': 'locked', 'http': 400, 'min_chapter': it['min_ch']}
    price, tid = it['price'], int(telegram_id)
    paid = func.coalesce(User.photo_credits, 0)
    try:
        with SessionLocal() as s:
            row = s.get(UserBodyItem, (tid, it['id']))
            # V3.116.29 (owner: «Купил одной, а другой купить нельзя — пишет что куплено»): underwear is bought once and
            # worn by any heroine; a course / clinic is used up on one heroine, so another one can be bought for the next
            if it['kind'] in ONE_TIME_KINDS and row is not None and (it['kind'] == 'worn' or int(row.qty or 0) >= 1):
                return {'ok': True, 'status': 'already_owned', 'http': 200, 'paid_peaches_balance': _paid(s, tid)}
            if it['kind'] in ONE_TIME_KINDS and row is None:
                s.add(UserBodyItem(telegram_id=tid, item_id=it['id'], qty=1, paid_total=price))
                try:
                    s.flush()
                except IntegrityError:
                    s.rollback()
                    return {'ok': True, 'status': 'already_owned', 'http': 200, 'paid_peaches_balance': _paid(s, tid)}
            elif row is None:
                s.add(UserBodyItem(telegram_id=tid, item_id=it['id'], qty=1, paid_total=price))
                s.flush()
            else:
                row.qty = int(row.qty or 0) + 1
                row.paid_total = int(row.paid_total or 0) + price
            res = s.execute(update(User).where(User.telegram_id == str(tid), paid >= price)
                            .values(photo_credits=paid - price).execution_options(synchronize_session=False))
            if res.rowcount != 1:
                s.rollback()
                n = _paid(s, tid)
                return {'ok': False, 'status': 'no_paid', 'http': 402, 'paid_peaches_balance': n, 'cost': price,
                        'show_topup': True,
                        'message': f'Покупается только за купленные персики 🍑. Сейчас доступно: {n}'}
            s.commit()
            return {'ok': True, 'status': 'bought', 'http': 200, 'paid_peaches_balance': _paid(s, tid), 'cost': price}
    except IntegrityError:
        return {'ok': True, 'status': 'already_owned', 'http': 200}
    except Exception:
        logger.exception('body_fx buy failed user=%s item=%s', telegram_id, item_id)
        return {'ok': False, 'status': 'error', 'http': 500}


def _take(s, tid: int, iid: str) -> bool:
    res = s.execute(update(UserBodyItem).where(UserBodyItem.telegram_id == tid, UserBodyItem.item_id == iid,
                                               UserBodyItem.qty >= 1)
                    .values(qty=UserBodyItem.qty - 1).execution_options(synchronize_session=False))
    return res.rowcount == 1


def give(telegram_id: int, item_id: str, qty: int = 1) -> None:
    """A free find (Вылазка) lands in the bag."""
    tid = int(telegram_id)
    try:
        with SessionLocal() as s:
            row = s.get(UserBodyItem, (tid, item_id))
            if row is None:
                s.add(UserBodyItem(telegram_id=tid, item_id=item_id, qty=int(qty), paid_total=0))
            else:
                row.qty = int(row.qty or 0) + int(qty)
            s.commit()
    except IntegrityError:
        give(telegram_id, item_id, qty)
    except Exception:
        logger.exception('body_fx give failed user=%s item=%s', telegram_id, item_id)


# ── using ─────────────────────────────────────────────────────────────────

def use(telegram_id: int, character_id: str, item_id: str, world: dict | None = None) -> dict:
    """«Надеть / Снять», «Дать ей», «Начать», «Подарить», «🧪 антидот».
    status: on | off | given | started | cleared | none | not_here | busy | active | too_many | locked | unknown | error
    ``say`` is his line for the chat (she answers it in character)."""
    it = item(item_id)
    if not it:
        return {'ok': False, 'status': 'unknown'}
    tid, cid, wk = int(telegram_id), str(character_id), world_key(world)
    now = _now()
    try:
        with SessionLocal() as s:
            mine = s.scalars(select(BodyEffect).where(BodyEffect.telegram_id == tid,
                                                      BodyEffect.character_id == cid)).all()
            live = [e for e in mine if _live(e, now)]
            for e in mine:   # tidy expired rows
                if not _live(e, now):
                    s.delete(e)
            kind = it['kind']
            if kind == 'antidote':
                if it['world'] != wk:
                    return {'ok': False, 'status': 'not_here'}
                gone = [e for e in live if e.world_id == wk and e.kind == 'temp']
                for e in gone:
                    s.delete(e)
                s.commit()
                return {'ok': True, 'status': 'cleared' if gone else 'none', 'cleared': len(gone),
                        'say': f'{it["emoji"]} Держи {it["name"]} — снимем все эффекты' if gone else ''}
            if kind == 'worn':
                on = next((e for e in live if e.item_id == it['id'] and e.kind == 'worn'), None)
                if on:
                    s.delete(on)
                    s.commit()
                    return {'ok': True, 'status': 'off', 'say': ''}
                if wk:
                    return {'ok': False, 'status': 'not_here'}
                row = s.get(UserBodyItem, (tid, it['id']))
                if not row or int(row.qty or 0) < 1:
                    return {'ok': False, 'status': 'none'}
                s.add(BodyEffect(telegram_id=tid, character_id=cid, item_id=it['id'], world_id='', kind='worn',
                                 started_at=now))
                s.commit()
                return {'ok': True, 'status': 'on', 'say': f'{it["emoji"]} Надень сегодня {it["name"].lower()} — для меня 😉'}
            if it['world'] != wk:
                return {'ok': False, 'status': 'not_here'}
            if it['min_ch'] and _chapter(world) < it['min_ch']:
                return {'ok': False, 'status': 'locked', 'min_chapter': it['min_ch']}
            if kind == 'temp':
                if any(e.item_id == it['id'] for e in live):
                    return {'ok': False, 'status': 'active'}
                if sum(1 for e in live if e.kind == 'temp' and e.world_id == wk) >= MAX_TEMP:
                    return {'ok': False, 'status': 'too_many'}
                exp = now + timedelta(hours=TEMP_HOURS)
                say = f'{it["emoji"]} Держи: {it["name"]}'
            elif kind == 'course':
                if any(e.item_id == it['id'] for e in live):
                    return {'ok': False, 'status': 'active'}
                exp = None
                say = f'{it["emoji"]} Я записал тебя: {it["name"]}'
            elif kind == 'salon':
                for e in live:
                    if e.item_id == it['id']:
                        s.delete(e)
                exp = now + timedelta(days=SALON_DAYS)
                say = f'{it["emoji"]} Дарю тебе сертификат: {it["name"]}'
            elif kind == 'perm':
                if any(e.item_id == it['id'] for e in live):
                    return {'ok': False, 'status': 'active'}
                exp = None
                say = f'{it["emoji"]} Если ты правда хочешь — {it["name"]}, я оплачу'
            else:
                return {'ok': False, 'status': 'unknown'}
            if not _take(s, tid, it['id']):
                s.rollback()
                return {'ok': False, 'status': 'none'}
            s.add(BodyEffect(telegram_id=tid, character_id=cid, item_id=it['id'], world_id=it['world'], kind=kind,
                             started_at=now, expires_at=exp))
            s.commit()
            return {'ok': True, 'status': 'started' if kind == 'course' else 'given', 'say': say}
    except Exception:
        logger.exception('body_fx use failed user=%s item=%s', telegram_id, item_id)
        return {'ok': False, 'status': 'error'}


def revert(telegram_id: int, character_id: str, item_id: str) -> bool:
    """«Вернуть как было» — a clinic change or a finished course goes away (free)."""
    try:
        with SessionLocal() as s:
            res = s.execute(delete(BodyEffect).where(BodyEffect.telegram_id == int(telegram_id),
                                                     BodyEffect.character_id == str(character_id),
                                                     BodyEffect.item_id == str(item_id),
                                                     BodyEffect.kind.in_(('perm', 'course'))))
            s.commit()
            return bool(res.rowcount)
    except Exception:
        logger.exception('body_fx revert failed user=%s item=%s', telegram_id, item_id)
        return False


# ── «🔦 Вылазка» ──────────────────────────────────────────────────────────

def raid(telegram_id: int, character_id: str, world: dict | None, rng: random.Random | None = None) -> dict:
    """The free daily search inside a world. status: found | empty | done_today | no_world | error.
    The first search in a world and the first one in every new chapter always find something."""
    wk = world_key(world)
    if not wk or wk not in PACKS:
        return {'ok': False, 'status': 'no_world'}
    r = rng or random
    tid, cid = int(telegram_id), str(character_id)
    chapter = _chapter(world)
    try:
        with SessionLocal() as s:
            st = s.get(BodyRaid, (tid, cid, wk))
            if st is None:
                st = BodyRaid(telegram_id=tid, character_id=cid, world_id=wk, last_day='', chapters='')
                s.add(st)
            if st.last_day == _today():
                return {'ok': False, 'status': 'done_today'}
            got = [c for c in (st.chapters or '').split(',') if c]
            key = str(chapter or 0)
            guaranteed = key not in got
            st.last_day = _today()
            if guaranteed:
                st.chapters = ','.join(got + [key])[:64]
            s.commit()
    except Exception:
        logger.exception('body_fx raid failed user=%s world=%s', telegram_id, wk)
        return {'ok': False, 'status': 'error'}
    if not guaranteed and r.random() >= RAID_CHANCE:
        return {'ok': True, 'status': 'empty', 'where': PACKS[wk]['raid']}
    pool = [ITEMS[i] for i in PACKS[wk]['items'] if ITEMS[i]['find'] and chapter >= ITEMS[i]['min_ch']]
    if not pool:
        return {'ok': True, 'status': 'empty', 'where': PACKS[wk]['raid']}
    it = r.choice(pool)
    give(tid, it['id'])
    return {'ok': True, 'status': 'found', 'item': _item_row(it), 'guaranteed': guaranteed,
            'say': f'🔦 Вернулись с вылазки — нашли {it["emoji"]} {it["name"]}'}


def raid_ready(telegram_id: int, character_id: str, world: dict | None) -> bool:
    wk = world_key(world)
    if not wk or wk not in PACKS:
        return False
    try:
        with SessionLocal() as s:
            st = s.get(BodyRaid, (int(telegram_id), str(character_id), wk))
            return not st or st.last_day != _today()
    except Exception:
        return False


# ── what the Mini App shows ───────────────────────────────────────────────

def _item_row(it: dict) -> dict:
    return {'id': it['id'], 'emoji': it['emoji'], 'name': it['name'], 'price': it['price'], 'kind': it['kind'],
            'fx': fx_text(it), 'note': it['note'], 'min_chapter': it['min_ch']}


def owned(telegram_id: int) -> dict[str, int]:
    try:
        with SessionLocal() as s:
            rows = s.execute(select(UserBodyItem.item_id, UserBodyItem.qty).where(
                UserBodyItem.telegram_id == int(telegram_id))).all()
        return {iid: int(q or 0) for iid, q in rows if iid in ITEMS}
    except Exception:
        logger.exception('body_fx owned read failed user=%s', telegram_id)
        return {}


def count(telegram_id: int) -> int:
    """Badge on the header 🎒: items in the bag."""
    return sum(q for q in owned(telegram_id).values() if q > 0)


def shop_view(telegram_id: int, world: dict | None = None, character_id: str = '') -> dict:
    """The «🛍 Магазин → ✨ Фигура» tab: the ordinary list, or this world's trader.
    ``owned`` = one is waiting in the bag (underwear: bought once for every heroine; a course / clinic: an unused one);
    ``on_her`` = it already acts on the heroine the shop is opened for."""
    wk, pk, have = world_key(world), pack(world), owned(telegram_id)
    chapter = _chapter(world)
    now = _now()
    hers = {e.item_id for e in _effects(telegram_id, character_id) if _live(e, now)} if character_id else set()
    rows = []
    for iid in pk['items']:
        it = ITEMS[iid]
        if it['kind'] == 'antidote':
            continue
        row = _item_row(it)
        if it['kind'] == 'worn':
            row['owned'] = iid in have
        elif it['kind'] in ONE_TIME_KINDS:
            row['owned'] = have.get(iid, 0) >= 1
        else:
            row['owned'] = False
        row['on_her'] = iid in hers
        row['qty'] = have.get(iid, 0)
        row['locked'] = bool(it['min_ch'] and chapter < it['min_ch'])
        rows.append(row)
    return {'world_id': wk, 'trader': pk['trader'], 'where': pk['where'], 'items': rows}


def _left(e: BodyEffect, now: datetime) -> str:
    if e.kind == 'course':
        d = _course_day(e, now)
        return 'результат есть · навсегда' if d >= COURSE_DAYS else f'день {d} из {COURSE_DAYS}'
    if e.expires_at is None:
        return 'надето' if e.kind == 'worn' else 'навсегда'
    secs = max(0, int((e.expires_at - now).total_seconds()))
    if secs >= 86400:
        return f'ещё {secs // 86400} д'
    return f'ещё {max(1, secs // 3600)} ч'


def backpack_view(telegram_id: int, character_id: str, world: dict | None = None) -> dict:
    """The «🎒» sheet's figure tab: what is in the bag for this world and what acts on her now."""
    wk, pk = world_key(world), pack(world)
    have = owned(telegram_id)
    now = _now()
    effs = [e for e in _effects(telegram_id, character_id) if _live(e, now)]
    by_item = {e.item_id: e for e in effs}
    rows = []
    # ordinary underwear/salon/clinic/course show in the ordinary world; a world shows its own pack + her body
    ids = list(pk['items']) + ([i['id'] for i in ORDINARY if i['kind'] in ('course', 'perm')] if wk else [])
    for iid in ids:
        it = ITEMS[iid]
        e = by_item.get(iid)
        q = have.get(iid, 0)
        if it['kind'] != 'antidote' and q <= 0 and e is None:
            continue
        row = _item_row(it)
        row['qty'] = q
        row['active'] = bool(e)
        row['left'] = _left(e, now) if e else ''
        if it['kind'] == 'worn':
            row['action'] = 'off' if e else 'wear'
        elif it['kind'] == 'antidote':
            row['action'] = 'antidote'
        elif it['kind'] in ('perm', 'course') and e:
            row['action'] = 'revert' if (it['kind'] == 'perm' or _course_day(e, now) >= COURSE_DAYS) else ''
        elif e and it['kind'] != 'salon':
            row['action'] = ''
        else:
            row['action'] = {'temp': 'give', 'course': 'start', 'salon': 'gift', 'perm': 'clinic'}.get(it['kind'], '')
        if it['world'] and it['world'] != wk:
            row['action'] = ''
        rows.append(row)
    steps, _extra, _w = steps_of(effs, wk, now)
    return {
        'world_id': wk, 'bag': pk['bag'], 'trader': pk['trader'], 'items': rows,
        'figure': [{'part': p, 'step': n, 'text': STEP_RU[p][n]} for p, n in steps.items()],
        'raid': ({'ready': raid_ready(telegram_id, character_id, world), 'where': pk['raid']} if wk in PACKS else None),
        'max_temp': MAX_TEMP, 'cap': CAP,
    }


# ── prompts ───────────────────────────────────────────────────────────────

def activate(telegram_id, character_id: str, world: dict | None = None) -> dict | None:
    """Pin her figure for the photo this request renders (``seedream_prompt.finalize`` reads it)."""
    try:
        fx = current(int(telegram_id), str(character_id), world) if telegram_id and character_id else None
        fx = fx if fx and (fx['steps'] or fx['extra']) else None
    except Exception:
        fx = None
    FX_CTX.set(fx)
    _ACTIVE.set(_key(telegram_id, character_id))
    looks_fx.activate(telegram_id, character_id)   # V3.116.91: his jewellery and lipstick
    return fx


# V3.116.86 (owner, screenshots: «Грудь» ballooned her): an edit of her own photo already shows the figure she had
# when it was made — asking for «bigger than the references» again stacked a second growth on the first
KEEP_FIGURE_LINE = ('BODY: her bust, waist, hips and lips keep exactly the size and shape they have in the first '
                    'reference photo — this edit changes nothing about her figure.')


def in_the_frame(telegram_id: int, character_id: str, made_at) -> bool:
    """True when nothing acting on her now started after ``made_at``: that photo already shows it."""
    if made_at is None:
        return False
    try:
        now = _now()
        return not any(e.started_at and e.started_at > made_at
                       for e in _effects(int(telegram_id), str(character_id)) if _live(e, now))
    except Exception:
        logger.debug('figure age check failed user=%s', telegram_id, exc_info=True)
        return True


def keep_as_framed(telegram_id: int, character_id: str, prompt: str = '') -> str:
    """This render keeps the figure of the photo it edits; returns ``prompt`` with the line that says so."""
    FX_CTX.set(None)
    _ACTIVE.set(_key(telegram_id, character_id))
    looks_fx.clear()   # the photo being edited already shows what she had on
    if not prompt or KEEP_FIGURE_LINE in prompt:
        return prompt
    lines = prompt.split('\n')
    at = next((i for i, l in enumerate(lines) if l.startswith(('Avoid', 'Also avoid'))), len(lines))
    lines.insert(at, KEEP_FIGURE_LINE)   # the framing line stays right under «EDIT THE REFERENCE»
    return '\n'.join(lines)


def _key(telegram_id, character_id) -> tuple | None:
    try:
        return (int(telegram_id), str(character_id)) if telegram_id and character_id else None
    except (TypeError, ValueError):
        return None


def ensure(telegram_id=None, character_id: str | None = None, world: dict | None = None) -> dict | None:
    """V3.116.35: every photo path draws her changed figure, not only the ones ``my_world.activate`` wraps
    (bot «Наедине» menu, blur unlock, live situations, the studio, direct ``generate_photo_set`` calls).
    No-op when this heroine's figure is already loaded for this request; the user falls back to the spend owner."""
    if not telegram_id:
        try:
            from services import spend_service
            telegram_id = spend_service.spend_user()
        except Exception:
            telegram_id = 0
    k = _key(telegram_id, character_id)
    if k is None:
        return FX_CTX.get()
    if _ACTIVE.get() == k:
        return FX_CTX.get()
    if world is None:
        try:
            from services import my_world as _mw
            world = _mw.WORLD_CTX.get()
            if not world or tuple(world.get('_user_key') or ()) != (str(k[0]), k[1]):
                world = _mw.get_world(k[0], k[1])
        except Exception:
            world = None
    return activate(k[0], k[1], world)


def photo_line(fx: dict) -> str:
    bits = [STEP_EN[p][n] for p, n in fx.get('steps', {}).items()] + list(fx.get('extra') or ())
    if not bits:
        return ''
    return ('BODY CHANGE (now part of her BODY IDENTITY; it OVERRIDES the declared bust, waist, hips and lips wherever '
            'they differ, and the reference images too): ' + '; '.join(bits) + '. ' + NATURAL_LINE)


# «nude» is nudity only on its own: «nude-pink lips», «nude heels», «nude satin dress» are colours
# (Жанна's passport has «nude-pink lips» — the old regex skipped the under-clause for her).
_NUDE = (r'nude\b(?![- ]?(?:pink|beige|peach|rose|brown|tone[ds]?|colou?r(?:ed)?|shade[ds]?|heels?|pumps|shoes|'
         r'sandals|mules|lips?|lipstick|gloss|makeup|make-up|manicure|nails?|polish|stockings|tights|hosiery|satin|'
         r'silk|knit|mesh|dress|top|blouse|skirt|bodysuit|slip|gown|palette|eyeshadow))')
_NOT = r'(?<!no )(?<!not )(?<!never )(?<!without )'
_SHOWN_RE = {
    'bust': re.compile(r'(?i)' + _NOT + r'(?<!sports )\b(?:bra|bralette|lingerie|bikini|' + _NUDE + r'|naked|topless|bare breasts)\b'),
    'waist': re.compile(r'(?i)' + _NOT + r'\b(?:corset|bodice|bustier|corsetry|lingerie|' + _NUDE + r'|naked)\b'),
    'butt': re.compile(r'(?i)' + _NOT + r'\b(?:panties|thong|briefs|lingerie|bikini|' + _NUDE + r'|naked|bottomless)\b'),
}


def _unlock(line: str, steps: dict) -> str:
    """V3.116.28: the identity locks of the changed parts stop pinning the old figure (BUST LOCK «exactly F cup,
    not bigger», BUTT LOCK «the same shape», FACE LOCK «same lips»); the bust names the bigger cup."""
    for part in steps:
        for a, b in _LOCK_FIX.get(part, ()):
            line = line.replace(a, b)
    if steps.get('bust'):
        line = _CUP_RE.sub(lambda m: CUPS[min(CUPS.index(m.group(1)) + int(steps['bust']), len(CUPS) - 1)]
                           + m.group(2) + 'cup', line)
        line = _RU_SIZE_RE.sub(lambda m: f"Russian size {min(int(m.group(1)) + int(steps['bust']), 10)}", line)
    return line


def apply_prompt(t: str, fx: dict | None = None) -> tuple[str, str]:
    """(prompt with the body change, extra negative) for ``seedream_prompt.finalize``. Idempotent."""
    fx = fx if fx is not None else FX_CTX.get()
    if not fx or 'BODY CHANGE (' in t:
        return t, ''
    line = photo_line(fx)
    if not line:
        return t, ''
    head = t.split('\nAvoid')[0]
    neg = [PROPORTION_NEGATIVE]
    hidden = []
    for p in sorted(fx.get('worn_parts') or ()):
        if p in _UNDER_POS and not _SHOWN_RE[p].search(head):
            hidden.append(_UNDER_POS[p])
            neg.append(_UNDER_NEG[p])
    if hidden:
        line += (' The change comes from her own body under the clothes: ' + '; '.join(hidden)
                 + '; opaque fabric; the outfit fits smoothly on this figure.')
    steps = fx.get('steps') or {}
    lines = [_unlock(l, steps) if not l.startswith('Avoid:') else l for l in t.split('\n')]
    at = next((i for i, l in enumerate(lines) if 'BODY IDENTITY:' in l), None)
    if at is None:
        at = next((i for i, l in enumerate(lines) if l.startswith('Avoid')), len(lines)) - 1
    lines.insert(at + 1, line)
    if fx.get('makeup'):   # V3.116.31: the salon makeup replaces her makeup of the day
        mk = (f"MAKEUP: {fx['makeup']} — fresh from the salon and visible, yet soft like a real woman's makeup: her "
              'skin texture shows through; it replaces the makeup seen in her reference images.')
        lines = [l for l in lines if not l.startswith('MAKEUP:')]
        lines.insert(at + 2, mk)
    return '\n'.join(lines), ', '.join(neg)


# ── V3.116.38: the rear shot ─────────────────────────────────────────────
# Owner (20.12, a reference screenshot «вот как должна выглядеть накачанная попа»): a bought butt never showed —
# most frames are front and waist-up. While a butt effect acts, the first photo after it changes and then every
# 3rd–4th photo is a three-quarter rear view: head to knees or feet, a glance back over her shoulder (her face stays
# hers), the outfit snug over her hips. Never on an edit, a duo, a POV or an undress frame.
REAR_MARK = 'REAR VIEW FRAME'
# V3.116.49 (owner 20.12: «все фото модель попой стоит в камеру — чтоб передом стояла»): the rhythm was 2–3 and every
# photo was counted twice (finalize runs in _build_prompt and again in the SpicyAPI render), so every 2nd frame was a
# rear one. Now 5–7 front photos between two rear shots, each photo counted once, and a front frame says so.
REAR_GAP = (5, 7)        # ordinary photos between two rear shots
FRONT_MARK = 'FACING:'
FRONT_LINE = ('FACING: she faces the camera — her face, her chest and the front of her body turn toward the lens; '
              'her fuller figure reads from the front, in the wide round curve of her hips at her sides.')
# the frame already turns her away (his «сзади», the «🍑 Дразнит» scene, a builder pose) — no front line, no count
_REAR_INTENT = re.compile(r'from behind|rear[- ]view|back[- ]view|back three-quarter|with her back (?:half-)?(?:turned )?to'
                          r'|(?:body |half-)turned (?:three-quarters )?away|(?:looks?|looking|glanc\w*|turn\w*) back\b'
                          r'|(?:glance|glancing|looks?|looking) over (?:her|the) shoulder|away from the camera', re.I)
# V3.116.41 (owner: «Все фото сзади сделай разные позиции»): the positions live in services/rear_poses.py — 12 for any
# place plus 4 on the bed when the frame is already in a bedroom; none repeats within her last 4 rear photos
from services import rear_poses as _rp
REAR_POSES = tuple(p[1] for p in _rp.ANY + _rp.BED + _rp.CAR + _rp.BATH)
REAR_NO_PHONE = ('VIEWPOINT: a third-person photo of her seen from about two metres behind her at hip height. Both her '
                 'hands are empty and free to pose. She has exactly two arms, both attached to her own shoulders and '
                 'fully inside the picture.')
_REAR_SKIP = ('EDIT THE REFERENCE', 'TWO WOMEN IN FRAME', 'TWO WOMEN REFS', 'BOTH of them', 'UNDRESS REVEAL:',
              'MIRROR SELFIE FRAME')
_REAR_DROP = ('CAMERA/POSE:', 'POSE NOTE:', 'POSE:', 'CAMERA:', 'POSE (he chose it)', 'CAMERA (he chose it)',
              'FULL-BODY FRAME:', 'SHOT POSE:', 'SINGLE BODY POSITION:', 'Keep exactly one body position')
# the pose clause inside a «📸 Фото» builder / scene head — up to the next CAPS label
_HEAD_POSE_RE = re.compile(r'\s*\bPOSE: .*?(?=\s+[A-Z][A-Z ]{2,20}:|$)')


def _butt_sig(telegram_id: int, character_id: str, level: int) -> str:
    now = _now()
    ids = [int(e.id or 0) for e in _effects(telegram_id, character_id)
           if _live(e, now) and 'butt' in ((item(e.item_id) or {}).get('fx') or {})]
    return f'{level}:{max(ids) if ids else 0}'


def rear_pick(t: str, rng: random.Random | None = None) -> bool:
    """Is this photo a rear shot? Counts the photo for her rhythm — call once per rendered prompt
    (``seedream_prompt.finalize``); a prompt that already carries the frame is never counted twice."""
    if not t or REAR_MARK in t or any(m in t for m in _REAR_SKIP):
        return False
    # V3.116.49: a front frame was already decided (the second finalize of one photo) or the pose turns her already
    if FRONT_MARK in t or _REAR_INTENT.search(t.split('\nAvoid')[0]):
        return False
    fx = FX_CTX.get()
    level = int(((fx or {}).get('steps') or {}).get('butt') or 0)
    key = _ACTIVE.get()
    if level < 1 or not key:
        return False
    try:
        from services import pov_photo
        if pov_photo.POV.get():
            return False
    except Exception:
        pass
    rng = rng or random
    sig = _butt_sig(key[0], key[1], level)
    try:
        with SessionLocal() as s:
            row = s.get(BodyShot, (key[0], key[1]))
            if row is None:
                row = BodyShot(telegram_id=key[0], character_id=key[1], sig='', since=0, gap=rng.choice(REAR_GAP))
                s.add(row)
            rear = row.sig != sig or int(row.since or 0) >= int(row.gap or REAR_GAP[-1])
            if rear:
                row.sig, row.since, row.gap, row.rear_at = sig, 0, rng.choice(REAR_GAP), utcnow()
            else:
                row.since = int(row.since or 0) + 1
            s.commit()
    except IntegrityError:   # two photos of one set raced on the first row — the other one decides
        return False
    except Exception:
        logger.exception('body_fx rear pick failed user=%s', key[0])
        return False
    if rear:
        logger.info('[REAR_SHOT] user=%s char=%s butt=%s sig=%s', key[0], key[1], level, sig)
    return rear


def rear_apply(t: str, rng: random.Random | None = None) -> str:
    """The rear frame leads the prompt; every other camera / pose / framing line leaves."""
    if not t or REAR_MARK in t:
        return t
    key = _ACTIVE.get()
    tag, pose = _rp.pick(_rp.rear_pool(t), key=(tuple(key) + ('rear',)) if key else None, rng=rng)
    from services.seedream_prompt import HANDS_POSE_LINE
    out = []
    for line in t.split('\n'):
        if line.startswith(_REAR_DROP):
            continue
        if line.startswith(('PHOTO SCENE (', 'PHOTO BUILDER (')):
            line = _HEAD_POSE_RE.sub('', line, count=1)
        elif line.startswith(('VIEWPOINT:', 'NO HANDHELD CAMERA:')):
            line = REAR_NO_PHONE
        elif line.startswith('HANDS:'):      # the position already says what both hands do
            line = HANDS_POSE_LINE
        out.append(line)
    frame = (f'{REAR_MARK} (overrides every other camera, framing and pose line): a rear view of her, seen from about '
             f'two metres behind her at hip height. POSITION: {pose}. Her face is clearly visible in profile or '
             'three-quarter profile as she looks back. Her back, narrow waist, round butt, hips and thighs are the '
             'focus of the frame; whatever she wears fits snugly over her hips and butt, so their round shape reads '
             'clearly.')
    logger.info('[REAR_SHOT] position=%s', tag)
    return frame + '\n' + '\n'.join(out)


def front_apply(t: str) -> str:
    """V3.116.49: while a butt effect acts, every frame that is not a rear shot says she faces the camera — the BODY
    CHANGE line («clearly visible at first glance») made the model turn her around to show it on its own."""
    if not t or REAR_MARK in t or FRONT_MARK in t or any(m in t for m in _REAR_SKIP):
        return t
    if int(((FX_CTX.get() or {}).get('steps') or {}).get('butt') or 0) < 1:
        return t
    try:
        from services import pov_photo
        if pov_photo.POV.get():
            return t
    except Exception:
        pass
    if _REAR_INTENT.search(t.split('\nAvoid')[0]):
        return t
    lines = t.split('\n')
    at = next((i for i, l in enumerate(lines) if l.startswith(('VIEWPOINT:', 'BODY CHANGE ('))), None)
    if at is None:
        at = next((i for i, l in enumerate(lines) if l.startswith('Avoid')), len(lines)) - 1
    lines.insert(at + 1, FRONT_LINE)
    return '\n'.join(lines)


def chat_line(telegram_id: int, character_id: str, world: dict | None = None) -> str:
    """Her system prompt: what acts on her figure right now (she may mention it, naturally)."""
    try:
        if world is None:
            from services import my_world as _mw
            world = _mw.get_world(telegram_id, character_id)
        wk = world_key(world)
        now = _now()
        effs = [e for e in _effects(telegram_id, character_id) if _live(e, now)]
        if not effs:
            return ''
        bits = []
        for e in effs:
            it = item(e.item_id)
            if not it:
                continue
            if e.kind == 'course' and _course_day(e, now) < COURSE_DAYS:
                if not e.world_id or e.world_id == wk:
                    bits.append(f'{it["name"]}: день {_course_day(e, now)} из {COURSE_DAYS} — ты стараешься, '
                                'иногда упоминаешь тренировку и что уже чуть-чуть видно результат')
                continue
            if not _applies(e, wk, now):
                continue
            what = ', '.join(STEP_RU[p][max(1, min(CAP, int(n)))] for p, n in it['fx'].items()) + (f', {it["extra_ru"]}' if it.get('extra_ru') else '')
            if e.kind == 'worn':
                bits.append(f'на тебе {it["name"].lower()} — {what}; он выбрал это для тебя')
            elif e.kind == 'temp':
                bits.append(f'действует «{it["name"]}» ({_left(e, now)}): {what}')
            elif e.kind == 'salon':
                bits.append(f'ты была в салоне: {what}')
            elif e.kind == 'perm':
                bits.append(f'ты сделала это сама, давно хотела: {what}')
            else:
                bits.append(f'результат «{it["name"]}»: {what}')
        if not bits:
            return ''
        return ('ТВОЯ ФИГУРА СЕЙЧАС: ' + '; '.join(bits) + '. Ты это чувствуешь и тебе нравится; упоминай изредка и '
                'естественно (как сидит одежда, как он смотрит), без анатомических подробностей.')
    except Exception:
        return ''

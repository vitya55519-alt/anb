"""V3.116.52 (owner: «Главное проработай хорошо мир сталкера»): the story engine of a world as data.

«Новый Свет» got the plot (③ forks, the finale, four endings, the album, a new run) and the risk thread (② «👁 Риск»)
first; this module is their per-world spec, so ``world_plot`` and ``world_risk`` run any world that has one:

- ``new_world_colonies`` — built lazily from the original tables of ``world_plot`` / ``world_risk`` / ``new_world``;
- ``stalker`` («Сталкер: Зона») — six chapter crossroads in the Zone, four endings with their art, the people who can
  catch them (Сыч behind the counter, Хмурый at the fire, Professor Круглов, Кузьмич the trader, the patrol…), and
  the Zone's own event ``☢️ Выброс``: sirens, a red sky and a run for shelter (the bunker, a village cellar, the depot).

Everything stays between adults and by choice: being seen is a thrill, a bribe is a bit of loot for a distraction, and
the Zone stays non-graphic — no wounds, sickness, blood or corpses; danger is a siren, a shimmer and a reason to hold
each other.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

STALKER_ID = 'stalker'
NW_ID = 'new_world_colonies'
# V3.116.53 («Делай все в одном… идем к финишу»): every other preset world got its own story — six crossroads, four
# endings with their art, an album, new runs and the people who can catch them. Their data is JSON
# (data/story_worlds/<id>.json); 🦴 goblins (admin-only), 🏠 life (its own NTR/NTS mechanics) and ✍️ custom stay out.
DATA_DIR = Path(__file__).resolve().parent.parent / 'data' / 'story_worlds'
MORE_IDS = ('medieval', 'dark_fantasy', 'space', 'cyberpunk', 'pirates', 'zombie', 'japan', 'ottoman', 'arctic',
            'heatwave', 'island', 'pompeii', 'invisible', 'wrong_number', 'closet', 'lottery', 'no_rules', 'virus',
            'victorian', 'vikings')   # V3.116.79


@dataclass
class Story:
    world_id: str
    name: tuple                 # (ru, en)
    nodes: dict                 # chapter -> {'q': (ru, en), 'opts': [10-tuples], 'final'?}
    endings: dict               # branch -> 10-tuple (emoji, tag ru/en, title ru/en, art, hint ru/en, epilogue ru/en)
    fallback_refs: tuple
    gen: dict                   # the side character -> genitive («от Сыча»)
    threats: dict               # place -> (who ru, who en, role ru, fork q, quiet exit, paid exit, crisis q)
    heat: dict                  # place -> step of the thread per message
    npc_where: dict             # place -> where the side character is right now (en)
    default_place: str
    crisis_opts: tuple = ()
    low: dict = field(default_factory=dict)       # how the side character reads mid-sentence («Сыч», «патруль»)
    emission: dict | None = None                  # the Zone's ☢️ event (stalker only)
    outdoor: frozenset = frozenset()
    sex: dict = field(default_factory=dict)       # V3.116.53: who -> 'm' | 'f' | 'p' (a group) for the verb forms

    # ── the world's own tables ──
    def chapters(self) -> list[tuple]:
        if self.world_id == NW_ID:
            from services import new_world as nw
            return list(nw.CHAPTERS)
        if self.world_id == STALKER_ID:
            from services import extra_worlds
            return list(extra_worlds.CHAPTERS[STALKER_ID])
        from services import my_world   # V3.116.53: the world's own chapters (the old worlds got theirs from the JSON)
        return list(my_world.CHAPTERS.get(self.world_id) or ())

    def loc(self, key: str, en: bool = False) -> str:
        """The place's label with its emoji («🍺 Бар «Сотка»»)."""
        if self.world_id == NW_ID:
            from services import new_world as nw
            p = nw.LOCATIONS.get(key)
            return (p[1] if en else p[0]) if p else key
        if self.world_id == STALKER_ID:
            from services import world_places
            p = world_places.PLACES.get(STALKER_ID, {}).get(key)
            return (p[1] if en else p[0]) if p else key
        from services import my_world
        p = (my_world.PLACE_WORLDS.get(self.world_id) or ({}, ''))[0].get(key)
        return (p[1] if en else p[0]) if p else key

    def loc_plain(self, key: str, en: bool = False) -> str:
        return re.sub(r'^[^\wА-Яа-яЁё«]+', '', self.loc(key, en)).strip()

    def unlock_on_visit(self, key: str) -> str:
        """The look a first visit opens for good («Новый Свет» shores); '' — none."""
        if self.world_id != NW_ID or not key:
            return ''
        from services import new_world as nw
        return nw.regional_unlock(key)

    def outfit_name(self, oid: str, en: bool = False) -> str:
        if self.world_id != NW_ID:
            return ''
        from services import new_world as nw
        o = nw.BY_ID.get(oid)
        return (o[3] if en else o[2]) if o else ''

    def chapter_outfits(self, n: int, en: bool = False) -> list[str]:
        """The world looks that open in chapter ``n`` (1-based) — the world's chapter wardrobe."""
        if self.world_id == NW_ID:
            return []
        from services import my_world_wear
        return [(r[3] if en else r[2]) for r in my_world_wear.CHAPTER_WARDROBE.get(self.world_id, []) if int(r[0]) == n]

    def v(self, who: str, m: str, f: str, p: str) -> str:
        """V3.116.53: the verb form that agrees with the side character («застал» / «застала» / «застали»)."""
        return {'f': f, 'p': p}.get(self.sex.get(who, 'm'), m)

    def who_low(self, who: str) -> str:
        return self.low.get(who, who.lower())


# ───────────────────────── «Сталкер: Зона» ─────────────────────────

# (id, label ru, label en, place, branch, weight, risk delta, 18+, memory ru, memory en)
STALKER_NODES: dict[int, dict] = {
    1: {'q': ('На рассвете выходим в Зону. Как идём к «Сотке»?', 'We enter the Zone at dawn. How do we get to the Sotka?'),
        'opts': [
            ('fire', '💞 Досидеть у костра до рассвета', '💞 Stay by the fire till dawn', 'sk_camp', 'rom', 2, 0, False,
             'Встретили рассвет у костра на Кордоне', 'we met the dawn by the fire at the Cordon'),
            ('wire', '🗡 Пролезть под колючкой мимо поста', '🗡 Slip under the wire past the army post', 'sk_bar', 'reb',
             2, 10, False, 'Пролезли под колючкой мимо военного поста', 'we slipped under the barbed wire past the army post'),
            ('tunnel', '🤫 Тайной тропой через старый тоннель', '🤫 A secret path through the old tunnel', 'sk_bar', 'sec',
             2, -10, False, 'Прошли в Зону тайной тропой через тоннель', 'we entered the Zone by a secret path through the old tunnel'),
            ('bag', '🔥 Один спальник на двоих', '🔥 One sleeping bag for two', 'sk_camp', 'pas', 2, 5, True,
             'Делили один спальник у костра на Кордоне', 'we shared one sleeping bag by the fire at the Cordon'),
        ]},
    2: {'q': ('Сыч даёт заказ: артефакт «Жар» из Рыжего леса. Что делаем?',
              'Сыч offers a job: the «Heat» artifact from the Red Forest. What do we do?'),
        'opts': [
            ('dance', '💞 Сначала танец — только со мной', '💞 First a dance — only with me', 'sk_bar', 'rom', 2, 5, False,
             'Танцевали в «Сотке» под старый джукбокс', 'we danced in the Sotka to the old jukebox'),
            ('job', '🗡 Взять заказ и идти ночью', '🗡 Take the job and go at night', 'sk_forest', 'reb', 2, 10, False,
             'Взяли заказ Сыча и ушли в Рыжий лес ночью', "we took Сыч's job and went into the Red Forest at night"),
            ('map', '🤫 Купить у Кузьмича карту тайных троп', "🤫 Buy Kuzmich's map of hidden paths", 'sk_depot', 'sec', 2, -10,
             False, 'Купили у Кузьмича карту тайных троп', "we bought Kuzmich's map of hidden paths"),
            ('back', '🔥 Ускользнуть в подсобку бара', '🔥 Slip into the back room of the bar', 'sk_bar', 'pas', 2, 10, True,
             'Ускользнули вдвоём в подсобку «Сотки»', 'we slipped into the back room of the Sotka together'),
        ]},
    3: {'q': ('«Жар» греет ей ладонь, а небо над лесом начинает краснеть. Что дальше?',
              'The Heat warms her palm and the sky over the forest begins to redden. What now?'),
        'opts': [
            ('give', '💞 Отдать «Жар» ей — пусть греет', '💞 Give her the Heat — let it warm her', 'sk_lab', 'rom', 2, 0,
             False, 'Грелись «Жаром» всю дорогу до бункера', 'we kept warm with the Heat all the way to the bunker'),
            ('sell', '🗡 Продать «Жар» Сычу втридорога', '🗡 Sell the Heat to Сыч at triple price', 'sk_bar', 'reb', 2, 10,
             False, 'Продали «Жар» Сычу втридорога', 'we sold the Heat to Сыч at triple the price'),
            ('cache', '🤫 Спрятать «Жар» в тайнике депо', '🤫 Hide the Heat in a cache at the depot', 'sk_depot', 'sec', 2,
             -10, False, 'Спрятали «Жар» в тайнике старого депо', 'we hid the Heat in a cache at the old depot'),
            ('skin', '🔥 Приложить «Жар» к её коже', '🔥 Hold the Heat against her skin', 'sk_decon', 'pas', 2, 5, True,
             'Забыли про выброс, пока «Жар» грел её кожу', 'we forgot the emission while the Heat warmed her skin'),
        ]},
    4: {'q': ('Выброс прошёл, небо светлеет. Куда идём, пока Зона тихая?',
              'The emission has passed and the sky is clearing. Where to while the Zone is quiet?'),
        'opts': [
            ('wheel', '💞 К колесу обозрения — встречать закат', '💞 To the Ferris wheel for the sunset', 'sk_town', 'rom',
             2, 0, False, 'Встречали закат у колеса обозрения', 'we watched the sunset by the Ferris wheel'),
            ('roof', '🗡 На крышу высотки над мёртвым городом', '🗡 Up a high-rise roof over the dead town', 'sk_town',
             'reb', 2, 10, False, 'Залезли на крышу высотки над мёртвым городом', 'we climbed a high-rise roof over the dead town'),
            ('village', '🤫 Тихо уйти в брошенную деревню', '🤫 Slip away to the abandoned village', 'sk_village', 'sec', 2,
             -10, False, 'Тихо ушли в брошенную деревню', 'we slipped away quietly to the abandoned village'),
            ('bunk', '🔥 Не вылезать с койки до утра', '🔥 Stay on the bunk till morning', 'sk_lab', 'pas', 2, 5, True,
             'Не вылезали с койки в бункере до утра', 'we stayed on the bunker bunk till morning'),
        ]},
    5: {'q': ('Она рассказала, зачем пришла в Зону. Как идём к Сердцу?',
              'She told you why she came to the Zone. How do we go to the Heart?'),
        'opts': [
            ('hands', '💞 Рука в руке, без оглядки', '💞 Hand in hand, no looking back', 'sk_heart', 'rom', 2, 0, False,
             'Шли к Сердцу Зоны рука в руке', 'we walked to the Heart of the Zone hand in hand'),
            ('first', '🗡 Обогнать всех и дойти первыми', '🗡 Outrun everyone and get there first', 'sk_heart', 'reb', 2,
             10, False, 'Обогнали всех сталкеров на пути к Сердцу', 'we outran every stalker on the way to the Heart'),
            ('lake', '🤫 В обход через озеро, чтобы никто не видел', '🤫 Round the lake, unseen', 'sk_lake', 'sec', 2, -10,
             False, 'Обошли всех тайной тропой вдоль озера', 'we went round everyone by the secret path along the lake'),
            ('swim', '🔥 Сначала искупаться в озере ночью', '🔥 First a night swim in the lake', 'sk_lake', 'pas', 2, 5, True,
             'Купались в озере Зоны под звёздами', 'we swam in the Zone lake under the stars'),
        ]},
    6: {'final': True,
        'q': ('Кристалл Сердца Зоны исполнит одно желание. Что загадываем?',
              'The crystal of the Heart grants one wish. What do we wish for?'),
        'opts': [
            ('out', '💞 Выйти из Зоны вместе — навсегда', '💞 Leave the Zone together — for good', 'sk_heart', 'rom', 3, 0,
             False, 'Загадали выйти из Зоны вместе', 'we wished to leave the Zone together'),
            ('legend', '🗡 Стать легендой Зоны', '🗡 Become the legend of the Zone', 'sk_heart', 'reb', 3, 0, False,
             'Загадали стать легендой Зоны', 'we wished to become the legend of the Zone'),
            ('secret', '🤫 Не говорить желание вслух', '🤫 Keep the wish unspoken', 'sk_heart', 'sec', 3, 0, False,
             'Загадали желание, не сказав его вслух', 'we made a wish without saying it aloud'),
            ('night', '🔥 «Хочу эту ночь — без конца»', '🔥 "I want this night — without end"', 'sk_heart', 'pas', 3, 0,
             True, 'Загадали ночь без конца', 'we wished for a night without end'),
        ]},
}

STALKER_ENDINGS: dict[str, tuple] = {
    'rom': ('💞', 'Романтика', 'Romance', 'За Периметр вдвоём', 'Beyond the Perimeter together', 'sk_end_rom.jpg',
            'Выбирай нежность и друг друга, а не хабар и славу', 'Choose tenderness and each other over loot and glory',
            'Шлагбаум Кордона остаётся за спиной, впереди — рассвет над жёлтым полем. {her} крепче сжимает твою руку: '
            '«Помнишь, ⟦{r1}⟧? А ⟦{r2}⟧… Зона отпустила нас — вдвоём». Счётчик молчит, и ей впервые не страшно.',
            'The Cordon gate stays behind, a dawn over a yellow field ahead. {her} squeezes your hand tighter: "Do you '
            'remember ⟦{r1}⟧? And ⟦{r2}⟧… The Zone let us go — together." The counter is silent, and for the first time '
            'she is not afraid.'),
    'reb': ('🗡', 'Бунт', 'Rebellion', 'Легенда Зоны', 'Legend of the Zone', 'sk_end_reb.jpg',
            'Иди первым, рискуй, бери самый ценный хабар', 'Go first, take risks, grab the richest loot',
            'Закат над мёртвым городом, вы стоите на крыше высотки, а в «Сотке» уже поют про вас песни. {her} поднимает '
            'светящийся артефакт к небу: «Помнишь, ⟦{r1}⟧? А ⟦{r2}⟧… Теперь Зона знает наши имена!»',
            'Sunset over the dead town, you stand on a high-rise roof, and the Sotka already sings songs about you. {her} '
            'raises a glowing artifact to the sky: "Do you remember ⟦{r1}⟧? And ⟦{r2}⟧… Now the Zone knows our names!"'),
    'pas': ('🔥', 'Страсть', 'Passion', 'Ночь после Выброса', 'The Night After the Emission', 'sk_end_pas.jpg',
            'Чаще выбирай риск и близость, чем осторожность', 'Choose risk and closeness over caution',
            'Небо в круглом окошке бункера из багрового становится розовым. {her} лениво тянется под зелёным одеялом: '
            '«Помнишь, ⟦{r1}⟧? А ⟦{r2}⟧… Пусть выбросы гремят хоть каждую ночь — лишь бы с тобой».',
            'The sky in the round bunker window turns from crimson to pink. {her} stretches lazily under the green '
            'blanket: "Do you remember ⟦{r1}⟧? And ⟦{r2}⟧… Let the emissions roar every night — as long as it is with you."'),
    'sec': ('🗝', 'Тайна', 'Secret', 'Кристалл, о котором никто не узнает', 'The crystal nobody will know of',
            'sk_end_sec.jpg',
            'Храни секрет: прячься, откупайся хабаром, ищи тайные тропы', 'Keep the secret: hide, pay with loot, find hidden paths',
            'Ночь у озера, кристалл тихо светится у неё в ладонях. {her} кладёт голову тебе на плечо: «Помнишь, ⟦{r1}⟧? '
            'А ⟦{r2}⟧… Пусть сталкеры ищут Сердце Зоны хоть сто лет. Наша тайна — только наша».',
            'Night by the lake, the crystal glows softly in her palms. {her} rests her head on your shoulder: "Do you '
            'remember ⟦{r1}⟧? And ⟦{r2}⟧… Let the stalkers search for the Heart for a hundred years. Our secret is ours '
            'alone."'),
}

STALKER_FALLBACK = (('как всё началось у костра на Кордоне', 'how it all began by the fire at the Cordon'),
                    ('как тикал счётчик и пахло дымом костра', 'how the counter ticked and the air smelled of campfire smoke'))

# place -> (who ru, who en, role ru, fork question, quiet exit, paid exit, crisis question)
STALKER_THREATS = {
    'sk_camp': ('Хмурый', 'Khmury the guide', 'проводник у костра на Кордоне',
                'Хмурый поднялся от костра и смотрит в вашу сторону', '🤫 Отойти за палатки',
                '🪙 Отвлечь его тушёнкой и гитарой', 'Хмурый с фонарём прямо у вашей палатки. Что делаешь?'),
    'sk_bar': ('Сыч', 'Сыч the barman', 'бармен «Сотки»',
               'Сыч протирает стойку и косится прямо на вас', '🤫 Уйти в тёмный угол у джукбокса',
               '🪙 Сунуть Сычу хабар — пусть отвернётся', 'Сыч заглянул в подсобку. Что делаешь?'),
    'sk_lab': ('Круглов', 'Professor Kruglov', 'профессор из бункера учёных',
               'Профессор Круглов идёт по коридору к лаборатории', '🤫 Выключить лампу',
               '🪙 Отдать профессору образец «Медузы»', 'Профессор открыл дверь лаборатории. Что делаешь?'),
    'sk_decon': ('Дежурный', 'the duty lab assistant', 'дежурный лаборант бункера',
                 'Дежурный лаборант стучит по трубам душевой', '🤫 Выключить воду и замереть',
                 '🪙 Подкупить дежурного банкой тушёнки', 'Дежурный заглянул в дезактивацию. Что делаешь?'),
    'sk_town': ('Ворон', 'Voron the lone stalker', 'сталкер-одиночка',
                'Сталкер Ворон бродит между пустых домов', '🤫 Спрятаться за ржавым автобусом',
                '🪙 Бросить Ворону наводку на тайник', 'Ворон вышел из-за угла прямо к вам. Что делаешь?'),
    'sk_forest': ('Патруль', 'an army patrol', 'военный патруль на опушке',
                  'Сквозь рыжие сосны мелькают фонари патруля', '🤫 Залечь в рыжую хвою',
                  '🪙 Оставить патрулю «пропуск» — флягу и тушёнку', 'Луч фонаря упёрся прямо в вас. Что делаешь?'),
    'sk_village': ('Дед Матвей', 'old Matvey', 'самосёл из брошенной деревни',
                   'Дед Матвей кряхтит у колодца совсем рядом', '🤫 Задуть свечи',
                   '🪙 Отнести деду консервы — пусть идёт спать', 'Дед Матвей стучит в окно избы. Что делаешь?'),
    'sk_lake': ('Рыбак', 'a stalker fisherman', 'сталкер-рыбак',
                'Рыбак-сталкер идёт вдоль берега с удочкой', '🤫 Уйти в камыши',
                '🪙 Отдать рыбаку блесну-артефакт', 'Рыбак вышел на пирс прямо к вам. Что делаешь?'),
    'sk_depot': ('Кузьмич', 'Kuzmich the trader', 'торговец из старого депо',
                 'Торговец Кузьмич гремит ключами у своего вагона', '🤫 Спрятаться в старом вагоне',
                 '🪙 Купить у Кузьмича что-нибудь ненужное', 'Кузьмич заглянул в вагон с фонарём. Что делаешь?'),
    'sk_heart': ('Ворон', 'Voron the lone stalker', 'сталкер-одиночка, что идёт следом',
                 'Ворон крадётся следом к Сердцу Зоны', '🤫 Укрыться в серебристом тумане',
                 '🪙 Отдать Ворону свой хабар', 'Ворон вышел из тумана прямо к вам. Что делаешь?'),
}
STALKER_GEN = {'Хмурый': 'Хмурого', 'Сыч': 'Сыча', 'Круглов': 'профессора Круглова', 'Дежурный': 'дежурного',
               'Ворон': 'Ворона', 'Патруль': 'патруля', 'Дед Матвей': 'деда Матвея', 'Рыбак': 'рыбака',
               'Кузьмич': 'Кузьмича'}
STALKER_LOW = {'Хмурый': 'Хмурый', 'Сыч': 'Сыч', 'Круглов': 'профессор Круглов', 'Ворон': 'Ворон',
               'Кузьмич': 'Кузьмич', 'Дед Матвей': 'дед Матвей'}
STALKER_HEAT = {'sk_bar': 9, 'sk_camp': 6, 'sk_lab': 5, 'sk_decon': 4, 'sk_depot': 4, 'sk_town': 3, 'sk_forest': 3,
                'sk_village': 2, 'sk_lake': 1, 'sk_heart': 0}
STALKER_WHERE = {
    'sk_camp': 'tunes a guitar by the campfire a few steps away',
    'sk_bar': 'wipes the counter of ammo crates across the room',
    'sk_lab': 'walks the bunker corridor with a clipboard',
    'sk_decon': 'checks the pipes right behind the shower wall',
    'sk_town': 'wanders between the empty blocks',
    'sk_forest': 'combs the red pines with flashlights',
    'sk_village': 'potters about by the well outside',
    'sk_lake': 'fishes along the reedy shore',
    'sk_depot': 'rattles his keys by his trading wagon',
    'sk_heart': 'follows somewhere in the silver mist',
}
STALKER_CRISIS = (('hide', '🤫 Затаиться и замереть', 'риск → 35%', None),
                  ('bribe', '🪙 Откупиться хабаром', 'риск → 20% · 3 хода под защитой 🛡', None),
                  ('stay', '🔥 Рискнуть и остаться', 'риск → 55% · на волосок', 0))

# ☢️ Выброс: sirens, a red sky, a run for shelter — the chapter «Выброс» always has one; under the open sky it may come
# at any time from chapter 2 (once a chapter). Exits: (id, label ru, label en, shelter, hint ru, hint en, memory ru,
# memory en, what she lives next (en), branch it leans to)
STALKER_EMISSION = {
    'q': ('☢️ Сирена! Небо наливается красным — выброс через пять минут. Где укрываемся?',
          '☢️ Sirens! The sky turns red — the emission hits in five minutes. Where do we shelter?'),
    'kick': ('☢️ выброс', '☢️ emission'),
    'from_ch': 2, 'force_ch': 4, 'chance': 0.06,
    'opts': (
        ('bunker', '🧪 Бегом в бункер учёных', '🧪 Run to the scientists\' bunker', 'sk_lab',
         'риск ↓ · одна койка на двоих', 'risk ↓ · one bunk for two',
         'Пережидали выброс в бункере учёных', 'how we waited out the emission in the scientists\' bunker',
         "they ran into the scientists' bunker as the emission hit: the steel door shut, the sky burns red in the round "
         'window, one narrow bunk for two, the professor busy with his instruments', 'rom'),
        ('cellar', '🏚 В подвал брошенной избы', '🏚 Into the cellar of an abandoned house', 'sk_village',
         'риск ↓↓ · никого вокруг', 'risk ↓↓ · nobody around',
         'Пережидали выброс в подвале брошенной избы', 'how we waited out the emission in an abandoned cellar',
         'they hid from the emission in the cellar of an abandoned village house: candles, an old quilt, the ground '
         'humming above, nobody for miles', 'pas'),
        ('depot', '🚂 Под бетон старого депо', '🚂 Under the concrete of the old depot', 'sk_depot',
         'риск ↓ · Кузьмич рядом', 'risk ↓ · Kuzmich nearby',
         'Пережидали выброс в вагоне старого депо', 'how we waited out the emission in a wagon of the old depot',
         'they sheltered from the emission in an old wagon of the depot: the red light through the broken roof, '
         "Kuzmich grumbling behind the wall, her shoulder pressed to his", 'sec'),
    ),
}


def _stalker() -> Story:
    from services import world_places
    places = world_places.PLACES.get(STALKER_ID, {})
    return Story(world_id=STALKER_ID, name=('Сталкер: Зона', 'Stalker: The Zone'), nodes=STALKER_NODES,
                 endings=STALKER_ENDINGS, fallback_refs=STALKER_FALLBACK, gen=STALKER_GEN, threats=STALKER_THREATS,
                 heat=STALKER_HEAT, npc_where=STALKER_WHERE, default_place='sk_camp', crisis_opts=STALKER_CRISIS,
                 low=STALKER_LOW, emission=STALKER_EMISSION,
                 outdoor=frozenset(k for k, v in places.items() if v[4]))


def _new_world() -> Story:
    from services import new_world as nw
    from services import world_plot as wp
    from services import world_risk as wr
    return Story(world_id=nw.WORLD_ID, name=('Новый Свет', 'New World'), nodes=wp.NODES, endings=wp.ENDINGS,
                 fallback_refs=wp.FALLBACK_REFS, gen=wp._GEN, threats=wr.THREATS, heat=wr.PLACE_HEAT,
                 npc_where=nw.NPC_WHERE, default_place='havana_tavern', crisis_opts=wr.CRISIS_OPTS,
                 low={'Купец': 'купец'}, outdoor=nw.OUTDOOR)


def _load(world_id: str) -> dict | None:
    try:
        return json.loads((DATA_DIR / f'{world_id}.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _from_json(world_id: str) -> Story | None:
    """V3.116.53: a world's story from data/story_worlds/<id>.json (the same tables as «Сталкер», as lists)."""
    d = _load(world_id)
    if not d:
        return None
    from services import my_world
    places = (my_world.PLACE_WORLDS.get(world_id) or ({}, ''))[0]
    return Story(world_id=world_id, name=tuple(d['name']),
                 nodes={int(k): {**v, 'q': tuple(v['q']), 'opts': [tuple(o) for o in v['opts']]}
                        for k, v in d['nodes'].items()},
                 endings={k: tuple(v) for k, v in d['endings'].items()},
                 fallback_refs=tuple(tuple(r) for r in d['fallback_refs']), gen=dict(d.get('gen') or {}),
                 threats={k: tuple(v) for k, v in d['threats'].items()}, heat=dict(d.get('heat') or {}),
                 npc_where=dict(d.get('npc_where') or {}), default_place=d['default_place'],
                 crisis_opts=tuple(tuple(c) for c in d.get('crisis') or ()), low=dict(d.get('low') or {}),
                 sex=dict(d.get('sex') or {}), outdoor=frozenset(k for k in places if k in my_world.OUTDOOR_LOCATIONS))


def extra_chapters() -> dict[str, list[tuple]]:
    """V3.116.53: the chapters of the old worlds (medieval, dark fantasy, space…) that had none before the story."""
    out = {}
    for wid in MORE_IDS:
        d = _load(wid) or {}
        if d.get('chapters'):
            out[wid] = [tuple(c) for c in d['chapters']]
    return out


IDS = (NW_ID, STALKER_ID) + MORE_IDS
_CACHE: dict[str, Story] = {}


def get(world_id: str | None) -> Story | None:
    """The story spec of a world, or None when the world has no story engine."""
    wid = str(world_id or '')
    if wid not in IDS:
        return None
    if wid not in _CACHE:
        sp = _stalker() if wid == STALKER_ID else _new_world() if wid == NW_ID else _from_json(wid)
        if sp is None:
            return None
        _CACHE[wid] = sp
    return _CACHE[wid]


def nw() -> Story:
    return get(NW_ID)


def applies(world: dict | None) -> bool:
    return bool(world) and get(str(world.get('world_id') or '')) is not None

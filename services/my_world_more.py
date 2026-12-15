"""V3.116.3: owner — «добавь 10 штук одежды и кнопок в мирах для фото».

+10 outfits (👗 «Гардероб мира») and +10 photo scene buttons («📸 Сцены») for every preset world.
my_world_wear appends them to WARDROBE / SCENES, so ids, prices and the photo flow stay the same.
Adults only (25+); private scenes are marked (18+) and stay behind the same gate as the old ones.
Dark worlds keep the clean, attractive look (no dirt, no wounds) — see my_world.DARK_NEGATIVE.
"""
from __future__ import annotations

_NC = ', no coat, no bag'

# world -> [(emoji, ru, en, price, prompt)]
MORE_WARDROBE: dict[str, list[tuple]] = {
    'ottoman': [
        ('🌙', 'Ночная рубашка из шёлка гарема', 'Harem silk nightgown', 400, 'a long sheer ivory silk harem nightgown with a plunging neckline, gold embroidery at the hem, bare shoulders' + _NC),
        ('💃', 'Костюм танцовщицы живота', 'Belly dancer costume', 450, 'a jeweled red belly dancer bra top with deep cleavage, a low coin hip belt, a sheer slit chiffon skirt, bare midriff' + _NC),
        ('👑', 'Наряд валиде-султан', "Valide sultan's robe", 500, 'a luxurious deep green velvet Ottoman robe open at the chest over a gold corset, a jeweled crown, long sheer sleeves, deep cleavage' + _NC),
        ('🌹', 'Розовый шёлковый энтари', 'Rose silk entari', 350, 'a fitted rose silk Ottoman entari gown with a very low neckline, pearl buttons undone to the waist, a sash belt' + _NC),
        ('🕊', 'Белая вуаль и лиф', 'White veil and bodice', 400, 'a white pearl-embroidered bodice with deep cleavage, a sheer white veil over the hair and shoulders, a long slit skirt' + _NC),
        ('🍇', 'Платье для пира', 'Feast gown', 350, 'a burgundy brocade Ottoman feast gown with an off-shoulder neckline, gold belt, sheer sleeves' + _NC),
        ('🐎', 'Наряд для конной прогулки', 'Riding outfit', 300, 'a short fitted Ottoman riding kaftan open at the chest over a silk blouse, tight trousers, tall soft boots, deep cleavage' + _NC),
        ('🌊', 'Мокрый шёлк после купания в Босфоре', 'Wet silk after a swim', 450, 'a thin wet ivory silk shift clinging to the body after a swim, bare shoulders, loose wet hair, gold anklets, deep cleavage' + _NC),
        ('💎', 'Рубиновые цепочки на тело', 'Ruby body chains', 500, 'gold body chains with rubies over a tiny silk bandeau and a low sheer skirt, bare midriff, bare shoulders, deep cleavage' + _NC),
        ('🧿', 'Синий кафтан нараспашку', 'Open blue kaftan', 400, 'an open sapphire silk kaftan worn loose over bare skin with a gold sash at the hips, deep neckline, bare legs' + _NC),
    ],
    'medieval': [
        ('🌲', 'Платье лесной ведуньи', "Forest herbalist's dress", 350, 'a soft moss-green linen dress laced loosely at a deep neckline, bare shoulders, herb pouch on a belt, barefoot' + _NC),
        ('🎭', 'Маскарадный наряд', 'Masquerade gown', 450, 'a black and gold medieval masquerade gown with a plunging corset, bare shoulders, a lace eye mask, deep cleavage' + _NC),
        ('⚔️', 'Наряд оруженосца', "Squire's tunic", 300, 'a short belted squire tunic with a deep laced neckline, tight leggings, knee boots, a short sword at the hip' + _NC),
        ('🪶', 'Наряд менестрельши', "Minstrel's outfit", 350, 'a colorful minstrel bodice with deep cleavage over a loose shirt falling off one shoulder, a short skirt, a lute strap' + _NC),
        ('🧶', 'Шерстяная накидка на сорочку', 'Wool shawl over a chemise', 300, 'a thin linen chemise slipping off one shoulder under a soft wool shawl, bare legs, warm fireside, deep cleavage' + _NC),
        ('💙', 'Голубое турнирное платье', 'Tournament blue gown', 400, 'a sky-blue silk tournament gown with a low square neckline and a tight laced bodice, a favor ribbon on the sleeve' + _NC),
        ('🍯', 'Платье медовухи', "Mead-maid's dress", 350, 'a honey-colored low-cut bodice over a white blouse pulled off the shoulders, short skirt, an apron, deep cleavage' + _NC),
        ('🏰', 'Бархатный халат принцессы', "Princess's velvet robe", 450, 'a loose crimson velvet robe with fur trim worn open over a sheer chemise, bare legs, a thin gold circlet, deep cleavage' + _NC),
        ('🐍', 'Наряд отравительницы', "Poisoner's gown", 450, 'a dark emerald silk gown with a plunging neckline, poison ring, black lace gloves, a high slit' + _NC),
        ('❄️', 'Белые меха на голое тело', 'White furs over bare skin', 500, 'soft white furs draped over bare shoulders and wrapped around the body like a short dress, bare legs, candlelight, deep cleavage' + _NC),
    ],
    'dark_fantasy': [
        ('🦋', 'Крылья феи и прозрачное платье', 'Fairy wings and sheer dress', 400, 'a sheer shimmering fairy dress with a plunging neckline, translucent glowing wings, bare legs, flower crown' + _NC),
        ('🩸', 'Корсет охотницы на вампиров', "Vampire hunter's corset", 450, 'a black leather vampire hunter corset with deep cleavage, silver stakes on the belt, a short skirt, thigh-high boots' + _NC),
        ('👁', 'Мантия пророчицы', "Seeress's mantle", 400, 'a sheer violet seeress mantle open over a fitted bodice with deep cleavage, silver eye pendant, bare shoulders' + _NC),
        ('🌹', 'Платье чёрной розы', 'Black rose gown', 450, 'a black velvet gown with rose embroidery, a plunging neckline to the waist, sheer sleeves, a high slit' + _NC),
        ('🧜\u200d♀️', 'Наряд морской сирены', 'Siren outfit', 450, 'a pearl and shell bra top with deep cleavage, a sheer sea-green skirt with high slits, wet hair, pearls' + _NC),
        ('🗡', 'Наряд ассасинки гильдии', 'Guild assassin outfit', 400, 'a tight dark leather assassin bodysuit laced at a low neckline, a hood, crossed dagger belts, thigh-high boots' + _NC),
        ('👻', 'Платье призрачной невесты', 'Ghost bride gown', 450, 'a pale translucent ghostly bridal gown with a plunging neckline and a long torn-edge veil, soft glow' + _NC),
        ('🔮', 'Наряд гадалки', "Fortune teller's outfit", 350, 'a deep purple fortune teller bodice with coins, bare midriff, a long slit skirt, many bracelets, a head scarf, deep cleavage' + _NC),
        ('🦊', 'Наряд девы-лисицы', 'Fox maiden outfit', 400, 'a short russet silk dress with a deep neckline, soft fox ears and a fluffy tail, bare shoulders, barefoot' + _NC),
        ('⛓', 'Наряд демонической королевы', 'Demon queen outfit', 500, 'a black and crimson demon queen corset with deep cleavage, curved horns, a sheer cape, long gloves, high slits' + _NC),
    ],
    'space': [
        ('🛰', 'Комбинезон исследовательницы', "Explorer's suit", 350, 'a fitted sand-colored explorer suit unzipped to the sternum, utility harness, tall boots, deep cleavage' + _NC),
        ('🎖', 'Парадная форма адмирала', "Admiral's dress uniform", 450, 'a white admiral dress uniform jacket with gold trim worn open over a low-cut top, a short pencil skirt, gloves, deep cleavage' + _NC),
        ('🧬', 'Халат учёной-генетика', "Geneticist's lab coat", 350, 'a sleek white futuristic lab coat open over a tight low-cut bodysuit, glowing badge, thigh-high boots, deep cleavage' + _NC),
        ('🌺', 'Наряд с курортной планеты', 'Resort planet swimwear', 400, 'an iridescent futuristic bikini with a sheer flowing wrap, bare midriff, glowing anklets, barefoot, deep cleavage' + _NC),
        ('🎤', 'Платье галактической певицы', 'Galactic singer dress', 450, 'a sequined starlight mini dress with a plunging neckline and open back, glowing microphone headset' + _NC),
        ('🛡', 'Лёгкая броня телохранительницы', 'Bodyguard light armor', 400, 'a sleek black light armor top with deep cleavage, bare midriff, tight armored pants, a holster' + _NC),
        ('🍷', 'Шёлковое платье дипломата', "Diplomat's silk gown", 450, 'a long liquid-silver silk gown with a plunging neckline and a thigh slit, alien jewelry' + _NC),
        ('🔧', 'Топ и шорты техника реактора', 'Reactor tech set', 300, 'a tight cropped tank with a low neckline, high-waist cargo shorts, tool belt, fingerless gloves' + _NC),
        ('💜', 'Неоновое бельё каюты', 'Cabin neon lingerie', 500, 'a futuristic lace lingerie set with thin glowing seams, a sheer open robe, bare legs, deep cleavage' + _NC),
        ('❄️', 'Термокостюм для ледяной планеты', 'Ice planet thermosuit', 350, 'a tight white thermal suit unzipped low at the chest, a fur-trimmed hood down, tall boots, deep cleavage' + _NC),
    ],
    'cyberpunk': [
        ('🐍', 'Голографическое платье-змея', 'Holo snake dress', 450, 'a tight holographic scale mini dress with a plunging neckline, side cut-outs, platform heels' + _NC),
        ('🏍', 'Костюм гонщицы', 'Street racer suit', 400, 'a tight neon racing suit unzipped to the navel over a sports bra, platform boots, fingerless gloves, deep cleavage' + _NC),
        ('🎧', 'Наряд диджейки', 'DJ outfit', 350, 'a cropped mesh top with deep cleavage, glowing headphones, tiny vinyl shorts, fishnet tights, platform boots' + _NC),
        ('🤖', 'Корпус киборга-компаньонки', 'Cyborg companion shell', 500, 'a glossy white cyborg bodysuit with glowing seams and translucent panels, plunging neckline, high-cut hips' + _NC),
        ('💼', 'Костюм корпоратки нараспашку', 'Corpo suit, open', 400, 'a sharp black corporate blazer worn open over a lace bralette, a tight pencil skirt with a slit, heels, deep cleavage' + _NC),
        ('🍜', 'Кимоно-бомбер с рынка', 'Night market kimono bomber', 300, 'a neon kimono-style bomber jacket open over a tight crop top, micro shorts, thigh-high socks, sneakers, deep cleavage' + _NC),
        ('🔫', 'Наряд наёмницы', 'Mercenary outfit', 400, 'a tight leather tactical corset with deep cleavage, harness straps, cargo micro shorts, thigh holster, boots' + _NC),
        ('💄', 'Латексное платье хостес', 'Latex hostess dress', 450, 'a glossy red latex mini dress with a plunging neckline and long gloves, sheer stockings, heels' + _NC),
        ('🌧', 'Прозрачный дождевик на бельё', 'Clear raincoat over lingerie', 500, 'a transparent neon-edged raincoat open over black lace lingerie, thigh-high boots, wet hair, deep cleavage' + _NC),
        ('🧪', 'Халат риппердока', "Ripperdoc's coat", 350, 'a short white clinic coat open over a tight low-cut top, glowing cyber-implants on the arms, a mini skirt, deep cleavage' + _NC),
    ],
    'pirates': [
        ('🧜\u200d♀️', 'Наряд русалки с ракушками', 'Mermaid shell top', 450, 'a seashell and pearl bikini top with deep cleavage, a sheer sea-green wrap skirt slit to the hip, wet hair' + _NC),
        ('🗡', 'Наряд абордажницы', 'Boarding fighter', 400, 'a red bandana, a tight leather bodice laced low, a short skirt with a cutlass belt, thigh-high boots, deep cleavage' + _NC),
        ('👑', 'Платье губернаторской дочки', "Governor's daughter gown", 450, 'a pale blue silk colonial gown with a very low neckline pushed up by a corset, lace sleeves off the shoulders' + _NC),
        ('🌴', 'Саронг и цветы', 'Sarong and flowers', 300, 'a short floral sarong tied low on the hips, a tiny bandeau top, a flower behind the ear, barefoot, deep cleavage' + _NC),
        ('🍾', 'Наряд хозяйки рома', "Rum mistress outfit", 350, 'an open black vest over a white shirt tied under the chest, deep cleavage, tight breeches, a rum bottle on the belt' + _NC),
        ('🎻', 'Платье для бала на корабле', 'Ship ball gown', 450, 'a crimson silk ball gown with a plunging neckline and bare shoulders, gold jewelry, lantern light' + _NC),
        ('🔭', 'Наряд впередсмотрящей', 'Lookout outfit', 300, 'a short belted linen shirt-dress unlaced to the chest, bare legs, a spyglass, barefoot on the rigging, deep cleavage' + _NC),
        ('⛓', 'Платье пленницы в цепях', 'Captive in silk chains', 500, 'a torn white silk shift slipping off the shoulders, decorative gold chains on the wrists, bare legs, deep cleavage' + _NC),
        ('🦈', 'Купальник ныряльщицы за жемчугом', "Pearl diver's swimwear", 400, 'a simple wet linen bandeau and low tied wrap, a pearl net bag on the hip, wet skin, bare legs, deep cleavage' + _NC),
        ('🧭', 'Камзол капитанши', "Captain's frock coat", 450, 'a long burgundy captain frock coat open over a lace corset with deep cleavage, tight breeches, tall boots' + _NC),
    ],
    'zombie': [
        ('🏍', 'Байкерские шорты и топ', 'Biker shorts and top', 350, 'a tight black cropped tank with a low neckline, leather biker shorts, fingerless gloves, combat boots, clean skin' + _NC),
        ('🎖', 'Армейская майка и камуфляж', 'Army tank and camo', 300, 'a tight olive army tank top with deep cleavage, low camo cargo pants, dog tags, combat boots, clean skin' + _NC),
        ('🩺', 'Медицинская форма выжившей', 'Survivor medic scrubs', 350, 'a tight short-sleeve scrub top unzipped low, short scrub shorts, a medic pouch on the belt, sneakers, clean skin, deep cleavage' + _NC),
        ('🏊', 'Купальник у бассейна на крыше', 'Rooftop pool swimsuit', 450, 'a high-cut black one-piece swimsuit with a plunging neckline, wet hair, bare legs, a rifle leaning nearby' + _NC),
        ('🧥', 'Только его худи', 'Only his hoodie', 400, "an oversized grey men's hoodie worn alone, slipping off one shoulder, bare long legs, thick socks, clean skin" + _NC),
        ('👗', 'Вечернее платье из ТЦ', 'Mall evening dress', 450, 'a red satin evening dress found in a dead mall, plunging neckline, high slit, combat boots, clean skin' + _NC),
        ('🔦', 'Комбинезон механика', 'Mechanic overalls', 300, 'denim overalls with one strap down over a tight white crop top, bare midriff, work boots, clean skin, deep cleavage' + _NC),
        ('🛁', 'Полотенце после душа', 'Towel after the shower', 450, 'only a white towel wrapped low around the body after a bucket shower, damp hair, bare shoulders and legs, deep cleavage' + _NC),
        ('🌾', 'Клетчатая рубашка фермерши', "Farm girl's plaid", 350, 'a red plaid shirt tied under the chest, deep cleavage, denim cut-off shorts, cowboy boots, clean skin' + _NC),
        ('🌙', 'Шёлковая сорочка из бутика', 'Boutique silk slip', 500, 'a black silk slip dress from an abandoned boutique, thin straps, deep neckline, bare legs, candlelight' + _NC),
    ],
    'japan': [
        ('🏮', 'Наряд гейши', 'Geisha kimono', 500, 'an ornate red geisha kimono worn low off the shoulders with a deep neckline, a wide gold obi, kanzashi pins' + _NC),
        ('🥷', 'Облегающий наряд куноити', 'Kunoichi outfit', 450, 'a tight black kunoichi outfit with a deep wrap neckline, bare thighs, arm guards, tabi boots' + _NC),
        ('⚔️', 'Хакама и открытое кимоно самурайки', 'Samurai hakama', 400, 'a white kimono top loosely open at the chest over dark hakama trousers, a katana at the hip, deep cleavage' + _NC),
        ('🎐', 'Летняя юката с веером', 'Summer yukata with fan', 300, 'a light blue summer yukata with goldfish print, loose obi, open neckline, a paper fan, geta' + _NC),
        ('🦊', 'Наряд кицунэ', 'Kitsune outfit', 450, 'a short white and red silk kimono slipping off the shoulders, soft fox ears and nine fluffy tails, deep cleavage' + _NC),
        ('♨️', 'Полотенце онсэна', 'Onsen towel', 450, 'only a small white onsen towel held at the chest, damp skin, hair pinned up, steam, deep cleavage' + _NC),
        ('🌺', 'Кимоно ойран', 'Oiran kimono', 500, 'a lavish layered oiran kimono open wide at the chest, a front-tied obi, tall geta, many hairpins, deep cleavage' + _NC),
        ('🍶', 'Наряд хозяйки чайного дома', 'Teahouse hostess', 350, 'a fitted dark plum kimono with a loosened collar showing cleavage, a slit at the thigh, a sake tray' + _NC),
        ('🎎', 'Ночное нагадзюбан', 'Nagajuban underkimono', 400, 'a thin pale pink silk nagajuban under-kimono loosely tied, deep neckline, bare legs, lantern light' + _NC),
        ('🌸', 'Хаори на голое тело', 'Haori over bare skin', 450, 'a short embroidered silk haori jacket worn open over bare skin, a thin obi cord, bare legs, deep cleavage' + _NC),
    ],
}

# world -> [(scene id, emoji, ru, en, private, location prompt)]
MORE_SCENES: dict[str, list[tuple]] = {
    'ottoman': [
        ('w_ot5', '🛶', 'Каик на Босфоре', 'Caique on the Bosphorus', False, 'a gilded Ottoman caique boat on the Bosphorus at sunset with silk cushions'),
        ('w_ot6', '🕌', 'Двор Голубой мечети', 'Mosque courtyard', False, 'a marble Ottoman courtyard with arches and blue Iznik tiles at golden hour'),
        ('w_ot7', '🛍', 'Гранд-базар', 'Grand Bazaar', False, 'a vaulted Ottoman Grand Bazaar alley with lanterns, silk and spices'),
        ('w_ot8', '📜', 'Дворцовая библиотека', 'Palace library', False, 'an Ottoman palace library with carved wooden shelves, scrolls and oil lamps'),
        ('w_ot9', '🌳', 'Фонтан под кипарисами', 'Fountain under cypresses', False, 'a marble fountain under cypress trees in a moonlit Ottoman garden'),
        ('w_ot10', '💃', 'Танец в гареме (18+)', 'Dance in the harem (18+)', True, 'a dim Ottoman harem hall with silk drapes, cushions, incense smoke and lamplight, dancing'),
        ('w_ot11', '🛏', 'Ложе под балдахином (18+)', 'Canopy divan (18+)', True, 'a low silk divan under a gold canopy with rose petals and oil lamps'),
        ('w_ot12', '🛁', 'Мраморная ванна с лепестками (18+)', 'Marble bath with petals (18+)', True, 'a carved marble bath full of rose petals and steam in a private chamber'),
        ('w_ot13', '🌙', 'На крыше дворца ночью (18+)', 'Palace rooftop at night (18+)', True, 'a palace rooftop with carpets and cushions under the stars above Istanbul'),
        ('w_ot14', '🪞', 'У зеркала в покоях (18+)', 'By the chamber mirror (18+)', True, 'an ornate gold-framed mirror in an Ottoman bedchamber with lamplight'),
    ],
    'medieval': [
        ('w_market', '🛒', 'На ярмарке', 'At the fair', False, 'a lively medieval fair with colorful tents, ribbons and torches at dusk'),
        ('w_tourney', '🏇', 'На турнире', 'At the tournament', False, 'a medieval jousting field with banners, tents and a crowd in the stands'),
        ('w_chapel', '⛪', 'В разрушенной часовне', 'In the ruined chapel', False, 'a ruined medieval chapel with ivy, broken arches and moonlight'),
        ('w_ballroom', '💃', 'На балу в замке', 'At the castle ball', False, 'a candlelit medieval great hall during a ball with musicians and banners'),
        ('w_garden', '🌹', 'В розовом саду замка', 'In the castle rose garden', False, 'a walled medieval rose garden with a stone fountain at sunset'),
        ('w_river', '🌊', 'Купание в лесной реке (18+)', 'Bathing in the forest river (18+)', True, 'a secluded forest river with a small waterfall and sunbeams'),
        ('w_tent', '⛺', 'В шатре рыцаря (18+)', "In the knight's tent (18+)", True, "a knight's tent at night with furs, candles and armor on a stand"),
        ('w_secret', '🗝', 'В тайном ходе (18+)', 'In the secret passage (18+)', True, 'a narrow candlelit secret stone passage behind a tapestry'),
        ('w_furs', '🐻', 'На шкурах у камина (18+)', 'On furs by the hearth (18+)', True, 'thick bear furs in front of a roaring castle hearth'),
        ('w_tower', '🌙', 'В башне при луне (18+)', 'In the tower by moonlight (18+)', True, 'a round castle tower room with a narrow window full of moonlight and a bed'),
    ],
    'dark_fantasy': [
        ('w_ruins', '🏛', 'В эльфийских руинах', 'In the elven ruins', False, 'overgrown white elven ruins with glowing vines at twilight'),
        ('w_crystal', '💎', 'В хрустальной пещере', 'In the crystal cave', False, 'a cave of huge glowing crystals in violet light'),
        ('w_graveyard', '🦇', 'На готическом кладбище', 'In the gothic graveyard', False, 'a misty gothic graveyard with stone angels under a blood moon'),
        ('w_dragon', '🐉', 'У логова дракона', "At the dragon's lair", False, "a dragon's lair with piles of gold and a sleeping dragon in the shadows"),
        ('w_market', '🧪', 'На рынке зелий', 'At the potion market', False, 'a night potion market with glowing bottles and lanterns in a fantasy city'),
        ('w_throne', '😈', 'На тёмном троне (18+)', 'On the dark throne (18+)', True, 'a black obsidian throne in a candlelit demon hall with red drapes'),
        ('w_mirror', '🪞', 'У заколдованного зеркала (18+)', 'By the enchanted mirror (18+)', True, 'a tall enchanted mirror glowing in a dark witch bedchamber'),
        ('w_petals', '🌸', 'На ложе из лепестков (18+)', 'On a bed of petals (18+)', True, 'a bed of glowing flower petals in a moonlit fairy glade'),
        ('w_rain', '🌧', 'Под колдовским дождём (18+)', 'Under the witch rain (18+)', True, 'warm glowing rain in a dark enchanted forest at night'),
        ('w_coffin', '🕯', 'В крипте графини (18+)', "In the countess's crypt (18+)", True, 'a candlelit gothic crypt with velvet drapes and a carved stone bed'),
    ],
    'space': [
        ('w_garden', '🌿', 'В оранжерее станции', 'In the station greenhouse', False, 'a lush hydroponic greenhouse on a space station with a window onto stars'),
        ('w_ring', '🪐', 'На смотровой у колец', 'Ring viewing deck', False, 'an observation deck with a giant ringed planet filling the window'),
        ('w_hangar', '🛩', 'В ангаре у истребителя', 'In the hangar by the fighter', False, 'a starfighter hangar with glowing lights and a sleek ship'),
        ('w_market', '🛍', 'На рынке чужой планеты', 'Alien planet market', False, 'a colorful alien bazaar under two suns with strange fruits'),
        ('w_beach', '🏖', 'На пляже курортной планеты', 'Resort planet beach', False, 'a pink sand beach on a resort planet with a violet sea and two moons'),
        ('w_pod', '💤', 'В криокапсуле (18+)', 'In the cryo pod (18+)', True, 'an open glowing cryo pod in a dim blue starship bay'),
        ('w_pool', '🌊', 'В бассейне станции (18+)', 'In the station pool (18+)', True, 'a glowing pool on a space station under a dome of stars'),
        ('w_holo', '✨', 'В голографической комнате (18+)', 'In the holodeck (18+)', True, 'a holodeck showing a tropical night, soft neon grid lines'),
        ('w_bunk', '🛏', 'На койке пилота (18+)', "On the pilot's bunk (18+)", True, 'a narrow pilot bunk in a dim cockpit cabin with stars outside'),
        ('w_spa', '🧖', 'В спа-капсуле (18+)', 'In the spa pod (18+)', True, 'a futuristic spa chamber with warm mist and soft violet light'),
    ],
    'cyberpunk': [
        ('w_market', '🍜', 'На ночном рынке', 'At the night market', False, 'a crowded neon night market with ramen stalls and holograms in the rain'),
        ('w_club', '🎧', 'В неоновом клубе', 'In the neon club', False, 'a packed cyberpunk nightclub with lasers and a holographic DJ'),
        ('w_garage', '🏍', 'В гараже с байком', 'In the bike garage', False, 'a neon-lit garage with a futuristic motorcycle and tools'),
        ('w_train', '🚝', 'В ночном монорельсе', 'On the night monorail', False, 'an empty neon monorail car speeding through the megacity at night'),
        ('w_alley', '🌧', 'В дождливом переулке', 'In the rainy alley', False, 'a rainy neon alley with glowing signs and steam'),
        ('w_capsule', '🛏', 'В капсульном отеле (18+)', 'In the capsule hotel (18+)', True, 'a cramped capsule hotel pod with pink neon light'),
        ('w_vr', '🕶', 'В VR-кресле (18+)', 'In the VR chair (18+)', True, 'a dark room with a VR chair, cables and glowing screens'),
        ('w_shower', '🚿', 'В неоновом душе (18+)', 'In the neon shower (18+)', True, 'a glass shower lit by neon pink and blue light with steam'),
        ('w_window', '🏙', 'У панорамного окна (18+)', 'By the panoramic window (18+)', True, 'a floor-to-ceiling window over the neon city at night in a dark apartment'),
        ('w_lovehotel', '💗', 'В лав-отеле (18+)', 'In the love hotel (18+)', True, 'a themed love hotel room with a round bed and neon hearts'),
    ],
    'pirates': [
        ('w_mast', '🔭', 'На вантах у мачты', 'On the rigging', False, 'the rigging of a tall pirate ship mast above the sea at sunset'),
        ('w_market', '🦜', 'На портовом рынке', 'At the port market', False, 'a colorful Caribbean port market with parrots and fruit'),
        ('w_fort', '🏰', 'В старом форте', 'In the old fort', False, 'an old stone sea fort with cannons overlooking a turquoise bay'),
        ('w_wreck', '⚓', 'У затонувшего корабля', 'By the shipwreck', False, 'a shipwreck on a white sand beach at golden hour'),
        ('w_waterfall', '💦', 'У водопада в джунглях', 'At the jungle waterfall', False, 'a jungle waterfall pool on a tropical island'),
        ('w_bath', '🛁', 'В капитанской ванне (18+)', "In the captain's bath (18+)", True, 'a copper bathtub in a lantern-lit captain cabin'),
        ('w_sand', '🏝', 'На песке под звёздами (18+)', 'On the sand under stars (18+)', True, 'a deserted beach at night with a campfire and stars'),
        ('w_cave', '💎', 'В пещере с сокровищами (18+)', 'In the treasure cave (18+)', True, 'a hidden sea cave full of gold, lit by torches'),
        ('w_storm', '⛈', 'В каюте во время шторма (18+)', 'In the cabin in a storm (18+)', True, 'a swaying ship cabin in a storm, lanterns and rain on the windows'),
        ('w_bow', '🌅', 'На носу корабля на рассвете (18+)', 'On the bow at dawn (18+)', True, 'the bow of a pirate ship at dawn over a calm sea'),
    ],
    'zombie': [
        ('w_pool', '🏊', 'У бассейна на крыше', 'At the rooftop pool', False, 'a rooftop pool of an empty hotel above the silent city at sunset'),
        ('w_library', '📚', 'В заброшенной библиотеке', 'In the abandoned library', False, 'an abandoned city library with sunlight through dusty windows'),
        ('w_bus', '🚌', 'В старом автобусе', 'In the old bus', False, 'inside an abandoned city bus turned into a camp with blankets'),
        ('w_church', '⛪', 'В пустой церкви', 'In the empty church', False, 'an empty church with candles and colored light through stained glass'),
        ('w_bridge', '🌉', 'На последнем мосту', 'On the last bridge', False, 'an empty highway bridge over the river at golden hour'),
        ('w_hotel', '🛏', 'В люксе заброшенного отеля (18+)', 'In the abandoned hotel suite (18+)', True, 'an abandoned luxury hotel suite with a big bed and candles'),
        ('w_tent', '⛺', 'В палатке у костра (18+)', 'In the tent by the fire (18+)', True, 'a camping tent lit by a campfire in a quiet forest'),
        ('w_boutique', '👗', 'В примерочной бутика (18+)', 'In the boutique fitting room (18+)', True, 'a fitting room in an abandoned boutique with a mirror and soft light'),
        ('w_lake', '🌊', 'Купание в озере (18+)', 'Swimming in the lake (18+)', True, 'a quiet lake at sunset far from the city'),
        ('w_truck', '🚚', 'В кузове пикапа под звёздами (18+)', 'Pickup bed under stars (18+)', True, 'the bed of an old pickup truck with blankets under the stars'),
    ],
    'japan': [
        ('w_bamboo', '🎋', 'В бамбуковой роще', 'In the bamboo grove', False, 'a tall green bamboo grove with sunbeams'),
        ('w_torii', '⛩', 'У ворот тории', 'At the torii gates', False, 'a path of red torii gates on a mountain at dusk'),
        ('w_festival', '🎆', 'На летнем фестивале', 'At the summer festival', False, 'a Japanese summer festival with lanterns, stalls and fireworks'),
        ('w_bridge', '🌉', 'На мостике над прудом', 'On the pond bridge', False, 'a red wooden bridge over a koi pond in a Japanese garden'),
        ('w_dojo', '🥋', 'В додзё', 'In the dojo', False, 'a quiet wooden dojo with paper screens and a katana stand'),
        ('w_bath', '🛁', 'В деревянной офуро (18+)', 'In the wooden ofuro (18+)', True, 'a wooden ofuro bathtub with steam and lanterns'),
        ('w_geisha', '🏮', 'В комнате гейши (18+)', "In the geisha's room (18+)", True, 'a dim geisha room with silk screens, sake and lanterns'),
        ('w_rain', '🌧', 'На энгаве под дождём (18+)', 'On the engawa in the rain (18+)', True, 'a wooden engawa porch in warm summer rain at night'),
        ('w_sakura', '🌸', 'Под сакурой ночью (18+)', 'Under sakura at night (18+)', True, 'under a blooming sakura tree at night with falling petals and lanterns'),
        ('w_ryokan', '🛏', 'В рёкане (18+)', 'In the ryokan (18+)', True, 'a ryokan room with futon, tatami and a view of a misty mountain'),
    ],
}


def extend(wardrobe: dict, scenes: dict) -> None:
    """Append the extras once (idempotent): new outfit names / scene ids only."""
    for wid, rows in MORE_WARDROBE.items():
        have = {r[1] for r in wardrobe.setdefault(wid, [])}
        wardrobe[wid].extend(r for r in rows if r[1] not in have)
    for wid, rows in MORE_SCENES.items():
        have = {r[0] for r in scenes.setdefault(wid, [])}
        scenes[wid].extend(r for r in rows if r[0] not in have)

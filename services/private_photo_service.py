"""
V3.45.0 — Фото «наедине» и «Косплей» — монетизация через персики.

Отдельная категория фото, доступная на ЛЮБОМ уровне отношений за персики.
Не заменяет бесплатную прогрессию по уровням — дополняет её.

Категории:
- 💋 Фото наедине: бельё, арт-нюдо, ролевые сцены, пикантная одежда
- 🎭 Косплей: 25 образов из игр/аниме/поп-культуры

Цены:
- 2 бесплатных фото/день (1 наедине + 1 косплей)
- После лимита: 2 персика за фото
- Hot Pass: 5/25/80 персиков (день/неделя/месяц) — 2 бесплатных фото/день суммарно
"""

import logging
import os
import hashlib
import json
import random
import re
import uuid
import asyncio
import aiohttp
from datetime import datetime, timedelta, date, timezone
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict
from sqlalchemy import select, func
from services import place_fit
from services.db import SessionLocal
from models.app_models import User, PrivateGallery
from services.user_service import ensure_user
from services.heroine_label import stamp as _her
from config import (
    PRIVATE_PHOTO_FREE_DAILY,
    COSPLAY_PHOTO_FREE_DAILY,
    PRIVATE_PHOTO_PEACH_COST,
    EXPLICIT_PHOTO_PEACH_COST,
    COSPLAY_PHOTO_PEACH_COST,
    HOT_PASS_DAY_PEACHES,
    HOT_PASS_WEEK_PEACHES,
    HOT_PASS_MONTH_PEACHES,
    HOT_PASS_FREE_DAILY,
    SPICYAPI_KEY,
    SPICYAPI_BASE_URL,
    SPICYAPI_IMAGE_MODEL,
    SPICYAPI_T2I_MODEL,
    SPICYAPI_RESOLUTION,
    SPICYAPI_ENABLE_THINKING,
    SPICYAPI_IMAGE_TIMEOUT,
    SPICYAPI_ESTIMATED_COST_USD,
    SPICYAPI_QWEN_EDIT_COST_USD,
    CHARACTER_ID,
    PUBLIC_BASE_URL,
)
from services import spend_service  # V3.56.0: ledger every billed SpicyAPI job

logger = logging.getLogger(__name__)


# ─── Категории и типы фото ─────────────────────────────────────────────────────

def _fetish_types() -> list:
    """V3.165.0 (#104): the types of «фото по фетишу» ARE the themes he picks in
    «🎭 Фетиши», so the gallery can name the frame it saved. The theme emoji leads
    the label, like every other type button."""
    try:
        from services import fetish_mode
        return [{'id': k, 'name_ru': f'{emoji} {ru}', 'name_en': f'{emoji} {en}'}
                for k, emoji, ru, en, _d, _o in fetish_mode.FETISHES]
    except Exception:
        return []


# V3.165.0 (#104): a frame whose prompt carries his fetish theme goes to the
# UNCENSORED engine, exactly like the nude categories — the owner's rule for
# this product is «движок не должен фильтровать промпт».
ADULT_RENDER_CATEGORIES = frozenset({'fully_nude', 'nude_art', 'fetish'})

# V3.75.0: «Фантазия» — his words outrank every added wardrobe tag. A dense-clothing
# request (wedding dress, suit, uniform, armor) never gets lingerie / sheer / nipple tags.
_DENSE_CLOTHES = re.compile(
    r'wedding dress|bridal|\bsuit\b|business suit|uniform|armou?r|ball gown|evening gown|'
    r'свадебн|костюм|форм[аеуы]|доспех|брон[яи]|вечернее платье|деловой', re.I)
_ASKED_REVEALING = re.compile(
    r'nude|naked|topless|bare|lingerie|sheer|transparent|see-through|nipple|bikini|underwear|'
    r'голая|голой|обнаж|прозрачн|бель[её]|без одежды|топлес|купальник', re.I)
CLOTHED_FANTASY_NEGATIVE = 'nightgown, lingerie, sheer fabric, transparent clothes, see-through'


def theme_is_dense_clothing(theme: str) -> bool:
    t = theme or ''
    return bool(t and _DENSE_CLOTHES.search(t) and not _ASKED_REVEALING.search(t))


def theme_forbids_revealing(theme: str) -> bool:
    """True when he did not ask for sheer / nipples / lingerie himself."""
    t = theme or ''
    return bool(t and not _ASKED_REVEALING.search(t))


# Фото «наедине» — категории
PRIVATE_PHOTO_CATEGORIES = {
    "lingerie": {
        "name_ru": "👙 В белье",
        "name_en": "🩲 Lingerie",
        "types": [
            {"id": "lace", "name_ru": "🖤 Кружевной комплект", "name_en": "Lace set"},
            {"id": "silk", "name_ru": "🤍 Шёлковый комплект", "name_en": "🤍 Silk set"},
            {"id": "corset", "name_ru": "❤️ Корсет и чулки", "name_en": "❤️ Corset + stockings"},
            {"id": "bodysuit", "name_ru": "🩱 Боди", "name_en": "🩱 Bodysuit"},
            {"id": "stockings", "name_ru": "🧦 Чулки с подвязками", "name_en": "🧦 Stockings + garters"},
            {"id": "braziliana", "name_ru": "🍑 Бразильские трусики", "name_en": "🩳 Brazilian"},
            {"id": "bows", "name_ru": "🎀 Бельё с бантиками", "name_en": "Lingerie with bows"},
            {"id": "fishnet", "name_ru": "🕸️ Бельё в сетку", "name_en": "🕸️ Fishnet lingerie"},
            {"id": "corset_garter", "name_ru": "🖤 Корсет, пояс и чулки", "name_en": "Corset + garter belt", "prompt": "satin lace-up corset with garter belt and thigh-high stockings"},
            {"id": "mesh_bodysuit", "name_ru": "🕸 Боди-сетка", "name_en": "Mesh bodysuit", "prompt": "sheer black mesh bodysuit"},
            {"id": "harness", "name_ru": "⛓ Портупея", "name_en": "Harness set", "prompt": "strappy black harness lingerie set"},
            {"id": "silk_slip", "name_ru": "🥂 Шёлковая комбинация", "name_en": "Silk slip", "prompt": "silk slip lingerie with lace trim"},
            {"id": "sheer_robe", "name_ru": "🪽 Прозрачный пеньюар", "name_en": "Sheer robe", "prompt": "sheer lace robe worn open over matching lingerie"},
            {"id": "leather_set", "name_ru": "🖤 Кожаное бельё", "name_en": "Faux leather set", "prompt": "black faux leather strappy bra and panties"},
            {"id": "sporty", "name_ru": "🏃 Спортивное", "name_en": "Sporty set", "prompt": "tight sporty cotton bralette and high-cut thong"},
            {"id": "micro", "name_ru": "🔥 Микро-бикини", "name_en": "Micro set", "prompt": "tiny micro string lingerie set"},
            {"id": "babydoll", "name_ru": "🩷 Бэби-долл", "name_en": "Babydoll", "prompt": "sheer chiffon babydoll with lace cups and a matching thong"},
            {"id": "teddy", "name_ru": "🖤 Кружевное тедди", "name_en": "Lace teddy", "prompt": "one-piece lace teddy with a plunging neckline and high-cut legs"},
            {"id": "cutout", "name_ru": "✂️ Боди с вырезами", "name_en": "Cut-out bodysuit", "prompt": "bodysuit with bold side and chest cut-outs"},
            {"id": "open_cup", "name_ru": "🔥 Бюстье без чашек", "name_en": "Open-cup bustier", "prompt": "open-cup lace bustier with a matching thong"},
            {"id": "garter_skirt", "name_ru": "🎀 Пояс-юбочка с чулками", "name_en": "Garter skirt", "prompt": "short lace garter skirt over a thong with thigh-high stockings"},
            {"id": "satin_pajama", "name_ru": "🌙 Атласная пижамка", "name_en": "Satin shorts set", "prompt": "satin camisole and tiny satin shorts"},
            {"id": "crop_tee", "name_ru": "👕 Его футболка на голое тело", "name_en": "His T-shirt", "prompt": "an oversized men's white T-shirt slipping off one shoulder over a thong"},
            {"id": "bandeau", "name_ru": "🎗 Бандо и стринги", "name_en": "Bandeau + thong", "prompt": "strapless bandeau bra with a string thong"},
            {"id": "chain", "name_ru": "⛓️ Бельё с цепочками", "name_en": "Chain lingerie", "prompt": "delicate body chains over a minimal triangle bra and thong"},
            {"id": "latex", "name_ru": "🖤 Латекс", "name_en": "Latex set", "prompt": "glossy latex bra and high-waist panties"},
            {"id": "velvet", "name_ru": "🍷 Бархатный комплект", "name_en": "Velvet set", "prompt": "plush velvet balconette bra and high-cut briefs"},
            {"id": "pearl", "name_ru": "🤍 Жемчужные стринги", "name_en": "Pearl thong", "prompt": "lace bralette with a pearl-string thong"},
            {"id": "bridal", "name_ru": "👰 Свадебное бельё", "name_en": "Bridal set", "prompt": "white lace bridal bra, garter belt, stockings and a sheer veil"},
            {"id": "kimono", "name_ru": "🌸 Кимоно-халатик", "name_en": "Short kimono", "prompt": "short silk kimono robe tied loosely over matching lingerie"},
            {"id": "bodystocking", "name_ru": "🕸 Комбинезон-сетка", "name_en": "Bodystocking", "prompt": "full sheer fishnet bodystocking"},
            {"id": "vintage", "name_ru": "📻 Винтаж пин-ап", "name_en": "Vintage pin-up", "prompt": "vintage high-waist panties, pointed bra, garters and seamed stockings"},
            {"id": "sport_mesh", "name_ru": "🏃‍♀️ Спорт-топ и шортики", "name_en": "Sport top + shorts", "prompt": "tight cropped sports top and tiny booty shorts"},
            {"id": "strappy_cage", "name_ru": "🖤 Бельё-клетка", "name_en": "Cage lingerie", "prompt": "strappy cage bra with a matching criss-cross thong"},
            {"id": "sheer_shirt", "name_ru": "🤍 Прозрачная рубашка", "name_en": "Sheer shirt", "prompt": "an unbuttoned sheer white shirt over matching lingerie"},
            {"id": "ribbon", "name_ru": "🎁 Лента-подарок", "name_en": "Gift ribbon", "prompt": "a wide satin ribbon tied around her like a gift over a tiny bra and thong"},
        ]
    },
    "nude_art": {
        "name_ru": "🎨 Красивое ню",
        "name_en": "🎨 Art nude",
        "types": [
            {"id": "sunset", "name_ru": "🌅 Силуэт на закате", "name_en": "🌅 Sunset silhouette"},
            {"id": "shower", "name_ru": "🚿 Под душем", "name_en": "🚿 In shower"},
            {"id": "bath", "name_ru": "🛁 В ванной", "name_en": "🛁 In bath"},
            {"id": "mirror", "name_ru": "🪞 Отражение в зеркале", "name_en": "🪞 Mirror reflection"},
            {"id": "moonlight", "name_ru": "🌙 При луне", "name_en": "🌙 Moonlight"},
            {"id": "underwater", "name_ru": "🌊 Под водой", "name_en": "Underwater"},
            {"id": "artistic", "name_ru": "🖌️ Как на картине", "name_en": "🎨 Artistic nude"},
            {"id": "garden", "name_ru": "🌿 В саду", "name_en": "🌿 In garden"},
            {"id": "cave", "name_ru": "🪨 В гроте", "name_en": "🌋 In cave"},
            {"id": "marble", "name_ru": "🏛️ Как античная статуя", "name_en": "🏛️ Marble statue"},
            {"id": "studio", "name_ru": "🖼️ В мастерской художника", "name_en": "🎨 In studio"},
            {"id": "field", "name_ru": "🌾 В поле", "name_en": "🌾 In field"},
            {"id": "snow", "name_ru": "❄️ На снегу", "name_en": "❄️ In snow"},
            {"id": "petals", "name_ru": "🌹 Ванна с лепестками", "name_en": "🪷 Bath with petals"},
            {"id": "space", "name_ru": "🌌 Среди звёзд", "name_en": "🌌 Space"},
            {"id": "cliff", "name_ru": "🏔️ На скале", "name_en": "🏔️ On cliff"},
            {"id": "backstage", "name_ru": "🎪 За кулисами", "name_en": "🎪 Backstage"},
            {"id": "fabric", "name_ru": "🤍 На белом фоне", "name_en": "🤍 On white"},
        ]
    },
    "roleplay": {
        "name_ru": "🎭 Сюжетная сцена",
        "name_en": "🎭 Roleplay scene",
        "types": [
            {"id": "bath_candles", "name_ru": "🕯️ Ванна при свечах", "name_en": "🛁 Bath with candles"},
            {"id": "morning_kitchen", "name_ru": "☕ Утро на кухне", "name_en": "Morning in kitchen"},
            {"id": "massage", "name_ru": "💆 Массаж", "name_en": "💆 Massage"},
            {"id": "library", "name_ru": "📚 В библиотеке", "name_en": "Library"},
            {"id": "after_workout", "name_ru": "💪 После тренировки", "name_en": "️ After workout"},
            {"id": "backstage", "name_ru": "🎭 За кулисами", "name_en": "🎭 Backstage"},
            {"id": "elevator", "name_ru": "🛗 Застряли в лифте", "name_en": "🛗 Elevator stuck"},
            {"id": "hotel", "name_ru": "🏨 Номер в отеле", "name_en": "🏨 Hotel room"},
            {"id": "shower_silhouette", "name_ru": "🚿 Душ вдвоём", "name_en": "🚿 Shared shower"},
            {"id": "private_dance", "name_ru": "💃 Приватный танец", "name_en": "🎭 Private dance"},
            {"id": "photoshoot", "name_ru": "📸 Фотосессия", "name_en": "📸 Photoshoot"},
            {"id": "rain", "name_ru": "🌧️ Промокла под дождём", "name_en": "🌧️ Got wet"},
            {"id": "lazy_sunday", "name_ru": "🛏️ Ленивое воскресенье", "name_en": "🛏️ Lazy Sunday"},
            {"id": "movie", "name_ru": "🎬 Кино вдвоём", "name_en": "🎬 Movie together"},
            {"id": "wine", "name_ru": "🍷 Вечер с вином", "name_en": "Wine tasting"},
            {"id": "beach", "name_ru": "🏖️ Пляж после заката", "name_en": "🏖️ Beach after sunset"},
            {"id": "costume_help", "name_ru": "👗 Помоги с костюмом", "name_en": "🎭 Costume help"},
            {"id": "rooftop", "name_ru": "🌃 Ночь на крыше", "name_en": "Rooftop at night"},
        ]
    },
    "suggestive": {
        "name_ru": "😏 Пикантно в одежде",
        "name_en": "Suggestive clothed",
        "types": [
            {"id": "shirt", "name_ru": "👔 В твоей рубашке", "name_en": "Men's shirt"},
            {"id": "coat", "name_ru": "🧥 Пальто на голое тело", "name_en": "Coat on bare body"},
            {"id": "dress", "name_ru": "👗 Вечернее платье", "name_en": "Evening dress"},
            {"id": "shorts", "name_ru": "🩳 Шортики и топ", "name_en": "Short shorts + top"},
            {"id": "wet", "name_ru": "💦 Мокрая футболка", "name_en": "Wet t-shirt"},
            # V3.60.1: owner's «подняла топ / спустила топ — видно бюстгальтер».
            {"id": "top_up", "name_ru": "👚 Подняла топ", "name_en": "Lifted top",
             "prompt": "she pulls her tight thin top up with one hand to just above her bra, her bra fully visible underneath, flat stomach, playful look into the camera; jeans or a fitted skirt below"},
            {"id": "top_down", "name_ru": "😈 Спустила топ", "name_en": "Top pulled down",
             "prompt": "the strap of her top has slipped off one shoulder and she tugs the neckline down so one cup of her bra and its strap show, teasing half-smile"},
            {"id": "open_shirt", "name_ru": "🔓 Расстёгнутая рубашка", "name_en": "Unbuttoned shirt",
             "prompt": "a fitted shirt unbuttoned halfway, the bra clearly visible between the open sides, one hand on the collar"},
            {"id": "tank_strap", "name_ru": "🎽 Майка и лямка", "name_en": "Tank top and strap",
             "prompt": "a tight thin tank top, the outline of her bra showing through the fabric and a thin bra strap slipping out at the shoulder"},
        ]
    },
    "fully_nude": {
        "name_ru": "🔥 Полностью обнажённая",
        "name_en": "Fully nude",
        # V3.165.0: the last frame price that still lived in this table (the old
        # 400 🍑) folds into the one number the owner set for every 18+ frame.
        "peach_cost": EXPLICIT_PHOTO_PEACH_COST,
        "types": [
            {"id": "bed", "name_ru": "🛏️ На кровати", "name_en": "On bed"},
            {"id": "shower", "name_ru": "🚿 В душе", "name_en": "In shower"},
            {"id": "mirror", "name_ru": "🪞 У зеркала", "name_en": "By mirror"},
            {"id": "window", "name_ru": "🪟 У окна", "name_en": "By window"},
            {"id": "bathtub", "name_ru": "🛁 В ванной", "name_en": "In bathtub"},
            {"id": "outdoor", "name_ru": "🌲 На природе", "name_en": "Outdoor"},
            {"id": "candles", "name_ru": "🕯️ При свечах", "name_en": "By candlelight"},
            {"id": "silk_sheets", "name_ru": "🤍 На шёлковых простынях", "name_en": "On silk sheets"},
        ]
    },
    # V3.165.0 (#104): «Фото по фетишу» — the theme he picked in «🎭 Фетиши» (or his
    # own words) drives her wardrobe and the scene. Not a «Наедине» category: the
    # wizard never lists it, the fetish sheet is its only door, so the price is the
    # one explicit frame price and the render goes to the uncensored engine.
    "fetish": {
        "name_ru": "🎭 По фетишу",
        "name_en": "🎭 Fetish frame",
        "peach_cost": EXPLICIT_PHOTO_PEACH_COST,
        "hidden": True,
        "types": _fetish_types(),
    },
}

# Косплей — 25 образов из игр/аниме/поп-культуры
COSPLAY_CHARACTERS = [
    {"id": "nurse", "name": "💉 Медсестра", "name_en": "💉 Nurse", "hair": "natural hair", "outfit": "sexy nurse cosplay, tight short white nurse dress unbuttoned at chest, white stockings", "accessories": "stethoscope, white nurse cap"},
    {"id": "maid", "name": "🖤 Горничная", "name_en": "🖤 French Maid", "hair": "natural hair", "outfit": "french maid cosplay, black dress with white lace apron, thigh-high stockings", "accessories": "frilly headband"},
    {"id": "police", "name": "🚔 Полицейская", "name_en": "🚔 Police Officer", "hair": "natural hair", "outfit": "female police officer cosplay, tight dark blue uniform shirt unbuttoned, short skirt", "accessories": "badge, police cap"},
    {"id": "bunny", "name": "🐰 Зайка", "name_en": "🐰 Bunny Girl", "hair": "natural hair", "outfit": "black satin bunny girl bodysuit, sheer black tights, high heels", "accessories": "bunny ears headband"},
    {"id": "catwoman", "name": "🐈‍⬛ Женщина-кошка", "name_en": "🐈‍⬛ Catwoman", "hair": "natural hair", "outfit": "tight black leather catsuit unzipped at cleavage, seductive pose", "accessories": "cat ears"},
    {"id": "office", "name": "💼 Секретарша", "name_en": "💼 Office Siren", "hair": "natural hair", "outfit": "office siren cosplay, sheer white blouse, tight black pencil skirt, stockings", "accessories": "glasses"},
    {"id": "elf_princess", "name": "🧝 Эльфийка", "name_en": "🧝 Elf Princess", "hair": "long flowing hair", "outfit": "fantasy elf princess cosplay, revealing emerald silk fantasy dress", "accessories": "pointed elf ears"},
    {"id": "vampire", "name": "🦇 Вампирша", "name_en": "🦇 Gothic Vampire", "hair": "long dark hair", "outfit": "gothic vampire cosplay, black and crimson lace corset dress", "accessories": "velvet choker"},
    {"id": "flight_attendant", "name": "✈️ Стюардесса", "name_en": "✈️ Flight Attendant", "hair": "neat styled hair", "outfit": "flight attendant cosplay, tight fitted uniform, short skirt", "accessories": "neck scarf"},
    {"id": "student", "name": "🎓 Студентка (21+)", "name_en": "🎓 College Student (21+)", "hair": "natural hair in a high ponytail", "outfit": "adult college student (21+) cosplay, knotted white shirt, short plaid skirt, knee-high socks", "accessories": "none"},
    {"id": "2b", "name": "🐱 2B (NieR: Automata)", "hair": "silver-white short bob", "outfit": "black gothic lolita dress with thigh-high slit, black thigh-high boots, black gloves", "accessories": "black blindfold over eyes"},
    {"id": "mikasa", "name": "🔴 Микаса (Attack on Titan)", "hair": "long straight black hair", "outfit": "white shirt unbuttoned at top, brown corset belt, short brown skirt, brown knee-high boots", "accessories": "brown harness straps on thighs"},
    {"id": "rei", "name": "💜 Рей Аянами (Evangelion)", "hair": "short blue bob", "outfit": "blue plugsuit (tight bodysuit) with deep V-neckline, blue and white color scheme", "accessories": "none"},
    {"id": "yor", "name": "🗡️ Йор Форджер (Spy x Family)", "hair": "long black hair in loose waves", "outfit": "black backless dress with deep side cutouts, black thigh-high heels", "accessories": "two long golden hair pins crossing at the back of head, red hair ribbon"},
    {"id": "tifa", "name": "🐉 Тифа (Final Fantasy VII)", "hair": "very long straight black hair past waist", "outfit": "white cropped tank top, black mini skirt, black suspenders", "accessories": "black leather gloves, red materia bracelet"},
    {"id": "zero_two", "name": "💋 Зеро Ту (Darling in the Franxx)", "hair": "long pink hair", "outfit": "red skin-tight bodysuit with deep cutouts at hips", "accessories": "two small red horns on top of head, white hair clip"},
    {"id": "lightning", "name": "⚡ Молния (Final Fantasy XIII)", "hair": "pink spiky short hair", "outfit": "pink and black armored corset top, short skirt, thigh-high boots", "accessories": "metal arm guard on left arm, sword on back"},
    {"id": "ahri", "name": "🦊 Ахри (League of Legends)", "hair": "long brown hair", "outfit": "white and red hanbok-inspired mini dress with deep neckline", "accessories": "brown fox ears on top of head, nine fluffy brown fox tails behind body"},
    {"id": "neko", "name": "🐱 Нэко (кошачий образ)", "hair": "natural hair", "outfit": "black latex bodysuit with front zipper pulled down to navel, black thigh-high stockings", "accessories": "black cat ears on headband, black cat tail at lower back, small bell on choker collar"},
    {"id": "sailor_moon", "name": "🌙 Сейлор Мун", "hair": "very long blonde hair in two high odango buns with long flowing tails", "outfit": "white and blue sailor mini dress with red bow, white gloves, blue knee-high boots with red trim", "accessories": "red bow on chest, golden tiara with red gem on forehead"},
    {"id": "esdeath", "name": "🔥 Эсдес (Akame ga Kill)", "hair": "long straight blue hair", "outfit": "white military-style uniform with deep V-neck, short white skirt, white thigh-high boots", "accessories": "white military cap, blue ice crystal earrings"},
    {"id": "lara", "name": "🏹 Лара Крофт (Tomb Raider)", "hair": "long brown hair in thick braid over shoulder", "outfit": "teal tight tank top, brown hot-pants, brown boots", "accessories": "two pistols in holsters on thighs, backpack"},
    {"id": "kasumi", "name": "🧊 Касуми (Dead or Alive)", "hair": "long brown hair", "outfit": "purple and silver armor-bikini with minimal coverage, purple arm guards", "accessories": "purple headband, arm guards"},
    {"id": "mai", "name": "👘 Май ШираНуи (KOF)", "hair": "long black hair in high ponytail", "outfit": "red and white sleeveless kunoichi outfit with deep cleavage opening, short skirt", "accessories": "large white fan, red hair ornaments"},
    {"id": "harley", "name": "🃏 Харли Квинн (DC)", "hair": "twin pigtails — one pink, one blue", "outfit": "red and black diamond-pattern corset, red and black hot-pants, mismatched thigh-high stockings", "accessories": "black choker with PUDDIN text, baseball bat"},
    {"id": "black_widow", "name": "🖤 Чёрная Вдова (Marvel)", "hair": "short red hair", "outfit": "black skin-tight catsuit with deep V-neckline and zipper front", "accessories": "black wrist gauntlets, utility belt"},
    {"id": "wonder_woman", "name": "⚡ Чудо-женщина (DC)", "hair": "long black wavy hair", "outfit": "red corset with golden eagle emblem, blue mini skirt with white stars, red and gold boots", "accessories": "golden tiara with red star, silver bracelets, golden lasso on hip"},
    {"id": "triss", "name": "💋 Трисс (The Witcher)", "hair": "long wavy auburn/red hair", "outfit": "deep blue velvet dress with extremely low neckline and thigh-high slit", "accessories": "none"},
    {"id": "yennefer", "name": "🖤 Йеннифэр (The Witcher)", "hair": "long black curly hair", "outfit": "black and white dress with tight corset, long sleeves, thigh-high slit", "accessories": "black choker with small pendant"},
    {"id": "aloy", "name": "🏹 Элой (Horizon)", "hair": "red hair in thick braid with small braids around", "outfit": "blue and tan tribal outfit with leather corset, short skirt, leg wraps", "accessories": "blue focus device on temple, bow on back, face paint stripes"},
    {"id": "sakura", "name": "🌸 Сакура (Naruto)", "hair": "short pink bob", "outfit": "red qipao-style mini dress with white circle on back, black shorts underneath", "accessories": "red headband with metal plate, black gloves"},
    {"id": "asuka", "name": "🔥 Аска (Evangelion)", "hair": "long red hair in twin tails", "outfit": "red plugsuit (tight bodysuit) with shoulder armor pieces, orange and red color scheme", "accessories": "orange interface headset clips on hair, red shoulder armor"},
    {"id": "rem", "name": "🎀 Рем (Re:Zero)", "hair": "short blue hair covering one eye", "outfit": "black and white maid dress with short skirt, white apron, white frilled headband", "accessories": "blue morning star weapon"},
    {"id": "ram", "name": "🌸 Рам (Re:Zero)", "hair": "short pink hair covering one eye", "outfit": "black and white maid dress with short skirt, white apron, white frilled headband", "accessories": "none"},
    {"id": "kitsune", "name": "🦊 Кицунэ (лисий образ)", "hair": "natural hair", "outfit": "short red and white kimono robe worn loosely off one shoulder, red obi sash", "accessories": "two fluffy fox ears on head, nine golden fox tails behind body, small bell on red string around neck"},
]

_REAL_PLACES = (
    "a cozy bedroom with warm lamps and soft sheets", "a sunlit modern apartment living room",
    "a stylish hotel room with a city view", "a dim bedroom lit by warm candles",
    "a candlelit bathroom with marble and steam", "a walk-in closet with a full-length mirror",
)

# V3.64.3: the owner — «пляж, балкон… вообще не вписываются» for lingerie; the
# list keeps only intimate indoor places. Old buttons with a dropped id fall
# back to a random real place in build_private_photo_prompt.
LOCATIONS = [
    {"id": "bedroom", "name_ru": "🛏️ Спальня", "name_en": "🛏️ Bedroom"},
    {"id": "bathroom", "name_ru": "🚿 Ванная", "name_en": "🚿 Bathroom"},
    {"id": "closet", "name_ru": "🪞 Гардеробная", "name_en": "🪞 Walk-in closet"},
    {"id": "candles", "name_ru": "🕯️ При свечах", "name_en": "🕯️ Candles (dark room)"},
    {"id": "hotel", "name_ru": "🏨 Отель", "name_en": "🏨 Hotel", "prompt": "a hotel room with a city view"},
    {"id": "studio", "name_ru": "📸 Фотостудия", "name_en": "📸 Photo studio", "prompt": "a styled photo studio set: warm textured backdrop in blush, beige or terracotta, a velvet armchair or draped fabric, plants and soft directional light — never a plain black void"},
    {"id": "shower", "name_ru": "🚿 В душе (в пару)", "name_en": "🚿 Steamy Shower", "prompt": "inside a glass walk-in shower, steamy foggy glass, water droplets on skin, warm moody lighting"},
    {"id": "balcony", "name_ru": "🌃 Ночной балкон", "name_en": "🌃 Night Balcony", "prompt": "luxury apartment balcony at night, city lights bokeh in background, warm evening glow"},
    {"id": "carback", "name_ru": "🚗 Заднее сиденье авто", "name_en": "🚗 Car Backseat", "prompt": "backseat of a luxury car at night, leather seats, dim neon streetlights through tinted window"},
    {"id": "sauna", "name_ru": "🧖‍♀️ Сауна / Баня", "name_en": "🧖‍♀️ Sauna", "prompt": "wooden sauna interior, warm dim light, slight steam, glowing skin"},
    {"id": "nightpool", "name_ru": "🏊‍♀️ Ночной бассейн", "name_en": "🏊‍♀️ Night Pool", "prompt": "luxury swimming pool at night, glowing underwater lights, reflections on water"},
    {"id": "office", "name_ru": "💼 Кабинет / Офис", "name_en": "💼 Office", "prompt": "modern luxury office late at night, sitting on a desk, dim desk lamp, city view"},
    {"id": "kitchen", "name_ru": "☕ Кухня утром", "name_en": "☕ Morning Kitchen", "prompt": "sunlit modern kitchen in the morning, leaning on kitchen counter, soft natural light"},
    {"id": "sunset", "name_ru": "🏖 Пляж на закате", "name_en": "🏖 Sunset Beach", "prompt": "secluded tropical beach at sunset, golden hour warm light, ocean waves"},
    {"id": "penthouse", "name_ru": "🏙 Пентхаус", "name_en": "🏙 Penthouse", "prompt": "luxury penthouse living room with floor-to-ceiling windows, night skyline view"},
    {"id": "lockerroom", "name_ru": "🚪 В раздевалке", "name_en": "🚪 Locker Room", "prompt": "private gym locker room, warm lighting, mirror in background"},
    {"id": "random", "name_ru": "🎲 Наугад", "name_en": "🎲 Random"},
]

# Настроения (8 вариантов)
MOODS = [
    {"id": "playful", "name_ru": "😏 Игривое", "name_en": "😏 Playful"},
    {"id": "morning", "name_ru": "🥱 Утреннее", "name_en": "🥱 Morning"},
    {"id": "bold", "name_ru": "💃 Дерзкое", "name_en": "💃 Bold"},
    {"id": "tender", "name_ru": "🌸 Нежное", "name_en": "Tender"},
    {"id": "passionate", "name_ru": "🔥 Страстное", "name_en": "🔥 Passionate"},
    {"id": "shy", "name_ru": "🦋 Застенчивое", "name_en": "🦋 Shy"},
    {"id": "confident", "name_ru": "👑 Уверенное", "name_en": "👑 Confident"},
    {"id": "naughty", "name_ru": "🔥 Развратное", "name_en": "🔥 Naughty", "prompt": "naughty seductive expression, biting lower lip, bedroom eyes, provocative pose"},
    {"id": "dominant", "name_ru": "😈 Доминирующее", "name_en": "😈 Dominant", "prompt": "dominant confident smirk, looking down at camera, commanding seductive gaze"},
    {"id": "submissive", "name_ru": "🥺 Покорное", "name_en": "🥺 Submissive", "prompt": "submissive needy gaze looking up at camera, slightly parted lips, vulnerable seductive pose"},
    {"id": "seductive", "name_ru": "💋 Соблазняющее", "name_en": "💋 Teasing", "prompt": "playful teasing expression, a teasing half-smile, alluring eye contact"},
    {"id": "aroused", "name_ru": "💦 Заведённое", "name_en": "💦 Aroused", "prompt": "heavily aroused expression, dewy glowing skin, parted lips, intense desiring eyes"},
    {"id": "bratty", "name_ru": "😏 Капризное", "name_en": "😏 Bratty", "prompt": "bratty pouty smirk, playful challenging look, teasing attitude"},
    {"id": "fresh", "name_ru": "🛁 После душа", "name_en": "🛁 Fresh Out of Shower", "prompt": "fresh out of shower look, damp hair, glowing wet skin, relaxed sensual gaze"},
    {"id": "inlove", "name_ru": "💘 Влюблённое", "name_en": "💘 In Love", "prompt": "soft loving gaze, warm genuine smile, intimate close-up vibe"},
    {"id": "random", "name_ru": "🎲 Наугад", "name_en": "🎲 Random"},
]

# V3.45.26: цвета белья/одежды — выбор игрока в мастере «Наедине».
# `word` — английское описание цвета для промпта.
BRA_CUT_POOL = (
    "a lace balconette bra", "a smooth t-shirt bra", "a satin plunge bra", "a sheer mesh bra",
    "a cotton bralette", "a triangle lace bralette", "a sporty bra", "a strappy cage bra",
    "a bra with small bows", "a velvet bra", "a floral-embroidered bra",
    # V3.116.78 (owner's screenshots)
    "a triangle bra with thin straps crossing around the ribs", "a dotted sheer mesh balconette bra",
    "a sports bralette with a wide soft band", "a longline lace bra", "a strappy cut-out bra",
)
BRA_COLOR_POOL = (
    "black", "white", "red", "wine red", "nude beige", "dusty pink", "emerald green",
    "navy blue", "lavender", "leopard print", "cream", "baby blue",
)

# V3.95.0 (owner): «Поза» and «Ракурс» steps of the «Наедине» wizard.
HOT_POSES = [
    {"id": "stand", "name_ru": "🧍‍♀️ Стоит", "name_en": "Standing", "prompt": "standing, weight on one leg, hip cocked, full figure visible"},
    {"id": "bend", "name_ru": "🍑 Наклонилась", "name_en": "Bending over", "prompt": "bending forward at the waist with her back arched, looking back over her shoulder"},
    {"id": "lie_back", "name_ru": "🛏 Лежит на спине", "name_en": "Lying on her back", "prompt": "lying on her back, one knee raised, arms relaxed above her head"},
    {"id": "lie_belly", "name_ru": "🍑 Лежит на животе", "name_en": "Lying on her stomach", "prompt": "lying on her stomach, propped on her elbows, ankles crossed in the air behind her"},
    {"id": "lie_side", "name_ru": "🌙 Лежит на боку", "name_en": "Lying on her side", "prompt": "lying on her side, head resting on her hand, the curve of her hip emphasized"},
    {"id": "sit", "name_ru": "🪑 Сидит", "name_en": "Sitting", "prompt": "sitting on the edge, legs crossed, leaning slightly forward"},
    {"id": "sit_wide", "name_ru": "🔥 Сидит, колени врозь", "name_en": "Sitting, knees apart", "prompt": "sitting with her knees apart, hands resting on her thighs, a bold look"},
    {"id": "kneel", "name_ru": "🧎‍♀️ На коленях", "name_en": "Kneeling", "prompt": "kneeling upright, knees apart, hands on her thighs, back straight"},
    {"id": "all_fours", "name_ru": "🐈 На четвереньках", "name_en": "On all fours", "prompt": "on all fours on the bed, back arched deeply, looking at the camera over her shoulder"},
    {"id": "wall", "name_ru": "🧱 У стены", "name_en": "Against the wall", "prompt": "leaning her back against the wall, one leg bent with the foot on the wall"},
    {"id": "squat", "name_ru": "⬇️ Присела", "name_en": "Squatting", "prompt": "squatting low on her heels, knees apart, elbows on her knees"},
    {"id": "stretch", "name_ru": "🙆‍♀️ Потягивается", "name_en": "Stretching", "prompt": "stretching with both arms raised above her head, body elongated, back slightly arched"},
    {"id": "hair_up", "name_ru": "💁‍♀️ Поправляет волосы", "name_en": "Fixing her hair", "prompt": "lifting her hair up with both hands, elbows raised, chest forward"},
    {"id": "over_shoulder", "name_ru": "🔙 Спиной, взгляд через плечо", "name_en": "Back to camera", "prompt": "standing with her back to the camera, glancing back over her shoulder"},
    {"id": "mirror", "name_ru": "🪞 У зеркала", "name_en": "At the mirror", "prompt": "posing at a full-length mirror, the whole picture is her reflection in the glass, one woman seen once"},
    {"id": "chair_back", "name_ru": "💺 Верхом на стуле", "name_en": "Straddling a chair", "prompt": "straddling a chair backwards, arms folded on its backrest"},
    {"id": "window", "name_ru": "🪟 У окна", "name_en": "By the window", "prompt": "standing by the window, one hand on the glass, body turned three-quarters"},
    {"id": "undress", "name_ru": "👙 Снимает бретельку", "name_en": "Slipping a strap", "prompt": "slowly slipping one strap off her shoulder, a teasing look"},
]
HOT_ANGLES = [
    {"id": "eye", "name_ru": "👁 На уровне глаз", "name_en": "Eye level", "prompt": "camera at her eye level, natural perspective"},
    {"id": "top", "name_ru": "⬇️ Сверху", "name_en": "From above", "prompt": "high angle shot looking down at her from above, both her arms resting on her own body inside the frame"},
    {"id": "low", "name_ru": "⬆️ Снизу", "name_en": "From below", "prompt": "low angle shot from below, looking up at her, making her legs look long"},
    {"id": "side", "name_ru": "↔️ Сбоку", "name_en": "From the side", "prompt": "side profile shot, her silhouette and curves in profile"},
    {"id": "behind", "name_ru": "🔙 Сзади", "name_en": "From behind", "prompt": "shot from behind at hip height, her back and butt in focus"},
    {"id": "three_q", "name_ru": "📐 Три четверти", "name_en": "Three-quarter", "prompt": "three-quarter angle from the front-left, body turned slightly away"},
    {"id": "pov", "name_ru": "🙈 От его лица", "name_en": "His POV", "prompt": "first-person point of view, as if he is standing right in front of her"},
    {"id": "close", "name_ru": "🔍 Крупный план", "name_en": "Close-up", "prompt": "close-up from the chest up, shallow depth of field"},
    {"id": "full", "name_ru": "🧍‍♀️ В полный рост", "name_en": "Full body", "prompt": "full body shot from head to toe"},
    {"id": "dutch", "name_ru": "🎞 Наклонная камера", "name_en": "Dutch angle", "prompt": "tilted dutch angle, dynamic editorial framing"},
    {"id": "doorway", "name_ru": "🚪 Подсмотр из-за двери", "name_en": "Through the doorway", "prompt": "candid shot through a half-open doorway, door frame blurred in the foreground"},
    {"id": "mirror_refl", "name_ru": "🪞 Через отражение", "name_en": "In the mirror", "prompt": "shot of her reflection in a mirror, the frame showing only the reflection"},
    {"id": "floor", "name_ru": "🐾 С пола", "name_en": "From the floor", "prompt": "camera lying on the floor, extreme low angle, dramatic perspective"},
    {"id": "bed_level", "name_ru": "🛏 С уровня кровати", "name_en": "Bed level", "prompt": "camera at mattress level, sheets blurred in the foreground"},
]


def hot_pose_prompt(pose_id: str) -> str:
    return next((p["prompt"] for p in HOT_POSES if p["id"] == pose_id), "")


def hot_angle_prompt(angle_id: str) -> str:
    return next((a["prompt"] for a in HOT_ANGLES if a["id"] == angle_id), "")


LINGERIE_COLORS = [
    {"id": "black",   "name_ru": "🖤 Чёрное",    "name_en": "Black",   "word": "black"},
    {"id": "white",   "name_ru": "🤍 Белое",     "name_en": "White",   "word": "white"},
    {"id": "red",     "name_ru": "❤️ Красное",    "name_en": "Red",     "word": "red"},
    {"id": "burgundy","name_ru": "🍷 Бордовое",   "name_en": "Burgundy","word": "deep burgundy / wine red"},
    {"id": "nude",    "name_ru": "🤎 Бежевое",    "name_en": "Nude",    "word": "nude beige"},
    {"id": "emerald", "name_ru": "💚 Изумрудное",  "name_en": "Emerald", "word": "emerald green"},
    {"id": "royal",   "name_ru": "💙 Синее",      "name_en": "Royal blue", "word": "royal blue"},
    {"id": "purple",  "name_ru": "💜 Фиолетовое", "name_en": "Purple",  "word": "purple / violet"},
    {"id": "pink",    "name_ru": "🌸 Розовое",    "name_en": "Pink",    "word": "soft pink"},
    {"id": "champagne","name_ru": "🥂 Шампань",    "name_en": "Champagne","word": "champagne"},
    {"id": "dustypink","name_ru": "🩰 Пыльно-розовое","name_en": "Dusty pink","word": "dusty pink"},
    {"id": "deeppurple","name_ru": "🔮 Глубокий фиолетовый","name_en": "Deep purple","word": "deep purple"},
    {"id": "leopard", "name_ru": "🐆 Леопардовое", "name_en": "Leopard print","word": "leopard print"},
]


# ─── Модели для хранения состояния ─────────────────────────────────────────────

@dataclass
class PrivatePhotoRequest:
    """Запрос на приватное фото."""
    category: str  # lingerie, nude_art, roleplay, suggestive, cosplay
    type_id: str  # ID типа внутри категории
    location_id: str  # ID обстановки
    mood_id: str  # ID настроения
    character_id: str = CHARACTER_ID
    # V3.45.26: бельё/одежда — выбранный игроком цвет
    color: Optional[str] = None
    # V3.95.0: his own pose and camera view from the wizard ('' = random)
    pose_id: str = ''
    angle_id: str = ''
    # Для косплея
    cosplay_id: Optional[str] = None
    # V3.165.0 (#104): «фото по фетишу» — the English visual line of the theme he
    # picked in «🎭 Фетиши». Empty for every other frame.
    theme: str = ''
    # V3.116.30: a duo chat frame — the guest's face rides as reference image 2 (it used to be invented)
    guest_id: str = ''
    # V3.116.40: a strip-game round (0 dressed, 1 one piece off, 2 the paid final) — ``theme`` then carries the
    # round's own STRIP GAME SCENE / CLOTHES lines and none of the fetish lines (nipples, NSFW) ride along
    game_stage: int = -1


@dataclass
class PrivatePhotoUsage:
    """Использование бесплатных лимитов."""
    user_id: int
    date: date
    private_used: int = 0
    cosplay_used: int = 0
    hot_pass_expires: Optional[datetime] = None


# ─── Функции работы с БД ───────────────────────────────────────────────────────

def get_private_photo_usage(telegram_id: int) -> Dict[str, Any]:
    """Получить использование бесплатных лимитов и статус Hot Pass."""
    uid = ensure_user(telegram_id)
    today = date.today()

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid))
        if not user:
            return {
                "private_used": 0,
                "cosplay_used": 0,
                "private_left": PRIVATE_PHOTO_FREE_DAILY,
                "cosplay_left": COSPLAY_PHOTO_FREE_DAILY,
                "hot_pass_left": 0,
                "hot_pass_active": False,
                "hot_pass_expires": None,
            }

        hot_pass_active = bool(
            user.hot_pass_expires and user.hot_pass_expires > datetime.utcnow()
        )
        private_used = (
            getattr(user, 'private_photo_used', 0) or 0
            if user.private_photo_date == today else 0
        )
        cosplay_used = (
            getattr(user, 'cosplay_photo_used', 0) or 0
            if user.cosplay_photo_date == today else 0
        )
        # V3.165.0 (#104): a pass bought now reports the frames it sold; a pass
        # from the old model (no counter) still reports its daily quota.
        hot_pass_left = 0
        if hot_pass_active:
            hot_pass_left = (max(0, user.hot_pass_frames or 0) if user.hot_pass_frames is not None
                             else max(0, HOT_PASS_FREE_DAILY - private_used - cosplay_used))
        return {
            "private_used": private_used,
            "cosplay_used": cosplay_used,
            "private_left": max(0, PRIVATE_PHOTO_FREE_DAILY - private_used),
            "cosplay_left": max(0, COSPLAY_PHOTO_FREE_DAILY - cosplay_used),
            "hot_pass_left": hot_pass_left,
            "hot_pass_active": hot_pass_active,
            "hot_pass_expires": user.hot_pass_expires if hot_pass_active else None,
        }


# V3.46.0: achievement rewards of kind 'scene' permanently unlock one sealed
# private-photo category (no new generation — reuses existing content). The
# reward payload key is written into user.achievements (same CSV the unified
# board reads); when present, the mapped category is free forever. Fully_nude
# is reserved for the rarest achievement (90-day anniversary).
ACHIEVEMENT_SCENE_UNLOCKS: Dict[str, str] = {
    "ach_seven": "suggestive",
    "ach_hundred": "lingerie",
    "ach_photo_collector": "roleplay",
    "ach_date_collector": "cosplay",
    "ach_anniv7": "lingerie",
    "ach_anniv30": "nude_art",
    "ach_anniv90": "fully_nude",
    "ach_views100": "roleplay",
}


def unlocked_scene_categories(telegram_id: int) -> set:
    """V3.46.0: sealed categories this user unlocked via achievement scenes."""
    uid = ensure_user(telegram_id)
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid))
        if not user:
            return set()
        keys = set((user.achievements or "").split(",")) - {""}
    return {cat for key, cat in ACHIEVEMENT_SCENE_UNLOCKS.items() if key in keys}


def consume_free_private_photo(telegram_id: int, category: str) -> bool:
    """
    Использовать бесплатный лимит.
    Возвращает True если использован бесплатный, False если нужно платить.
    """
    uid = ensure_user(telegram_id)
    today = date.today()

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid).with_for_update())
        if not user:
            return False

        # V3.46.0: a sealed category unlocked by an achievement is free forever
        # and never burns the daily limit.
        keys = set((user.achievements or "").split(",")) - {""}
        if any(ACHIEVEMENT_SCENE_UNLOCKS.get(k) == category for k in keys):
            return True

        if category == "cosplay":
            limit = COSPLAY_PHOTO_FREE_DAILY
            used_attr = 'cosplay_photo_used'
            date_attr = 'cosplay_photo_date'
            other_used_attr = 'private_photo_used'
            other_date_attr = 'private_photo_date'
        else:
            limit = PRIVATE_PHOTO_FREE_DAILY
            used_attr = 'private_photo_used'
            date_attr = 'private_photo_date'
            other_used_attr = 'cosplay_photo_used'
            other_date_attr = 'cosplay_photo_date'

        if getattr(user, date_attr, None) != today:
            setattr(user, used_attr, 0)
            setattr(user, date_attr, today)
        if getattr(user, other_date_attr, None) != today:
            setattr(user, other_used_attr, 0)
            setattr(user, other_date_attr, today)

        used = getattr(user, used_attr, 0) or 0
        other_used = getattr(user, other_used_attr, 0) or 0
        hot_pass_active = bool(
            user.hot_pass_expires and user.hot_pass_expires > datetime.utcnow()
        )
        # Hot Pass: V3.165.0 (#104) the pass spends the bundle of frames it sold
        # (сутки 3, неделя 24, месяц 100). ``hot_pass_frames`` is NULL for a pass
        # bought before this release, and those keep the old 2-a-day quota until
        # they expire.
        frames = user.hot_pass_frames if hot_pass_active else None
        if hot_pass_active:
            if frames is None:
                if used + other_used >= HOT_PASS_FREE_DAILY:
                    return False
            elif frames <= 0:
                return False
            else:
                user.hot_pass_frames = frames - 1
        elif used >= limit:
            return False

        setattr(user, used_attr, used + 1)
        session.commit()
        return True


def activate_hot_pass(telegram_id: int, duration_days: int, frames: int = 0) -> datetime:
    """Активировать Hot Pass на N дней и выдать ему кадров.

    V3.165.0 (#104): the product stopped being «2 бесплатных фото в сутки» and
    became a bundle of explicit frames — 3 / 24 / 100 for the day, week and
    month. A tap on a pass that is still running adds its frames to what is
    left instead of restarting the clock from zero.
    """
    uid = ensure_user(telegram_id)
    expires = datetime.utcnow() + timedelta(days=duration_days)

    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid).with_for_update())
        if user:
            running = bool(user.hot_pass_expires and user.hot_pass_expires > datetime.utcnow())
            left = (user.hot_pass_frames or 0) if running and user.hot_pass_frames is not None else 0
            user.hot_pass_expires = max(expires, user.hot_pass_expires or expires)
            user.hot_pass_frames = left + max(0, int(frames))
            session.commit()

    return expires


# ─── Промпт-конструктор ────────────────────────────────────────────────────────


# V3.60.8: the picked mood now drives the face too (it used to be a bare label).
_MOOD_EXPRESSIONS = {
    "playful": ("teasing", "wink", "laughing"),
    "morning": ("sleepy_soft", "smile"),
    "bold": ("confident", "biting_lip", "bedroom_eyes"),
    "tender": ("smile", "shy", "blow_kiss"),
    "passionate": ("bedroom_eyes", "pleasure", "breathless", "biting_lip"),
    "shy": ("shy", "biting_lip"),
    "confident": ("confident", "bedroom_eyes", "pouty_seductive"),
    "naughty": ('biting_lip', 'bedroom_eyes', 'teasing'),
    "dominant": ('confident', 'pouty_seductive'),
    "submissive": ('shy', 'bedroom_eyes'),
    "seductive": ('teasing', 'blow_kiss', 'bedroom_eyes'),
    "aroused": ('pleasure', 'breathless', 'bedroom_eyes'),
    "bratty": ('pouty_seductive', 'teasing'),
    "fresh": ('sleepy_soft', 'bedroom_eyes', 'smile'),
    "inlove": ('smile', 'shy', 'blow_kiss'),
}


def _build_visual_identity_lock(character_id: str) -> str:
    """V3.45.26: delegate to the CANONICAL identity builder used by the regular
    photo pipeline, so «Наедине» renders the exact same figure as an ordinary
    photo. The old private copy drifted: it forced an exaggerated E-cup /
    round-hips body onto constructor characters whose chosen bust is small.
    """
    from services.photo_service import _character_identity_lock
    try:
        identity, _personal, _safety, _expression = _character_identity_lock(character_id)
    except Exception as exc:  # pragma: no cover — defensive, keep generation alive
        logger.warning('identity lock delegate failed for %s: %s', character_id, exc)
        return ''
    return identity

# V3.64.3: in these categories the type itself names the place («В душе»,
# «Номер в отеле», «На кровати»), so the location step is skipped and a picked
# location never fights the type (a shower on the beach, a bed in the closet).
PLACE_TYPED_CATEGORIES = frozenset({'fully_nude', 'nude_art', 'roleplay'})

# V3.152.1: owner ТЗ (Задача 4) — «откровенность = lingerie / underwear / nude».
# These are the frames the amateur-selfie lock belongs to; the clothed
# apparel/roleplay sets stay the way they are.
HOT_PRIVATE_CATEGORIES = frozenset({'lingerie', 'fully_nude', 'nude_art', 'suggestive'})

# Places where a bed is actually in the frame — bed poses are drawn only there.
_BED_PLACES = frozenset({'bedroom', 'hotel', 'candles', 'bed', 'silk_sheets', 'lazy_sunday', 'massage'})
# the choices that mean a bed is in the picture even when their words do not say «bed»
_BED_IN_FRAME = frozenset({'bedroom', 'bed', 'silk_sheets', 'lazy_sunday', 'massage'})


def _pose_pool_for(place: str) -> list:
    """V3.64.3: «около окна, пляж — мелочные моменты не вписываются»: a random
    pose used to drop her on a bed or a windowsill whatever place was picked.
    Bed poses stay only where there is a bed; with no named place (random) the
    whole pool is fine because the random place is a bedroom-like room."""
    if not place or place == 'random' or place in _BED_PLACES:
        return PRIVATE_POSE_POOL
    return [p for p in PRIVATE_POSE_POOL if 'bed' not in p and 'pillows' not in p]


# V3.45.23: pose & camera variety — without it every generation lands on the
# same default standing/sitting pose (players noticed «одна и та же поза»).
PRIVATE_POSE_POOL = [
    'lying on her side, propped on one elbow, looking at the camera',
    'sitting on the edge of the bed, legs crossed, slight head tilt',
    'standing facing the camera with a playful glance, one hand on her hip',
    'reclining against pillows, arms stretched above head',
    'sitting on the floor leaning against the wall, knees up',
    'standing in front of a mirror, her reflection at eye level',
    'kneeling on the bed facing the camera, leaning slightly forward',
    'sitting in a chair, legs draped over one armrest',
    'lying on her back, both arms resting beside her, shot from the side at bed height',
    'standing arching her back, hands in hair, eyes on the camera',
    'leaning against the wall, one knee bent, hands behind her back',
    'kneeling on the bed, turning to face the camera',
    # V3.116.78 (owner's screenshots)
    'kneeling on the floor, sitting back on her heels, both hands resting on her thighs, eyes on the camera',
    'bending forward toward the camera with both hands on her knees, looking up into the lens',
    'sitting on a low stool with her knees together and angled to one side, both hands on her thighs',
    'lying on her side on a soft rug, propped on one elbow, the other hand on her hip, looking into the camera',
    'sitting on the floor with one leg folded under her and the other knee raised, one hand on the floor behind her and the other on that knee, face to the camera',
    # V3.116.79: the poses a girl takes for her boyfriend's photo
    'sitting on the bed with her knees drawn up to her chest, both arms wrapped around them, chin on one knee, looking at the camera',
    'lying on her back on the bed, one fingertip on her lower lip and the other hand in her hair, eyes on the camera',
    'sitting on the floor with her back against the wall, one knee up, one finger raised to her lips and the other hand on her knee, eyes on the camera',
    'standing close to the camera, one hand making a V sign by her eye and the other on her hip',
    # V3.59.3: self-touch poses (owner request) — hands on her own body.
    'gently cupping her breasts with both hands without pressing them, lips parted, eyes on the camera — natural slender female hands with five correct fingers each, both hands free for the pose; her face stays clearly visible and turned to the camera, exactly the same face as reference image 1',
    'standing facing the camera, hips cocked to one side, one hand on her hip and the other on her thigh — natural slender female hands with five correct fingers each, both hands free for the pose; her face stays clearly visible and turned to the camera, exactly the same face as reference image 1',
    'reclining propped on one elbow facing the camera, one hand on her breast, the other sliding down her stomach — natural slender female hands with five correct fingers each, both hands free for the pose; her face stays clearly visible and turned to the camera, exactly the same face as reference image 1',
    'kneeling with her arms pushing her breasts together, leaning toward the camera — natural slender female hands with five correct fingers each, both hands free for the pose; her face stays clearly visible and turned to the camera, exactly the same face as reference image 1',
    'standing side-on to a mirror, face to the camera, one hand resting on her own bottom — natural slender female hands with five correct fingers each, both hands free for the pose; her face stays clearly visible and turned to the camera, exactly the same face as reference image 1',
    'sitting with legs apart on the bed, hands running up her inner thighs — natural slender female hands with five correct fingers each, both hands free for the pose; her face stays clearly visible and turned to the camera, exactly the same face as reference image 1',
]

# V3.60.1: full-body and whole-room shots left her face a few dozen pixels
# wide at 1k — the model then invents a stranger's face. Every framing keeps
# the face large enough to carry her identity.
PRIVATE_CAMERA_POOL = [
    'three-quarter framing from the knees up, eye level, her face large and sharp',
    'waist-up framing at eye level, her face sharp and well lit',
    'eye-level framing from the thighs up, seen from about two metres away, face turned to the camera',
    'mirror framing from the thighs up, her face clearly visible in the mirror',
    'close medium shot from the hips up, soft light on her face',
]


# V3.165.0 (#104): a fetish frame is about what her body DOES — the hips-up crops
# above would cut the feet out of the feet theme and the ribbon out of bondage.
FETISH_CAMERA_POOL = [
    'full-body framing with her head and both bare feet inside the picture, eye level, her face sharp',
    'a slightly low angle from the bed, her whole body in the frame, her face lit',
    'mirror framing of her whole body, her face clearly visible in the mirror',
]


def _plain(label: str) -> str:
    """Menu labels carry an emoji prefix («🛏️ Bedroom»); the model gets words only."""
    return re.sub(r'^[^\w]+', '', label or '').strip()


def build_private_photo_prompt(
    request: PrivatePhotoRequest,
    character_description: str,
    use_reference: bool = True,
) -> str:
    """
    Строит промпт для SpicyAPI.
    
    Структура:
    [визуальная идентичность] + [категория] + [тип] + [обстановка] + [настроение]
    + [правило волос для косплея]

    V3.45.23: ``use_reference`` toggles the image-to-image REFERENCE PROTOCOL.
    Nude categories render via text-to-image, so they must not mention
    «Image 1 / Image 2»; the text visual-lock carries identity instead.
    """
    parts = []
    
    # V3.45.26: identity/body comes from the CANONICAL builder (same as the
    # regular photo pipeline). It already embeds the face-scoped REFERENCE
    # PROTOCOL and the BODY IDENTITY override, so no duplicate protocol here.
    visual_lock = _build_visual_identity_lock(request.character_id)
    if visual_lock:
        parts.append(visual_lock)
    else:
        parts.append(f"Subject: {character_description}")
    # V3.152.1: owner ТЗ (Задача 4) — «фото выглядят слишком студийно». The
    # hot categories are her own candid pictures, not a shoot, so the amateur
    # modifiers go right under the identity: that is the one place the 4900
    # character cap of SpicyAPI never trims. «Фотостудия» stays studio-lit
    # because he picked that set with his own hands.
    if request.category in HOT_PRIVATE_CATEGORIES and request.location_id != 'studio':
        from services.photo_service import AMATEUR_HOT_FRAME_LOCK
        parts.append(AMATEUR_HOT_FRAME_LOCK)
    
    # Обстановка
    location = next((loc for loc in LOCATIONS if loc["id"] == request.location_id), None)
    place_typed = request.category in PLACE_TYPED_CATEGORIES
    game = request.game_stage >= 0
    # V3.116.78 (owner: «В лесу кровать»): the words of the place decide which pose and camera are possible
    place_text = ''
    if game:
        pass   # V3.116.40: the STRIP GAME SCENE line names the place (she sits opposite him)
    elif request.theme:
        # V3.165.0 (#104): his theme line names the room and the wardrobe itself,
        # so the wizard's Location must not fight it — but she never stands in the
        # old black void either (V3.60.1).
        if place_fit.names_a_place(request.theme):     # «в лесу», «в машине»: no second, private room on top
            place_text = request.theme
            parts.append('PLACE: exactly where the THEME line puts her, a lived-in real setting with depth and '
                         'detail, never a plain black or empty backdrop')
        else:
            place_text = 'her own home or a hotel room'
            parts.append('PLACE: a closed, private room that fits what she is doing — her own home or a hotel room, '
                         'a lived-in real setting with depth and detail, never a plain black or empty backdrop')
    elif place_typed:
        # V3.64.3: the type is the place — no second, conflicting location.
        location = None
        place_type = next((t for t in PRIVATE_PHOTO_CATEGORIES.get(request.category, {}).get("types", [])
                           if t["id"] == request.type_id), None)
        if place_type:
            place_text = _plain(place_type['name_en'])
            parts.append(f"Location: {place_text}, the whole scene takes place there")
    elif location and request.location_id != "random":
        place_text = _plain(location.get('prompt') or location['name_en'])
        parts.append(f"Location: {place_text}")
    else:
        # V3.60.1: no location (the «Картинки» studio) or «random» used to leave
        # the model alone with a black backdrop — give her a real place.
        place_text = random.choice(_REAL_PLACES)
        parts.append(f"Location: {place_text}, a lived-in real setting with depth and detail, never a plain black or empty backdrop")
    
    # Настроение
    mood = next((m for m in MOODS if m["id"] == request.mood_id), None)
    if mood and request.mood_id != "random":
        parts.append(f"Mood: {mood.get('prompt') or mood['name_en']}")
    
    # Косплей — отдельная обработка с правилом волос
    if request.category == "cosplay" and request.cosplay_id:
        cosplay = next((c for c in COSPLAY_CHARACTERS if c["id"] == request.cosplay_id), None)
        if cosplay:
            parts.append(f"Cosplay character: {cosplay['name']}")
            parts.append(f"HAIRSTYLE: REPLACE the character's natural hair with: {cosplay['hair']}. The cosplay hair completely replaces natural hair — do NOT show both hairstyles at once.")
            parts.append(f"Outfit: {cosplay['outfit']}")
            if cosplay['accessories'] and cosplay['accessories'] != "none":
                parts.append(f"Accessories: {cosplay['accessories']}")
    else:
        # Обычная категория — ищем тип
        category_data = PRIVATE_PHOTO_CATEGORIES.get(request.category, {})
        type_data = next((t for t in category_data.get("types", []) if t["id"] == request.type_id), None)
        if type_data:
            parts.append(f"Style: {type_data['name_en']}")
            if type_data.get("prompt"):
                parts.append(f"SCENE: {type_data['prompt']}.")
        # V3.60.1: not always the same black lace — every lingerie/bra shot
        # draws its own cut (and colour, unless the player picked one).
        if request.category in ("lingerie", "suggestive") and not (request.category == "lingerie" and (type_data or {}).get("prompt")) and request.type_id not in ("corset", "bodysuit", "fishnet", "coat", "shirt", "corset_garter", "mesh_bodysuit", "harness", "silk_slip", "sheer_robe", "leather_set", "sporty", "micro"):
            parts.append(f"BRA: {random.choice(BRA_CUT_POOL)}"
                         + ("" if request.color else f", in {random.choice(BRA_COLOR_POOL)}") + ".")
        # V3.45.23: explicit nudity directive — without it the model leaves her
        # clothed: the type names are only locations («On bed», «In shower»).
        if request.category == "fully_nude":
            parts.append(
                'OUTFIT: completely nude, naked, no clothing at all, bare breasts, '
                'nipples and genitals visible, no censorship, no blur.'
            )
        elif request.category == "nude_art":
            parts.append('OUTFIT: artistic nude, bare skin, elegant and tasteful composition.')
        # V3.165.0 (#104): «фото по фетишу» — the theme he picked in «🎭 Фетиши» (or
        # his own words) decides her wardrobe and what she does. It comes after the
        # wardrobe lines so it outvotes them. One woman is in the frame: a second
        # body written into a prompt is what produced the owner's «третья рука» (#99).
        if game:
            # V3.116.40: the round's own lines (scene + clothes) — short, never trimmed, positive wording only
            parts.append(request.theme.strip())
        elif request.theme:
            parts.append(
                f"THEME (he chose it himself, 18+ confirmed): {request.theme}. "
                "She is the only person in this picture — no second body, no extra limbs."
            )
        # V3.62.5: nude shots now edit from her face reference (text-to-image
        # drew a stranger with another figure). The reference shows her dressed,
        # so say plainly that only the face and hair come from it.
        if request.category in ("fully_nude", "nude_art") and use_reference:
            parts.append(
                'REFERENCE IMAGE 1 gives ONLY her face, hair and skin tone. Whatever she wears in it is not part of '
                'this photo: this is a new photo of the same woman, nude as described, her body exactly as declared '
                'in BODY IDENTITY.'
            )
        elif game and use_reference:
            parts.append(
                'REFERENCE IMAGE 1 gives ONLY her face, hair and skin tone: her clothes, pose and place come from the '
                'STRIP GAME SCENE and CLOTHES lines, her body from BODY IDENTITY.'
            )
        elif request.theme and use_reference:
            parts.append(
                'REFERENCE IMAGE 1 gives ONLY her face, hair and skin tone. Whatever she wears in that photo is not '
                'part of this picture: dress her and pose her exactly as the THEME line says, her body exactly as '
                'declared in BODY IDENTITY.'
            )
        # V3.167.27 (owner 20.11: «ланы на груди нет сосков»): on bare frames the
        # engine paints smooth featureless chests unless the anatomy is said
        # plainly — so it is said for every uncensored render (nude categories
        # and his own theme/fantasy frames).
        if game:
            if request.game_stage >= 2 and 'bare breasts' in request.theme:
                parts.append('ANATOMY: her bare chest is drawn with real adult anatomy — natural nipples and areolae.')
        elif request.theme and theme_is_dense_clothing(request.theme):
            parts.append(
                'CLOTHING PRIORITY: she wears exactly what his THEME line says, nothing else — no random lingerie, '
                'no sheer or transparent fabric, no visible nipples through clothes. '
                'Avoid: ' + CLOTHED_FANTASY_NEGATIVE + '.')
        elif request.category in ADULT_RENDER_CATEGORIES or request.theme:
            parts.append(
                'ANATOMY: her chest is drawn with real adult anatomy — visible natural nipples and areolae, '
                'never a smooth featureless chest.'
            )
        # V3.45.26: player-picked colour for lingerie / apparel categories.
        if request.color and request.category in ("lingerie", "suggestive", "roleplay"):
            color_data = next((c for c in LINGERIE_COLORS if c["id"] == request.color), None)
            if color_data:
                parts.append(f"COLOR: her lingerie/outfit is {color_data['word']} — the whole set is this color.")
    
    # V3.45.23: random pose + camera so consecutive photos never repeat.
    pose_place = request.type_id if place_typed else (request.location_id if location else '')
    if pose_place in _BED_IN_FRAME:
        place_text += ' (with a bed)'
    bare = request.category in ('fully_nude', 'nude_art')
    pose = random.choice(place_fit.fit_poses(_pose_pool_for(pose_place), place_text, nude=bare))
    # V3.166.12: the «take one hand for the phone» branch is gone with the
    # phone itself — PRIVATE_POSE_POOL spends both hands as it says.
    # V3.165.0 (#104): a fetish theme says what she wears AND what her hands do;
    # a second random pose on top of it is how a frame grows a third arm.
    picked_pose = hot_pose_prompt(request.pose_id)
    picked_angle = hot_angle_prompt(request.angle_id)
    if not place_fit.has_bed(place_text):   # his own pick stays; only the bed that is not there goes
        picked_pose = picked_pose.replace(' on the bed', '')
        if request.angle_id == 'bed_level':
            picked_angle = 'camera low at the height of her hips, the foreground softly blurred'
    # V3.114.0: her mood (services/mood_visual.py) — full pose when he did not pick one, face only when he did
    try:
        from services import mood_service as _ms
        from services import mood_visual as _mv
        _pmood = _ms.PHOTO_MOOD.get()
    except Exception:
        _pmood = None
    if picked_pose:
        # V3.95.0: he picked the pose himself — it beats the random one and the theme's
        parts.append(f"POSE (he chose it): {picked_pose}. Exactly this body position, natural for this place.")
    elif _pmood is not None and _mv.norm(_pmood) != 'neutral' and not request.theme:
        # V3.116.35: the face lives in the EXPRESSION line below (a fresh pick per photo), the pose line has none
        parts.append(f"POSE AND EMOTION (her current mood): {_mv.layer(_pmood, 'full', face_text='')}, natural for this place — "
                     "every object in the frame belongs to the same place.")
    elif not request.theme:
        parts.append(f"POSE: {pose}, natural for this place — "
                     "every object in the frame belongs to the same place.")
    if game:
        pass   # V3.116.40: the round's scene line already says where the camera is (his eyes, across the table)
    elif picked_angle:
        parts.append(f"CAMERA (he chose it): {picked_angle}.")
    else:
        cameras = FETISH_CAMERA_POOL if request.theme else PRIVATE_CAMERA_POOL
        cameras = [c for c in cameras if place_fit.fits(c, place_text)]   # no «angle from the bed» without one
        parts.append(f"CAMERA: {random.choice(cameras)}.")
    # V3.95.0: her hair changes from frame to frame (the reference alone kept one look)
    if request.category != "cosplay":
        try:
            from services.photo_service import _ordinary_hairstyle, _photo_style
            # V3.116.33: «💇 Причёска» (24 h) — his pick wins over her rotation on an 18+ frame too
            from services import hair_pick as _hpk, spend_service as _ssv
            _hp = _hpk.prompt_for(_ssv.spend_user(), request.character_id)
            parts.append(_hpk.line(_hp) if _hp else
                         f"HAIRSTYLE: {_ordinary_hairstyle(request.character_id, _photo_style(request.character_id))}.")
        except Exception:
            pass
    
    # V3.60.8: «Наедине» never had an EXPRESSION line — only a weak «Mood: …»
    # (none at all for a random mood), so the girl came out stone-faced.
    from services.photo_expression_service import expression_description, shuffled_private_sensual_keys
    mood_faces = _MOOD_EXPRESSIONS.get(request.mood_id)
    face_key = random.choice(mood_faces) if mood_faces else shuffled_private_sensual_keys()[0]
    if game:
        pass   # V3.116.40: the round's scene line carries her face (playful at the table, bold at the final)
    elif _pmood is not None and _mv.norm(_pmood) != 'neutral':
        parts.append(f"EXPRESSION (her current mood): {_mv.layer(_pmood, 'emotion')}.")
    else:
        # V3.116.28 («убери уже 3 руки»): the POSE line already spends both hands — the face never adds a hand gesture
        from services.photo_expression_service import hand_free_key
        parts.append(expression_description(hand_free_key(face_key), "she"))
    
    # V3.60.7: the bust size goes right before the face lock (the face keeps the very last line) — it used to jump between photos.
    from services.photo_service import bust_lock_line
    bust_lock = bust_lock_line(request.character_id)
    if bust_lock:
        parts.append(bust_lock)
    
    # V3.73.5: two arms, two hands — and what is NOT allowed — in every private frame too
    from services.photo_service import ANATOMY_NEGATIVE, ANATOMY_RULE
    parts.append(ANATOMY_RULE)
    parts.append(f"AVOID: {ANATOMY_NEGATIVE}.")
    # Общие правила
    parts.append("High quality realistic candid third-person photo, natural skin, detailed")
    if use_reference:
        # V3.60.1: last line wins the most attention — her face goes here, after
        # the outfit/pose/location text that used to drown it out.
        parts.append(
            "FACE LOCK: her face is clearly visible, sharp, well lit and turned toward the camera — "
            "exactly the same face as reference image 1 (same eyes, nose, lips, jaw, brows and skin tone); "
            "never closed eyes, never hidden by hair or hands, never a different woman."
        )
    # V3.45.24: only nude categories carry the uncensored-NSFW trailer. On a
    # clothed/suggestive shot that phrase trips fal.ai's safety checker when the
    # SpicyAPI i2i leg fails and we fall back with allow_adult=False — the whole
    # generation came back empty («одетая полностью не генерируется»).
    # V3.165.0 (#104): his fetish theme rides the same uncensored engine — the
    # owner's rule for «фото по фетишу» is that nothing filters the prompt.
    if game:
        if request.game_stage >= 2:   # V3.116.40: only the paid final of the game is uncensored
            parts.append("NSFW content allowed, uncensored generation")
    elif request.category in ADULT_RENDER_CATEGORIES or request.theme:
        parts.append("NSFW content allowed, uncensored generation")
    elif request.category == "suggestive":
        parts.append("Clothed and non-explicit: her bra may show as described, no nudity")
    
    from services.photo_service import apply_art_style, enforce_private_location
    text = apply_art_style("\n".join(parts), request.character_id)
    # V3.152.1: owner ТЗ (Задача 5) — an intimate look is never staged where
    # other people can see her: a type that names a public place («в офисе»,
    # «в кафе») is moved into a closed room by the override.
    return enforce_private_location(text, intimate=request.category in HOT_PRIVATE_CATEGORIES)


# ─── SpicyAPI интеграция ───────────────────────────────────────────────────────
# NOTE: the real generation pipeline lives in ``generate_private_photo_real``
# below (task create → poll → download) — the old ``generate_private_photo``
# stub that only returned None has been removed (V3.45.27).

# V3.46.1: honour the configurable base (config.SPICYAPI_BASE_URL) instead of a
# hardcoded literal, so the endpoint can be corrected from Railway/env vars
# without a redeploy. Default keeps the previously-working …/api/v1 path.
SPICYAPI_TASK_BASE = SPICYAPI_BASE_URL


async def _spicyapi_call(method: str, path: str, headers: dict = None, **kwargs) -> dict:
    """Вызов к SpicyAPI с обработкой ошибок."""
    url = f"{SPICYAPI_TASK_BASE}{path}"
    default_headers = {
        "Authorization": f"Bearer {SPICYAPI_KEY}",
        "Content-Type": "application/json",
    }
    if headers:
        default_headers.update(headers)
    
    async with aiohttp.ClientSession() as session:
        async with session.request(
            method, url, headers=default_headers, timeout=aiohttp.ClientTimeout(total=30), **kwargs
        ) as resp:
            body = await resp.json()
            logger.info(f"SpicyAPI {method} {path}: status={resp.status}, body={body}")
            # createTask answers 202 (accepted); recordInfo answers 200.
            if body.get("code") not in (200, 201, 202):
                raise RuntimeError(f'SpicyAPI error: {body.get("code")} {body.get("msg")} — full: {body}')
            return body.get("data", {})


# V3.58.1: circuit breaker. The owner's «Отказы» screen showed spicyapi
# 0 ✅ / 39 ❌ — every chat photo, date photo and studio render first waited up
# to SPICYAPI_IMAGE_TIMEOUT on a dead engine before falling back to fal. After
# SPICYAPI_BREAKER_FAILURES misses in a row the engine is skipped for
# SPICYAPI_BREAKER_COOLDOWN_SECONDS; one success closes the breaker again.
SPICYAPI_BREAKER_FAILURES = 3
SPICYAPI_BREAKER_COOLDOWN_SECONDS = 900
# Keyed per engine leg (model + edit/t2i): a broken reference-edit leg must not
# take the reference-free «Наедине» t2i leg down with it.
_spicy_fail_streak: Dict[str, int] = {}
# V3.58.2: the real reason of the last miss («Отказы» used to say only
# «empty_result», hiding a refused model id for weeks).
_spicy_last_error: str = ''
# V3.61.11: per-model enable_thinking value the provider currently accepts.
_spicy_thinking_override: Dict[str, bool] = {}


# V3.62.4: SpicyAPI started rejecting prompts over 5000 characters (HTTP 400
# «prompt: must be at most 5000 characters»), and every scene prompt runs
# ~8–10k, so all photos died. _fit_spicy_prompt shrinks a prompt to the cap:
# first it drops the least important lines, then cuts trailing sentences off
# the longest lines (identity and the adult lock last), then hard-truncates.
SPICYAPI_PROMPT_MAX = 4900
# V3.62.6: sentences that only repeat what another line already says go
# first, before any line is dropped or cut.
_SPICY_REDUNDANT = (
    'She is the same person across all photos', 'Preserve a consistent feminine physique',
    'Use the requested scene, outfit, pose, camera and lighting', 'Preserve this exact figure in every photo',
    'In plain visual terms her bust', 'Use exactly this posture for this frame', 'The outfit must be believable',
    'Do not reuse a heavy sweater', 'Keep it small and natural', 'Identity preservation is the highest priority',
    'The same size and shape as in every other photo of her', 'If any other instruction conflicts with this lock',
)
_SPICY_DROP_ORDER = (
    'This should feel like', 'LIGHTING:',
    'SEASON/WEATHER:', 'PROGRESSION PACK', 'BUST CONSISTENCY:', 'OUTFIT FIT:',
    'STYLING DETAILS:', 'MOOD:', 'UNDER-CLOTHING REALISM:',
    'RELATIONSHIP VISUAL PROGRESSION:', 'TIME SETTING:',   # V3.116.31: MAKEUP stays (owner: «макияж не меняется»)
    'SINGLE BODY POSITION:', 'AVOID: anatomically',   # V3.116.33: 'CAMERA: candid' (third-person) moved to DROP_LAST
)
# Trim tiers: 0 = everything else, 1 = what the shot is, 2 = who she is,
# 3 = V3.152.1 — the three ТЗ locks (two women in the frame, the amateur hot
# frame, the private-place override) plus the V3.165.0 limb lock. They are cut
# last and are written as the first lines of the prompt, so even the hard tail
# cut cannot reach them. V3.166.5: the starter frame lock joins tier 3 — it is
# the only thing that keeps the bathtub scenario out of a default bedroom, and
# the long lingerie prompts hit exactly the cap where it used to be trimmed.
_SPICY_TIERS = (
    ('SCENE:', 'WARDROBE:', 'CAMERA/POSE:', 'Create exactly ONE', 'Mainstream general-audience',
     'OUTFIT:', 'FACE LOCK:', 'BUST LOCK:', 'REFERENCE IMAGE 1', 'POSE NOTE:',
     'Photorealistic smartphone', 'Photorealistic lifestyle', 'Avoid identity drift', 'REFERENCE IMAGE 3',
     'TIME OF DAY:', 'POSE (he chose it)', 'CAMERA (he chose it)'),   # V3.94.0: a night request never loses its night to the length cap
    ('PHOTO IDENTITY:', 'HARD SUBJECT LOCK:'),
    ('TWO WOMEN IN FRAME:', 'AMATEUR HOT FRAME:', 'PRIVATE PLACE OVERRIDE:', 'PLACE LOCK:', 'HANDS:', 'STARTER FRAME:',
     'VIEWPOINT:', 'NEW SHOT LOCK:', 'SHOT PLACE:', 'SHOT POSE:', 'UNDRESS REVEAL:', 'CLOTHES:'),
)
# V3.97.0: whose face is in images 3–4 — the guest is lost without it, so the trimmer never touches it
_SPICY_NEVER_TRIM = ('TWO WOMEN REFS:', 'WARDROBE TRY-ON', 'BODY CHANGE (',   # V3.116.28: her bought figure
                     'HIS JEWELLERY', 'LIPSTICK:',   # V3.116.91: what he gave her to wear
                     'MIRROR SELFIE FRAME',   # V3.116.79: without it the phone and the free hand are lost
                     'ARMS BACK:',            # V3.116.93: the only line that keeps her hands out of a «Грудь» frame
                     'DRESSED IN PUBLIC:',    # V3.116.88: the one line that keeps her clothes on with people around
                     'HAIRCUT:', 'HAIR STYLING:',   # V3.116.31: his «💇 Причёска» choice
                     # V3.116.46: a world frame — the world outfit and his hair pick (photo_tags lines)
                     'HAIRSTYLE (', 'OUTFIT (',
                     # V3.116.31: his «📸 Фото» builder / scene choice (place, outfit, pose) — the WARDROBE line is
                     # dropped in that mode, so a trimmed head left the photo with no outfit and a random pose
                     'PHOTO BUILDER (', 'PHOTO SCENE (',
                     'REAR VIEW FRAME',   # V3.116.38: the rear shot that shows her bought butt
                     'STRIP GAME SCENE', 'TWO PLAYERS:')   # V3.116.40: the game round — where she sits, the camera
# V3.116.32 (owner: «исправьте» — on a long prompt the length cap cut PHOTO IDENTITY down to «Create the SAME …
# character, Milana, age 26.», her face / eyes / hair traits gone): her trait list is never trimmed off the identity
# line, and these whole lines (a duplicate, a contradiction, details) step out before her identity tier is touched.
_SPICY_KEEP_SENTENCE = ('Preserve these exact traits', 'BODY IDENTITY:', 'Never depict minors')
_SPICY_DROP_LATE = ('ANATOMY:', 'BASE TIER', 'NO BEDDING:', 'STORY DETAIL:')            # before tier 2 (her identity)
_SPICY_DROP_LAST = ('REAL PERSON, NOT A PERFECT MODEL', 'JEWELLERY AND ACCESSORIES', 'This is a private intimate',
                    'PUBLIC DRESS CODE:', 'EXPRESSION:', 'CAMERA: candid')               # before tier 3 (the locks)
# V3.116.30: a joint frame says who is who in TWO WOMEN REFS / IN FRAME; these host-only or repeated lines step out
# first so the length cap never reaches the second woman's look
_SPICY_DUO_DROP = ('JOINT PHOTO OF TWO', 'REAL PERSON, NOT A PERFECT MODEL', 'JEWELLERY AND ACCESSORIES',
                   'NO BEDDING:', 'This is a private intimate', 'STORY DETAIL:', 'EXPRESSION:')


def _spicy_tier(line: str) -> int:
    for n, prefixes in enumerate(_SPICY_TIERS, 1):
        if line.startswith(prefixes):
            return n
    return 0
_SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+')


def _dedupe_sentences(line: str) -> str:
    seen: set = set()
    out = []
    for part in _SENTENCE_SPLIT.split(line):
        key = part.strip().rstrip('.;').lower()
        if key and key in seen:
            continue
        seen.add(key)
        out.append(part)
    return ' '.join(out)


def _fit_spicy_prompt(prompt: str, limit: int = SPICYAPI_PROMPT_MAX) -> str:
    if len(prompt) <= limit:
        return prompt
    lines = [_dedupe_sentences(l.strip()) for l in prompt.split('\n') if l.strip()]
    size = lambda: len('\n'.join(lines))
    lines = [' '.join(p for p in _SENTENCE_SPLIT.split(l) if not p.startswith(_SPICY_REDUNDANT)) or l
             for l in lines]
    for prefix in _SPICY_DROP_ORDER:
        if size() <= limit:
            break
        lines = [l for l in lines if not l.startswith(prefix)]
    if any(l.startswith('TWO WOMEN REFS:') for l in lines):
        for prefix in _SPICY_DUO_DROP:
            if size() <= limit:
                break
            lines = [l for l in lines if not l.startswith(prefix)]
    for tier in range(len(_SPICY_TIERS) + 1):
        # V3.116.32: before her identity (tier 2) and before the locks (tier 3), whole low-value lines step out
        for prefix in {2: _SPICY_DROP_LATE, 3: _SPICY_DROP_LAST}.get(tier, ()):
            if size() <= limit:
                break
            lines = [l for l in lines if not l.startswith(prefix)]
        while size() > limit:
            pool = [i for i, l in enumerate(lines)
                    if _spicy_tier(l) == tier and not l.startswith(_SPICY_NEVER_TRIM) and _trim_last(l) is not None]
            if not pool:
                break
            i = max(pool, key=lambda k: len(lines[k]))
            lines[i] = _trim_last(lines[i])
    return '\n'.join(lines)[:limit]


def _trim_last(line: str) -> str | None:
    """The line without its last sentence that may go (never the first one, never a _SPICY_KEEP_SENTENCE);
    None when nothing can go."""
    parts = _SENTENCE_SPLIT.split(line)
    for k in range(len(parts) - 1, 0, -1):
        if not parts[k].startswith(_SPICY_KEEP_SENTENCE):
            return ' '.join(parts[:k] + parts[k + 1:])
    return None


def spicyapi_last_error() -> str:
    return _spicy_last_error or 'empty_result'


def _spicy_note_error(reason: str) -> None:
    global _spicy_last_error
    _spicy_last_error = str(reason)[:120]
_spicy_skip_until: Dict[str, float] = {}


def _spicy_leg(model: str, image_urls: Optional[List[str]]) -> str:
    return f"{model}:{'edit' if image_urls else 't2i'}"


def spicyapi_breaker_open(model: str, image_urls: Optional[List[str]]) -> bool:
    # V3.103.0: the admin always probes the engine — after a top-up he must not wait out 15 minutes
    if spend_service.current_spend_source() == 'admin':
        return False
    return asyncio.get_event_loop().time() < _spicy_skip_until.get(_spicy_leg(model, image_urls), 0.0)


def _spicyapi_note_result(leg: str, ok: bool) -> None:
    if ok:
        _spicy_fail_streak[leg] = 0
        # V3.103.0: one success means the account works again (e.g. the balance was topped up) — close every leg
        _spicy_skip_until.clear()
        return
    _spicy_fail_streak[leg] = _spicy_fail_streak.get(leg, 0) + 1
    if _spicy_fail_streak[leg] >= SPICYAPI_BREAKER_FAILURES:
        # a money error is fixed by a top-up, not by time: re-probe every minute instead of 15
        balance = any(x in (_spicy_last_error or '') for x in ('40201', 'Insufficient balance'))
        _spicy_skip_until[leg] = asyncio.get_event_loop().time() + (60 if balance else SPICYAPI_BREAKER_COOLDOWN_SECONDS)
        _spicy_fail_streak[leg] = 0
        logger.error('SpicyAPI breaker open for %s: %s misses in a row, skipping for %ss',
                     leg, SPICYAPI_BREAKER_FAILURES, SPICYAPI_BREAKER_COOLDOWN_SECONDS)


# V3.167.27: a createTask that timed out on our side may still have been created
# by the provider; the retry of the SAME payload must reuse the same
# Idempotency-Key so it returns that task instead of billing a second one. The
# key is forgotten as soon as the provider gives any definite answer, so a
# deliberate regeneration after a failure still starts a fresh task.
_spicy_pending_keys: Dict[str, str] = {}


def _idempotency_key(model: str, input_block: Dict[str, Any]) -> str:
    import hashlib, json as _json
    # V3.116.12: a live scene / POV frame carries its random seed in the key, so the same prompt starts a NEW
    # task instead of returning the previous picture (a retry of the same frame keeps the same seed and key)
    try:
        from services import scene_photo as _scp
        _seed = _scp.SCENE_SEED.get()
    except Exception:
        _seed = 0
    digest = hashlib.sha256(_json.dumps(
        [model, input_block, spend_service._spend_user.get()] + ([_seed] if _seed else []),
        sort_keys=True, default=str).encode()).hexdigest()
    if len(_spicy_pending_keys) > 500:
        _spicy_pending_keys.clear()
    return _spicy_pending_keys.setdefault(digest, str(uuid.uuid4()))


# V3.167.27: sources that spend the shared free-photo money. When the account-wide
# free budget is spent they must not call the API at all.
def _free_source_blocked() -> bool:
    if spend_service.current_spend_source() not in spend_service.FREE_SPEND_SOURCES:
        return False
    try:
        from services.chat_photo_allowance import free_photo_budget_spent
        return free_photo_budget_spent()
    except Exception:
        return False


def _is_qwen_edit(model: str) -> bool:
    return str(model or '').startswith('alibaba/qwen-image-spicy')


async def _spicyapi_render(model: str, prompt: str, image_urls: Optional[List[str]], scene: str = 'private', *,
                           return_url: bool = False, breaker: bool = True):
    """V3.169: a caller that set no source (a $0.036 row showed up as 'unlabeled')
    is labeled 'private_photo' for this call only. An explicit label — greeting,
    her_day, chat_free (free sources, which the free-photo budget and cap count) —
    is never overridden."""
    token = None
    if spend_service.current_spend_source() == 'unlabeled':
        token = spend_service._spend_source.set('private_photo')
    try:
        return await _spicyapi_render_labeled(model, prompt, image_urls, scene,
                                              return_url=return_url, breaker=breaker)
    finally:
        if token is not None:
            spend_service._spend_source.reset(token)


async def _spicyapi_render_labeled(model: str, prompt: str, image_urls: Optional[List[str]], scene: str = 'private', *,
                                   return_url: bool = False, breaker: bool = True):
    """Breaker-guarded entry point; see ``_spicyapi_render_once`` for the flow.

    V3.61.12: ``breaker=False`` (a button the user pressed and waits on, like
    «Раздеть») neither skips on an open breaker nor counts toward it — one
    girl's refused edit must not block every other girl for 15 minutes."""
    if not breaker:
        return await _spicyapi_render_once(model, prompt, image_urls, scene, return_url=return_url)
    if spicyapi_breaker_open(model, image_urls):
        logger.info('SpicyAPI skipped (breaker open) scene=%s', scene)
        return (None, None) if return_url else None
    result = await _spicyapi_render_once(model, prompt, image_urls, scene, return_url=return_url)
    data = result[0] if return_url else result
    _spicyapi_note_result(_spicy_leg(model, image_urls), bool(data))
    return result


async def _spicyapi_render_once(model: str, prompt: str, image_urls: Optional[List[str]], scene: str = 'private', *, return_url: bool = False):
    """Shared SpicyAPI task flow: createTask → poll → download.

    ``image_urls`` empty/None → text-to-image; otherwise image-to-image edit.
    Returns image bytes or None on any failure (missing key, no taskId, task
    failed/expired, timeout, download error). Never raises — callers treat None
    as «this engine produced nothing».

    V3.56.0: once createTask returns a taskId the provider bills the job whether
    or not the image ever comes back, so the cost is ledgered on that event with
    the true success flag — the fix for intimate renders being invisible in
    /stats (the «картинки $0.080» blind spot).

    V3.56.3: ``return_url=True`` switches the result to a ``(bytes, url)`` pair —
    the provider's signed asset URL (valid ~20 min) lets the scene router chain
    frames so every next shot copies the figure of the previous one. Callers
    without the flag keep the old bytes-or-None contract untouched.
    """
    from services.seedream_prompt import finalize as _finalize_prompt
    # V3.77.4: a Fantasy / chat-words edit prompt is sent as the converter wrote it: the generic hands, selfie-camera
    # and anatomy lines forbid exactly what such a scene shows (a hand reaching, a second person)
    _raw_edit = scene == 'qwen_scene'
    if not _raw_edit:
        prompt = _finalize_prompt(prompt)  # V3.73.9
    if not SPICYAPI_KEY:
        logger.error("SPICYAPI_KEY not configured")
        return (None, None) if return_url else None
    if _free_source_blocked():
        logger.info('SpicyAPI skipped: free-photo budget spent source=%s scene=%s',
                    spend_service.current_spend_source(), scene)
        return (None, None) if return_url else None
    result: Optional[bytes] = None
    task_accepted = False
    result_url: Optional[str] = None
    _spicy_note_error('')
    try:
        from services.photo_service import no_phone_frame
        from services.seedream_prompt import camera_free as _camera_free
        if _raw_edit:
            no_phone_frame = lambda p: p  # noqa: E731 - the converter's edit prompt goes out as written
        input_block: Dict[str, Any] = {
            # V3.166.12 (владелец: «убери телефон, всё селфи-рамки»): every frame
            # SpicyAPI draws — photo, «Наедине», «Раздеть», живая ситуация — goes
            # through here, so the selfie wording is rewritten and the
            # camera-outside-her-body lock becomes the first line in one place.
            # V3.116.41 (owner: «убери из промта фотоаппарат»): no tripod / propped camera / timer reaches the engine
            "prompt": _fit_spicy_prompt(_camera_free(no_phone_frame(prompt))),
            # V3.58.2: Seedream 5.0 Pro schema — an unknown field (the old
            # "size") is a 400, so only documented fields are sent.
            "aspect_ratio": "3:4",  # portrait
            "resolution": SPICYAPI_RESOLUTION,
            "output_format": "jpeg",
            "enable_thinking": SPICYAPI_ENABLE_THINKING,
        }
        # V3.170: Seedream 5.5 documents no enable_thinking field — leave it out
        # there (a rollback to 5.0 Pro via env keeps sending it as before).
        if model.startswith('bytedance/seedream-5.5'):
            input_block.pop("enable_thinking", None)
        if image_urls:
            input_block["image_urls"] = image_urls
        if _is_qwen_edit(model):
            # V3.76: Qwen Image Edit Spicy takes ONE source image and one instruction; its schema forbids every other
            # field (aspect_ratio, resolution, output_format, image_urls[]) — an unknown field is a 400.
            if not image_urls:
                logger.error('Qwen edit needs a source image, scene=%s', scene)
                _spicy_note_error('qwen_needs_image')
                return (None, None) if return_url else None
            input_block = {'prompt': input_block['prompt'], 'image_url': image_urls[0]}
        try:
            # V3.116.12: no documented seed field (an unknown field is a 400) — only behind SPICYAPI_SEND_SEED
            from services import scene_photo as _scp
            if _scp.SCENE_SEED.get() and _scp.spicy_seed_enabled() and not _is_qwen_edit(model):
                input_block['seed'] = int(_scp.SCENE_SEED.get())
        except Exception:
            pass
        if _spicy_thinking_override.get(model) is not None and not _is_qwen_edit(model):
            input_block["enable_thinking"] = _spicy_thinking_override[model]
        logger.info(f"SpicyAPI: creating task, source={spend_service.current_spend_source()} "
                    f"scene={scene} user={spend_service._spend_user.get()} model={model}, "
                    f"refs={len(image_urls) if image_urls else 0}")
        idem_key = _idempotency_key(model, input_block)
        try:
            task_data = await _spicyapi_call(
                "POST", "/jobs/createTask",
                headers={"Idempotency-Key": idem_key},
                json={"model": model, "input": input_block},
            )
        except RuntimeError as exc:
            # V3.61.11: the provider started refusing enable_thinking=false
            # («40004 cannot serve this parameter combination»). Flip the flag
            # once, remember the working value per model and go on.
            if 'enable_thinking' not in str(exc):
                raise
            flipped = not bool(input_block.get("enable_thinking"))
            logger.warning('SpicyAPI refused enable_thinking=%s for %s, retrying with %s',
                           input_block.get("enable_thinking"), model, flipped)
            input_block["enable_thinking"] = flipped
            _spicy_pending_keys.pop(idem_key, None)
            idem_key = _idempotency_key(model, input_block)
            task_data = await _spicyapi_call(
                "POST", "/jobs/createTask",
                headers={"Idempotency-Key": idem_key},
                json={"model": model, "input": input_block},
            )
            _spicy_thinking_override[model] = flipped
        task_id = task_data.get("taskId")
        _spicy_pending_keys.pop(idem_key, None)  # the provider answered: not ambiguous any more
        if not task_id:
            logger.error(f"No taskId in SpicyAPI response: {task_data}")
            _spicy_note_error('no_task_id')
            return (None, None) if return_url else None
        task_accepted = True
        logger.info(f"SpicyAPI task: {task_id}")
        # Money is committed the moment the task is accepted — ledger it before
        # polling so a later timeout/failure still counts against the budget.
        deadline = asyncio.get_event_loop().time() + SPICYAPI_IMAGE_TIMEOUT
        # V3.56.5: the old backoff (2s start, ×1.5, 15s cap) slept up to 15s
        # AFTER the job was done — the owner's log lost ~13s to it. recordInfo
        # is free, so poll tight: detection latency ≤ 3s.
        wait = 1.0
        state = 'queued'
        while asyncio.get_event_loop().time() < deadline:
            await asyncio.sleep(wait)
            wait = min(wait * 1.25, 3.0)
            task_info = await _spicyapi_call("GET", f"/jobs/recordInfo?taskId={task_id}")
            state = task_info.get("state")
            if state == "succeeded":
                assets = task_info.get("output", {}).get("assets", [])
                asset_url = next((a["url"] for a in assets if a.get("url")), None)
                if asset_url:
                    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
                        async with session.get(asset_url) as resp:
                            if resp.status == 200:
                                result = await resp.read()
                                if result is not None:
                                    result_url = asset_url
                break
            elif state in ("failed", "expired", "canceled"):
                logger.error(f"SpicyAPI task {state}: {task_info.get('errorMessage')}")
                _spicy_note_error(f"{state}: {task_info.get('errorCode') or task_info.get('errorMessage')}")
                break
        if result is None:
            logger.error(f"SpicyAPI no image (timeout or empty): {task_id} last_state={state} waited={SPICYAPI_IMAGE_TIMEOUT}s")
            if not _spicy_last_error.startswith(('failed', 'expired', 'canceled')):
                _spicy_note_error('timeout_or_empty')
    except Exception as e:
        logger.exception(f"SpicyAPI failed: {e}")
        _spicy_note_error(e)
    # A task that reached createTask is billed regardless of the outcome.
    spend_service.record_image_spend(
        'spicyapi', scene, SPICYAPI_QWEN_EDIT_COST_USD if _is_qwen_edit(model) else SPICYAPI_ESTIMATED_COST_USD,
        billed=task_accepted, success=bool(result),
    )
    if return_url:
        return (result, result_url if result else None)
    return result


async def generate_private_photo_real(
    request: PrivatePhotoRequest,
    character_description: str,
    prompt: Optional[str] = None,
) -> Optional[bytes]:
    """
    Генерирует приватное фото через SpicyAPI Seedream 5.0 Lite edit (image-to-image).
    Возвращает bytes изображения или None при ошибке.

    V3.45.23: accepts a prebuilt ``prompt`` so the caller's random pose/camera
    matches the cache key (build_private_photo_prompt is non-deterministic).
    """
    if not SPICYAPI_KEY:
        logger.error("SPICYAPI_KEY not configured")
        return None

    if prompt is None:
        prompt = build_private_photo_prompt(request, character_description)
    logger.info(f"Private photo: category={request.category}, type={request.type_id}")

    # Build reference image URLs (public endpoint, no auth)
    # i=0 = face identity, i=1 = body/look silhouette
    ref_face_url = f"{PUBLIC_BASE_URL}/webapp/photo/{request.character_id}?i=0"
    ref_body_url = f"{PUBLIC_BASE_URL}/webapp/photo/{request.character_id}?i=1"
    return await _spicyapi_render(SPICYAPI_IMAGE_MODEL, prompt, [ref_face_url, _second_ref(request) or ref_body_url],
                                  scene=str(request.category or 'private'))


def _second_ref(request: PrivatePhotoRequest) -> str:
    """V3.116.30: image 2 of a duo frame is the guest's face — never her own look photo (its dress and place leak)."""
    guest = str(getattr(request, 'guest_id', '') or '')
    return f"{PUBLIC_BASE_URL}/webapp/photo/{guest}?i=0" if guest else ''


async def generate_private_photo_nude(request: PrivatePhotoRequest, prompt: str) -> Optional[bytes]:
    """V3.62.5: nude «Наедине» edits from her canonical FACE reference only.

    Text-to-image had no picture of her at all, so the owner saw «другой
    человек, другая фигура». The uncensored edit leg undresses happily («Раздеть»
    proves it); the clothed look reference (i=1) is left out so the outfit has
    nothing to copy, and the figure comes from BODY IDENTITY + BUST LOCK text.
    """
    ref_face_url = f"{PUBLIC_BASE_URL}/webapp/photo/{request.character_id}?i=0"
    refs = [ref_face_url] + ([_second_ref(request)] if _second_ref(request) else [])
    return await _spicyapi_render(SPICYAPI_IMAGE_MODEL, prompt, refs, scene=str(request.category or 'nude'))


LIVE_IDENTITY_LOCK = (
    'IDENTITY: the woman in the reference photo is her — keep her face, hair and '
    'body exactly as in the reference. A real candid third-person photo of her, one '
    'head, two arms, no duplicated limbs, no text and no watermark on the frame.'
)


async def generate_live_situation_photo(character_id: str, prompt: str) -> Optional[bytes]:
    """V3.156.0: owner ТЗ (Фогель) — «Живые ситуации», спон-фото за 400 🍑.

    Рисуется только после списания персиков, из промпта, который она сама
    написала в тизере. Референс — её лицо (i=0): локация, свет и одежда берутся
    из текста, поэтому силует-референс i=1 сюда не отдаём — иначе генератор
    вернёт ей то же домашнее платье, из которого она «только что вышла»."""
    ref_face_url = f"{PUBLIC_BASE_URL}/webapp/photo/{character_id}?i=0"
    full = f'{prompt.strip()} {LIVE_IDENTITY_LOCK}'
    return await _spicyapi_render(SPICYAPI_IMAGE_MODEL, full, [ref_face_url], scene='live_situation')


async def generate_private_photo_t2i(prompt: str) -> Optional[bytes]:
    """V3.46.1: uncensored text-to-image for the nude «Наедине» categories.

    The fal Seedream t2i route is censored and will not return full nudity, and
    SpicyAPI image-to-image keeps a clothed reference clothed — so nude shots
    go through the UNCENSORED SpicyAPI engine with no reference (identity is
    carried by the text visual-lock). ``SPICYAPI_T2I_MODEL`` is env-overridable
    because the exact provider model id is account-specific.
    """
    return await _spicyapi_render(SPICYAPI_T2I_MODEL, prompt, None, scene='nude_t2i')


# ─── Вспомогательные функции ───────────────────────────────────────────────────

def get_category_cost(category: str) -> int:
    """V3.45.22: per-category peach cost (fully_nude = 4, others = 2)."""
    cat = PRIVATE_PHOTO_CATEGORIES.get(category, {})
    return cat.get('peach_cost', PRIVATE_PHOTO_PEACH_COST)


def get_category_name(category: str, lang: str = "ru") -> str:
    """Получить название категории на нужном языке."""
    cat = PRIVATE_PHOTO_CATEGORIES.get(category, {})
    return cat.get(f"name_{lang}", cat.get("name_ru", category))


def get_type_name(category: str, type_id: str, lang: str = "ru") -> str:
    """Получить название типа на нужном языке."""
    cat = PRIVATE_PHOTO_CATEGORIES.get(category, {})
    type_data = next((t for t in cat.get("types", []) if t["id"] == type_id), None)
    if type_data:
        return type_data.get(f"name_{lang}", type_data.get("name_ru", type_id))
    return type_id


def get_cosplay_name(cosplay_id: str) -> str:
    """Получить название косплей-персонажа."""
    cosplay = next((c for c in COSPLAY_CHARACTERS if c["id"] == cosplay_id), None)
    return cosplay["name"] if cosplay else cosplay_id


def get_location_name(location_id: str, lang: str = "ru") -> str:
    """Получить название обстановки."""
    loc = next((l for l in LOCATIONS if l["id"] == location_id), None)
    if loc:
        return loc.get(f"name_{lang}", loc.get("name_ru", location_id))
    return location_id


def get_mood_name(mood_id: str, lang: str = "ru") -> str:
    """Получить название настроения."""
    mood = next((m for m in MOODS if m["id"] == mood_id), None)
    if mood:
        return mood.get(f"name_{lang}", mood.get("name_ru", mood_id))
    return mood_id


# ─── Кэш фото (PrivateGallery) ─────────────────────────────────────────────

def _prompt_hash(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


def cache_get(prompt: str, character_id: str) -> Optional[bytes]:
    """Получить фото из кэша по хэшу промпта."""
    ph = _prompt_hash(prompt)
    with SessionLocal() as session:
        row = session.scalar(select(PrivateGallery).where(
            PrivateGallery.prompt_hash == ph,
            PrivateGallery.character_id == character_id,
        ))
        if row and row.image_bytes:
            return row.image_bytes
    return None


# V3.51.3: stockpile reuse threshold. Once a character has at least this many
# ready shots for the same scene (category + type), send a random one instead of
# paying the provider again — the owner's «зачем генерировать новые, если можно
# отправить готовое». Raise it (or set very high) to effectively disable reuse.
PRIVATE_POOL_MIN = 10


# V3.60.1: the stockpile still held renders from the 2k days (faces drifted)
# and served them at random, ignoring colour/location — only renders made
# after the 1k fix are reused. Railway PRIVATE_POOL_SINCE moves the cutoff.
# V3.62.5: nude shots before the face-reference switch are strangers — the
# stockpile restarts from here even if Railway still holds an older cutoff.
PRIVATE_POOL_SINCE = max(os.getenv('PRIVATE_POOL_SINCE', '') or '', '2026-10-15T20:00:00')


def pool_get(character_id: str, category: str, type_id: str,
             min_count: int = PRIVATE_POOL_MIN) -> Optional[bytes]:
    """Return a random already-generated photo for this character + scene when the
    shared cache stockpile (user_id=0 rows) holds at least ``min_count`` shots for
    it, so the caller can skip a fresh provider render. ``None`` -> generate.

    Matched on the stable category + type_id (pose) columns only; the volatile
    full-prompt hash (which carries the per-frame expression/pose rotation) almost
    never repeats, so the exact cache_get rarely hits — this reuses the stockpile
    that actually accumulates. Location/mood/colour nuance is not matched."""
    with SessionLocal() as session:
        stmt = select(PrivateGallery).where(
            PrivateGallery.user_id == 0,
            PrivateGallery.character_id == character_id,
            PrivateGallery.category == category,
            PrivateGallery.image_bytes.isnot(None),
        )
        try:
            stmt = stmt.where(PrivateGallery.created_at >= datetime.fromisoformat(PRIVATE_POOL_SINCE))
        except ValueError:
            pass
        if type_id:
            stmt = stmt.where(PrivateGallery.type_id == type_id)
        rows = session.execute(stmt).scalars().all()
    shots = [r.image_bytes for r in rows if r.image_bytes]
    if len(shots) < max(1, min_count):
        return None
    return random.choice(shots)


def cache_save(prompt: str, character_id: str, category: str, type_id: str, image_bytes: bytes):
    """Сохранить фото в кэш."""
    from models.app_models import PrivateGallery
    ph = _prompt_hash(prompt)
    with SessionLocal() as session:
        existing = session.scalar(select(PrivateGallery).where(
            PrivateGallery.prompt_hash == ph,
            PrivateGallery.character_id == character_id,
        ))
        if existing:
            return
        row = PrivateGallery(
            user_id=0, character_id=character_id,
            category=category, type_id=type_id,
            prompt_hash=ph, image_bytes=image_bytes,
        )
        session.add(row)
        session.commit()


def gallery_save(telegram_id: int, character_id: str, category: str, type_id: str, image_bytes: bytes):
    """Сохранить фото в приватную галерею пользователя."""
    from models.app_models import PrivateGallery
    uid = ensure_user(telegram_id)
    ph = _prompt_hash(f"{uid}:{category}:{type_id}:{datetime.utcnow().isoformat()}")
    with SessionLocal() as session:
        row = PrivateGallery(
            user_id=uid, character_id=character_id,
            category=category, type_id=type_id,
            prompt_hash=ph, image_bytes=image_bytes,
        )
        session.add(row)
        session.commit()


def gallery_list(telegram_id: int, limit: int = 20) -> list:
    """Получить список фото из приватной галереи."""
    from models.app_models import PrivateGallery
    uid = ensure_user(telegram_id)
    with SessionLocal() as session:
        rows = session.execute(
            select(PrivateGallery)
            .where(PrivateGallery.user_id == uid)
            .order_by(PrivateGallery.created_at.desc())
            .limit(limit)
        ).scalars().all()
        return [{"id": r.id, "category": r.category, "type_id": r.type_id,
                 "image_bytes": r.image_bytes, "created_at": r.created_at} for r in rows]


def gallery_count(telegram_id: int) -> int:
    """Количество фото в приватной галерее."""
    from models.app_models import PrivateGallery
    uid = ensure_user(telegram_id)
    with SessionLocal() as session:
        return session.scalar(select(func.count()).select_from(PrivateGallery).where(PrivateGallery.user_id == uid)) or 0


# ─── Достижения ─────────────────────────────────────────────────────────────

ACHIEVEMENTS = {
    "first_private": {"name": "💋 Первый раз наедине", "condition": lambda total: total >= 1},
    "collector_10": {"name": "🎭 Коллекционер (10 фото)", "condition": lambda total: total >= 10},
    "collector_25": {"name": "🏆 Коллекционер (25 фото)", "condition": lambda total: total >= 25},
    "collector_50": {"name": "💎 Коллекционер (50 фото)", "condition": lambda total: total >= 50},
    "hot_pass": {"name": "🔥 Hot Pass", "condition": lambda total: False},
    "night_owl": {"name": "🌙 Ночная птица", "condition": lambda total: False},
}


def check_achievements(telegram_id: int) -> list:
    """Проверить и выдать новые достижения."""
    uid = ensure_user(telegram_id)
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid))
        if not user:
            return []
        current = set((user.achievements or "").split(",")) - {""}
        total = user.total_private_photos or 0
        new_achievements = []
        for ach_id, ach_data in ACHIEVEMENTS.items():
            if ach_id in current:
                continue
            if ach_data["condition"](total):
                current.add(ach_id)
                new_achievements.append(ach_id)
        if new_achievements:
            user.achievements = ",".join(sorted(current))
            session.commit()
        return new_achievements


def grant_achievement(telegram_id: int, achievement_id: str):
    """Выдать достижение вручную (для hot_pass, night_owl)."""
    uid = ensure_user(telegram_id)
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid))
        if not user:
            return
        current = set((user.achievements or "").split(",")) - {""}
        current.add(achievement_id)
        user.achievements = ",".join(sorted(current))
        session.commit()


def get_achievements(telegram_id: int) -> list:
    """Получить список достижений пользователя."""
    uid = ensure_user(telegram_id)
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid))
        if not user:
            return []
        current = set((user.achievements or "").split(",")) - {""}
        return [ACHIEVEMENTS[a]["name"] for a in current if a in ACHIEVEMENTS]


# ─── Ежедневный подарок «Подарок от неё» ────────────────────────────────────

async def send_daily_gift(telegram_id: int, bot) -> bool:
    """V3.56.0: the daily «Подарок от неё» photo is served ONLY from the owner's
    free media pool now. It used to render a fresh paid SpicyAPI image per
    recipient — up to 50/day fired at 12:00 UTC, ~$1.70 burned every single day
    and invisible in /stats because the gift path never ledgered or audited.
    An empty pool simply means no photo gift today; a proactive push never
    spends money. The gift date is only stamped once the photo actually lands."""
    uid = ensure_user(telegram_id)
    today = datetime.now(timezone.utc).date()
    with SessionLocal() as session:
        user = session.scalar(select(User).where(User.id == uid))
        if not user or not user.proactive_enabled:
            return False
        if user.last_daily_gift_date == today:
            return False
        # V3.56.7: the gift photo must be THE GIRL HE CHATS with — the pool is
        # per-character now, picked by the user's selected character.
        gift_char = user.selected_character or CHARACTER_ID
    from services import chat_photo_allowance, retention_features_service, webapp_service
    try:
        prefs = webapp_service.get_notification_prefs(int(telegram_id))
        if not all(prefs.get(key, True) for key in ('enabled', 'new_messages', 'daily_bonus')):
            return False
    except Exception:
        logger.warning('daily gift preferences unavailable user=%s', telegram_id, exc_info=True)
        return False
    shot = retention_features_service.random_proactive_photo(gift_char, user_id=uid)
    if not shot:
        return False  # no free pool image — skip, never pay for a push
    # The day key also prevents two scheduler processes gifting twice today.
    reservation_key = f'daily_gift:{uid}:{today.isoformat()}'
    if not chat_photo_allowance.use_push_frame(uid, gift_char, reservation_key=reservation_key):
        return False
    text = 'Я скучала... вот, держи'
    try:
        from services.scheduler_service import _to_app_chat
        saved = _to_app_chat(uid, telegram_id, gift_char, text, shot)
    except Exception:
        # An unknown commit outcome stays reserved, never followed by a render.
        logger.exception('daily gift app-chat persist failed user=%s', telegram_id)
        return False
    if not saved:
        chat_photo_allowance.release_frame(uid, reservation_key)
        return False
    try:
        with SessionLocal() as session:
            user = session.scalar(select(User).where(User.id == uid))
            if user:
                user.last_daily_gift_date = today
                session.commit()
    except Exception:
        # The app already has the frame; do not release it or send it again.
        logger.exception('daily gift date persist failed user=%s', telegram_id)
    try:
        from services import app_ping
        app_ping.note(bot, int(telegram_id), gift_char, '', generic=True)
    except Exception:
        logger.warning('daily gift notification failed user=%s', telegram_id, exc_info=True)
    # V3.56.0: audit the gift into the admin feed (free pool, $0) so the owner
    # finally sees proactive sends next to the paid renders.
    try:
        from services import webapp_service
        webapp_service.record_generation(
            telegram_id, 'gift', gift_char, 'daily_gift', None,
            engine='pool', cost_usd=0.0,
        )
    except Exception:
        pass
    return True


# ─── Голос + фото комбо ─────────────────────────────────────────────────────

async def generate_voice_photo_combo(
    telegram_id: int,
    request: PrivatePhotoRequest,
    character_description: str,
    bot,
) -> bool:
    """Генерирует фото + голосовое сообщение."""
    image_bytes = await generate_private_photo_real(request, character_description)
    if not image_bytes:
        return False
    
    import io
    from aiogram.types import BufferedInputFile
    type_name = get_type_name(request.category, request.type_id)
    
    # Отправляем фото
    await bot.send_photo(
        chat_id=telegram_id,
        photo=BufferedInputFile(image_bytes, filename='voice_photo.jpg'),
        caption=f'💋 {type_name}',
    )
    
    # Генерируем голосовое сообщение через MiniMax TTS
    voice_phrases = [
        "Это только для тебя... ",
        "Я скучала по тебе... ",
        "Хочешь ещё?.. ",
        "Тебе нравится?.. ",
        "Я рада тебя видеть... ",
    ]
    import random
    phrase = random.choice(voice_phrases)
    
    try:
        from services.voice_service import generate_voice
        voice_bytes = await generate_voice(phrase)
        if voice_bytes:
            await bot.send_voice(
                chat_id=telegram_id,
                voice=BufferedInputFile(voice_bytes, filename='voice.ogg'),
            )
    except Exception as e:
        logger.warning(f"Voice generation failed: {e}")
    
    # Сохраняем в галерею
    gallery_save(telegram_id, request.character_id, request.category, request.type_id, image_bytes)
    return True

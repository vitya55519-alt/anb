"""V3.81.0: three photo tiers for the base («Романтика») mode, by relationship level.

tier_1_2  : strictly everyday casual, neutral places, hard exclusions of underwear / swimwear / boudoir;
tier_3_5  : date outfits (cocktail or evening dress, sundress), fully clothed, evening / city places;
tier_6_10 : cozy home or romantic evening (closed silk robe, evening dress, candles), still the base rating.
Full nudity stays excluded everywhere in this mode. ``tier_block`` is a text for the photo prompt;
``tier_for_level`` is also part of the «1 к 5» cache key, so a level-1 user is never served a frame
made for a higher tier or for the uncensored mode."""
from __future__ import annotations

TIERS = ('tier_1_2', 'tier_3_5', 'tier_6_10')
_WATER = {'beach', 'pool', 'spa', 'yacht'}

_STYLE = {
    'tier_1_2': ('BASE TIER 1-2 LOOK: strictly everyday casual: a sweater, shirt, casual dress, jeans or a jacket; '
                 'neutral place such as a cafe, a walk or a living room; fully clothed, nothing revealing.'),
    'tier_3_5': ('BASE TIER 3-5 LOOK: a date outfit: cocktail or evening dress or a sundress, fully clothed, '
                 'evening or city place; elegant, romantic, not revealing.'),
    'tier_6_10': ('BASE TIER 6-10 LOOK: cozy home or romantic evening: a closed silk robe or an evening dress, '
                  'candles, warm light; romantic and tasteful, still a general-audience rating.'),
}
_NEG_COMMON = 'nude, naked, topless, bare nipples, genitals, explicit pose, fetish'
_NEG = {
    'tier_1_2': ('lingerie, visible bra, underwear, panties, bikini, swimsuit, bodysuit, corset, negligee, '
                 'see-through clothes, boudoir, bed scene, deep cleavage, ' + _NEG_COMMON),
    'tier_3_5': 'lingerie, underwear, panties, bikini, see-through clothes, boudoir, bed scene, ' + _NEG_COMMON,
    'tier_6_10': _NEG_COMMON + ', open robe, exposed breasts',
}


def tier_for_level(level: int) -> str:
    lv = int(level or 1)
    return 'tier_1_2' if lv <= 2 else ('tier_3_5' if lv <= 5 else 'tier_6_10')


def negatives(level: int, scene: str = '') -> str:
    neg = _NEG[tier_for_level(level)]
    if scene in _WATER:
        neg = ', '.join(p for p in neg.split(', ') if p not in ('bikini', 'swimsuit'))
    return neg


# V3.116.86: at home the tier keeps its exclusions, but never names a café, a silk robe or an evening dress
_HOME_STYLE = ('BASE TIER LOOK: at home in her own home clothes, exactly as the WARDROBE line says; '
               'relaxed and natural, general-audience rating.')


_PUBLIC_STYLE = ('BASE TIER LOOK: out among people, fully clothed exactly as the WARDROBE line says; warm and '
                 'romantic, general-audience rating.')


def tier_block(level: int, scene: str = '', home: bool = False, public: bool = False) -> str:
    t = tier_for_level(level)
    neg = negatives(level, scene)
    if home:   # she may well be in bed or on the sofa — that is her home, not boudoir
        neg = ', '.join(x for x in neg.split(', ') if x != 'bed scene')
    style = _HOME_STYLE if home else _STYLE[t]
    if public and t == 'tier_6_10':   # V3.116.88: no silk robe or candles out in a park or a gym
        style = _PUBLIC_STYLE
    return f'{style}\nTIER EXCLUSIONS (never in this frame): {neg}.\n'


def mode_flag(uncensored: bool) -> str:
    return 'unc' if uncensored else 'base'

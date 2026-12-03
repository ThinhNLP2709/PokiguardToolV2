"""Support-card knowledge and the Suy luận card plan (user decisions D-C1..D-C5, 03/12/2026).

Descriptors come from the B19 card library the game itself loads (resources/
card_library_b19.json); magnitudes come from the in-match CardData (about 1%
above the library value per account). Only cards listed in the library are
usable (D-C5). One support card per turn, without spending the turn (D-C1).
The plan is advice: it names one card and a reason; it never claims a kill,
a survival or a probability.
"""
from dataclasses import dataclass
import json
from pathlib import Path

LIBRARY_PATH = Path(__file__).resolve().parent / "resources/card_library_b19.json"

# element type -> (family, unit, team, uses per match key, needs target)
FAMILIES = {
    "HEALTH": ("HEAL", "HP", False),
    "HEAL_PCT": ("HEAL", "PCT_MAX_HP", False),
    "HEAL_CELL": ("HEAL", "PCT_MAX_HP", False),
    "HEAL_TEAM_PCT": ("HEAL", "PCT_MAX_HP", True),
    "MANA": ("MANA", "FLAT", False),
    "MANA_TEAM": ("MANA", "FLAT", True),
    "MANA_REGEN": ("MANA_REGEN", "PER_TURN_3", False),
    "POWER": ("RAGE", "FLAT", False),
    "POWER_TEAM": ("RAGE", "FLAT", True),
    "POWER_REGEN": ("RAGE_REGEN", "PER_TURN_3", False),
    "REFLECT_FULL": ("REFLECT", "PCT_DAMAGE_2_TURNS", False),
    "DEATH_WARD": ("DEATH_WARD", "SAVES", False),
}
# Not planned yet: Domain missions need C8 evidence; revive needs a target (Coop, U13).
EXCLUDED = frozenset(("DOMAIN_EXPANSION", "REVIVE_ALLY"))
LOW_HP_RATIO = .35          # D-C2 default, flexible with the boss threat below
HALF_BAR_THREAT = .5        # D-C2: a boss hit that can take half the HP bar
MANY_BOSS_SWORDS = 6        # D-C3: Sword units the boss could take on the known board


def library():
    data = json.loads(LIBRARY_PATH.read_text(encoding="utf-8"))
    return {(e["ref_id"], e["element_type"]) for e in data["entries"] if e["kind"] == "BASIC"}


_LIBRARY = None


def known_card(card):
    global _LIBRARY
    if _LIBRARY is None:
        _LIBRARY = library()
    return (getattr(card, "card_id", None), (getattr(card, "element_type", "") or "").upper()) in _LIBRARY


@dataclass(frozen=True)
class CardAdvice:
    card: object
    family: str
    reason: str
    detail: dict


def usable_support_cards(cards, *, mana):
    """Listed, current, clickable support cards not used this turn (D-C1 one per turn)."""
    out = []
    if any(getattr(c, "has_used_this_turn", False) and (getattr(c, "element_type", "") or "").upper() in FAMILIES
           for c in cards or ()):
        return out  # a support card was already used this turn
    for card in cards or ():
        element = (getattr(card, "element_type", "") or "").upper()
        if element not in FAMILIES or element in EXCLUDED or not known_card(card):
            continue
        # CombatCardState says ui_interactable, the engine CardState says interactable; count None = not limited.
        clickable = getattr(card, "ui_interactable", getattr(card, "interactable", False))
        count = getattr(card, "count", None)
        if (getattr(card, "is_placeholder", False) or getattr(card, "action_pending", False)
                or clickable is not True or (type(count) is int and count <= 0)):
            continue
        if element in ("HEAL_CELL", "DEATH_WARD") and getattr(card, "has_used_this_match", False):
            continue
        cost = getattr(card, "condition_use", None) or 0
        if type(mana) is not int or mana < cost:
            continue
        out.append(card)
    return out


def _gain(card, own):
    element = card.element_type.upper()
    family, unit, _team = FAMILIES[element]
    value = card.value
    if unit == "PCT_MAX_HP":
        return value / 100 * own.max_hp if type(own.max_hp) is int else None
    return value


def plan_support_card(state, cards, *, missing_mana=0, missing_rage=0, boss_hit_upper=None,
                      boss_swords=None, needs_resource_gems=False, boss_skill_ready=False, protect_skill_mana=0):
    """Pick at most one support card for this turn, or None.

    `boss_hit_upper`: largest boss hit next turn we can bound (e.g. U5 card threat or an observed skill);
    `boss_swords`: boss best Sword reply units on the known board; `protect_skill_mana`: Mana a pet skill
    about to fire still needs (D-C1 keeps it unless the card saves us).
    """
    own = state.player
    mana = own.mana if type(own.mana) is int else None
    cards = usable_support_cards(cards, mana=mana)
    if not cards:
        return None
    hp, max_hp, shield = own.hp, own.max_hp, own.shield or 0
    ratio = hp / max_hp if type(hp) is int and type(max_hp) is int and max_hp > 0 else None
    by_family = {}
    for card in cards:
        by_family.setdefault(FAMILIES[card.element_type.upper()][0], []).append(card)

    # D-C2: heal when HP is low or a bounded boss hit could take half the bar (or kill).
    threat = type(boss_hit_upper) in (int, float) and type(hp) is int and (
        boss_hit_upper >= HALF_BAR_THREAT * hp or boss_hit_upper >= hp + shield)
    if (ratio is not None and ratio < LOW_HP_RATIO) or threat:
        heals = [c for c in by_family.get("HEAL", ()) if _gain(c, own)]
        if heals:
            need = (boss_hit_upper or 0) - (hp + shield) + 1 if threat else LOW_HP_RATIO * max_hp - hp
            enough = [c for c in heals if _gain(c, own) >= need]
            # User 04/12/2026: Hồi Sinh Tế Bào first, then the smallest heal that covers the need.
            cells = [c for c in heals if c.element_type.upper() == "HEAL_CELL"]
            pick = cells[0] if cells else min(enough or heals,
                key=lambda c: _gain(c, own) if enough else -_gain(c, own))
            return CardAdvice(pick, "HEAL", "HEAL_LOW_HP" if not threat else "HEAL_BOSS_THREAT",
                              dict(hp=hp, need=round(need), gain=round(_gain(pick, own))))
        if threat and by_family.get("DEATH_WARD"):
            return CardAdvice(by_family["DEATH_WARD"][0], "DEATH_WARD", "DEATH_WARD_LETHAL_POSSIBLE", dict(hp=hp))
    # D-C1: top up the missing Mana/Rage so the skill fires this turn.
    if missing_mana > 0 and not missing_rage:
        tops = [c for c in by_family.get("MANA", ()) if c.value >= missing_mana]
        if tops:
            return CardAdvice(min(tops, key=lambda c: c.value), "MANA", "TOP_UP_FOR_SKILL",
                              dict(missing_mana=missing_mana))
    if missing_rage > 0 and not missing_mana:
        tops = [c for c in by_family.get("RAGE", ()) if c.value >= missing_rage]
        if tops:
            return CardAdvice(min(tops, key=lambda c: c.value), "RAGE", "TOP_UP_FOR_SKILL",
                              dict(missing_rage=missing_rage))
    # D-C3: reflect when the boss can take many Swords while we must eat Mana/Rage, or its skill is ready.
    reflects = [c for c in by_family.get("REFLECT", ()) if mana is not None
                and mana - (c.condition_use or 0) >= protect_skill_mana]
    if reflects and (boss_skill_ready or (needs_resource_gems and type(boss_swords) is int
                                          and boss_swords >= MANY_BOSS_SWORDS)):
        return CardAdvice(max(reflects, key=lambda c: c.value), "REFLECT",
                          "REFLECT_BOSS_SKILL_READY" if boss_skill_ready else "REFLECT_MANY_BOSS_SWORDS",
                          dict(boss_swords=boss_swords))
    # Regen cards early while the skill still needs that resource.
    for family, missing in (("MANA_REGEN", missing_mana), ("RAGE_REGEN", missing_rage)):
        if missing > 0 and by_family.get(family):
            return CardAdvice(by_family[family][0], family, "REGEN_WHILE_CHARGING", dict(missing=missing))
    return None

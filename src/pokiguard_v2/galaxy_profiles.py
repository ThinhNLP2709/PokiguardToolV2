"""User-supplied Galaxy card effects, bound to verified live card types.

Descriptions were also captured from the B15 CardData in the user's logs.
These declarations do not establish server damage, RNG probabilities or active
buff timers. Current resource costs always come from the owned CardUI.
"""
from dataclasses import dataclass

from .pet_skill_shadow import current_click_only_card_type
from .state import GemType


@dataclass(frozen=True)
class GalaxyProfile:
    alias: str
    name: str
    element_type: str
    cycle_length: int | None


PROFILES = {
    "GALAXY_RICKY": GalaxyProfile("G1", "Galaxy Risky", "GALAXY_RICKY", 4),
    "GALAXY_2": GalaxyProfile("G2", "Galaxy Glank", "GALAXY_2", None),
    "GALAXY_DRAGON_KNIGHT": GalaxyProfile("G3", "Galaxy Dragon Knight", "GALAXY_DRAGON_KNIGHT", 3),
    # B19 card types (reverse_1.7.4-b19 string literals); aliases chosen by the user 01/12/2026.
    "GALAXY_AQUAR": GalaxyProfile("G5", "Galaxy Aquar", "GALAXY_AQUAR", None),
    "GALAXY_FROSTFOX": GalaxyProfile("G17", "Galaxy Hollyfrost Fox", "GALAXY_FROSTFOX", None),
}

# User card text 01/12/2026: both destroy every gem of two kinds, one hit per gem,
# and cannot be used while the board has none of them.
BURST_TARGETS = {
    "GALAXY_AQUAR": (GemType.MANA, GemType.DRAIN),
    "GALAXY_FROSTFOX": (GemType.HEALTH, GemType.DRAIN),
}
G5_DECLARATION = dict(name="Lưỡi Kiếm Linh Thể", mana_cost=200, rage_cost=150,
    mana_fullness_max_multiplier=2.0, seal_burst_at=3, seal_burst_max_hp_fraction=.02,
    seal_burst_boss_attack_cap=20, seal_burst_heal_fraction=.10, triple_below_hp_fraction=.35,
    triple_chance="DECLARED_30_PERCENT_NEVER_USED_AS_PROBABILITY", armor_every_own_turns=3,
    armor_lasts_turns=2, armor_reflect=2.0, armor_reflect_heal=.5)
G17_DECLARATION = dict(name="Bão Tuyết Cửu Vĩ", mana_cost=200, rage_cost=150, heal_after_fraction=.08,
    health_gems_per_tail=12, max_tails=9, damage_per_tail=.08, damage_reduction_from_tails=5,
    damage_reduction=.10, freeze_at_tails=9, freeze_turns=1, tails_reset_on_freeze=True)

G1_OPTIONS = (
    dict(card="BLUE", mana_refund=500, rage_refund=0),
    dict(card="RED", mana_refund=0, rage_refund=200, lifesteal_fraction=.05),
    dict(card="YELLOW", mana_refund=0, rage_refund=0, stun_turns=1),
)
G3_STAGES = {
    1: dict(name="Long Thương Khắc Ấn", skill_damage_multiplier=170, mana_refund=250,
            rage_refund=0, starts_mark=True, anti_drain_turns=2),
    2: dict(name="Long Hống Hồi Âm", skill_damage_multiplier=125, mana_refund=0,
            rage_refund=150, echo_fraction=.30, mark_continues=True),
    3: dict(name="Thiên Hà Long Xung", skill_damage_multiplier=100, mana_refund=150,
            rage_refund=50, detonation_fraction=.42, ends_mark=True),
}


def current_profile(capability, session):
    return PROFILES.get(current_click_only_card_type(capability, session))

"""U5 effect knowledge as bounded intervals with explicit support; abstains instead of guessing.

Sources are user declarations (DECISIONS), logs that confirm them, and in-run
observations the user allowed (S02). Sword and skill damage formulas stay
UNKNOWN (DAMAGE_* research, 21/11/2026). Nothing here produces a probability:
a boss card that may be cast is POSSIBLE, never a percentage.

Boss resources before a boss decision follow plan section 4.3:
  R_min = min(cap, max(0, M - h_max) + c_min + g_min)
  R_max = min(cap, max(0, M - h_min) + c_max + g_max)
with our drain h, boss self-pump c and boss gem gains g. An unknown component
widens the interval (an unknown drain can empty the pool, an unknown pump can
fill it); it never becomes zero.
"""
from dataclasses import dataclass

from .reasoning_snapshot import FrozenJSON

SCHEMA = 'pokiguard.reasoning_effects.v1'
SUPPORTS = ('UNKNOWN', 'HEURISTIC', 'USER_DECLARED', 'EMPIRICAL_VALIDATED', 'VERIFIED_FOR_SCOPE')

MANA_PER_GEM = 30  # RESOURCE_DECLARATION (user)
RAGE_PER_GEM = 20  # RESOURCE_DECLARATION (user)
FULL_POWER_RAGE = 100  # KNOWN: eating Swords at Rage >= 100 spends 100 Rage (FULL_POWER)
# Live boss MOVE_RES records start with POWER +5 before the boss acts, so a boss
# at 95..99 Rage may already count as enraged when its card resolves.
TURN_START_RAGE_GAIN = 5

BOSS_CARD_DECLARATION = FrozenJSON.of(dict(
    id='user.boss_card.chuong.20261129.v1', name='THE_CHUONG', mana_cost=160,
    attack_multiplier=4, enraged_multiplier=1.3, enraged_rage=100, rage_spent=100,
    target='LOWEST_HP_PLAYER', timing='BOSS_TURN_START_BEFORE_SWAP',
    cast_rule='NEVER_BELOW_COST_NOT_CERTAIN_AT_OR_ABOVE',
    support='USER_DECLARED',
    evidence='EXACT_DAMAGE_7_OF_7_NO_CAST_BELOW_COST_41_OF_41_CAST_7_OF_17_AT_OR_ABOVE_20261130'))
BOSS_CARD = BOSS_CARD_DECLARATION.plain()

# User 04/12/2026 (card screenshot): from Ancient Island on every boss carries "Diệt Thế Ấn" plus a
# +100 Mana and a +50 Rage card. Diệt Thế Ấn eats every Sword, Rage and Drain gem on the board, each
# Sword hits for 2x attack as when Swords are eaten normally, may freeze for 1 turn (declared 35%,
# never used as a probability), cooldown 2 turns, needs 200 Mana + 100 Rage; cast when affordable.
DIET_THE_AN = FrozenJSON.of(dict(
    id='user.boss_card.diet_the_an.20261204.v1', name='DIET_THE_AN', mana_cost=200, rage_cost=100,
    eats=('sword', 'rage', 'drain'), sword_attack_multiplier=2, freeze_turns=1, cooldown_turns=2,
    boss_support_cards=dict(mana=100, rage=50), scope='FROM_ANCIENT_ISLAND_ONWARD',
    cast_rule='CAST_WHEN_AFFORDABLE', support='USER_DECLARED')).plain()


def diet_the_an_threat(boss, board_cells):
    """Next-boss-turn Diệt Thế Ấn: READY / POSSIBLE (its +100 Mana / +50 Rage cards) / NOT_READY / UNKNOWN,
    with the damage interval of eating every Sword left on the board (known cells; unknown cells leave
    the upper bound open). Evidence for caution only, never a probability or a survival proof."""
    boss = boss if type(boss) is dict else {}
    mana, rage, attack = _number(boss.get('mana')), _number(boss.get('rage')), _number(boss.get('attack'))
    card = DIET_THE_AN
    if mana is None or rage is None:
        state = 'UNKNOWN'
    elif mana >= card['mana_cost'] and rage + TURN_START_RAGE_GAIN >= card['rage_cost']:
        state = 'READY'
    elif (mana + card['boss_support_cards']['mana'] >= card['mana_cost']
          and rage + TURN_START_RAGE_GAIN + card['boss_support_cards']['rage'] >= card['rage_cost']):
        state = 'POSSIBLE'
    else:
        state = 'NOT_READY'
    swords = unknown = drains = 0
    for row in board_cells or ():
        for cell in row:
            gem = getattr(getattr(cell, 'gem', None), 'value', None)
            if gem == 'sword':
                swords += getattr(cell, 'multiplier', 1) or 1
            elif gem == 'drain':
                drains += 1
            elif gem in (None, 'unknown'):
                unknown += 1
    if attack is None or attack == 0:
        damage = Interval(None, None, 'UNKNOWN')
    else:
        low = card['sword_attack_multiplier'] * attack * swords
        damage = Interval(low, None if unknown else low, 'USER_DECLARED')
    return dict(schema=SCHEMA, card=card['name'], readiness=state, damage_if_cast=damage.plain(),
        sword_load=swords, drain_gems=drains, unknown_cells=unknown, support=card['support'], probability=None)


# Self-pump by declared island tier (boss_knowledge.ISLAND_TIER). Only the
# tier the user placed before Ancient Island is known not to self-charge.
SELF_PUMP_BY_TIER = {'BEFORE_ANCIENT_ISLAND': (0, 0)}


@dataclass(frozen=True)
class Interval:
    """Closed interval; None on a side means unbounded (low None = no proof of any floor)."""
    low: float | None
    high: float | None
    support: str = 'UNKNOWN'

    def plain(self):
        return dict(low=self.low, high=self.high, support=self.support)


def _bounds(value):
    """(lo, hi) for a known range, None for UNKNOWN. A bare int is an exact amount."""
    if value is None:
        return None
    if type(value) in (int, float):
        return (value, value) if value >= 0 else None
    if type(value) in (tuple, list) and len(value) == 2:
        lo, hi = value
        if type(lo) in (int, float) and type(hi) in (int, float) and 0 <= lo <= hi:
            return (lo, hi)
    return None


def _number(value):
    return value if type(value) in (int, float) and value >= 0 else None


def resource_before_decision(current, cap=None, *, drained=(0, 0), self_pump=None, gained=(0, 0)):
    """Section 4.3 interval of a boss resource just before the boss decides.

    `drained`: our transfer away from the boss (0,0 when the move has no Drain,
    None when the amount or the drained resource is unknown). `self_pump` and
    `gained` are the boss's own additions before the decision (None = unknown).
    """
    m = _number(current)
    if m is None:
        return Interval(None, None, 'UNKNOWN')
    h, c, g = _bounds(drained), _bounds(self_pump), _bounds(gained)
    support = 'USER_DECLARED' if h is not None and c is not None and g is not None else 'PARTIAL_EVIDENCE'
    h_lo, h_hi = (0, m) if h is None else h  # an unknown Drain may take nothing or everything
    c_lo, c_hi = (0, None) if c is None else c
    g_lo, g_hi = (0, None) if g is None else g
    low = max(0, m - h_hi) + c_lo + g_lo
    high = None if c_hi is None or g_hi is None else max(0, m - h_lo) + c_hi + g_hi
    cap = _number(cap)
    if cap is not None:
        low = min(cap, low)
        high = cap if high is None else min(cap, high)
    return Interval(low, high, support)


def readiness(resource, threshold):
    """READY / NOT_READY / PARTIAL / UNKNOWN against a threshold interval (T_min, T_max)."""
    t = _bounds(threshold)
    if type(resource) is not Interval or resource.low is None or t is None:
        return 'UNKNOWN'
    if resource.low >= t[1]:
        return 'READY'
    if resource.high is not None and resource.high < t[0]:
        return 'NOT_READY'
    return 'PARTIAL'


def denial(with_drain, without_drain):
    """Blocking value of a Drain branch against the best branch without Drain (section 4.3.3)."""
    if 'UNKNOWN' in (with_drain, without_drain):
        return 'UNKNOWN'
    if without_drain == 'READY' and with_drain == 'NOT_READY':
        return 'CERTAIN'
    if (without_drain, with_drain) in (('READY', 'PARTIAL'), ('PARTIAL', 'NOT_READY')):
        return 'PARTIAL'
    return 'NONE'


def boss_card_damage(attack, rage):
    """Interval of THE_CHUONG damage if cast; exact per the user's card text and live logs."""
    a, r = _number(attack), _number(rage)
    if a is None or a == 0:
        return Interval(None, None, 'UNKNOWN')
    base = BOSS_CARD
    plain = round(base['attack_multiplier'] * a)
    enraged = round(base['attack_multiplier'] * a * base['enraged_multiplier'])
    if r is None:
        return Interval(plain, enraged, 'USER_DECLARED')
    if r >= base['enraged_rage']:
        return Interval(enraged, enraged, 'USER_DECLARED')
    if r + TURN_START_RAGE_GAIN >= base['enraged_rage']:
        return Interval(plain, enraged, 'USER_DECLARED')
    return Interval(plain, plain, 'USER_DECLARED')


def drain_amount(drain_units, *, boss_shield=None, hits_boss_first=False, per_unit=None):
    """Interval of boss Mana our Drain can remove; the drained resource may be Rage instead.

    U2: a boss with Shield loses nothing to Drain unless the same move hits it
    first. The amount per Drain unit is UNKNOWN unless an observed bound is given.
    """
    units = _number(drain_units)
    if units is None:
        return None
    if units == 0:
        return (0, 0)
    if type(boss_shield) is int and boss_shield > 0 and not hits_boss_first:
        return (0, 0)
    per = _bounds(per_unit)
    if per is None:
        return None
    return (0, units * per[1])  # the server may take Rage, so the Mana floor stays 0


def card_threat(boss, own, *, tier=None, drained=(0, 0)):
    """Boss-card threat for the next boss turn; evidence and pressure, never a kill or survival proof.

    `boss`/`own` use hp, shield, mana, max_mana, rage, attack keys. The card
    resolves at the boss turn start, before its swap, so boss gem gains do not
    count; self-pump is known only for the tier the user declared.
    """
    boss = boss if type(boss) is dict else {}
    own = own if type(own) is dict else {}
    pump = SELF_PUMP_BY_TIER.get(tier)
    resource = resource_before_decision(boss.get('mana'), boss.get('max_mana'), drained=drained,
        self_pump=pump, gained=(0, 0))
    state = readiness(resource, (BOSS_CARD['mana_cost'], BOSS_CARD['mana_cost']))
    damage = boss_card_damage(boss.get('attack'), boss.get('rage'))
    hp, shield = _number(own.get('hp')), _number(own.get('shield'))
    # A threat may only make us more careful: an unpublished own Shield counts as none.
    effective = None if hp is None else hp + (shield or 0)
    if state == 'NOT_READY':
        lethal = 'NO_CAST'
    elif state == 'UNKNOWN' or damage.high is None or effective is None:
        lethal = 'UNKNOWN'
    elif damage.high >= effective:
        lethal = 'LETHAL_POSSIBLE'
    else:
        lethal = 'NOT_LETHAL'
    return dict(schema=SCHEMA, card=BOSS_CARD['name'], readiness=state,
        mana_before_card=resource.plain(), damage_if_cast=damage.plain(), own_effective_hp=effective,
        lethal=lethal, cast_certain=False, self_pump_known=pump is not None, tier=tier,
        support=BOSS_CARD['support'], probability=None)


def drain_card_denial(boss, own, drain_units, *, tier=None, hits_boss_first=False, per_unit=None):
    """Denial class of one Drain move against the same turn without Drain."""
    boss = boss if type(boss) is dict else {}
    drained = drain_amount(drain_units, boss_shield=boss.get('shield'), hits_boss_first=hits_boss_first,
        per_unit=per_unit)
    without = card_threat(boss, own, tier=tier)
    if drained is None:  # unknown Drain amount: no credit and no penalty (section 4.3.3)
        return dict(denial='UNKNOWN', without_drain=without['readiness'], with_drain='UNKNOWN', drained=None)
    with_drain = card_threat(boss, own, tier=tier, drained=drained)
    return dict(denial=denial(with_drain['readiness'], without['readiness']),
        without_drain=without['readiness'], with_drain=with_drain['readiness'],
        drained=None if drained is None else list(drained))

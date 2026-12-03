"""Scoped G2 tactics over the existing solver; no reader or input authority.

The supplied card description declares 30,000 per Shield (without clearing),
100 Mana returned and 50% mitigation for three turns. Damage modifiers, the
active mitigation timer and the passive armor timer are not decoded. B15
ShowGalaxyScanFx sums max(1, Dot.multiplier). Refill is never synthesized.

Live runs showed the real coefficient is higher than the card text, so the
planner also keeps a measured value: the boss HP drop observed between a cast
decision and the next state inside the same match. Boss regen inside that
window only shrinks the drop, so each sample is a lower bound. A large upward
boss HP jump marks the boss's one-time evolution heal; after that, capped
Rage that cannot charge the skill (Mana is the only missing cost) may spend
itself as Sword damage instead of overflowing uselessly.
"""
from dataclasses import dataclass

from .board_simulator import (
    MoveEvaluation, _candidate_swaps, _resolve_known_reply, _CellValue,
)
from .state import GemType
from .boss_threat import state_boss_threat


G2_ELEMENT = "GALAXY_2"
SHIELD_REFERENCE = 16  # Effective-value reference, not an eligibility/kill threshold.
NOMINAL_DAMAGE_PER_SHIELD = 30_000
MEASURED_DAMAGE_BOUND = "BOSS_HP_DROP_LOWER_BOUND"
MEASURED_SAMPLES_MAX = 4
# A rejected cast leaves no HP drop; expire its observation window instead of
# attributing a later drop to it.
PENDING_CAST_STALE_TURNS = 3
# The one-time boss evolution restores to ≈80% of max HP. The observed jump can
# be far smaller than the heal itself because an intervening cast's damage is
# masked inside it (live: +8..9% of max landing exactly at 80%). Detect it as a
# rise landing near-full, or any huge rise; routine regen stays far below both.
# User 04/12/2026: every Chinh Phục boss evolves at 30-35% HP and heals to 80% (slightly more damage),
# so a kill is only possible after that evolution was observed in the match.
CONQUEST_EVOLUTION_REQUIRED = True
BOSS_EVOLVE_RESTORE_MIN_SHARE = 0.70
BOSS_EVOLVE_JUMP_SHARE = 0.05
BOSS_EVOLVE_HUGE_JUMP_SHARE = 0.30
BOSS_EVOLVE_JUMP_ABSOLUTE = 50_000
BOSS_EVOLVE_RESTORE_JUMP_MIN = 25_000
# Bounded wait per cast-ready window when chasing a measured one-shot; a boss
# that cannot be one-shot still gets the cast after this bound.
KILLSHOT_HOLD_LIMIT = 8


class CastMeasure:
    """Within-run measured skill damage from observed boss HP drops.

    Samples survive across matches of one tool session but stay pinned to one
    boss body, keyed by observed max HP. A pending cast observation expires
    after a few turns so a rejected cast never absorbs a later drop. The one-
    time boss evolution shows up as a large upward HP jump inside a match.
    """

    # Per-process shared measures let per-match planner instances keep the
    # run's measured damage across attempts. Keyed by pet element so pets never
    # contaminate each other; the boss signature guard still isolates bosses.
    _SHARED = {}

    @classmethod
    def shared(cls, key):
        measure = cls._SHARED.get(key)
        if measure is None:
            measure = cls()
            cls._SHARED[key] = measure
        return measure

    @classmethod
    def shared_store(cls):
        return cls._SHARED

    def __init__(self):
        self.signature = None
        self.samples = []
        self.tier_samples = {}
        # The windows above keep only recent samples for diagnostics. Damage varies
        # between casts, so the lower bound keeps the smallest sample ever recorded
        # for this boss body instead of the minimum of the current window.
        self.sample_floor = None
        self.sample_total = 0
        self.tier_floor = {}
        self.tier_total = {}
        self.contaminated = 0
        self.pending = None
        self.prev_hp = None
        self.evolved = False

    def reset_match(self):
        self.pending = None
        self.prev_hp = None
        self.evolved = False

    def observe(self, state, boss):
        signature = boss.max_hp if boss is not None and type(boss.max_hp) is int else None
        if signature is not None and self.signature is not None and signature != self.signature:
            self.signature = None
            self.samples = []
            self.tier_samples = {}
            self.sample_floor = None
            self.sample_total = 0
            self.tier_floor = {}
            self.tier_total = {}
        pending = self.pending
        if pending is not None:
            if (boss is not None and type(boss.hp) is int
                    and boss.hp < pending["boss_hp"] and pending["units"] >= 1):
                self.signature = signature
                drop = pending["boss_hp"] - boss.hp
                if pending.get("sword"):
                    # The same move's collected Swords also hit the boss; the
                    # drop mixes passive damage with unknown Sword damage, so
                    # it cannot certify either component.
                    self.contaminated += 1
                elif type(pending.get("tier")) is int:
                    tier = pending["tier"]
                    samples = self.tier_samples.setdefault(tier, [])
                    samples.append(drop)
                    del samples[:-MEASURED_SAMPLES_MAX]
                    floor = self.tier_floor.get(tier)
                    self.tier_floor[tier] = drop if floor is None else min(floor, drop)
                    self.tier_total[tier] = self.tier_total.get(tier, 0) + 1
                else:
                    unit = drop / pending["units"]
                    self.samples = (self.samples + [unit])[-MEASURED_SAMPLES_MAX:]
                    self.sample_floor = unit if self.sample_floor is None else min(self.sample_floor, unit)
                    self.sample_total += 1
                self.pending = None
            elif (type(state.battle.turn_number) is int and type(pending["turn"]) is int
                    and state.battle.turn_number > pending["turn"] + PENDING_CAST_STALE_TURNS):
                self.pending = None
        if boss is not None and type(boss.hp) is int:
            if type(self.prev_hp) is int and boss.hp > self.prev_hp:
                rise = boss.hp - self.prev_hp
                max_hp = boss.max_hp if type(boss.max_hp) is int and boss.max_hp > 0 else None
                restored = (max_hp is not None and boss.hp >= max_hp * BOSS_EVOLVE_RESTORE_MIN_SHARE
                            and rise >= max(BOSS_EVOLVE_RESTORE_JUMP_MIN,
                                            int(max_hp * BOSS_EVOLVE_JUMP_SHARE)))
                huge = (rise >= int(max_hp * BOSS_EVOLVE_HUGE_JUMP_SHARE)
                        if max_hp is not None else rise >= BOSS_EVOLVE_JUMP_ABSOLUTE)
                if restored or huge:
                    self.evolved = True
                    # The restoration makes any in-flight drop ambiguous: the
                    # next drop below the old pending HP would count healed HP
                    # as damage and inflate the sample.
                    self.pending = None
            self.prev_hp = boss.hp

    def fired(self, state, boss, units, *, sword=0, tier=None):
        # units < 1 records "a non-triggering action was sent" so a stale
        # pending record from a superseded proposal cannot misattribute a
        # later HP drop to a trigger that was never sent.
        self.pending = (
            dict(turn=state.battle.turn_number, boss_hp=boss.hp, units=units,
                 sword=sword, tier=tier)
            if boss is not None and type(boss.hp) is int and boss.hp > 0
                and type(units) in (int, float) and units >= 1
            else None
        )

    def value(self):
        known = list(self.samples) + ([] if self.sample_floor is None else [self.sample_floor])
        return min(known) if known else None

    def value_for(self, tier):
        if type(tier) is not int:
            return None
        known = list(self.tier_samples.get(tier, ())) + (
            [self.tier_floor[tier]] if tier in self.tier_floor else [])
        return min(known) if known else None

    def tier_values(self):
        values = {tier: self.value_for(tier) for tier in sorted(set(self.tier_samples) | set(self.tier_floor))}
        return {tier: value for tier, value in values.items() if value is not None}

    def sample_count(self):
        return max(self.sample_total, len(self.samples))

    def tier_counts(self):
        counts = {tier: max(self.tier_total.get(tier, 0), len(self.tier_samples.get(tier, ())))
                  for tier in sorted(set(self.tier_samples) | set(self.tier_total))}
        return {tier: count for tier, count in counts.items() if count > 0}

    def cast_count(self):
        return self.sample_count() + sum(self.tier_counts().values())


def shield_count(grid):
    return sum(cell.gem is GemType.SHIELD for row in grid for cell in row)


def shield_value(grid):
    return sum(max(1, cell.multiplier or 1) for row in grid for cell in row if cell.gem is GemType.SHIELD)


@dataclass(frozen=True)
class GlankPlan:
    action: str
    step: str
    selected: MoveEvaluation | None
    facts: dict


class GlankPlanner:
    def __init__(self, measure=None):
        self.session = None
        self.deferred_turn = None
        self.last_skill_turn = None
        self.measure = measure if measure is not None else CastMeasure()
        self.killshot_holds = 0

    def decide(self, state, evaluations, *, can_cast, missing_mana, missing_rage,
               protection_ratio, pass_allowed, last_skill_turn=None):
        if state.battle.session_key != self.session:
            self.session = state.battle.session_key
            self.deferred_turn = None
            self.last_skill_turn = None
            self.measure.reset_match()
            self.killshot_holds = 0
        if (type(last_skill_turn) is int
                and (self.last_skill_turn is None or last_skill_turn > self.last_skill_turn)):
            # Only existing exact-session success history starts a new cycle.
            self.deferred_turn = None
            self.last_skill_turn = last_skill_turn
        own = state.player
        hp_ratio = own.hp / own.max_hp if own.hp is not None and own.max_hp and own.max_hp > 0 else None
        boss = next((actor for actor in state.opponents if actor.is_boss), None)
        self.measure.observe(state, boss)
        shields = shield_count(state.board.cells)
        effective_shields = shield_value(state.board.cells)
        boss_threat = state_boss_threat(state)
        measured_per_shield = self.measure.value()
        predicted_damage = (measured_per_shield * effective_shields
                            if measured_per_shield is not None else None)
        # S01/S20: boss Shield absorbs damage before HP (recorded BLOCK steps), so a
        # kill must cover HP + Shield; an unpublished Shield cannot certify a kill.
        boss_effective_hp = (boss.hp + boss.shield
            if boss is not None and type(boss.hp) is int and boss.hp > 0
                and type(boss.shield) is int and boss.shield >= 0 else None)
        # A capped Rage pool makes further Rage pickups worthless; when Mana is
        # the only missing skill cost and the boss already spent its one-time
        # evolution, Sword damage is the only useful conversion left.
        rage_capped = (type(own.power) is int and type(own.max_power) is int
                       and own.max_power > 0 and own.power >= own.max_power)
        sword_allowance = "EMPTY_RAGE" if own.power == 0 else "NONE"
        if (sword_allowance == "NONE" and rage_capped and self.measure.evolved
                and type(missing_mana) is int and missing_mana > 0
                and type(missing_rage) is int and missing_rage <= 0):
            sword_allowance = "RAGE_CAPPED_MANA_ONLY_MISSING_POST_EVOLVE"
        sword_allowed = sword_allowance != "NONE"  # UNKNOWN never means empty.
        current_swords = max((move.sword_effective for move in evaluations), default=0)
        nominal_reply = (current_swords * boss.attack
                         if boss is not None and boss.attack is not None else None)
        facts = dict(pet_alias="G2", pet_name="Galaxy Glank", identity_source="CURRENT_OWNED_CARD_UI",
            element_type=G2_ELEMENT, shield_cells=shields,
            shield_effective=effective_shields, shield_reference=SHIELD_REFERENCE,
            count_kind="B15_SUM_MAX_1_DOT_MULTIPLIER",
            nominal_skill_damage=effective_shields * NOMINAL_DAMAGE_PER_SHIELD,
            damage_support="USER_CARD_DESCRIPTION_NOT_SERVER_DAMAGE_OR_KILL_PROOF",
            mana_refund_declared=100, damage_reduction_declared=.5,
            reduction_turns_declared=3, active_reduction_remaining="UNKNOWN",
            passive_armor_remaining="UNKNOWN", hp_ratio=hp_ratio, rage=own.power,
            sword_allowed=sword_allowed, sword_allowance=sword_allowance,
            rage_capped=rage_capped, current_sword_effective_max=current_swords,
            nominal_boss_sword_pressure=nominal_reply, refill_credit=0,
            boss_skill_threat=boss_threat,
            measured_damage_per_shield=measured_per_shield,
            measured_damage_bound=MEASURED_DAMAGE_BOUND if measured_per_shield is not None else None,
            measured_casts=self.measure.sample_count(),
            predicted_skill_damage=int(predicted_damage) if predicted_damage is not None else None,
            boss_effective_hp=boss_effective_hp,
            boss_evolve_observed=self.measure.evolved, killshot_holds=self.killshot_holds,
            deferred_source_turn=self.deferred_turn if self.deferred_turn != state.battle.turn_number else None)

        def result(action, step, selected=None, **detail):
            return GlankPlan(action, "GALAXY_G2_" + step, selected, dict(facts, **detail))

        def fire(step, **detail):
            self.killshot_holds = 0
            self.measure.fired(state, boss, effective_shields)
            return result("pet_skill", step, **detail)

        # Casting now also protects. Never postpone the available defense at
        # low/unknown HP or substantial known Sword pressure for a refill bet.
        # D-U6 (29/11/2026): holding a ready skill needs no possible lethal boss card next turn.
        from .reasoning_effects import card_threat
        card = card_threat(dict(mana=getattr(boss, 'mana', None), max_mana=getattr(boss, 'max_mana', None),
                rage=getattr(boss, 'power', None), attack=getattr(boss, 'attack', None)),
            dict(hp=own.hp, shield=own.shield)) if boss is not None else None
        facts['boss_card_lethal'] = None if card is None else card['lethal']
        needs_defense = (hp_ratio is None or hp_ratio <= .35 or boss_threat['protection_requested']
            or (card is not None and card['lethal'] == 'LETHAL_POSSIBLE')
            or (nominal_reply is not None and own.hp is not None
                and nominal_reply >= .25 * (own.hp + (own.shield or 0))))
        killshot_hold = False
        if can_cast:
            if needs_defense:
                return fire("FIRE_PROTECTION")
            # User 04/12/2026: Chinh Phục bosses evolve at 30-35% HP and heal to 80%, so no hit is a
            # kill (and no kill is worth holding the skill for) until the evolution was observed.
            if (predicted_damage is not None and boss_effective_hp is not None
                    and (self.measure.evolved or not CONQUEST_EVOLUTION_REQUIRED)):
                if predicted_damage >= boss_effective_hp:
                    return fire("FIRE_MEASURED_KILLSHOT", kill_certified=False)
                if self.killshot_holds >= KILLSHOT_HOLD_LIMIT:
                    return fire("FIRE_KILLSHOT_HOLD_LIMIT",
                                killshot_hold_limit=KILLSHOT_HOLD_LIMIT, kill_certified=False)
                killshot_hold = True
            if not killshot_hold:
                if effective_shields >= SHIELD_REFERENCE:
                    return fire("FIRE_SHIELDS")
                if boss is not None and boss.hp is not None and 0 < boss.hp <= facts["nominal_skill_damage"]:
                    return fire("FIRE_NOMINAL_FINISH", kill_certified=False)
                if (self.deferred_turn is not None and state.battle.turn_number is not None
                        and state.battle.turn_number > self.deferred_turn):
                    return fire("FIRE_WAIT_LIMIT")

        eligible = tuple(move for move in evaluations if sword_allowed or move.sword_effective == 0)
        safe = tuple(move for move in eligible if move.sword_risk.safe)
        protecting = (protection_ratio is not None and hp_ratio is not None and hp_ratio <= protection_ratio)

        def progress(move):
            # Same declared resource conversions as common reasoning. Only
            # the currently missing cost earns progress, not surplus stock.
            return (min(missing_mana or 0, move.total.effective(GemType.MANA) * 30)
                    + min(missing_rage or 0, move.total.effective(GemType.RAGE) * 20))

        def rank(move):
            risk = move.sword_risk
            return (move.total.effective(GemType.SHIELD), -progress(move),
                risk.opponent_sword_reply_effective_max, risk.opponent_sword_replies,
                -shield_value(move.result), move.unknown_exposure.cells,
                risk.danger_score, move.move)

        if can_cast:
            setup = tuple(move for move in safe
                          if move.sword_effective == 0 and move.total.cells(GemType.SHIELD) == 0)
            if setup and state.battle.turn_number is not None:
                # Bound the deeper comparison to eight candidates and all
                # 112 known boss swaps per candidate. No refill predictions.
                compared = []
                for move in sorted(setup, key=rank)[:8]:
                    grid = [[_CellValue(cell.gem, cell.multiplier) for cell in row] for row in move.result]
                    floors = [shield_value(move.result)]
                    for reply in _candidate_swaps():
                        resolved = _resolve_known_reply(grid, reply)
                        if resolved is not None:
                            floors.append(shield_value(resolved[3]))
                    compared.append((min(floors), move))
                floor, chosen = min(compared, key=lambda item: (-item[0], rank(item[1])))
                if floor < effective_shields:
                    return fire("FIRE_SHIELDS_AT_RISK", best_known_shield_floor=floor)
                if killshot_hold:
                    self.killshot_holds += 1
                    return result("swap", "SETUP_KILLSHOT", chosen,
                        known_shields_after=shield_count(chosen.result),
                        known_shield_effective_after=shield_value(chosen.result),
                        shield_floor_after_known_boss_reply=floor,
                        setup_candidates_examined=len(compared),
                        waiting="BOUNDED_KILLSHOT_HOLD_NO_REFILL_GAIN_ASSUMED",
                        killshot_hold_limit=KILLSHOT_HOLD_LIMIT,
                        killshot_holds=self.killshot_holds)
                # This is an observed planning deferral, not an input ACK or
                # evidence that a buff is active. Repeated preflights do not
                # consume another waiting turn.
                self.deferred_turn = state.battle.turn_number
                return result("swap", "SETUP_SHIELDS", chosen,
                    known_shields_after=shield_count(chosen.result),
                    known_shield_effective_after=shield_value(chosen.result),
                    shield_floor_after_known_boss_reply=floor,
                    setup_candidates_examined=len(compared),
                    waiting="AT_MOST_ONE_OBSERVED_LOCAL_TURN_NO_REFILL_GAIN_ASSUMED")
            return fire("FIRE_KILLSHOT_NO_SAFE_SETUP" if killshot_hold else "FIRE_NO_SAFE_SETUP")

        if not eligible:
            if pass_allowed:
                return result("pass", "WAIT_RAGE_PRESERVE")
            return result("none", "SWORD_BLOCKED_WITH_RAGE")

        if protecting:
            # Respect the operator's selected protection threshold while
            # keeping the explicit G2 prohibition on spending nonzero Rage.
            for gem in (GemType.HEALTH, GemType.SHIELD, GemType.DRAIN):
                pool = tuple(move for move in safe if move.total.effective(gem) > 0)
                if pool:
                    chosen = min(pool, key=lambda move: (-move.total.effective(gem), rank(move)))
                    return result("swap", "PROTECT_" + gem.value.upper(), chosen)
        safe_progress = tuple(move for move in safe if progress(move) > 0)
        if safe_progress:
            return result("swap", "RESOURCE_PROGRESS", min(safe_progress, key=rank))
        risky_progress = tuple(move for move in eligible if progress(move) > 0)
        if risky_progress and hp_ratio is not None and hp_ratio > .5 and not protecting:
            chosen = min(risky_progress, key=lambda move: (
                move.sword_risk.opponent_sword_reply_effective_max,
                move.sword_risk.opponent_sword_replies, rank(move)))
            return result("swap", "RESOURCE_RISK_ACCEPTED", chosen)
        # At zero Rage a safe Sword can deny the boss without spending the
        # next skill's Rage. A capped pool that cannot charge the skill may
        # spend itself as damage after the boss's one-time evolution. Resource
        # progress above still has first priority.
        empty_rage_swords = tuple(move for move in safe if sword_allowed and move.sword_effective > 0)
        if empty_rage_swords:
            step = "SWORD_EMPTY_RAGE" if sword_allowance == "EMPTY_RAGE" else "SWORD_RAGE_CAPPED"
            return result("swap", step, min(empty_rage_swords, key=lambda move: (
                -move.sword_effective, rank(move))))
        if safe:
            preserving = tuple(move for move in safe if move.total.cells(GemType.SHIELD) == 0)
            pool = preserving or safe
            # Retain valuable board Shields; use known Health/Drain support
            # when charging is blocked. Do not guess how many refills are Shield.
            chosen = min(pool, key=lambda move: (
                -move.total.effective(GemType.HEALTH) * (1 - hp_ratio if hp_ratio is not None else 1),
                -move.total.effective(GemType.DRAIN) if boss is not None and boss.mana else 0,
                rank(move)))
            return result("swap", "PRESERVE_SHIELDS", chosen)
        chosen = min(eligible, key=lambda move: (
            move.sword_risk.opponent_sword_reply_effective_max,
            move.sword_risk.opponent_sword_replies, rank(move)))
        return result("swap", "LOWEST_KNOWN_RISK", chosen)

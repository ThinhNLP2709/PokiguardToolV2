"""G5 Galaxy Aquar / G17 Galaxy Hollyfrost Fox board-burst tactics (Suy luận only).

User card text 01/12/2026: both cost 200 Mana + 150 Rage and destroy every gem
of two kinds on the board, one hit per gem; with none of those gems the card
cannot be used. G5 (Mana + Drain) hits grow with current Mana (up to x2 when
full) and every third cast bursts its seals. G17 (Health + Drain) heals after
the hit; Health gems eaten by swaps grow tails (+8% damage each, max 9) and a
cast with 9 tails freezes the opponent for one turn, then resets the tails.

Damage per hit is UNKNOWN (DAMAGE_* research): ranking uses target hits and
the declared multipliers; a kill is claimed only from in-run measured per-hit
damage (run-minimum lower bound, >= 2 casts) against boss HP + Shield.
Holding a ready skill follows the user rule (fewer than 5 of each target kind
is few, 3 or fewer very few) and is allowed only while the cast provably stays
affordable after the boss turn and a move keeps every target gem, for at most
HOLD_LIMIT turns. The declared 30% triple seal burst is never a probability.
"""
from .boss_threat import state_boss_threat
from .galaxy_cycle import GalaxyCyclePlanner
from .galaxy_glank import CastMeasure, GlankPlan
from .galaxy_profiles import BURST_TARGETS, G17_DECLARATION, G5_DECLARATION, current_profile
from .state import GemType

FEW = 5
VERY_FEW = 3
HOLD_LIMIT = 3
# One 3-cell boss Drain at the signed pack's per-cell maximum (45 Mana / 30 Rage).
STEAL_MARGIN_MANA = 135
STEAL_MARGIN_RAGE = 90
MEASURED_KILL_SAMPLES = 2
SWORD_FULL_POWER_RAGE = 100


def drain_reply_possible(grid, gem=GemType.DRAIN):
    """True when one adjacent swap on the known cells lines up 3+ gems of `gem` (refill stays unknown)."""
    gems = [[cell.gem for cell in row] for row in grid]
    size = len(gems)

    def lined(g, r, c):
        if g[r][c] is not gem:
            return False
        for dr, dc in ((0, 1), (1, 0)):
            count = 1
            for sign in (-1, 1):
                rr, cc = r + sign * dr, c + sign * dc
                while 0 <= rr < size and 0 <= cc < size and g[rr][cc] is gem:
                    count += 1; rr += sign * dr; cc += sign * dc
            if count >= 3:
                return True
        return False

    for r in range(size):
        for c in range(size):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 >= size or c2 >= size:
                    continue
                g = [row[:] for row in gems]
                g[r][c], g[r2][c2] = g[r2][c2], g[r][c]
                if lined(g, r, c) or lined(g, r2, c2):
                    return True
    return False


class GalaxyBurstPlanner(GalaxyCyclePlanner):
    def __init__(self, measure_store=None):
        super().__init__(measure_store)
        self.holds = 0
        self.tail_health = 0
        self._charging_alias = None

    def observe(self, state):
        if self.session != state.battle.session_key:
            self.holds = 0
            self.tail_health = 0
        super().observe(state)

    def context(self, state, capability, history):
        profile = current_profile(capability, state.battle.session_key)
        if profile is None or profile.element_type not in BURST_TARGETS:
            return None
        if self.measure_store is not None:
            self.measure = self.measure_store.setdefault(profile.element_type, CastMeasure())
        self.observe(state)
        targets = BURST_TARGETS[profile.element_type]
        counts = {gem.value: sum(cell.gem is gem for row in state.board.cells for cell in row) for gem in targets}
        hits = sum(counts.values())
        own = state.player
        current_history = history is not None and history.session_key == state.battle.session_key
        casts = history.successful_pet_skills if current_history else None
        supply = ('EMPTY' if hits == 0 else 'VERY_FEW' if all(v <= VERY_FEW for v in counts.values())
                  else 'FEW' if all(v < FEW for v in counts.values()) else 'ENOUGH')
        facts = dict(pet_alias=profile.alias, pet_name=profile.name, element_type=profile.element_type,
            identity_source="CURRENT_OWNED_CARD_UI", target_gems=[gem.value for gem in targets],
            target_counts=counts, target_hits=hits, board_supply=supply, observed_tool_successes=casts,
            holds=self.holds, hold_limit=HOLD_LIMIT, damage_per_hit="UNKNOWN_UNLESS_MEASURED",
            model_support="USER_CARD_TEXT_20261201", doubled_fourth=None, declared_stage=None, next_phase=None)
        from .server_event_evidence import player_counters
        # Server MATCH_TURN_END counters of this player (same dispatcher JSON, no extra read).
        counters = player_counters(state.battle.match_id, state.battle.local_username)
        facts["server_counters"] = counters
        if profile.alias == "G5":
            fullness = (own.mana / own.max_mana if type(own.mana) is int and type(own.max_mana) is int
                        and own.max_mana > 0 else None)
            if counters is not None:
                seals, seal_support = counters["gxA"] % G5_DECLARATION["seal_burst_at"], "SERVER_MATCH_TURN_END_GXA"
            elif casts is not None:
                seals, seal_support = casts % G5_DECLARATION["seal_burst_at"], "TOOL_SUCCESS_COUNT_THIS_MATCH"
            else:
                seals, seal_support = None, "UNKNOWN"
            facts.update(declaration=G5_DECLARATION, mana_fullness=fullness, seals_before_cast=seals,
                seal_support=seal_support,
                armor_turns_left=None if counters is None else counters["gxB"],
                armor_up=None if counters is None else counters["gxC"] > 0)
        else:
            if counters is not None:
                tails, support = min(G17_DECLARATION["max_tails"], counters["gxA"]), "SERVER_MATCH_TURN_END_GXA"
            else:
                tails = min(G17_DECLARATION["max_tails"], self.tail_health // G17_DECLARATION["health_gems_per_tail"])
                support = "TOOL_ESTIMATE_FROM_SENT_SWAPS_KNOWN_CELLS"
            facts.update(declaration=G17_DECLARATION, tails_estimate=tails, tail_health_cells=self.tail_health,
                tail_support=support, health_toward_next_tail=None if counters is None else counters["gxC"],
                freeze_ready=tails >= G17_DECLARATION["freeze_at_tails"])
        return facts

    def _move_preference(self, move):
        """G17 while charging: among equally good moves eat more Health gems to grow tails (user 02/12/2026)."""
        return -move.total.cells(GemType.HEALTH) if self._charging_alias == "G17" else 0

    def _multipliers(self, facts, own, cost):
        """(low, high) declared damage multiplier of one hit for this cast."""
        if facts["pet_alias"] == "G5":
            if type(own.mana) is not int or type(own.max_mana) is not int or own.max_mana <= 0:
                return 1.0, G5_DECLARATION["mana_fullness_max_multiplier"]
            # Whether fullness is read before or after paying the cost is UNKNOWN: bound both.
            low = 1 + max(0, min(1, (own.mana - (cost or 0)) / own.max_mana))
            high = 1 + max(0, min(1, own.mana / own.max_mana))
            return low, high
        tails = facts["tails_estimate"]
        step = G17_DECLARATION["damage_per_tail"]
        if facts.get("tail_support") == "SERVER_MATCH_TURN_END_GXA":
            return 1 + step * tails, 1 + step * tails  # exact server tail count
        return 1 + step * max(0, tails - 1), 1 + step * min(G17_DECLARATION["max_tails"], tails + 1)

    def _measured_kill(self, facts, own, boss, cost):
        value = self.measure.value()
        if (value is None or self.measure.sample_count() < MEASURED_KILL_SAMPLES or boss is None
                or type(boss.hp) is not int or type(boss.shield) is not int):
            return False
        from . import galaxy_glank
        if galaxy_glank.CONQUEST_EVOLUTION_REQUIRED and not self.measure.evolved:
            # Chinh Phục bosses evolve at 30-35% HP and heal to 80% (user 04/12/2026): no kill before.
            facts["kill_blocked"] = "BOSS_EVOLUTION_PENDING"
            return False
        low, _ = self._multipliers(facts, own, cost)
        damage = value * facts["target_hits"] * low
        if facts["pet_alias"] == "G5" and facts.get("seals_before_cast") == G5_DECLARATION["seal_burst_at"] - 1:
            burst = (min(G5_DECLARATION["seal_burst_max_hp_fraction"] * boss.max_hp,
                         G5_DECLARATION["seal_burst_boss_attack_cap"] * own.attack)
                     if type(boss.max_hp) is int and type(own.attack) is int else 0)
            damage += burst
        facts.update(measured_damage_per_hit=value, measured_casts=self.measure.sample_count(),
            kill_effective_hp=boss.hp + boss.shield, kill_damage_lower_bound=round(damage))
        return damage >= boss.hp + boss.shield

    def _fire_reason(self, state, facts, boss, required_mana, required_rage, protection_ratio):
        from .reasoning_effects import card_threat
        own = state.player
        hp_ratio = own.hp / own.max_hp if type(own.hp) is int and type(own.max_hp) is int and own.max_hp > 0 else None
        if self._measured_kill(facts, own, boss, required_mana):
            return "FIRE_MEASURED_KILL"
        if (hp_ratio is None or hp_ratio <= max(.35, protection_ratio or 0)
                or state_boss_threat(state)["protection_requested"]):
            return "FIRE_PROTECTION"
        card = card_threat(dict(mana=getattr(boss, "mana", None), max_mana=getattr(boss, "max_mana", None),
                rage=getattr(boss, "power", None), attack=getattr(boss, "attack", None)),
            dict(hp=own.hp, shield=own.shield)) if boss is not None else None
        facts["boss_card_lethal"] = None if card is None else card["lethal"]
        if card is not None and card["lethal"] == "LETHAL_POSSIBLE":
            return "FIRE_CARD_THREAT"
        if facts.get("freeze_ready"):
            return "FIRE_FREEZE"
        if facts.get("seals_before_cast") == G5_DECLARATION["seal_burst_at"] - 1:
            return "FIRE_SEAL_BURST"
        if facts["board_supply"] == "ENOUGH":
            return "FIRE_FULL_BOARD"
        if self.holds >= HOLD_LIMIT:
            return "FIRE_HOLD_LIMIT"
        if type(own.mana) is not int or type(own.power) is not int or required_mana is None or required_rage is None:
            return "FIRE_RESOURCES_UNKNOWN"
        return None

    def _castable_after_boss(self, own, required_mana, required_rage, grid):
        """The cast must stay affordable after the boss turn (user rule)."""
        margin = (own.mana - required_mana >= STEAL_MARGIN_MANA and own.power - required_rage >= STEAL_MARGIN_RAGE)
        return margin or not drain_reply_possible(grid)

    def _hold(self, state, evaluations, facts, required_mana, required_rage, pass_allowed):
        own = state.player
        targets = [GemType(value) for value in facts["target_gems"]]
        keep = [m for m in evaluations
                if m.sword_effective == 0 and all(m.total.cells(gem) == 0 for gem in targets)
                and self._castable_after_boss(own, required_mana, required_rage, m.result)]
        if keep:
            chosen = min(keep, key=lambda m: (not m.sword_risk.safe, m.sword_risk.opponent_sword_reply_effective_max,
                m.sword_risk.opponent_sword_replies, m.unknown_exposure.cells, -m.total.total_effective, m.move))
            return "swap", chosen
        if pass_allowed and self._castable_after_boss(own, required_mana, required_rage, state.board.cells):
            return "pass", None
        return None

    def _fire(self, state, boss, facts, reason, required_mana):
        _, high = self._multipliers(facts, state.player, required_mana)
        # Normalise by the high multiplier so the per-hit sample stays a lower bound.
        self.measure.fired(state, boss, facts["target_hits"] * high)
        self.holds = 0
        if facts["pet_alias"] == "G17" and facts.get("freeze_ready"):
            self.tail_health = 0
        return GlankPlan("pet_skill", f"GALAXY_{facts['pet_alias']}_{reason}", None, dict(facts, fire_reason=reason))

    def decide(self, state, evaluations, *, capability, history, can_cast, required_mana, required_rage,
               missing_mana, missing_rage, protection_ratio, pass_allowed):
        facts = self.context(state, capability, history)
        if facts is None:
            return None
        alias = facts["pet_alias"]
        boss = next((actor for actor in state.opponents if actor.is_boss), None)
        if can_cast and facts["target_hits"] > 0:
            reason = self._fire_reason(state, facts, boss, required_mana, required_rage, protection_ratio)
            if reason is None:
                hold = self._hold(state, evaluations, facts, required_mana, required_rage, pass_allowed)
                if hold is not None:
                    self.holds += 1
                    action, move = hold
                    if move is not None and alias == "G17":
                        self.tail_health += move.total.cells(GemType.HEALTH)
                    return GlankPlan(action, f"GALAXY_{alias}_HOLD_FOR_TARGETS", move,
                        dict(facts, holds=self.holds, hold_support="NO_TARGET_SPENT_NO_SWORD_CAST_STAYS_AFFORDABLE"))
                reason = "FIRE_NO_SAFE_HOLD"
            return self._fire(state, boss, facts, reason, required_mana)
        self._charging_alias = alias
        try:
            plan = super().decide(state, evaluations, capability=capability, history=history, can_cast=False,
                required_mana=required_mana, required_rage=required_rage, missing_mana=missing_mana,
                missing_rage=missing_rage, protection_ratio=protection_ratio, pass_allowed=pass_allowed)
        finally:
            self._charging_alias = None
        if plan is None:
            return None
        if plan.action == "swap" and plan.selected is not None and alias == "G17":
            self.tail_health += plan.selected.total.cells(GemType.HEALTH)
        if can_cast:
            plan = GlankPlan(plan.action, plan.step, plan.selected,
                             dict(plan.facts, cast_blocked="NO_TARGET_GEMS_ON_BOARD"))
        return plan

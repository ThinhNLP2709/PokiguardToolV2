"""G4 passive combo adviser over the existing deterministic match solver.

The user confirms 9..13 multiplier-weighted units per swap, including cascades.
Sum the observed x1..x7 values of every collected gem, retaining physical
cell counts as separate diagnostics. Unknown refill is never invented. Neither
the displayed damage tiers nor 2% lifesteal certify actual damage or survival.
"""
from dataclasses import dataclass
import time

from .board_simulator import _CellValue, _candidate_swaps, _resolve_known_reply
from .state import GemType
from .boss_threat import state_boss_threat

DECLARED_TIERS = ((9, 500000), (10, 700000), (11, 1000000), (12, 1500000), (13, 2000000))
# Shared CastMeasure registry key for the live route's cross-match G4 samples.
G4_MEASURE_KEY = 'GALAXY_SHADOW_SWORD'
# One sample of a tier can still carry Sword damage from an unseen refill
# cascade (live tier-9 drops ranged 0.87M..3.1M), so a kill needs at least two
# samples of that exact tier.
G4_KILL_MIN_SAMPLES = 2


def milestone(units):
    return max((n for n, _ in DECLARED_TIERS if units >= n), default=0)


def projection(move, *, passive_active=True):
    units = move.total.total_effective
    tier = milestone(units) if passive_active else 0
    return dict(known_destroyed_cells=move.total.total_cells, direct_cells=move.direct.total_cells,
        cascade_cells=move.cascade.total_cells, known_cascade_rounds=move.cascade_rounds,
        known_combo_units=units, direct_combo_units=move.direct.total_effective,
        cascade_combo_units=move.cascade.total_effective,
        effective_resource_units=units, declared_milestone=tier, passive_active=passive_active,
        declared_damage_reference=dict(DECLARED_TIERS).get(tier),
        lifesteal_opportunity=tier >= 11, actual_damage=None, actual_heal=None,
        kill_certified=False, survival_certified=False, steadfast_active='UNKNOWN',
        trigger_counting='MULTIPLIER_WEIGHTED_ALL_GEMS_PER_SWAP',
        trigger_support='USER_CONFIRMED_MULTIPLIERS_20261122_NOT_LIVE_VERIFIED',
        actual_refill_used=False, unknown_refill_cells=move.unknown_exposure.cells)


@dataclass(frozen=True)
class G4Plan:
    selected: object
    step: str
    facts: dict


class _Budget:
    def __init__(self, milliseconds, clock):
        self.clock = clock
        self.deadline = clock() + milliseconds * 1000000
        self.nodes = 0

    def tick(self):
        if self.nodes >= 1800 or self.clock() >= self.deadline:
            raise TimeoutError('G4 bounded setup exhausted')
        self.nodes += 1


def _options(source, budget):
    grid = [[_CellValue(c.gem, c.multiplier) for c in row] for row in source]
    options = []
    for swap in _candidate_swaps():
        budget.tick()
        result = _resolve_known_reply(grid, swap)
        if result is not None:
            direct, cascade, _, after = result
            options.append((swap, direct.total_effective + cascade.total_effective,
                direct.effective(GemType.SWORD) + cascade.effective(GemType.SWORD), after))
    return options


def _future(move, budget):
    # Conditional on the user's known Sword-first boss tendency. Every tie is
    # retained; different replies are never added into one response.
    replies = _options(move.result, budget)
    if not replies:
        return dict(complete=True, conditional_floor=0, reply_count=0,
            support='NO_KNOWN_BOSS_REPLY_NOT_PROOF_BOSS_PASSES')
    maximum = max(r[2] for r in replies)
    nominal = [r for r in replies if r[2] == maximum]
    if len(nominal) > 4:
        return dict(complete=False, conditional_floor=0, reply_count=len(nominal),
            support='TOO_MANY_REPLY_TIES_NO_SETUP_CREDIT')
    counts = [max((r[1] for r in _options(reply[3], budget)), default=0) for reply in nominal]
    return dict(complete=True, conditional_floor=min(counts), conditional_ceiling=max(counts),
        reply_count=len(nominal), boss_sword_reference=maximum,
        support='KNOWN_COLLAPSE_NO_REFILL_CONDITIONAL_SWORD_FIRST_ALL_TIES')


def plan_g4(state, moves, *, reasoning=False, budget_ms=150, clock=time.perf_counter_ns,
            passive_active=True, evolution_pending=False, evolution_mana_cost=None, evolved=False,
            measured=None, boss_turn_rules=False, boss_tier=None, drain_per_cell=None):
    """Always return an existing legal swap when one exists, even if risky.

    `boss_turn_rules` (U5, default off) adds the next-boss-turn card threat: a
    boss card that could kill us raises protection pressure (a certified kill
    still comes first) and is recorded as evidence. `boss_tier` is the declared
    island tier from boss knowledge, or None when unknown.
    """
    if (type(reasoning) is not bool or type(passive_active) is not bool
            or type(evolution_pending) is not bool or type(evolved) is not bool
            or type(budget_ms) is not int or not 1 <= budget_ms <= 250):
        raise ValueError('G4 requires a boolean mode and a bounded 1..250ms setup budget')
    if measured is not None and type(measured) is not dict:
        raise ValueError('G4 measured evidence must be a per-tier dict or None')
    # Per-tier lower bounds measured from live boss HP drops on zero-Sword
    # triggers. Tiers are flat, so only the exact tier's samples count; nothing
    # is interpolated between declared milestones.
    per_tier = {}
    per_tier_counts = {}
    measured_casts = 0
    measured_evolved = False
    def tier_key(t):
        return type(t) is int or (type(t) is str and t.isdigit())
    if type(measured) is dict:
        raw_tiers = measured.get('per_tier')
        if type(raw_tiers) is dict:
            # Facts reach the worker through JSON, where int keys arrive as
            # digit strings; accept both so host and worker agree.
            per_tier = {int(t): v for t, v in raw_tiers.items()
                if tier_key(t) and type(v) in (int, float) and v > 0}
        raw_counts = measured.get('counts')
        if type(raw_counts) is dict:
            per_tier_counts = {int(t): v for t, v in raw_counts.items()
                if tier_key(t) and type(v) is int and v > 0}
        measured_casts = measured['casts'] if type(measured.get('casts')) is int else 0
        measured_evolved = measured.get('evolved') is True
    if not moves:
        return G4Plan(None, 'NO_LEGAL_MOVE', dict(legal_moves=0, actual_refill_used=False))
    own = state.player
    hp = getattr(own, 'hp', None); maximum = getattr(own, 'max_hp', None)
    fill = hp / maximum if type(hp) is int and type(maximum) is int and maximum > 0 else None
    critical = fill is not None and fill <= .30
    boss = next((a for a in state.opponents if a.is_boss), None)
    boss_abs_hp = getattr(boss, 'hp', None)
    boss_shield = getattr(boss, 'shield', None)
    # S01/S20: recorded BLOCK steps show boss Shield absorbs damage before HP, so
    # a kill must cover HP + Shield; an unpublished Shield cannot certify one.
    boss_effective_hp = (boss_abs_hp + boss_shield
        if type(boss_abs_hp) is int and boss_abs_hp > 0
            and type(boss_shield) is int and boss_shield >= 0 else None)
    def fraction(actor, value, cap):
        n, d = getattr(actor, value, None), getattr(actor, cap, None)
        return n/d if type(n) is int and type(d) is int and d > 0 else None
    boss_hp = fraction(boss, 'hp', 'max_hp')
    boss_rage = fraction(boss, 'power', 'max_power')
    own_rage = fraction(own, 'power', 'max_power')
    boss_threat = state_boss_threat(state)
    pressure = critical or (fill is not None and fill <= .60 and boss_rage is not None and boss_rage >= .80)
    # K7 (D-U1): boss-threat early protection only before a successful evolution;
    # once evolved, protection follows the configured HP rule like BASIC.
    early_protection = bool(reasoning and not evolved)
    if early_protection:
        pressure = pressure or boss_threat['protection_requested']
    card = None
    if boss_turn_rules is True and reasoning:
        from .reasoning_effects import card_threat
        card = card_threat(dict(mana=getattr(boss, 'mana', None), max_mana=getattr(boss, 'max_mana', None),
                rage=getattr(boss, 'power', None), attack=getattr(boss, 'attack', None),
                shield=getattr(boss, 'shield', None)),
            dict(hp=hp, shield=getattr(own, 'shield', None)), tier=boss_tier)
        # S02: a possible lethal boss card asks for protection unless we kill first.
        pressure = pressure or card['lethal'] == 'LETHAL_POSSIBLE'
    denials = {}
    if card is not None and card['lethal'] == 'LETHAL_POSSIBLE' and drain_per_cell is not None:
        from .reasoning_effects import drain_card_denial
        boss_view = dict(mana=getattr(boss, 'mana', None), max_mana=getattr(boss, 'max_mana', None),
            rage=getattr(boss, 'power', None), attack=getattr(boss, 'attack', None), shield=getattr(boss, 'shield', None))
        for m in moves:
            units = m.total.effective(GemType.DRAIN)
            if units > 0:
                denials[m.move] = drain_card_denial(boss_view, dict(hp=hp, shield=getattr(own, 'shield', None)),
                    units, tier=boss_tier, hits_boss_first=m.sword_effective > 0, per_unit=drain_per_cell)['denial']
    mana = getattr(own, 'mana', None)
    cost_known = type(evolution_mana_cost) is int and evolution_mana_cost > 0
    balance_known = type(mana) is int and mana >= 0
    missing_mana = (max(0, evolution_mana_cost - mana)
        if evolution_pending and cost_known and balance_known else None)
    maximum_mana = getattr(own, 'max_mana', None)
    mana_capped = (balance_known and type(maximum_mana) is int and maximum_mana > 0
        and mana >= maximum_mana)
    needs_mana = evolution_pending and not mana_capped and (missing_mana is None or missing_mana > 0)
    # The selected route defines the current goal. Known Sword denial applies
    # in either phase; unknown refill never becomes a safety guarantee.
    stats = {m.move: projection(m, passive_active=passive_active) for m in moves}
    minimum_reply = min(m.sword_risk.opponent_sword_reply_effective_max for m in moves)
    pool = tuple(m for m in moves if m.sword_risk.opponent_sword_reply_effective_max == minimum_reply)
    activated = tuple(m for m in pool if stats[m.move]['declared_milestone'])
    mana_moves = tuple(m for m in pool if m.total.effective(GemType.MANA) > 0)
    def risk(m):
        r = m.sword_risk
        return (r.opponent_sword_reply_effective_max, r.opponent_sword_replies,
            m.unknown_exposure.hypothetical_sword_effective_max, r.danger_score)
    def health(m):
        return m.total.effective(GemType.HEALTH) * (1-fill if fill is not None else 0)
    def combo_rank(m):
        return (-stats[m.move]['declared_milestone'], -m.sword_effective, -health(m),
            risk(m), -m.total.total_effective, m.unknown_exposure.cells, m.move)
    def fallback_rank(m):
        return (-m.total.total_effective, risk(m), -health(m), -m.sword_effective, m.move)
    def mana_rank(m):
        return (-m.total.effective(GemType.MANA), -health(m),
            -m.total.effective(GemType.SHIELD), risk(m), -m.total.total_effective, m.move)
    def protection(m):
        # Resource opportunities, not predicted HP or skill denial. Drain may
        # target Mana OR Rage; never add two simultaneous transfers.
        health_value = min(1., m.total.effective(GemType.HEALTH)/6) * (1-fill if fill is not None else 1.)
        existing = fraction(own, 'shield', 'max_hp')
        shield_value = min(1., m.total.effective(GemType.SHIELD)/6) * boss_threat['shield_buffer_pressure'] * (1-min(1., existing or 0.))
        exposed = boss_threat['stored_resource_pressure']
        drain_value = min(1., m.total.effective(GemType.DRAIN)/6) * (exposed if exposed is not None else 0.)
        return dict(health=health_value, shield=shield_value, drain=drain_value,
            combined=health_value+.5*shield_value+.5*drain_value)
    def protection_rank(m):
        return (-protection(m)['combined'], combo_rank(m), fallback_rank(m))

    def certified_kill(m):
        # Chinh Phục bosses evolve at 30-35% HP and heal to 80% (user 04/12/2026): a kill is only
        # possible once that evolution was observed.
        tier = stats[m.move]['declared_milestone']
        from . import galaxy_glank
        evolution_ok = measured_evolved or not galaxy_glank.CONQUEST_EVOLUTION_REQUIRED
        return bool(evolution_ok and tier and per_tier_counts.get(tier, 0) >= G4_KILL_MIN_SAMPLES
            and per_tier.get(tier, -1) >= boss_effective_hp)
    # S01: a proven kill ends the match before the boss acts, so every legal
    # move is considered (its known boss Sword reply never happens) and the kill
    # precedes evolution, protection and setup.
    killers = (tuple(m for m in moves if certified_kill(m))
        if per_tier and boss_effective_hp is not None else ())
    if killers:
        selected = min(killers, key=lambda m: (risk(m),
            -stats[m.move]['declared_milestone'], -m.total.total_effective, m.move))
        step = 'MEASURED_KILLTRIGGER'
    elif needs_mana and mana_moves:
        selected = min(mana_moves, key=mana_rank); step = 'EVOLUTION_MANA'
    elif evolution_pending:
        if pressure and any(health(m) > 0 or m.total.effective(GemType.SHIELD) > 0 for m in pool):
            selected = min(pool, key=lambda m: (-health(m), -m.total.effective(GemType.SHIELD),
                risk(m), fallback_rank(m)))
            step = 'EVOLUTION_PROTECT'
        else:
            selected = min(pool, key=fallback_rank); step = 'EVOLUTION_BOARD_PROGRESS'
    elif activated:
        # Only an exact measured tier certifies a kill; unmeasured tiers keep
        # the declared ranking.
        selected = min(activated, key=combo_rank); step = 'TRIGGER'
    else:
        selected = min(pool, key=fallback_rank); step = 'BEST_AVAILABLE'
    future = {}; work = _Budget(budget_ms, clock); exhausted = False
    deny = tuple(m for m in pool if denials.get(m.move) in ('CERTAIN', 'PARTIAL'))
    if deny and not killers and not evolution_pending:
        # U5 section 4.3: a Drain that can pull the boss below the card cost blocks a possible lethal card.
        selected = min(deny, key=lambda m: (denials[m.move] != 'CERTAIN', protection_rank(m)))
        step = 'CARD_DENIAL'
    elif reasoning and not evolution_pending and not killers:
        # Refills can still create threats even when this known board has no
        # Sword reply. This is a ranking preference, never a safety certificate.
        healed_trigger = tuple(m for m in activated if stats[m.move]['lifesteal_opportunity'])
        defensive_trigger = tuple(m for m in activated if protection(m)['combined'] > 0)
        if pressure and healed_trigger:
            selected = min(healed_trigger, key=lambda m: (
                -stats[m.move]['declared_milestone'], protection_rank(m)))
            step = 'HEALING_COMBO'
        elif pressure and defensive_trigger:
            # Keep a passive trigger that already collects protection instead
            # of discarding its attack for a slightly larger Health-only proxy.
            selected = min(defensive_trigger, key=lambda m: (
                -stats[m.move]['declared_milestone'], protection_rank(m)))
            step = 'PROTECTING_TRIGGER'
        elif pressure and any(protection(m)['combined'] > 0 for m in pool):
            selected = min(pool, key=protection_rank)
            step = 'PROTECT'
        elif not activated and passive_active and not pressure:
            # A Sword action is one candidate, not a compulsory goal. Setup
            # cannot leave more known Sword for the boss. Partial work gets no credit.
            for move in sorted(pool, key=fallback_rank)[:6]:
                try:
                    future[move.move] = _future(move, work)
                except TimeoutError:
                    exhausted = True
                    break
            setups = tuple(m for m in pool if future.get(m.move, {}).get('complete')
                and future[m.move]['conditional_floor'] >= 9)
            if setups:
                selected = min(setups, key=lambda m: (
                    -milestone(future[m.move]['conditional_floor']), risk(m), fallback_rank(m)))
                step = 'CONDITIONAL_SETUP'
    facts = dict(mode='REASONING' if reasoning else 'BASIC', legal_moves=len(moves),
        trigger_candidates=len(activated), hp_fraction=fill, selected=stats[selected.move],
        **({'measured_casts': measured_casts, 'measured_damage_per_tier': dict(per_tier),
            'measured_samples_per_tier': dict(per_tier_counts),
            'measured_contaminated': measured.get('contaminated') if type(measured.get('contaminated')) is int else None,
            'measured_bound': 'RUN_MIN_BOSS_HP_DROP_ZERO_SWORD_TRIGGER_ONLY',
            'kill_min_samples': G4_KILL_MIN_SAMPLES, 'kill_effective_hp': boss_effective_hp,
            'kill_precedence': 'S01_PROVEN_KILL_BEFORE_EVOLUTION_PROTECTION_SETUP',
            'killtrigger_candidates': len(killers), 'boss_evolve_observed': measured_evolved}
            if type(measured) is dict else {}),
        foundation='ROUTE_GOAL_WITH_MINIMUM_KNOWN_SWORD_REPLY',
        passive_active=passive_active, evolution_mana_cost=evolution_mana_cost,
        evolution_pending=evolution_pending, evolution_missing_mana=missing_mana,
        goal='EVOLUTION' if evolution_pending else 'PASSIVE_COMBO',
        phase=('BUILD_EVOLUTION_MANA' if needs_mana else
            'EVOLUTION_MANA_CAPPED' if mana_capped and missing_mana != 0 else 'WAIT_EVOLUTION_ACTION')
            if evolution_pending else 'PASSIVE_COMBO',
        evolution_cost_known=cost_known if evolution_pending else None,
        evolution_mana_capped=mana_capped if evolution_pending else None,
        evolution_mana_progress_units=selected.total.effective(GemType.MANA) if needs_mana else 0,
        evolution_progress_prediction='OBSERVED_GEM_UNITS_NOT_CERTIFIED_MANA_GAIN',
        minimum_known_boss_sword_reply=minimum_reply, minimum_reply_candidates=len(pool),
        zero_known_sword_reply_available=minimum_reply == 0,
        avoidable_known_sword_reply=False, refill_safety_certified=False,
        boss_hp_fraction=boss_hp, boss_rage_fraction=boss_rage, own_rage_fraction=own_rage,
        pressure_proxy=pressure, pressure_is_lethality_proof=False,
        **({'early_protection_allowed': False} if reasoning and evolved else {}),
        boss_skill_threat=boss_threat, selected_protection_proxy=protection(selected),
        **({'boss_card_threat': card} if card is not None else {}),
        **({'card_denial_candidates': sum(v in ('CERTAIN', 'PARTIAL') for v in denials.values())} if denials else {}),
        protection_amounts_and_drain_target='UNKNOWN_NOT_SURVIVAL_OR_CAST_PREVENTION',
        low_boss_hp_bonus='DECLARED_OPPORTUNITY_NOT_A_DAMAGE_FORMULA' if boss_hp is not None and boss_hp < 1 else 'UNKNOWN_OR_NOT_ACTIVE',
        boss_reply_sword_max=selected.sword_risk.opponent_sword_reply_effective_max,
        setup=future.get(selected.move), setup_candidates_checked=len(future),
        setup_candidates_completed=sum(bool(v['complete']) for v in future.values()),
        setup_nodes=work.nodes, setup_budget_ms=budget_ms, setup_budget_exhausted=exhausted,
        resource_cost=dict(mana=0, rage=0), skill_card_click=False, seal=False,
        identity_source='OPERATOR_G4_STYLE_NOT_RUNTIME_PET_IDENTIFICATION',
        effect_formula='SERVER_UNKNOWN', actual_refill_used=False,
        recommendation_only=True, auto_stop_for_danger=False)
    return G4Plan(selected, step, facts)

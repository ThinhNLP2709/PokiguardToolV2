"""U5 refill knowledge as bounds and hazards only; no sampled or invented refill distribution.

Plan section 4.2: until the model pack carries an empirical refill prior with
sample counts, a refill is a set of unknown cells. This module reports how
many cells are unknown after a move and which Sword completions an unknown
cell could create, reusing the existing solver's one-cell hazard. It never
returns a probability and never treats "no known hazard" as safety.
"""
from .board_simulator import _CellValue, _hypothetical_unknown_hazard
from .state import GemType

SCHEMA = 'pokiguard.reasoning_refill.v1'


def refill_hazard(grid):
    """Bounds for one post-move board (cells with .gem and .multiplier)."""
    unknown = sum(1 for row in grid for cell in row if cell.gem is GemType.UNKNOWN)
    base = dict(schema=SCHEMA, unknown_cells=unknown, probability=None, damage=None,
                complete_refill=False, safety_certified=False)
    if unknown == 0:
        return dict(base, status='NO_UNKNOWN_CELLS', completion_sites=0, effective_swords=0,
                    auto_match_sites=0, auto_match_effective_swords=0)
    board = [[_CellValue(cell.gem, cell.multiplier) for cell in row] for row in grid]
    sites, units, auto_sites, auto_units = _hypothetical_unknown_hazard(board)
    return dict(base, status='HAZARD' if sites else 'NO_KNOWN_ONE_CELL_HAZARD', completion_sites=sites,
                effective_swords=units, auto_match_sites=auto_sites, auto_match_effective_swords=auto_units)


def compare(before, after):
    """Hazard delta between two candidate boards (after - before); None sides stay UNKNOWN."""
    if type(before) is not dict or type(after) is not dict:
        return 'UNKNOWN'
    delta = after.get('effective_swords', 0) - before.get('effective_swords', 0)
    return 'MORE_HAZARD' if delta > 0 else 'LESS_HAZARD' if delta < 0 else 'SAME_HAZARD'

"""Read-only DTO-first state provider for the current hashed build.

Publishable post-opening boards must be tied to the current match's persistent
render-ACK set and current presentation. A complete same-sequence DTO remains
preferred. During the untouched first local turn, where the ACK set can still
be empty, the provider may instead validate the exact active session and all
64 current Dot components across repeated stable samples. The same bounded Dot
walk also reconstructs acknowledged ops-only responses without a heap scan.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
import struct
import time
from typing import Any, Protocol

from .acked_sequences import AckedSequenceSnapshot, read_acked_sequences

_PROFILE_UNSET = object()
LEARNED_REGION_MISS_RETRY_SECONDS = 3600.0
from .combat_cards import (
    ATTACK_ELEMENT_TYPES,
    CARD_UI_BOARD_OFFSET,
    CardDataState,
    CombatCardState as MemoryCardState,
    FusionState as MemoryFusionState,
    FusionUiState as MemoryFusionUiState,
    read_card_data,
    read_cards_in_hand_anchors,
    read_selected_card_data_addresses,
    read_fusion_state,
    validate_combat_card_hits,
    validate_fusion_card_ui_hits,
)
from .combat_lifecycle import (
    CombatLifecycleObservation,
    CombatLifecycleState,
    CombatSessionTracker,
    read_combat_lifecycle,
)
from .il2cpp_external import (
    ACTIVE_SINGLETON,
    ACTIVE_PLAYER_STATS_TYPE_INFO_RVA,
    BOARD_SINGLETON,
    BOARD_RESULT_TITLE_OFFSET,
    CHAT_SERVICE_CONNECTING_OFFSET,
    CHAT_MESSAGE_DTO_TYPE_INFO_RVA,
    CHAT_SERVICE_EXPLICIT_DISCONNECT_OFFSET,
    CHAT_SERVICE_IS_CONNECTED_OFFSET,
    CHAT_SERVICE_RECONNECT_COROUTINE_OFFSET,
    CHAT_SERVICE_SINGLETON,
    CHAT_SERVICE_USERNAME_OFFSET,
    BOARD_WS_APPLIER_BOARD_OFFSET,
    BOARD_WS_APPLIER_BOOTSTRAPPED_MATCH_ID_OFFSET,
    BOARD_WS_APPLIER_PREFAB_BY_TAG_OFFSET,
    BOARD_WS_APPLIER_PENDING_BATCHES_OFFSET,
    BOARD_WS_APPLIER_RENDER_RUNNING_OFFSET,
    BOARD_WS_APPLIER_TYPE_INFO_RVA,
    CARD_UI_TYPE_INFO_RVA,
    DOT_TYPE_INFO_RVA,
    FUSION_CARD_UI_TYPE_INFO_RVA,
    IL2CPP_CLASS_STATIC_FIELDS_OFFSET,
    MATCH_SERVICE_CURRENT_TURN_PLAYER_OFFSET,
    MATCH_SERVICE_CURRENT_MATCH_ID_OFFSET,
    MATCH_SERVICE_DEFERRED_WINNER_OFFSET,
    MATCH_SERVICE_PENDING_COMBAT_OFFSET,
    MATCH_SERVICE_CLOCK_PAUSED_OFFSET,
    MATCH_SERVICE_CLOCK_PAUSE_REASON_OFFSET,
    MATCH_SERVICE_HAS_DEFERRED_GAME_OVER_OFFSET,
    MATCH_SERVICE_HAS_SERVER_CLOCK_OFFSET,
    MATCH_SERVICE_IN_FLIGHT_BATCHES_OFFSET,
    MATCH_SERVICE_LAST_MOVE_FROM_COL_OFFSET,
    MATCH_SERVICE_LAST_MOVE_FROM_ROW_OFFSET,
    MATCH_SERVICE_LAST_MOVE_SEQ_NUM_OFFSET,
    MATCH_SERVICE_LAST_MOVE_TO_COL_OFFSET,
    MATCH_SERVICE_LAST_MOVE_TO_ROW_OFFSET,
    MATCH_SERVICE_LOCAL_SEQ_NUM_OFFSET,
    MATCH_SERVICE_MATCH_OVER_OFFSET,
    MATCH_SERVICE_RESYNC_COROUTINE_OFFSET,
    MATCH_SERVICE_SINGLETON,
    MATCH_SERVICE_TURN_NUMBER_OFFSET,
    MATCH_SERVICE_TURN_DURATION_SEC_OFFSET,
    MATCH_SERVICE_TURN_TIME_REMAINING_SEC_OFFSET,
    TURN_ANNOUNCER_BLOCKING_STATIC_OFFSET,
    TURN_ANNOUNCER_TYPE_INFO_RVA,
    UNITY_UI_TEXT_VALUE_OFFSET,
    WS_COMBAT_BATCH_TYPE_INFO_RVA,
    ExternalReadError,
    is_canonical_user_pointer,
)
from .il2cpp_layout import (
    CombatBatchSnapshot,
    LayoutValidationError,
    observe_rectangular_reference_array,
    read_combat_batch,
    read_il2cpp_string,
)
from .live_state import (
    EVIDENCED_MULTIPLIERS,
    StableSnapshotGate,
    board_state_hash,
    dto_rejection_reasons,
    gem_for_tag,
    to_board_state,
)
from .match_presence import read_left_actor_numbers
from .gameplay_ui import (
    RuntimeCardStripLayout,
    resolve_native_standard_card_strip,
    resolve_runtime_card_strip,
)
from .native_card_ui import (
    PET_SKILL_GEOMETRY_BUSY_PREFIX, NativeCardHand, NativeCardUiReader, NativeGeometryBusyError,
)
from .memory_scan import (
    MEM_PRIVATE,
    WRITABLE_PAGE_TYPES,
    DotCandidateResult,
    bounded_private_writable_regions,
    regions_containing_addresses,
    regions_sharing_anchor_allocations,
    scan_aligned_qwords,
    validate_combat_batch_hits,
    validate_dot_pointer_hits,
)
from .player_stats import read_active_participants, read_match_local_actor_number
from .opening_snapshot import (
    ACK_ATTESTED_LIVE_BOARD_SOURCE,
    PRISTINE_NATIVE_OPENING_BOARD_SOURCE,
    OpeningBoardSnapshot,
    is_transport_board_source,
)
from .pet_skill_shadow import PET_SKILL_ELEMENT_TYPES
from .state import (
    BattleState,
    BoardStateProvider,
    CardState,
    CombatSessionKey,
    FusionState,
    GamePhase,
    GameState,
    ParticipantState,
    TerminalCombatSnapshot,
)
from .terminal_result import capture_terminal_snapshot, merge_terminal_snapshots


UNITY_OBJECT_CACHED_PTR_OFFSET = 0x10
QUEUE_ARRAY_OFFSET = 0x10
QUEUE_HEAD_OFFSET = 0x18
QUEUE_TAIL_OFFSET = 0x1C
QUEUE_SIZE_OFFSET = 0x20
QUEUE_VERSION_OFFSET = 0x24
ARRAY_DATA_OFFSET = 0x20
PENDING_TUPLE_SIZE = 0x18
PENDING_TUPLE_BATCH_OFFSET = 0x08
OWNER_ADDRESS_MISS_GRACE_POLLS = 4
# Live provider polls include validated owner/card/state reads and are not a
# cheap 100 ms spin. One complete poll still gives BoardWsApplier a bounded
# direct-owner publication window. Retry 12 proved that two polls followed by
# learned-region miss + next-poll full fallback consumed the 14-second turn.
DIRECT_OWNER_BATCH_GRACE_POLLS = 1


def _blocking_board_modal_open(board: Any) -> bool:
    """Return only modal states that block ordinary board input.

    Phase 3C.0 retry 5 proved that ``is_using_legend_card`` can remain latched
    through the next settled local turn after the Legend QTE has ended.  Keep
    that exact field as telemetry, but do not let the durable latch deadlock
    normal board play.  Mega execution and both Mega panels remain blockers.
    """

    return bool(
        board.is_mega2_panel_open
        or board.is_mega1_panel_open
        or board.is_using_mega
    )


class RuntimeTargetLike(Protocol):
    memory: Any
    resolver: Any

    def is_running(self) -> bool: ...


class StateUnavailableError(RuntimeError):
    pass


class ProviderSetupError(RuntimeError):
    pass


@dataclass(frozen=True)
class MemoryProviderConfig:
    max_region_mib: int = 8
    chunk_mib: int = 2
    required_confirmations: int = 2
    require_lobby_start: bool = True
    full_rescan_interval: int = 24
    max_anchor_region_mib: int = 128
    max_anchor_total_mib: int = 256
    allow_ack_heap_scan: bool = True
    enable_dot_audit: bool = True
    ack_heap_region_mib: int | None = None
    extended_fusion_ui_region_mib: int | None = None
    extended_card_ui_region_mib: int | None = None
    coop_mode: bool = False
    # Explicit current-combat controller only. Ordinary farm and status readers
    # retain the clean-lobby baseline requirement and its historical behavior.
    active_combat_start: bool = False

    def __post_init__(self) -> None:
        if type(self.active_combat_start) is not bool:
            raise ValueError("active_combat_start must be bool")
        if self.active_combat_start and self.require_lobby_start:
            raise ValueError("active_combat_start requires require_lobby_start=False")
        if not 1 <= self.max_region_mib <= 32:
            raise ValueError("max_region_mib must be between 1 and 32")
        if not 1 <= self.chunk_mib <= 16:
            raise ValueError("chunk_mib must be between 1 and 16")
        if self.required_confirmations < 2:
            raise ValueError("required_confirmations must be at least two")
        if self.full_rescan_interval < 2:
            raise ValueError("full_rescan_interval must be at least two")
        if not 8 <= self.max_anchor_region_mib <= 128:
            raise ValueError("max_anchor_region_mib must be between 8 and 128")
        if not self.max_anchor_region_mib <= self.max_anchor_total_mib <= 512:
            raise ValueError(
                "max_anchor_total_mib must cover one anchor region and be <= 512"
            )
        if (
            self.ack_heap_region_mib is not None
            and not self.max_region_mib <= self.ack_heap_region_mib <= 32
        ):
            raise ValueError(
                "ack_heap_region_mib must cover max_region_mib and be <= 32"
            )
        if (
            self.extended_fusion_ui_region_mib is not None
            and not self.max_region_mib
            <= self.extended_fusion_ui_region_mib
            <= 32
        ):
            raise ValueError(
                "extended_fusion_ui_region_mib must be between "
                "max_region_mib and 32"
            )
        if (
            self.extended_card_ui_region_mib is not None
            and not self.max_region_mib
            <= self.extended_card_ui_region_mib
            <= 32
        ):
            raise ValueError(
                "extended_card_ui_region_mib must be between "
                "max_region_mib and 32"
            )


def _region_size_band(
    regions: tuple[Any, ...],
    *,
    minimum_exclusive_mib: int,
    maximum_inclusive_mib: int,
) -> tuple[Any, ...]:
    """Select only the evidenced extension beyond the normal scan envelope."""

    minimum = minimum_exclusive_mib * 1024 * 1024
    maximum = maximum_inclusive_mib * 1024 * 1024
    return tuple(region for region in regions if minimum < region.size <= maximum)


_EXTENDED_FUSION_SCAN_MIN_REMAINING_SECONDS = 13
_EXTENDED_UI_SCAN_MAX_REGIONS_PER_POLL = 4
_OPTIONAL_UI_SCAN_MAX_BYTES_PER_POLL = 16 * 1024 * 1024
# Live Pokiguard 1.7.4 evidence showed Board/GameObject/CardUI wrappers split
# across VirtualQueryEx regions while retaining one exact AllocationBase.  A
# card-owner scan may cover that allocation, but it must remain no larger than
# the already accepted optional-UI per-poll budget.
_CARD_OWNER_ALLOCATION_MAX_BYTES = _OPTIONAL_UI_SCAN_MAX_BYTES_PER_POLL
# A fallback executes inside the local 14-second action window.  Live B6 run
# 28 measured a 64 MiB retry at almost eight seconds, leaving only two seconds
# after the two-sample stability gate.  Two configured 16 MiB allocation
# regions are the largest safe per-poll envelope; rotation preserves eventual
# coverage without letting one provider poll consume the whole turn.
_ACK_HEAP_FALLBACK_MAX_BYTES_PER_POLL = 32 * 1024 * 1024
_ACK_HEAP_FALLBACK_MAX_REGIONS_PER_POLL = 512


def _rotating_region_window(
    regions: tuple[Any, ...],
    *,
    cursor: int,
    preferred_base: int | None,
    max_regions: int = _EXTENDED_UI_SCAN_MAX_REGIONS_PER_POLL,
) -> tuple[tuple[Any, ...], int]:
    """Return a bounded deterministic window over a large allocation band."""

    if max_regions <= 0:
        raise ValueError("max_regions must be positive")
    ordered = tuple(sorted(regions, key=lambda region: region.base))
    if not ordered:
        return (), 0
    if preferred_base is not None:
        for index, region in enumerate(ordered):
            if region.base == preferred_base:
                return (region,), (index + 1) % len(ordered)
    start = cursor % len(ordered)
    count = min(max_regions, len(ordered))
    selected = tuple(ordered[(start + offset) % len(ordered)] for offset in range(count))
    return selected, (start + count) % len(ordered)


def _regions_with_address_neighbors(
    regions: tuple[Any, ...],
    seeds: tuple[Any, ...],
    *,
    span: int = 1,
) -> tuple[Any, ...]:
    """Expand validated allocation hints to immediately adjacent regions."""

    if span < 0:
        raise ValueError("span cannot be negative")
    ordered = tuple(sorted(regions, key=lambda region: region.base))
    if not ordered or not seeds:
        return ()
    indexes: set[int] = set()
    for index, region in enumerate(ordered):
        if any(region.base < seed.end and seed.base < region.end for seed in seeds):
            indexes.update(
                range(max(0, index - span), min(len(ordered), index + span + 1))
            )
    return tuple(ordered[index] for index in sorted(indexes))


def _rotating_region_byte_window(
    regions: tuple[Any, ...],
    *,
    cursor: int,
    max_bytes: int = _ACK_HEAP_FALLBACK_MAX_BYTES_PER_POLL,
    max_regions: int = _ACK_HEAP_FALLBACK_MAX_REGIONS_PER_POLL,
) -> tuple[tuple[Any, ...], int]:
    """Bound one fallback heap scan by bytes while rotating full coverage."""

    if max_bytes <= 0 or max_regions <= 0:
        raise ValueError("fallback scan bounds must be positive")
    ordered = tuple(sorted(regions, key=lambda region: region.base))
    if not ordered:
        return (), 0
    start = cursor % len(ordered)
    selected: list[Any] = []
    total = 0
    for offset in range(len(ordered)):
        if len(selected) >= max_regions:
            break
        region = ordered[(start + offset) % len(ordered)]
        if selected and total + region.size > max_bytes:
            break
        selected.append(region)
        total += region.size
    next_cursor = (start + len(selected)) % len(ordered)
    return tuple(selected), next_cursor


def _fusion_ui_discovery_expected(
    memory_fusion: MemoryFusionState | None,
) -> bool:
    """Whether this combat is expected to render a Fusion card UI.

    Discovery is deliberately based only on the selected-pet identity. Game
    action fields such as ``FusionEnabled``, ``SkillCard``, affordability,
    prior-use and per-turn lock are allowed to change while the same UI object
    remains alive. They gate EVOLVE input later; they must never suppress
    learning the current-session UI address.
    """

    return bool(
        memory_fusion is not None
        and (
            memory_fusion.selected_user_pet_id > 0
            or memory_fusion.selected_pet_id > 0
        )
    )


def _attack_card_ui_discovery_expected(
    selected_cards: tuple[CardDataState, ...] | None,
    *,
    preentry_attack_card_count: int,
    preentry_sources_agree: bool | None,
) -> bool:
    """Decide whether this combat can contain an ordinary Attack CardUI.

    ``Board.selectedCards`` is the strongest source because it is owned by the
    current Board.  A successfully cross-checked boss-lobby loadout is the
    fallback before that list becomes readable.  Unknown or conflicting input
    keeps discovery enabled; a proven zero-attack loadout suppresses needless
    heap scans without ever manufacturing a playable card.
    """

    if selected_cards is not None:
        return any(
            card.element_type.upper() in ATTACK_ELEMENT_TYPES
            for card in selected_cards
        )
    if preentry_sources_agree is True:
        return preentry_attack_card_count > 0
    return True


def _pet_skill_ui_discovery_expected(
    memory_fusion: MemoryFusionState | None,
) -> bool:
    """Whether to inspect the current hand for a post-Fusion Pet Skill.

    LocalFusionUsed is a discovery trigger, not proof of a card's existence or
    position. LocalFusionSkillCard was non-null BEFORE activation in retry 3;
    an earlier scan miss must not be interpreted as an absent skill. Exact
    authority still requires one current
    Board/Active-owned CardUI, a validated Button and a recognized Pet Skill
    element type; this helper merely says that such a wrapper is expected.
    """

    return bool(memory_fusion is not None and memory_fusion.used_successfully)


def _expected_fusion_ui_pet_ids(
    memory_fusion: MemoryFusionState | None,
) -> tuple[int, ...]:
    """Return the strongest current-pet identity for FusionCardUI ownership."""

    if memory_fusion is None:
        return ()
    # Live 1.7.4 evidence binds FusionCardUI._boundPetId to selectedPetId.
    # selectedUserPetId is a weaker fallback for states where selectedPetId
    # has not materialized; never mix both identities and reintroduce stale
    # candidate ambiguity.
    if int(memory_fusion.selected_pet_id) > 0:
        return (int(memory_fusion.selected_pet_id),)
    if int(memory_fusion.selected_user_pet_id) > 0:
        return (int(memory_fusion.selected_user_pet_id),)
    return ()


def _extended_fusion_scan_relevant(
    memory_fusion: MemoryFusionState | None,
    participants: tuple[ParticipantState, ...],
    *,
    is_local_turn: bool | None,
    turn: int,
    last_scanned_turn: int | None,
    turn_time_remaining_seconds: int | None,
) -> bool:
    """Discover Fusion UI independently from current Mana affordability.

    Live Phase 2E.3 evidence measured an extended FusionCardUI scan taking
    several seconds. Running it on every eligible local turn can consume the
    configured gameplay floor before a board decision is published. The UI
    persists across turns, so use an opponent turn for rotating discovery and
    suppress the immediately following local-turn duplicate. A local-turn
    scan remains a bounded fallback only when no preceding opponent-turn scan
    ran, the latest server tick still shows the full safety budget, and Mana
    already permits an action. Opponent-turn discovery deliberately does not
    require Mana: affordability gates EVOLVE input, not locating its live UI.
    """

    if (
        not _fusion_ui_discovery_expected(memory_fusion)
        or is_local_turn is None
        or turn == last_scanned_turn
        or (
            is_local_turn is True
            and (
                last_scanned_turn == turn - 1
                or turn_time_remaining_seconds is None
                or turn_time_remaining_seconds
                < _EXTENDED_FUSION_SCAN_MIN_REMAINING_SECONDS
            )
        )
    ):
        return False
    if is_local_turn is False:
        return True
    if memory_fusion is None or memory_fusion.mana_cost <= 0:
        return False
    local = next(
        (participant for participant in participants if participant.is_local is True),
        None,
    )
    return bool(
        local is not None
        and local.mana is not None
        and local.mana >= memory_fusion.mana_cost
    )


def _extended_card_scan_relevant(
    participants: tuple[ParticipantState, ...],
    *,
    is_local_turn: bool | None,
    turn: int,
    last_scanned_turn: int | None,
    attempts: int,
    turn_time_remaining_seconds: int | None = None,
    max_attempts: int = 4,
) -> bool:
    """Bound CardUI discovery and keep it off the normal local deadline."""

    if (
        is_local_turn is None
        or turn == last_scanned_turn
        or attempts < 0
        or attempts >= max_attempts
        or (
            is_local_turn is True
            and (
                last_scanned_turn == turn - 1
                or turn_time_remaining_seconds is None
                or turn_time_remaining_seconds
                < _EXTENDED_FUSION_SCAN_MIN_REMAINING_SECONDS
            )
        )
    ):
        return False
    if attempts == 0:
        return True
    local = next(
        (participant for participant in participants if participant.is_local is True),
        None,
    )
    return bool(local is not None and local.mana is not None and local.mana > 0)


def _opponent_ui_warmup_required(
    *,
    completed: bool,
    opening_board_action_priority: bool,
    is_local_turn: bool | None,
    turn: int,
    optional_card_action_expected: bool,
) -> bool:
    """Run one current-session UI discovery pass on the first boss turn.

    The mandatory opening turn belongs to board publication and its SWAP.
    Once that window has passed, the first observed opponent turn is the safe
    place to discover/cache every equipped optional-card UI. This decision is
    intentionally independent from Mana so the address is ready before a
    later local turn becomes affordable.
    """

    return bool(
        not completed
        and not opening_board_action_priority
        and is_local_turn is False
        and turn >= 2
        and optional_card_action_expected
    )


def _match_start_opening_has_priority(
    *,
    opening_snapshot_available: bool,
    turn: int,
    local_move_sequence: int,
    last_move_sequence: int | None,
) -> bool:
    """Reserve the pristine first-turn window for MATCH_START capture.

    Card/UI and ACK-heap discovery can take seconds.  The authoritative
    MATCH_START/Newtonsoft object is shorter-lived, so a newly bound session
    with no local action reserves the window for either that DTO or the
    bounded current Board.allDots reconstruction.  No broad candidate scan is
    allowed until one succeeds or the game advances.
    """

    return bool(
        not opening_snapshot_available
        and turn in (0, 1)
        and local_move_sequence == 0
        and last_move_sequence in (None, -1, 0)
    )


def _pristine_native_opening_generation_allowed(
    *,
    match_start_opening_pending: bool,
    effective_acked_highest: int | None,
    is_local_turn: bool | None,
    turn: int,
    local_move_sequence: int,
    last_move_sequence: int | None,
) -> bool:
    """Allow a native opening only before either side has advanced combat.

    The game can expose no ACK at all for the complete opening turn.  In that
    narrow state the current active session, local-turn identity and untouched
    move generation replace the otherwise mandatory ACK witness.  Full Dot
    ownership, presentation-idle and repeated stability checks are still
    required by the caller before publication.
    """

    return bool(
        match_start_opening_pending
        and effective_acked_highest is None
        and is_local_turn is True
        and turn in (0, 1)
        and local_move_sequence == 0
        and last_move_sequence in (None, -1, 0)
    )


def _opening_board_action_has_priority(
    *,
    is_local_turn: bool | None,
    turn: int,
    local_move_sequence: int,
    last_move_sequence: int | None,
) -> bool:
    """Keep optional UI discovery out of the mandatory opening window.

    Runtime evidence from Phase 2D.6 showed that the broad FusionUI/CardUI
    fallbacks can consume most of the first 14-second turn.  The opening board
    is already authoritative at this point and the first local action cannot
    be PASS, so publish it before doing optional card discovery.  Later polls
    (or any non-opening turn) retain the normal discovery cadence.
    """

    return bool(
        is_local_turn is True
        and turn in (0, 1)
        and local_move_sequence == 0
        and last_move_sequence in (None, -1, 0)
    )


def _extended_card_scan_still_needed(
    requested: bool,
    current_cards: tuple[CardState, ...],
) -> bool:
    """Avoid the 8--16 MiB fallback when normal discovery found Attack."""

    return bool(requested and not any(card.is_attack for card in current_cards))


_SESSION_VOLATILE_LEARNED_REGION_NAMES = ("batch", "card_ui", "fusion_ui")


def _drop_session_volatile_learned_regions(
    learned_regions: dict[str, set[Any]],
) -> None:
    """Discard raw candidate regions owned by the combat being replaced."""

    for name in _SESSION_VOLATILE_LEARNED_REGION_NAMES:
        learned_regions.pop(name, None)


@dataclass
class ProviderMetrics:
    polls: int = 0
    memory_scans: int = 0
    board_lifecycles: int = 0
    board_losses: int = 0
    server_transitions: int = 0
    stable_published: int = 0
    duplicate_skips: int = 0
    stale_skips: int = 0
    unstable_skips: int = 0
    ambiguous_latest_skips: int = 0
    read_errors: int = 0
    dot_anchor_scans: int = 0
    dot_anchor_bytes: int = 0
    owner_batches_seen: int = 0
    unowned_batches_seen: int = 0
    dot_complete_polls: int = 0
    dot_incomplete_polls: int = 0
    dto_rejections: int = 0
    lobby_baseline_scans: int = 0
    ack_reads: int = 0
    ack_batch_scans: int = 0
    highest_acked_sequence: int | None = None
    opening_snapshots_offered: int = 0
    opening_snapshots_accepted: int = 0
    opening_snapshot_rejections: int = 0
    transient_capture_polls: int = 0
    transient_batches_captured: int = 0
    native_dot_board_reads: int = 0
    native_dot_boards_accepted: int = 0
    native_dot_board_rejections: int = 0
    native_dot_board_last_seconds: float = 0.0
    native_dot_board_max_seconds: float = 0.0
    extended_fusion_ui_scans: int = 0
    extended_fusion_ui_bytes: int = 0
    extended_card_ui_scans: int = 0
    extended_card_ui_bytes: int = 0
    card_owner_anchor_scans: int = 0
    card_owner_anchor_bytes: int = 0
    fusion_owner_anchor_scans: int = 0
    fusion_owner_anchor_bytes: int = 0


@dataclass(frozen=True)
class BoardWsObservation:
    address: int
    queue: int
    render_running: bool
    bootstrapped_match_id: str | None
    prefab_by_tag: int = 0


@dataclass(frozen=True)
class QueueObservation:
    address: int
    capacity: int
    head: int
    tail: int
    size: int
    version: int
    batch_addresses: tuple[int, ...]


@dataclass(frozen=True)
class RenderCrosscheck:
    matches: int
    mismatches: tuple[tuple[int, int, int, int], ...]
    missing: tuple[tuple[int, int], ...]
    ambiguous: tuple[tuple[int, int], ...]

    @property
    def exact(self) -> bool:
        return (
            self.matches == 64
            and not self.mismatches
            and not self.missing
            and not self.ambiguous
        )


@dataclass(frozen=True)
class ProviderPoll:
    state: GameState | None
    publish: bool
    reason: str
    lifecycle_event: str | None = None
    cards_changed: bool = False
    fusion_changed: bool = False
    render_crosscheck: RenderCrosscheck | None = None
    confirmations: int = 0
    session_key: CombatSessionKey | None = None
    dto_rejections: tuple[str, ...] = ()
    combat_lifecycle: CombatLifecycleObservation | None = None
    # Never disguise a QTE control-only read as a playable GameState.
    control_battle: BattleState | None = None


@dataclass(frozen=True)
class ActionRuntimeSignals:
    """Durable fields used to reproduce the game's own move permission checks."""

    local_username: str | None
    connection_ready: bool | None
    reconnecting: bool | None
    match_over: bool
    deferred_game_over: bool
    match_resyncing: bool
    in_flight_batches: int
    clock_paused: bool
    clock_pause_reason: str | None
    start_gate_paused: bool
    turn_announcer_blocking: bool
    local_move_sequence: int
    last_move_from_col: int | None
    last_move_from_row: int | None
    last_move_to_col: int | None
    last_move_to_row: int | None
    last_move_sequence: int | None

    def is_local_turn(self, current_turn_player: str | None) -> bool | None:
        if not self.local_username or not current_turn_player:
            return None
        # MatchService.IsLocalTurn uses StringComparison.OrdinalIgnoreCase (5).
        return self.local_username.casefold() == current_turn_player.casefold()


def _normalize_last_move_telemetry(
    local_sequence: int,
    last_sequence: int,
    coordinates: tuple[int, int, int, int],
) -> tuple[int | None, tuple[int | None, int | None, int | None, int | None]]:
    """Fail only stale optional LastMove telemetry closed during match entry."""

    valid = -1 <= last_sequence <= local_sequence
    if last_sequence > 0 and any(not 0 <= value < 8 for value in coordinates):
        valid = False
    if not valid:
        return None, (None, None, None, None)
    return last_sequence, coordinates


@dataclass(frozen=True)
class TurnTimerObservation:
    """Latest integer countdown tick stored by MatchService.

    This is deliberately not described as a smooth local countdown.  The game
    getter additionally uses Unity ``Time.unscaledTime``; an external reader
    does not currently have a proven pointer to that clock.
    """

    duration_seconds: int
    remaining_seconds: int
    source: str = "MatchService.server_tick"


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def batch_identity(batch: CombatBatchSnapshot) -> tuple[int, int, str]:
    return (batch.address, batch.sequence, board_state_hash(batch.cells))


def _combat_type_info_blocker(
    *,
    batch_class: int | None,
    board_ws_class: int | None,
    opening_snapshot_available: bool,
    native_opening_fallback_available: bool = False,
) -> str | None:
    """Return the exact type-info gate that prevents a safe publication.

    A clean game process does not initialize ``WsCombatBatch`` until after the
    first move.  The fully decoded, current-match MATCH_START board does not
    depend on that class, but it still requires the live BoardWsApplier owner
    for the normal presentation-idle and Board ownership checks.
    """

    if board_ws_class is None:
        return "board_ws_type_info_not_initialized"
    if (
        batch_class is None
        and not opening_snapshot_available
        and not native_opening_fallback_available
    ):
        return "combat_batch_type_info_not_initialized"
    return None


def _presentation_idle_for_publication(
    *,
    opening_authoritative: bool,
    owner_idle: bool,
    pending_before: int | None,
    pending_after: int | None,
    in_flight_before: int,
    in_flight_after: int | None,
) -> bool:
    """Prove presentation idle, with a narrow clean-process opening path.

    BoardWsApplier may not have a live managed owner before the first move in a
    freshly started game.  Only an authoritative MATCH_START opening may use
    the equivalent durable MatchService idle signals; every later DTO still
    requires the validated owner/queue path.
    """

    return bool(
        owner_idle
        or (
            opening_authoritative
            and pending_before is None
            and pending_after is None
            and in_flight_before == 0
            and in_flight_after == 0
        )
    )


def _owner_batches_confirmed_by_ack(
    tracked: dict[tuple[int, int, str], CombatBatchSnapshot],
    owner_attested: set[tuple[int, int, str]],
    ack_sequences: set[int],
) -> set[tuple[int, int, str]]:
    """Intersect current-owner captures with the game's durable ACK set."""

    return {
        identity
        for identity in owner_attested
        if identity in tracked and identity[1] in ack_sequences
    }


def _batch_has_current_session_witness(
    identity: tuple[int, int, str],
    *,
    runtime_heap_attested: set[tuple[int, int, str]],
    current_session_strong: set[tuple[int, int, str]],
) -> bool:
    """Reject a raw heap batch unless another path binds that exact object.

    ``WsCombatBatch`` has no MatchId. Its sequence restarts in each combat, so
    an old managed object can collide with the current MatchService ACK. A raw
    RuntimeSequenceMonitor hit is therefore diagnostic only. The same identity
    becomes usable only if a current Board owner or current-match transport DTO
    independently attests it.
    """

    return (
        identity not in runtime_heap_attested
        or identity in current_session_strong
    )


def _acknowledged_transport_source(sources: set[str]) -> str:
    """Preserve the exact transport decoder when ACK grants authority."""

    ack_suffix = "+MatchService._ackedSeqs"
    candidates = sorted(
        source[: -len(ack_suffix)] if source.endswith(ack_suffix) else source
        for source in sources
        if any(
            is_transport_board_source(source, event_type=event_type)
            for event_type in {
                "MATCH_MOVE_RES",
                "MATCH_CARD_USE_RES",
                "MATCH_SKILL_USE_RES",
            }
        )
    )
    base = (
        candidates[-1]
        if candidates
        else "ChatMessageDTO.UNKNOWN.matchPayload.board"
    )
    return base + ack_suffix


def _recovered_ack_epoch_view(
    *,
    raw_highest: int | None,
    stale_baseline_highest: int | None,
    current_session_sequences: set[int],
) -> tuple[int | None, bool, str | None]:
    """Derive a session-scoped ACK watermark after a forced-room recovery.

    Live recovery evidence proved that ``MatchService._ackedSeqs`` can retain
    the failed match's frozen maximum after a distinct MATCH_START has already
    bound a new MatchId/Board/lifecycle. Small sequence numbers in the new
    match then collide with values left in that set. In that one explicitly
    armed case, the raw process-wide maximum cannot identify the current
    session. Only batches independently tied to the current BoardWs owner or
    current-match ChatMessageDTO are eligible.

    Isolation ends when the client exposes a reset epoch, or when a
    current-session attestation advances beyond the frozen baseline. An
    unexplained advance remains fail-closed.
    """

    if stale_baseline_highest is None:
        return raw_highest, False, None
    if raw_highest is None or raw_highest < stale_baseline_highest:
        return raw_highest, False, None
    if raw_highest == stale_baseline_highest:
        return max(current_session_sequences, default=None), True, None
    if raw_highest in current_session_sequences:
        return raw_highest, False, None
    return None, True, "recovery_ack_epoch_advanced_without_current_session_evidence"


def _select_latest_identity(
    latest: list[tuple[int, int, str]],
    owner_attested: set[tuple[int, int, str]],
) -> tuple[int, int, str] | None:
    """Resolve one latest DTO hash, preferring exact current-owner evidence.

    Heap duplicates with one common hash are equivalent. If hashes conflict,
    only a non-conflicting subset previously observed through PendingCombat or
    BoardWsApplier._pendingBatches may resolve the ambiguity. Conflicting or
    absent owner evidence fails closed.
    """

    if not latest:
        return None
    if len({identity[2] for identity in latest}) == 1:
        return max(latest, key=lambda identity: identity[0])
    owned = [identity for identity in latest if identity in owner_attested]
    if not owned or len({identity[2] for identity in owned}) != 1:
        return None
    return max(owned, key=lambda identity: identity[0])


def _prefer_exact_transport_or_current_live(
    eligible: list[tuple[int, int, str]],
    *,
    acknowledged_highest: int,
    transport_attested: set[tuple[int, int, str]],
    live_board_attested: set[tuple[int, int, str]],
    live_board_generations: dict[tuple[int, int, str], tuple[int, int]],
    current_generation: tuple[int, int] | None,
) -> list[tuple[int, int, str]]:
    """Prefer the exact server response board, retaining native fallback."""

    exact_transport = [
        identity
        for identity in eligible
        if identity[1] == acknowledged_highest
        and identity in transport_attested
    ]
    if exact_transport:
        return exact_transport
    current_live = [
        identity
        for identity in eligible
        if identity in live_board_attested
        and live_board_generations.get(identity) == current_generation
    ]
    return current_live or eligible


def _next_direct_owner_grace(
    *,
    acked_highest: int | None,
    have_highest: bool,
    valid_owner_count: int,
    previous_sequence: int | None,
    previous_polls: int,
    limit: int = DIRECT_OWNER_BATCH_GRACE_POLLS,
) -> tuple[int | None, int, bool]:
    """Give a validated direct owner a short non-blocking capture window."""

    if (
        acked_highest is None
        or have_highest
        or valid_owner_count != 1
        or limit <= 0
    ):
        return None, 0, False
    polls = previous_polls + 1 if previous_sequence == acked_highest else 1
    return acked_highest, polls, polls <= limit


def _needs_immediate_full_ack_rescan(
    *,
    acked_highest: int | None,
    ack_attested: set[tuple[int, int, str]],
    prior_scan_was_full: bool,
) -> bool:
    """Escalate a learned-region miss without spending another loop/turn tick."""

    return bool(
        acked_highest is not None
        and not prior_scan_was_full
        and not any(identity[1] == acked_highest for identity in ack_attested)
    )


def _durable_non_board_fusion_transition(
    *,
    acked_highest: int | None,
    last_accepted_sequence: int | None,
    last_accepted_turn: int | None,
    current_turn: int | None,
    last_local_move_sequence: int | None,
    action: ActionRuntimeSignals,
    previous_fusion: FusionState | None,
    current_fusion: MemoryFusionState | None,
    last_all_dots: tuple[int, ...] | None,
    current_all_dots: tuple[int, ...] | None,
    pending_batch: int | None,
    current_turn_player: str | None,
    retained_sequence: int | None = None,
) -> int | None:
    """Recognize an exact terminal EVOLVE ACK that leaves Board unchanged.

    Both success and failure advance ``LocalFusionLastAttemptTurn``. A failed
    attempt keeps ``LocalFusionUsed`` false, but it is still a durable
    non-board transition and must not make the controller wait for a Board DTO
    that the server never sends.
    """

    common = bool(
        acked_highest is None
        or last_accepted_sequence is None
        or last_accepted_turn is None
        or current_turn != last_accepted_turn
        or last_local_move_sequence is None
        or action.local_move_sequence != last_local_move_sequence
        or action.is_local_turn(current_turn_player) is not True
        or pending_batch is not None
        or action.in_flight_batches != 0
        or current_fusion is None
        or current_fusion.last_attempt_turn != current_turn
        or last_all_dots is None
        or current_all_dots != last_all_dots
    )
    if common:
        return None
    fusion_attempt_advanced = bool(
        previous_fusion is not None
        and current_fusion.last_attempt_turn
        != previous_fusion.last_attempt_turn
    )
    success_transition = bool(
        previous_fusion is not None
        and previous_fusion.used is False
        and current_fusion.used_successfully is True
    )
    new_transition = bool(
        acked_highest > last_accepted_sequence
        and (fusion_attempt_advanced or success_transition)
    )
    retained_transition = bool(
        retained_sequence is not None
        and acked_highest == retained_sequence == last_accepted_sequence
    )
    return acked_highest if new_transition or retained_transition else None


def batch_semantics_valid(batch: CombatBatchSnapshot) -> bool:
    return all(
        gem_for_tag(cell.tag).value != "unknown"
        and cell.multiplier in EVIDENCED_MULTIPLIERS
        for cell in batch.cells
    )


def sequence_rejection_reason(
    last_sequence: int | None,
    last_hash: str | None,
    candidate_sequence: int,
    candidate_hash: str,
) -> str | None:
    """Classify per-session ordering without treating sequence as identity."""

    if candidate_sequence < 0:
        return "negative_sequence"
    if last_sequence is None:
        return None
    if candidate_sequence < last_sequence:
        return "stale_sequence"
    if candidate_sequence == last_sequence and candidate_hash != last_hash:
        return "sequence_hash_changed"
    if candidate_sequence == last_sequence:
        return "duplicate_sequence"
    return None


def _attested_board_is_current_for_generation(
    identity: tuple[int, int, str],
    *,
    live_board_attested: set[tuple[int, int, str]],
    live_board_generations: dict[tuple[int, int, str], tuple[int, int]],
    current_generation: tuple[int, int],
) -> bool:
    """Treat a native live board as current only in its sampled generation."""

    return bool(
        identity not in live_board_attested
        or live_board_generations.get(identity) == current_generation
    )


def _same_ack_live_generation_advanced(
    *,
    selected: tuple[int, int, str],
    live_board_attested: set[tuple[int, int, str]],
    live_board_generations: dict[tuple[int, int, str], tuple[int, int]],
    current_generation: tuple[int, int],
    last_sequence: int | None,
    current_sequence: int,
    last_turn: int | None,
    current_turn: int,
    last_local_move_sequence: int | None,
    current_local_move_sequence: int,
) -> bool:
    """Prove a fresh allDots sample supersedes one frozen ACK watermark."""

    return bool(
        selected in live_board_attested
        and live_board_generations.get(selected) == current_generation
        and last_sequence == current_sequence
        and (
            last_turn != current_turn
            or last_local_move_sequence != current_local_move_sequence
        )
    )


def dot_crosscheck(
    batch: CombatBatchSnapshot, dots: DotCandidateResult
) -> RenderCrosscheck:
    matches = 0
    mismatches: list[tuple[int, int, int, int]] = []
    missing: list[tuple[int, int]] = []
    ambiguous: list[tuple[int, int]] = []
    for cell in batch.cells:
        candidates = dots.by_coordinate.get((cell.row, cell.col), ())
        if not candidates:
            missing.append((cell.row, cell.col))
        elif len(candidates) != 1:
            ambiguous.append((cell.row, cell.col))
        elif candidates[0].multiplier == cell.multiplier:
            matches += 1
        else:
            mismatches.append(
                (cell.row, cell.col, cell.multiplier, candidates[0].multiplier)
            )
    return RenderCrosscheck(
        matches,
        tuple(mismatches),
        tuple(missing),
        tuple(ambiguous),
    )


def read_board_ws_candidate(
    memory: Any,
    address: int,
    *,
    expected_class: int,
    expected_board: int,
) -> BoardWsObservation:
    raw = memory.read(address, BOARD_WS_APPLIER_RENDER_RUNNING_OFFSET + 1)
    class_pointer = struct.unpack_from("<Q", raw, 0)[0]
    cached_pointer = struct.unpack_from("<Q", raw, UNITY_OBJECT_CACHED_PTR_OFFSET)[0]
    board_pointer = struct.unpack_from("<Q", raw, BOARD_WS_APPLIER_BOARD_OFFSET)[0]
    queue_pointer = struct.unpack_from(
        "<Q", raw, BOARD_WS_APPLIER_PENDING_BATCHES_OFFSET
    )[0]
    prefab_by_tag_pointer = struct.unpack_from(
        "<Q", raw, BOARD_WS_APPLIER_PREFAB_BY_TAG_OFFSET
    )[0]
    match_id_pointer = struct.unpack_from(
        "<Q", raw, BOARD_WS_APPLIER_BOOTSTRAPPED_MATCH_ID_OFFSET
    )[0]
    render_raw = raw[BOARD_WS_APPLIER_RENDER_RUNNING_OFFSET]
    if class_pointer != expected_class or board_pointer != expected_board:
        raise LayoutValidationError("BoardWsApplier class/Board owner mismatch")
    if not is_canonical_user_pointer(cached_pointer):
        raise LayoutValidationError("BoardWsApplier native pointer is invalid")
    if not is_canonical_user_pointer(queue_pointer) or not memory.is_readable(
        queue_pointer, 0x30
    ):
        raise LayoutValidationError("BoardWsApplier queue is invalid")
    if not is_canonical_user_pointer(
        prefab_by_tag_pointer
    ) or not memory.is_readable(prefab_by_tag_pointer, 0x30):
        raise LayoutValidationError("BoardWsApplier prefab table is invalid")
    if render_raw not in (0, 1):
        raise LayoutValidationError("BoardWsApplier render flag is invalid")
    match_id = (
        read_il2cpp_string(memory, match_id_pointer, max_length=256)
        if is_canonical_user_pointer(match_id_pointer)
        else None
    )
    return BoardWsObservation(
        address,
        queue_pointer,
        bool(render_raw),
        match_id or None,
        prefab_by_tag_pointer,
    )


def read_pending_queue(memory: Any, address: int) -> QueueObservation:
    """Decode the runtime-validated Queue<ValueTuple<...,WsCombatBatch,...>>."""

    raw = memory.read(address, 0x30)
    array = struct.unpack_from("<Q", raw, QUEUE_ARRAY_OFFSET)[0]
    head = struct.unpack_from("<i", raw, QUEUE_HEAD_OFFSET)[0]
    tail = struct.unpack_from("<i", raw, QUEUE_TAIL_OFFSET)[0]
    size = struct.unpack_from("<i", raw, QUEUE_SIZE_OFFSET)[0]
    version = struct.unpack_from("<i", raw, QUEUE_VERSION_OFFSET)[0]
    if not is_canonical_user_pointer(array) or not memory.is_readable(array, 0x20):
        raise LayoutValidationError("pending queue array is invalid")
    array_header = memory.read(array, 0x20)
    array_class, _monitor, bounds, capacity = struct.unpack("<4Q", array_header)
    if (
        not is_canonical_user_pointer(array_class)
        or not memory.is_readable(array_class, 8)
        or bounds != 0
        or not 1 <= capacity <= 128
        or not 0 <= size <= capacity
        or not 0 <= head < capacity
        or not 0 <= tail < capacity
        or version < 0
    ):
        raise LayoutValidationError("pending queue shape failed validation")
    addresses: list[int] = []
    for offset in range(size):
        index = (head + offset) % capacity
        item = array + ARRAY_DATA_OFFSET + index * PENDING_TUPLE_SIZE
        batch = struct.unpack(
            "<Q", memory.read(item + PENDING_TUPLE_BATCH_OFFSET, 8)
        )[0]
        if not is_canonical_user_pointer(batch):
            raise LayoutValidationError("pending queue contains an invalid batch")
        addresses.append(batch)
    return QueueObservation(
        address, capacity, head, tail, size, version, tuple(addresses)
    )


def _canonical_card(
    card: MemoryCardState,
    *,
    ui_slot: int | None = None,
    ui_slot_count: int | None = None,
) -> CardState:
    return CardState(
        object_address=card.address,
        data_address=card.card_data,
        data_id=card.data_id,
        card_id=card.card_id,
        name=card.name,
        description=card.description,
        element_type=card.element_type,
        skill_type=card.skill_type,
        interactable=card.ui_interactable,
        has_used_this_match=card.has_used_this_match,
        has_used_this_turn=card.has_used_this_turn,
        last_turn_used=card.last_turn_used,
        action_pending=card.action_pending,
        is_placeholder=card.is_placeholder,
        mana_cost=card.mana_cost,
        power_cost=card.power_cost,
        cooldown_turns=card.cooldown_turns,
        need_perfection=card.need_perfection,
        value=card.value,
        max_level=card.max_level,
        count=card.count,
        level=card.level,
        condition_use=card.condition_use,
        power=card.power,
        damage_multiplier=card.damage_multiplier,
        color_requirements=(
            ("green", card.green),
            ("blue", card.blue),
            ("red", card.red),
            ("yellow", card.yellow),
            ("white", card.white),
            ("purple", card.purple),
        ),
        quality_values=(
            ("perfect", card.eat_perfect),
            ("good", card.eat_good),
            ("bad", card.eat_bad),
        ),
        ui_slot=ui_slot,
        ui_slot_count=ui_slot_count,
        interaction_authority="CARD_UI_BUTTON",
        button_address=card.button,
    )


def _canonical_direct_card(
    card: CardDataState,
    *,
    ui_slot: int,
    ui_slot_count: int,
) -> CardState:
    """Build a visual-gated action candidate from exact Board-owned data.

    This is not a fabricated ``CardUI``.  ``object_address`` deliberately uses
    the current ``CardData`` address as the stable per-session action identity,
    and the explicit authority field preserves that provenance.  Dynamic
    duplicate prevention is owned by the controller's exact session/turn
    capability; a current screenshot must still prove this exact strip slot.
    """

    return CardState(
        object_address=card.address,
        data_address=card.address,
        data_id=card.data_id,
        card_id=card.card_id,
        name=card.name,
        description=card.description,
        element_type=card.element_type,
        skill_type=card.skill_type,
        # Without CardUI we cannot read its cooldown/placeholder flags.  The
        # standard Attack card observed in this build has cooldownTurns=0; a
        # non-zero cooldown therefore remains fail-closed on the direct path.
        interactable=card.cooldown_turns == 0,
        has_used_this_match=False,
        has_used_this_turn=False,
        last_turn_used=-1,
        action_pending=False,
        is_placeholder=False,
        mana_cost=card.mana_cost,
        power_cost=card.power_cost,
        cooldown_turns=card.cooldown_turns,
        need_perfection=card.need_perfection,
        value=card.value,
        max_level=card.max_level,
        count=card.count,
        level=card.level,
        condition_use=card.condition_use,
        power=card.power,
        damage_multiplier=card.damage_multiplier,
        color_requirements=(
            ("green", card.green),
            ("blue", card.blue),
            ("red", card.red),
            ("yellow", card.yellow),
            ("white", card.white),
            ("purple", card.purple),
        ),
        quality_values=(
            ("perfect", card.eat_perfect),
            ("good", card.eat_good),
            ("bad", card.eat_bad),
        ),
        ui_slot=ui_slot,
        ui_slot_count=ui_slot_count,
        interaction_authority="BOARD_SELECTED_CARDDATA_CARD_STRIP",
    )


def _canonical_fusion(
    state: MemoryFusionState | None,
    ui: MemoryFusionUiState | None,
    *,
    ui_slot: int | None = None,
    ui_slot_count: int | None = None,
) -> FusionState | None:
    if state is None:
        return None
    return FusionState(
        enabled=state.enabled,
        available=state.candidate_available,
        used=state.used_successfully,
        locked_this_turn=state.locked_this_turn,
        last_attempt_turn=state.last_attempt_turn,
        mana_cost=state.mana_cost,
        stat_bonus_percent=state.stat_percent,
        selected_user_pet_id=state.selected_user_pet_id,
        selected_pet_id=state.selected_pet_id,
        skill_card_data_address=state.skill_card,
        drop_reason=state.drop_reason,
        ui_address=ui.address if ui is not None else None,
        ui_interactable=ui.interactable if ui is not None else None,
        ui_slot=ui_slot,
        ui_slot_count=ui_slot_count,
        interaction_authority=(
            "FUSION_CARD_UI_BUTTON"
            if ui is not None
            else (
                "MATCH_SERVICE_BOARD_CARD_STRIP"
                if ui_slot is not None and ui_slot_count is not None
                else "MATCH_SERVICE_ONLY"
            )
        ),
    )


def _resolve_native_fusion_control(
    memory: Any,
    reader: NativeCardUiReader,
    hand: NativeCardHand,
    *,
    expected_class: int,
    expected_bound_pet_ids: tuple[int, ...],
) -> tuple[MemoryFusionUiState | None, int | None]:
    """Resolve Fusion from exact current-hand component ownership.

    PetPuzzle b6 can place the Evolution control beside an already-present
    Mega skill card.  The ordinary selected-card list is empty in that route,
    so strip cardinality alone cannot name the Evolution slot.  Walk only the
    current ``Board.cardsInHand`` GameObjects, require one exact
    ``FusionCardUI`` component plus its current-pet identity and Button owner,
    and otherwise fail closed.
    """

    candidates: list[tuple[MemoryFusionUiState, int]] = []
    for slot, entry in enumerate(hand.visible):
        component = reader.find_game_object_component(
            entry.game_object,
            "FusionCardUI",
        )
        if component is None:
            continue
        validated = validate_fusion_card_ui_hits(
            memory,
            (component,),
            expected_class=expected_class,
            expected_bound_pet_ids=expected_bound_pet_ids,
        )
        if len(validated) != 1:
            continue
        candidate = validated[0]
        reader.validate_button_owner(
            candidate.address,
            candidate.button,
            entry,
        )
        candidates.append((candidate, slot))
    if len(candidates) > 1:
        raise LayoutValidationError(
            "native_card_ui: current FusionCardUI is ambiguous"
        )
    return candidates[0] if candidates else (None, None)


class MemoryBoardStateProvider(BoardStateProvider):
    """Stateful lobby-to-combat provider with currentness and dedup guards."""

    def __init__(
        self,
        target: RuntimeTargetLike,
        config: MemoryProviderConfig | None = None,
    ) -> None:
        self.target = target
        self.config = config or MemoryProviderConfig()
        self.metrics = ProviderMetrics()
        self._batch_class = target.resolver.resolve_type_info_class(
            WS_COMBAT_BATCH_TYPE_INFO_RVA
        )
        self._dot_class = target.resolver.resolve_type_info_class(DOT_TYPE_INFO_RVA)
        self._board_ws_class = target.resolver.resolve_type_info_class(
            BOARD_WS_APPLIER_TYPE_INFO_RVA
        )
        self._card_ui_class = target.resolver.resolve_type_info_class(
            CARD_UI_TYPE_INFO_RVA
        )
        self._fusion_ui_class = target.resolver.resolve_type_info_class(
            FUSION_CARD_UI_TYPE_INFO_RVA
        )
        self._chat_message_class = target.resolver.resolve_type_info_class(
            CHAT_MESSAGE_DTO_TYPE_INFO_RVA
        )
        self._player_stats_class = target.resolver.resolve_type_info_class(
            ACTIVE_PLAYER_STATS_TYPE_INFO_RVA
        )
        board = self._resolve_board()
        if self.config.require_lobby_start and board is not None:
            raise ProviderSetupError(
                "start MemoryBoardStateProvider in the lobby before Board.Instance exists"
            )
        self._learned_regions: dict[str, set[Any]] = {}
        self._last_scan_was_full = False
        self._force_full_scan = False
        self._optional_ui_region_cursor = 0
        self._lifecycle_epoch = 0
        self._lifecycle_tracker = CombatSessionTracker()
        self._last_combat_lifecycle = CombatLifecycleState.UNKNOWN
        self._current_board: int | None = None
        self._current_match_id: str | None = None
        self._session_key: CombatSessionKey | None = None
        self._tracked: dict[tuple[int, int, str], CombatBatchSnapshot] = {}
        self._sources: dict[tuple[int, int, str], set[str]] = {}
        self._owner_attested: set[tuple[int, int, str]] = set()
        self._transport_attested: set[tuple[int, int, str]] = set()
        self._runtime_heap_attested: set[tuple[int, int, str]] = set()
        self._live_board_attested: set[tuple[int, int, str]] = set()
        self._live_board_generations: dict[
            tuple[int, int, str], tuple[int, int]
        ] = {}
        self._last_native_board_generation: tuple[int, int] | None = None
        self._ack_attested: set[tuple[int, int, str]] = set()
        self._lobby_batch_baseline: set[tuple[int, int, str]] = set()
        self._session_batch_baseline: set[tuple[int, int, str]] = set()
        self._lobby_baseline_ready = False
        self._needs_lobby_baseline = True
        self._batch_scan_miss_seq: int | None = None
        self._ack_heap_region_cursor = 0
        self._last_ack_heap_fallback_bounded = False
        self._latest_identity: tuple[int, int, str] | None = None
        self._last_accepted_seq: int | None = None
        self._last_accepted_hash: str | None = None
        self._last_accepted_turn: int | None = None
        self._last_accepted_local_move_sequence: int | None = None
        self._last_accepted_all_dots: tuple[int, ...] | None = None
        self._non_board_fusion_sequence: int | None = None
        self._opening_snapshot: OpeningBoardSnapshot | None = None
        # A forced recovery can leave MatchService._ackedSeqs frozen at the
        # failed match's watermark even after a distinct MATCH_START binds.
        # This mode is armed only by the exact-lobby recovery coordinator and
        # consumed by the next lifecycle; normal entries never enable it.
        self._pending_recovery_ack_baseline: int | None = None
        self._pending_recovery_ack_local_sequence: int | None = None
        self._recovery_ack_epoch_session: CombatSessionKey | None = None
        self._recovery_ack_baseline_highest: int | None = None
        self._recovery_ack_baseline_local_sequence: int | None = None
        self._recovery_ack_effective_highest: int | None = None
        self._recovery_ack_isolated = False
        self._recovery_ack_unsafe_reason: str | None = None
        self._gate = StableSnapshotGate(self.config.required_confirmations)
        self._published: set[tuple[CombatSessionKey, int, str]] = set()
        self._last_phase = GamePhase.UNKNOWN
        self._last_cards: tuple[CardState, ...] = ()
        # Pet Skill CardUI is deliberately kept outside GameState.cards until
        # a later policy phase.  Exposing ATTACK_LEGEND* there would let BASIC
        # mistake it for an ordinary CAST action.  Phase 3B.3 consumes this
        # separate, read-only exact-CardUI view through its controlled harness.
        self._last_pet_skill_cards: tuple[CardState, ...] = ()
        self._last_card_layout = RuntimeCardStripLayout(
            False, 0, (), None, "not_observed"
        )
        self._native_card_reader: NativeCardUiReader | None = None
        self._native_card_reason = "not_requested"
        self._native_dot_reason = "not_requested"
        self._preentry_card_identity: tuple[tuple[int, int, str], ...] = ()
        self._preentry_attack_card_count = 0
        self._preentry_card_sources_agree: bool | None = None
        self._last_fusion: FusionState | None = None
        self._last_memory_fusion_state: MemoryFusionState | None = None
        self._local_actor_number: int | None = None
        self._last_published_state: GameState | None = None
        self._frozen_terminal_snapshot: TerminalCombatSnapshot | None = None
        self._dot_pointer_hits: set[int] = set()
        self._card_addresses: set[int] = set()
        self._card_data_cache: dict[int, CardDataState] = {}
        self._last_attack_card_ui_discovery_expected: bool | None = None
        self._last_selected_card_count: int | None = None
        self._last_cards_in_hand_count: int | None = None
        self._fusion_ui_addresses: set[int] = set()
        self._session_ui_warmup_completed = False
        self._fusion_owner_anchor_scan_turn: int | None = None
        self._extended_fusion_scan_turn: int | None = None
        self._extended_fusion_region_cursor = 0
        self._extended_fusion_region_hint_base: int | None = None
        self._last_extended_fusion_regions: tuple[Any, ...] = ()
        self._extended_card_scan_turn: int | None = None
        self._extended_card_scan_attempts = 0
        self._extended_card_region_cursor = 0
        self._extended_card_region_hint_base: int | None = None
        self._last_extended_card_regions: tuple[Any, ...] = ()
        self._card_owner_anchor_scan_turn: int | None = None
        self._card_owner_anchor_scan_attempts = 0
        self._last_card_owner_anchor_regions: tuple[Any, ...] = ()
        self._last_card_owner_anchor_reason: str | None = None
        self._last_fusion_owner_anchor_regions: tuple[Any, ...] = ()
        self._last_fusion_owner_anchor_reason: str | None = None
        self._last_cards_in_hand_allocation_expanded = False
        self._batch_addresses: set[int] = set()
        self._board_ws_addresses: set[int] = set()
        self._board_ws_address_misses: dict[int, int] = {}
        self._direct_owner_grace_seq: int | None = None
        self._direct_owner_grace_polls = 0
        self._last_dot_anchor_regions: tuple[Any, ...] = ()
        self._last_dot_anchor_bytes = 0
        if board is None:
            self._refresh_lobby_baseline()
        elif self.config.active_combat_start:
            # There is no pre-match observation to fingerprint here. Never scan
            # the live board into a pretend lobby baseline. Current-session
            # owner/transport/native board, ACK and two-sample checks below
            # still establish freshness before anything is published.
            self._lobby_baseline_ready = True
            self._needs_lobby_baseline = False

    def _refresh_type_info(self) -> bool:
        """Resolve combat-only classes lazily after Unity initializes them.

        A clean process can sit in the lobby with these global type-info slots
        still encoded/uninitialized.  That is a waiting state, not a setup
        failure, because the watcher is required to start before combat.
        """

        if self._batch_class is None:
            self._batch_class = self.target.resolver.resolve_type_info_class(
                WS_COMBAT_BATCH_TYPE_INFO_RVA
            )
        if self._board_ws_class is None:
            self._board_ws_class = self.target.resolver.resolve_type_info_class(
                BOARD_WS_APPLIER_TYPE_INFO_RVA
            )
        if self._dot_class is None:
            self._dot_class = self.target.resolver.resolve_type_info_class(
                DOT_TYPE_INFO_RVA
            )
        if self._fusion_ui_class is None:
            self._fusion_ui_class = self.target.resolver.resolve_type_info_class(
                FUSION_CARD_UI_TYPE_INFO_RVA
            )
        if self._chat_message_class is None:
            self._chat_message_class = self.target.resolver.resolve_type_info_class(
                CHAT_MESSAGE_DTO_TYPE_INFO_RVA
            )
        return self._batch_class is not None and self._board_ws_class is not None

    def _regions(self) -> tuple[Any, ...]:
        return bounded_private_writable_regions(
            self.target.memory.iter_readable_regions(),
            max_region_size=self.config.max_region_mib * 1024 * 1024,
        )

    def _refresh_lobby_baseline(self) -> bool:
        """Fingerprint every complete pre-match batch and learn source regions."""

        if self._batch_class is None:
            # A clean process before its first combat cannot contain an
            # initialized/allocated WsCombatBatch while that class's type-info
            # slot is still unavailable. BoardWsApplier can initialize earlier
            # in the boss lobby, so it must not prevent this empty baseline.
            self._lobby_batch_baseline.clear()
            self._lobby_baseline_ready = True
            self._needs_lobby_baseline = False
            return True
        # WsCombatBatch is the only class required to fingerprint stale DTOs.
        # BoardWsApplier is a useful region-learning needle, but on a clean
        # process its type-info may remain uninitialized until combat starts.
        # Requiring it here prevents a valid boss-lobby baseline forever.
        try:
            needles = {"batch": int(self._batch_class)}
            if self._board_ws_class is not None:
                needles["board_ws"] = int(self._board_ws_class)
            scan = self._scan(
                needles,
                force_full=True,
            )
            batches = validate_combat_batch_hits(
                self.target.memory,
                scan.matches["batch"],
                batch_class=int(self._batch_class),
            )
        except (ExternalReadError, OSError):
            self.metrics.read_errors += 1
            return False
        self._lobby_batch_baseline = {batch_identity(batch) for batch in batches}
        self._lobby_baseline_ready = True
        self._needs_lobby_baseline = False
        self.metrics.lobby_baseline_scans += 1
        return True

    def _scan(
        self,
        needles: dict[str, int],
        *,
        force_full: bool = False,
        bounded_fallback: bool = False,
    ) -> Any:
        self.metrics.memory_scans += 1
        all_regions = self._regions()
        learned_complete = all(
            bool(self._learned_regions.get(name)) for name in needles
        )
        periodic_full = (
            self.metrics.memory_scans % self.config.full_rescan_interval == 0
        )
        wants_fallback = bool(
            force_full or not learned_complete or periodic_full
        )
        if wants_fallback and bounded_fallback:
            fallback, self._optional_ui_region_cursor = (
                _rotating_region_byte_window(
                    all_regions,
                    cursor=self._optional_ui_region_cursor,
                    max_bytes=_OPTIONAL_UI_SCAN_MAX_BYTES_PER_POLL,
                )
            )
            selected = {
                region
                for name in needles
                for region in self._learned_regions.get(name, ())
            }
            selected.update(fallback)
            regions = tuple(sorted(selected, key=lambda region: region.base))
            self._last_scan_was_full = regions == all_regions
        elif wants_fallback:
            regions = all_regions
            self._last_scan_was_full = True
        else:
            selected = {
                region
                for name in needles
                for region in self._learned_regions.get(name, ())
            }
            regions = tuple(sorted(selected, key=lambda region: region.base))
            self._last_scan_was_full = False
        result = scan_aligned_qwords(
            self.target.memory,
            regions,
            needles,
            chunk_size=self.config.chunk_mib * 1024 * 1024,
        )
        for name, hits in result.matches.items():
            learned = regions_containing_addresses(regions, hits)
            if learned:
                self._learned_regions.setdefault(name, set()).update(learned)
        return result

    def _scan_extended_fusion_ui(self) -> Any:
        """Scan only the 8--16 MiB band evidenced for live FusionCardUI.

        This is deliberately separate from the board/DTO scanner.  It runs at
        most once per eligible local turn and never teaches the normal bounded
        scanner to traverse an out-of-envelope region.
        """

        maximum_mib = self.config.extended_fusion_ui_region_mib
        if maximum_mib is None or self._fusion_ui_class is None:
            raise RuntimeError("extended FusionCardUI scan is not configured")
        all_regions = bounded_private_writable_regions(
            self.target.memory.iter_readable_regions(),
            max_region_size=maximum_mib * 1024 * 1024,
        )
        band = _region_size_band(
            all_regions,
            minimum_exclusive_mib=self.config.max_region_mib,
            maximum_inclusive_mib=maximum_mib,
        )
        preferred = self._extended_fusion_region_hint_base
        self._extended_fusion_region_hint_base = None
        regions, self._extended_fusion_region_cursor = _rotating_region_byte_window(
            band,
            cursor=self._extended_fusion_region_cursor,
            max_bytes=_OPTIONAL_UI_SCAN_MAX_BYTES_PER_POLL,
            max_regions=_EXTENDED_UI_SCAN_MAX_REGIONS_PER_POLL,
        )
        if preferred is not None:
            preferred_regions = tuple(
                region for region in band if region.base == preferred
            )
            if preferred_regions:
                regions = preferred_regions
        self._last_extended_fusion_regions = regions
        result = scan_aligned_qwords(
            self.target.memory,
            regions,
            {"fusion_ui": int(self._fusion_ui_class)},
            chunk_size=self.config.chunk_mib * 1024 * 1024,
        )
        self.metrics.extended_fusion_ui_scans += 1
        self.metrics.extended_fusion_ui_bytes += result.bytes_read
        return result

    def _scan_extended_card_ui(self) -> Any:
        """Scan the adjacent managed-allocation band for live ``CardUI``.

        Unity can allocate current combat UI outside the normal DTO scan
        envelope while stale CardUI objects remain in learned smaller regions.
        Every hit still has to pass exact current Board/Active ownership and
        Button/native-object validation before it reaches ``GameState.cards``.
        """

        maximum_mib = self.config.extended_card_ui_region_mib
        if maximum_mib is None or self._card_ui_class is None:
            raise RuntimeError("extended CardUI scan is not configured")
        all_regions = bounded_private_writable_regions(
            self.target.memory.iter_readable_regions(),
            max_region_size=maximum_mib * 1024 * 1024,
        )
        band = _region_size_band(
            all_regions,
            minimum_exclusive_mib=self.config.max_region_mib,
            maximum_inclusive_mib=maximum_mib,
        )
        preferred = self._extended_card_region_hint_base
        self._extended_card_region_hint_base = None
        regions, self._extended_card_region_cursor = _rotating_region_byte_window(
            band,
            cursor=self._extended_card_region_cursor,
            max_bytes=_OPTIONAL_UI_SCAN_MAX_BYTES_PER_POLL,
            max_regions=_EXTENDED_UI_SCAN_MAX_REGIONS_PER_POLL,
        )
        if preferred is not None:
            preferred_regions = tuple(
                region for region in band if region.base == preferred
            )
            if preferred_regions:
                regions = preferred_regions
        self._last_extended_card_regions = regions
        result = scan_aligned_qwords(
            self.target.memory,
            regions,
            {"card_ui": int(self._card_ui_class)},
            chunk_size=self.config.chunk_mib * 1024 * 1024,
        )
        self.metrics.extended_card_ui_scans += 1
        self.metrics.extended_card_ui_bytes += result.bytes_read
        return result

    def _scan_ack_heap(self, *, force_full: bool) -> Any:
        """Scan only the bounded allocation envelope evidenced for live batches.

        This is deliberately separate from the normal provider envelope. Live
        retry-8 measurement found the newest WsCombatBatch in a 8--16 MiB
        managed region: the bounded 16 MiB scan took about 1.94 seconds, while
        an unrestricted 3.36 GiB process scan took 14.5 seconds. Exact ACK and
        DTO validation remain downstream requirements.
        """

        maximum_mib = (
            self.config.ack_heap_region_mib
            if self.config.ack_heap_region_mib is not None
            else self.config.max_region_mib
        )
        all_regions = bounded_private_writable_regions(
            self.target.memory.iter_readable_regions(),
            max_region_size=maximum_mib * 1024 * 1024,
        )
        learned = tuple(self._learned_regions.get("batch", ()))
        current_learned = tuple(
            region
            for region in all_regions
            if any(
                region.base < old.end and old.base < region.end
                for old in learned
            )
        )
        # Current-session UI/owner/Dot objects are useful allocation anchors even
        # before the first WsCombatBatch has been learned.  Live Phase 2E.3
        # evidence placed the newest ACK batch in the same 11.25 MiB managed
        # region as the ownership-validated FusionCardUI.  Ignoring that known
        # region forced the bounded fallback to rotate for several polls and
        # consumed most of a 14-second local turn.  These anchors only select
        # regions to scan; exact WsCombatBatch class, cell and ACK validation
        # below remains mandatory before any state can be published.
        anchor_addresses = (
            set(getattr(self, "_fusion_ui_addresses", ()))
            | set(getattr(self, "_card_addresses", ()))
            | set(getattr(self, "_board_ws_addresses", ()))
            | set(getattr(self, "_dot_pointer_hits", ()))
        )
        anchor_regions = tuple(
            sorted(
                regions_containing_addresses(all_regions, anchor_addresses),
                key=lambda region: region.base,
            )
        )
        evidenced_seeds = tuple(set(current_learned) | set(anchor_regions))
        evidenced_envelope = (
            _regions_with_address_neighbors(all_regions, evidenced_seeds)
            or evidenced_seeds
        )
        self._last_ack_heap_fallback_bounded = False
        if force_full or not current_learned:
            fallback, self._ack_heap_region_cursor = _rotating_region_byte_window(
                all_regions,
                cursor=self._ack_heap_region_cursor,
            )
            regions = tuple(
                sorted(
                    set(evidenced_envelope) | set(fallback),
                    key=lambda region: region.base,
                )
            )
            self._last_ack_heap_fallback_bounded = regions != all_regions
        else:
            # WsCombatBatch allocations move between contiguous Unity heap
            # regions during a long fight. Live run 21 placed the next batch
            # in the region immediately preceding the last validated hit.
            regions = evidenced_envelope
        self.metrics.memory_scans += 1
        self._last_scan_was_full = regions == all_regions
        result = scan_aligned_qwords(
            self.target.memory,
            regions,
            {"batch": int(self._batch_class)},
            chunk_size=self.config.chunk_mib * 1024 * 1024,
        )
        evidenced = regions_containing_addresses(
            all_regions, result.matches.get("batch", ())
        )
        if evidenced:
            self._learned_regions.setdefault("batch", set()).update(evidenced)
        return result

    def _retain_validated_learned_regions(
        self,
        name: str,
        addresses: set[int],
    ) -> None:
        """Keep only regions that contain current, ownership-validated objects.

        Raw class-pointer hits include stale managed objects from every prior
        combat.  Retaining those raw regions process-wide made the learned
        batch/UI sets grow on every match and eventually delayed entry beyond
        the first turn.  Learned regions are an optimization only; replacing
        them with current validated evidence cannot weaken downstream object
        validation.
        """

        if not addresses:
            self._learned_regions.pop(name, None)
            return
        # The usual path needs no VirtualQuery walk: validation addresses came
        # from the regions just scanned (or from the already retained hint).
        # This keeps the pruning itself out of the 14-second turn budget.
        learned = tuple(self._learned_regions.get(name, ()))
        current = regions_containing_addresses(learned, addresses)
        if current:
            self._learned_regions[name] = set(current)
            return
        # U4: live polls repeated this full VirtualQuery walk (~90 ms) every poll when the
        # validated objects sat outside every bounded region. Same addresses: retry after a bound.
        key = frozenset(addresses)
        misses = self.__dict__.setdefault("_learned_region_misses", {})
        now = time.monotonic()
        miss = misses.get(name)
        if (
            miss is not None
            and miss[0] == key
            and now - miss[1] < LEARNED_REGION_MISS_RETRY_SECONDS
        ):
            self._learned_regions.pop(name, None)
            return
        current = regions_containing_addresses(self._regions(), addresses)
        if current:
            misses.pop(name, None)
            self._learned_regions[name] = set(current)
        else:
            misses[name] = (key, now)
            self._learned_regions.pop(name, None)

    def _owned_anchor_regions(self, addresses: set[int]) -> tuple[Any, ...]:
        """Resolve bounded allocation regions evidenced by current objects."""

        if not addresses:
            return ()
        writable = tuple(
            region
            for region in self.target.memory.iter_readable_regions()
            if region.memory_type == MEM_PRIVATE
            and (region.protection & 0xFF) in WRITABLE_PAGE_TYPES
        )
        regions = regions_containing_addresses(writable, addresses)
        per_region_limit = self.config.max_anchor_region_mib * 1024 * 1024
        total_limit = self.config.max_anchor_total_mib * 1024 * 1024
        if (
            not regions
            or any(region.size > per_region_limit for region in regions)
            or sum(region.size for region in regions) > total_limit
        ):
            return ()
        return regions

    def _card_owner_allocation_regions(
        self, addresses: set[int]
    ) -> tuple[tuple[Any, ...], bool]:
        """Resolve the bounded OS allocation containing card GameObjects.

        ``Board.cardsInHand`` proves the current GameObject anchors.  In the
        1.7.4 runtime, the corresponding managed CardUI component can live in
        another committed region of the same VirtualAlloc allocation.  Cover
        that exact AllocationBase when it fits the optional-UI time budget;
        otherwise retain the former direct-region behavior and fail closed if
        no fully validated CardUI is found.
        """

        if not addresses:
            return (), False
        writable = tuple(
            region
            for region in self.target.memory.iter_readable_regions()
            if region.memory_type == MEM_PRIVATE
            and (region.protection & 0xFF) in WRITABLE_PAGE_TYPES
        )
        direct = regions_containing_addresses(writable, addresses)
        if not direct:
            return (), False
        expanded = regions_sharing_anchor_allocations(writable, addresses)
        per_region_limit = self.config.max_anchor_region_mib * 1024 * 1024
        total_limit = min(
            self.config.max_anchor_total_mib * 1024 * 1024,
            _CARD_OWNER_ALLOCATION_MAX_BYTES,
        )
        if (
            expanded
            and all(region.size <= per_region_limit for region in expanded)
            and sum(region.size for region in expanded) <= total_limit
        ):
            return expanded, set(expanded) != set(direct)
        if (
            all(region.size <= per_region_limit for region in direct)
            and sum(region.size for region in direct) <= total_limit
        ):
            return direct, False
        return (), False

    def _dot_anchor_regions(self, addresses: set[int]) -> tuple[Any, ...]:
        """Resolve only allocation regions evidenced by live allDots objects."""

        return self._owned_anchor_regions(addresses)

    def _scan_cards_in_hand_regions(
        self,
        board_instance: int,
        needles: dict[str, int],
        *,
        card_game_objects: tuple[int, ...] | None = None,
        selected_card_count: int | None = None,
    ) -> tuple[tuple[int, ...], tuple[Any, ...], Any | None]:
        """Scan regions selected by current card GameObjects and Board owner.

        Cpp2IL proves the list ownership and that the spawned Fusion GameObject
        is appended to it. Live 1.7.4 HT7 evidence additionally places the
        post-Fusion Pet Skill ``CardUI`` beside the current Board rather than
        beside its ``cardsInHand`` GameObject. Include the exact Board address
        only for ``CardUI.board`` discovery; it selects a bounded allocation
        region and never authorizes a candidate by itself. Every class-pointer
        hit still needs exact CardUI class, Board, Active, native object,
        CardData and Button validation.
        """

        if not needles:
            raise ValueError("cards-in-hand anchor scan requires a needle")
        if card_game_objects is None:
            card_game_objects = read_cards_in_hand_anchors(
                self.target.memory,
                board_instance,
            )
        anchor_addresses = set(card_game_objects)
        if "card_board_owner" in needles:
            anchor_addresses.add(board_instance)
        if (
            "card_board_owner" in needles
            and selected_card_count is not None
            and 0 <= selected_card_count <= len(card_game_objects)
        ):
            # Ordinary CardUI owners correspond to the selected-card prefix;
            # do not make their scan pay for a separately allocated Fusion GO.
            anchor_addresses = {
                board_instance,
                *card_game_objects[:selected_card_count],
            }
        if (
            "fusion_ui" in needles
            and "card_board_owner" not in needles
            and card_game_objects
        ):
            # Board.LoadSelectedCards appends the Fusion GameObject after the
            # ordinary selected-card objects. Pokiguard 1.7.4 commonly places
            # those two owners in separate ~12.5 MiB allocations. Combining
            # both exceeded the accepted 16 MiB optional-UI budget and reduced
            # the scan to tiny direct regions that do not contain FusionCardUI.
            if selected_card_count is None:
                selected_card_count = len(
                    read_selected_card_data_addresses(
                        self.target.memory,
                        board_instance,
                    )
                )
            if selected_card_count < len(card_game_objects):
                anchor_addresses = {
                    card_game_objects[selected_card_count]
                }
        regions, allocation_expanded = self._card_owner_allocation_regions(
            anchor_addresses
        )
        self._last_cards_in_hand_allocation_expanded = allocation_expanded
        if not regions:
            return card_game_objects, regions, None
        self.metrics.memory_scans += 1
        result = scan_aligned_qwords(
            self.target.memory,
            regions,
            needles,
            chunk_size=self.config.chunk_mib * 1024 * 1024,
        )
        return card_game_objects, regions, result

    def _current_dots(
        self,
        board_instance: int,
        array_before: Any | None,
        batch: CombatBatchSnapshot,
        bounded_pointer_hits: set[int],
    ) -> DotCandidateResult:
        # Revalidate cached object addresses first. A settled board normally
        # needs no region scan after the initial 64 objects have been learned.
        cached = validate_dot_pointer_hits(
            self.target.memory,
            self._dot_pointer_hits | bounded_pointer_hits,
            board_pointer=board_instance,
            dot_class=int(self._dot_class),
        )
        if (
            len(cached.by_coordinate) == 64
            and not cached.duplicate_coordinates
            and dot_crosscheck(batch, cached).exact
        ):
            self._last_dot_anchor_regions = ()
            self._last_dot_anchor_bytes = 0
            return cached

        anchor_addresses = {
            address
            for address in (
                array_before.elements
                if array_before is not None
                and array_before.layout_verified
                and array_before.elements is not None
                else ()
            )
        }
        anchor_addresses.update(
            hit - 0x48 for hit in self._dot_pointer_hits if hit >= 0x48
        )
        regions = self._dot_anchor_regions(anchor_addresses)
        self._last_dot_anchor_regions = regions
        self._last_dot_anchor_bytes = sum(region.size for region in regions)
        if not regions:
            return cached
        self.metrics.memory_scans += 1
        self.metrics.dot_anchor_scans += 1
        self.metrics.dot_anchor_bytes += self._last_dot_anchor_bytes
        scan = scan_aligned_qwords(
            self.target.memory,
            regions,
            {"board": board_instance},
            chunk_size=self.config.chunk_mib * 1024 * 1024,
        )
        return validate_dot_pointer_hits(
            self.target.memory,
            set(scan.matches["board"])
            | self._dot_pointer_hits
            | bounded_pointer_hits,
            board_pointer=board_instance,
            dot_class=int(self._dot_class),
        )

    def _resolve_board(self) -> Any | None:
        board_resolution = self.target.resolver.resolve_singleton(BOARD_SINGLETON)
        if not board_resolution.resolved or board_resolution.instance is None:
            return None
        active_resolution = self.target.resolver.resolve_singleton(ACTIVE_SINGLETON)
        active = active_resolution.instance if active_resolution.resolved else None
        board = self.target.resolver.read_board(board_resolution.instance, active)
        return board if board.accepted else None

    def _resolve_match_service(self) -> int | None:
        value = self.target.resolver.resolve_singleton(MATCH_SERVICE_SINGLETON)
        return value.instance if value.resolved else None

    def _resolve_chat_service(self) -> int | None:
        value = self.target.resolver.resolve_singleton(CHAT_SERVICE_SINGLETON)
        return value.instance if value.resolved else None

    def _read_string_field(
        self, instance: int, offset: int, *, max_length: int = 256
    ) -> str | None:
        pointer = self.target.resolver.read_pointer(instance + offset)
        if pointer == 0:
            return None
        if not is_canonical_user_pointer(pointer):
            raise LayoutValidationError("string field pointer is not canonical")
        value = read_il2cpp_string(
            self.target.memory, pointer, max_length=max_length
        )
        return value or None

    def _read_turn_announcer_blocking(self) -> bool:
        """Read the game-owned turn-announcement input block fail-closed."""

        resolver = self.target.resolver
        turn_announcer_class = resolver.resolve_type_info_class(
            TURN_ANNOUNCER_TYPE_INFO_RVA
        )
        if turn_announcer_class is None:
            raise LayoutValidationError("TurnAnnouncer type-info is unavailable")
        turn_announcer_fields = resolver.read_pointer(
            turn_announcer_class + IL2CPP_CLASS_STATIC_FIELDS_OFFSET
        )
        required_size = TURN_ANNOUNCER_BLOCKING_STATIC_OFFSET + 1
        if (
            not is_canonical_user_pointer(turn_announcer_fields)
            or not self.target.memory.is_readable(turn_announcer_fields, required_size)
        ):
            raise LayoutValidationError("TurnAnnouncer static fields are invalid")
        # Native Board.IsPlayerAllowedToMove calls
        # TurnAnnouncer.get_IsBlockingInput. That getter also checks Unity's
        # unscaled time; its Runner clears this bool when the deadline expires.
        # Reading the bool can conservatively block one extra frame but never
        # invents a delay or opens input while the game's announcement owns it.
        return resolver.read_bool(
            turn_announcer_fields + TURN_ANNOUNCER_BLOCKING_STATIC_OFFSET
        )

    def _read_action_signals(self, match_service: int) -> ActionRuntimeSignals:
        """Read only native-proven fields; unavailable identity fails closed later."""

        resolver = self.target.resolver
        match_over = resolver.read_bool(
            match_service + MATCH_SERVICE_MATCH_OVER_OFFSET
        )
        deferred = resolver.read_bool(
            match_service + MATCH_SERVICE_HAS_DEFERRED_GAME_OVER_OFFSET
        )
        has_clock = resolver.read_bool(
            match_service + MATCH_SERVICE_HAS_SERVER_CLOCK_OFFSET
        )
        clock_paused = resolver.read_bool(
            match_service + MATCH_SERVICE_CLOCK_PAUSED_OFFSET
        )
        clock_reason = self._read_string_field(
            match_service, MATCH_SERVICE_CLOCK_PAUSE_REASON_OFFSET
        )
        in_flight = resolver.read_i32(
            match_service + MATCH_SERVICE_IN_FLIGHT_BATCHES_OFFSET
        )
        if not 0 <= in_flight <= 1_000:
            raise LayoutValidationError("MatchService in-flight count is invalid")
        local_move_sequence = resolver.read_i64(
            match_service + MATCH_SERVICE_LOCAL_SEQ_NUM_OFFSET
        )
        last_move_sequence = resolver.read_i64(
            match_service + MATCH_SERVICE_LAST_MOVE_SEQ_NUM_OFFSET
        )
        if not 0 <= local_move_sequence <= 10_000_000:
            raise LayoutValidationError("MatchService local move sequence is invalid")
        last_move_coordinates = (
            resolver.read_i32(match_service + MATCH_SERVICE_LAST_MOVE_FROM_COL_OFFSET),
            resolver.read_i32(match_service + MATCH_SERVICE_LAST_MOVE_FROM_ROW_OFFSET),
            resolver.read_i32(match_service + MATCH_SERVICE_LAST_MOVE_TO_COL_OFFSET),
            resolver.read_i32(match_service + MATCH_SERVICE_LAST_MOVE_TO_ROW_OFFSET),
        )
        # MatchService publishes the new CurrentMatchId/turn before it resets
        # LastMove* from the previous match. This transition was already
        # runtime-proven and handled by idle_state_watch.read_match_runtime.
        # LastMove* is optional request telemetry, so make only that evidence
        # UNKNOWN until it is internally consistent; never reinterpret it as
        # an ACK or discard the otherwise current combat sample.
        last_move_sequence, last_move_coordinates = _normalize_last_move_telemetry(
            local_move_sequence, last_move_sequence, last_move_coordinates
        )
        resync_pointer = resolver.read_pointer(
            match_service + MATCH_SERVICE_RESYNC_COROUTINE_OFFSET
        )
        if resync_pointer and not is_canonical_user_pointer(resync_pointer):
            raise LayoutValidationError("MatchService resync pointer is invalid")
        turn_announcer_blocking = self._read_turn_announcer_blocking()

        local_username: str | None = None
        connected: bool | None = None
        reconnecting: bool | None = None
        chat_service = self._resolve_chat_service()
        if chat_service is not None:
            local_username = self._read_string_field(
                chat_service, CHAT_SERVICE_USERNAME_OFFSET
            )
            connected = resolver.read_bool(
                chat_service + CHAT_SERVICE_IS_CONNECTED_OFFSET
            )
            explicit_disconnect = resolver.read_bool(
                chat_service + CHAT_SERVICE_EXPLICIT_DISCONNECT_OFFSET
            )
            connecting = resolver.read_bool(
                chat_service + CHAT_SERVICE_CONNECTING_OFFSET
            )
            reconnect_pointer = resolver.read_pointer(
                chat_service + CHAT_SERVICE_RECONNECT_COROUTINE_OFFSET
            )
            if reconnect_pointer and not is_canonical_user_pointer(reconnect_pointer):
                raise LayoutValidationError("ChatService reconnect pointer is invalid")
            reconnecting = bool(
                explicit_disconnect or connecting or reconnect_pointer or resync_pointer
            )

        return ActionRuntimeSignals(
            local_username=local_username,
            connection_ready=(
                bool(connected and not reconnecting)
                if connected is not None and reconnecting is not None
                else None
            ),
            reconnecting=reconnecting,
            match_over=match_over,
            deferred_game_over=deferred,
            match_resyncing=bool(resync_pointer),
            in_flight_batches=in_flight,
            clock_paused=bool(has_clock and clock_paused),
            clock_pause_reason=clock_reason,
            start_gate_paused=bool(
                has_clock and clock_paused and clock_reason == "START_GATE"
            ),
            turn_announcer_blocking=turn_announcer_blocking,
            local_move_sequence=local_move_sequence,
            last_move_from_col=last_move_coordinates[0],
            last_move_from_row=last_move_coordinates[1],
            last_move_to_col=last_move_coordinates[2],
            last_move_to_row=last_move_coordinates[3],
            last_move_sequence=last_move_sequence,
        )

    def _read_turn_timer(self, match_service: int) -> TurnTimerObservation:
        resolver = self.target.resolver
        duration = resolver.read_i32(
            match_service + MATCH_SERVICE_TURN_DURATION_SEC_OFFSET
        )
        remaining = resolver.read_i32(
            match_service + MATCH_SERVICE_TURN_TIME_REMAINING_SEC_OFFSET
        )
        if not 1 <= duration <= 300:
            raise LayoutValidationError("MatchService turn duration is implausible")
        if not 0 <= remaining <= duration:
            raise LayoutValidationError("MatchService remaining turn time is invalid")
        return TurnTimerObservation(duration, remaining)

    def arm_recovery_ack_epoch_isolation(
        self,
        *,
        stale_highest: int,
        stale_local_move_sequence: int,
    ) -> bool:
        """Arm one frozen lobby ACK baseline for the next distinct combat.

        The recovery coordinator has already proved an owner-free exact boss
        room and a stable, non-advancing MatchService watermark. This method
        does not clear or write game state; it only scopes later read evidence
        to the next provider lifecycle.
        """

        if (
            self._session_key is not None
            or not isinstance(stale_highest, int)
            or stale_highest <= 0
            or not isinstance(stale_local_move_sequence, int)
            or stale_local_move_sequence < 0
        ):
            return False
        self._pending_recovery_ack_baseline = int(stale_highest)
        self._pending_recovery_ack_local_sequence = int(
            stale_local_move_sequence
        )
        self._recovery_ack_epoch_session = None
        self._recovery_ack_baseline_highest = None
        self._recovery_ack_baseline_local_sequence = None
        self._recovery_ack_effective_highest = None
        self._recovery_ack_isolated = False
        self._recovery_ack_unsafe_reason = None
        return True

    def cancel_recovery_ack_epoch_isolation(self) -> None:
        """Discard an unconsumed or failed recovery-only ACK scope."""

        self._pending_recovery_ack_baseline = None
        self._pending_recovery_ack_local_sequence = None
        self._recovery_ack_epoch_session = None
        self._recovery_ack_baseline_highest = None
        self._recovery_ack_baseline_local_sequence = None
        self._recovery_ack_effective_highest = None
        self._recovery_ack_isolated = False
        self._recovery_ack_unsafe_reason = None

    def recovery_ack_epoch_isolated_for(
        self, session: CombatSessionKey
    ) -> bool:
        """Report an active, fail-closed isolation for exactly one session."""

        return bool(
            self._recovery_ack_epoch_session == session
            and self._session_key == session
            and self._recovery_ack_isolated
            and self._recovery_ack_unsafe_reason is None
        )

    def _reset_lifecycle(
        self,
        board_instance: int,
        match_id: str,
        session_key: CombatSessionKey,
    ) -> None:
        """Start a new combat and discard every prior batch/sequence cache."""

        self._lifecycle_epoch = session_key.lifecycle_epoch
        self._current_board = board_instance
        self._current_match_id = match_id
        self._session_key = session_key
        if self._pending_recovery_ack_baseline is not None:
            self._recovery_ack_epoch_session = session_key
            self._recovery_ack_baseline_highest = (
                self._pending_recovery_ack_baseline
            )
            self._recovery_ack_baseline_local_sequence = (
                self._pending_recovery_ack_local_sequence
            )
            self._pending_recovery_ack_baseline = None
            self._pending_recovery_ack_local_sequence = None
        else:
            self._recovery_ack_epoch_session = None
            self._recovery_ack_baseline_highest = None
            self._recovery_ack_baseline_local_sequence = None
        self._recovery_ack_effective_highest = None
        self._recovery_ack_isolated = False
        self._recovery_ack_unsafe_reason = None
        # UI objects are recreated into potentially different small managed
        # regions for every combat. Discovery cursors are session-scoped and
        # stale learned UI regions are dropped below; the next combat starts
        # again from its exact Board.cardsInHand owners.
        self._optional_ui_region_cursor = 0
        # Batch/Card/Fusion objects are session-owned.  Their raw learned
        # regions must never accumulate across combats; BoardWsApplier remains
        # the only useful stable discovery hint and is revalidated below.
        _drop_session_volatile_learned_regions(self._learned_regions)
        self._session_batch_baseline = set(self._lobby_batch_baseline)
        self._tracked.clear()
        self._sources.clear()
        self._owner_attested.clear()
        self._transport_attested.clear()
        self._runtime_heap_attested.clear()
        self._live_board_attested.clear()
        self._live_board_generations.clear()
        self._last_native_board_generation = None
        self._ack_attested.clear()
        self._batch_scan_miss_seq = None
        self._ack_heap_region_cursor = 0
        self._last_ack_heap_fallback_bounded = False
        self._latest_identity = None
        self._last_accepted_seq = None
        self._last_accepted_hash = None
        self._last_accepted_turn = None
        self._last_accepted_local_move_sequence = None
        self._last_accepted_all_dots = None
        self._non_board_fusion_sequence = None
        # This is a current-session gauge, not a cumulative counter.  A shared
        # provider is deliberately reused by technical recovery; retaining the
        # failed match's watermark would make a pristine recovered opening look
        # ACK-contaminated before the new session performs its first ACK read.
        self.metrics.highest_acked_sequence = None
        self._opening_snapshot = None
        self._gate = StableSnapshotGate(self.config.required_confirmations)
        self._published.clear()
        self._last_cards = ()
        self._last_pet_skill_cards = ()
        self._last_card_layout = RuntimeCardStripLayout(
            False, 0, (), None, "new_combat_not_observed"
        )
        self._native_card_reason = "session_reset"
        self._native_dot_reason = "session_reset"
        self._last_fusion = None
        self._last_memory_fusion_state = None
        self._local_actor_number = None
        self._last_published_state = None
        # A new current session is the only point where the prior immutable
        # POSTMATCH audit record is no longer relevant to provider consumers.
        self._frozen_terminal_snapshot = None
        self._dot_pointer_hits.clear()
        self._card_addresses.clear()
        self._card_data_cache.clear()
        self._last_attack_card_ui_discovery_expected = None
        self._last_selected_card_count = None
        self._last_cards_in_hand_count = None
        self._fusion_ui_addresses.clear()
        self._session_ui_warmup_completed = False
        self._fusion_owner_anchor_scan_turn = None
        self._extended_fusion_scan_turn = None
        self._extended_fusion_region_cursor = 0
        self._extended_fusion_region_hint_base = None
        self._last_extended_fusion_regions = ()
        self._extended_card_scan_turn = None
        self._extended_card_scan_attempts = 0
        self._extended_card_region_cursor = 0
        self._extended_card_region_hint_base = None
        self._last_extended_card_regions = ()
        self._card_owner_anchor_scan_turn = None
        self._card_owner_anchor_scan_attempts = 0
        self._last_card_owner_anchor_regions = ()
        self._last_card_owner_anchor_reason = None
        self._last_fusion_owner_anchor_regions = ()
        self._last_fusion_owner_anchor_reason = None
        self._last_cards_in_hand_allocation_expanded = False
        self._batch_addresses.clear()
        self._board_ws_addresses.clear()
        self._board_ws_address_misses.clear()
        self._direct_owner_grace_seq = None
        self._direct_owner_grace_polls = 0
        self._force_full_scan = not bool(self._learned_regions.get("board_ws"))
        self.metrics.board_lifecycles += 1

    def _clear_lifecycle(self) -> None:
        """Fail closed on Board loss; no state may cross into the next room."""

        self._current_board = None
        self._current_match_id = None
        self._session_key = None
        self._recovery_ack_epoch_session = None
        self._recovery_ack_baseline_highest = None
        self._recovery_ack_baseline_local_sequence = None
        self._recovery_ack_effective_highest = None
        self._recovery_ack_isolated = False
        self._recovery_ack_unsafe_reason = None
        self._session_batch_baseline.clear()
        self._tracked.clear()
        self._sources.clear()
        self._owner_attested.clear()
        self._transport_attested.clear()
        self._runtime_heap_attested.clear()
        self._live_board_attested.clear()
        self._live_board_generations.clear()
        self._last_native_board_generation = None
        self._ack_attested.clear()
        self._batch_scan_miss_seq = None
        self._optional_ui_region_cursor = 0
        self._ack_heap_region_cursor = 0
        self._last_ack_heap_fallback_bounded = False
        self._latest_identity = None
        self._last_accepted_seq = None
        self._last_accepted_hash = None
        self._last_accepted_turn = None
        self._last_accepted_local_move_sequence = None
        self._last_accepted_all_dots = None
        self._non_board_fusion_sequence = None
        self.metrics.highest_acked_sequence = None
        self._opening_snapshot = None
        self._published.clear()
        self._batch_addresses.clear()
        self._board_ws_addresses.clear()
        self._board_ws_address_misses.clear()
        self._direct_owner_grace_seq = None
        self._direct_owner_grace_polls = 0
        self._dot_pointer_hits.clear()
        self._card_addresses.clear()
        self._card_data_cache.clear()
        self._last_attack_card_ui_discovery_expected = None
        self._last_selected_card_count = None
        self._last_cards_in_hand_count = None
        self._fusion_ui_addresses.clear()
        self._session_ui_warmup_completed = False
        self._fusion_owner_anchor_scan_turn = None
        self._extended_fusion_scan_turn = None
        self._extended_fusion_region_cursor = 0
        self._extended_fusion_region_hint_base = None
        self._last_extended_fusion_regions = ()
        self._extended_card_scan_turn = None
        self._extended_card_scan_attempts = 0
        self._extended_card_region_cursor = 0
        self._extended_card_region_hint_base = None
        self._last_extended_card_regions = ()
        self._card_owner_anchor_scan_turn = None
        self._card_owner_anchor_scan_attempts = 0
        self._last_card_owner_anchor_regions = ()
        self._last_card_owner_anchor_reason = None
        self._last_fusion_owner_anchor_regions = ()
        self._last_fusion_owner_anchor_reason = None
        self._last_cards_in_hand_allocation_expanded = False
        _drop_session_volatile_learned_regions(self._learned_regions)
        self._gate = StableSnapshotGate(self.config.required_confirmations)
        self._last_cards = ()
        self._last_pet_skill_cards = ()
        self._last_card_layout = RuntimeCardStripLayout(
            False, 0, (), None, "combat_cleared"
        )
        self._native_card_reason = "session_reset"
        self._native_dot_reason = "session_reset"
        self._last_fusion = None
        self._last_memory_fusion_state = None
        self._local_actor_number = None
        self._last_published_state = None
        self._force_full_scan = not bool(self._learned_regions.get("board_ws"))
        self._needs_lobby_baseline = True
        self._lobby_baseline_ready = False

    def _register(
        self, batch: CombatBatchSnapshot, source: str
    ) -> tuple[int, int, str]:
        identity = batch_identity(batch)
        self._tracked[identity] = batch
        self._sources.setdefault(identity, set()).add(source)
        if source in {
            "MatchService.PendingCombat",
            "BoardWsApplier._pendingBatches",
        }:
            if identity not in self._owner_attested:
                self.metrics.owner_batches_seen += 1
            self._owner_attested.add(identity)
        return identity

    def offer_opening_snapshot(self, snapshot: OpeningBoardSnapshot) -> bool:
        """Bind a decoded MATCH_START board to the current combat session.

        This is deliberately separate from heap discovery. The caller must
        first decode the current-match ``ChatMessageDTO.matchPayload['board']``
        through :mod:`opening_snapshot`; this method then enforces session,
        sequence and replacement rules. No unowned or cross-match snapshot is
        retained.
        """

        self.metrics.opening_snapshots_offered += 1
        session = self._session_key
        if (
            session is None
            or snapshot.match_id != session.match_id
            or not 0 <= snapshot.sequence <= 10_000_000
            or dto_rejection_reasons(snapshot.cells)
        ):
            self.metrics.opening_snapshot_rejections += 1
            return False
        existing = self._opening_snapshot
        if existing is not None:
            if (
                existing.match_id != snapshot.match_id
                or board_state_hash(existing.cells) != board_state_hash(snapshot.cells)
            ):
                self.metrics.opening_snapshot_rejections += 1
                return False
            # A match may leave more than one MATCH_START DTO in the managed
            # heap. Live evidence showed identical 64-cell boards at srvSeq 1
            # and 3. Retain the newest transport sequence deterministically;
            # never replace it with an older duplicate found by scan order.
            if snapshot.sequence > existing.sequence:
                self._opening_snapshot = snapshot
            return True
        self._opening_snapshot = snapshot
        self.metrics.opening_snapshots_accepted += 1
        return True

    def offer_transport_board_snapshot(
        self, snapshot: OpeningBoardSnapshot, *, event_type: str
    ) -> bool:
        """Retain a decoded current-match board until its exact ACK is seen.

        The enclosing ChatMessageDTO and payload are validated by the caller's
        transport decoder.  This method binds the snapshot to the provider's
        current combat session, but deliberately does not make it publishable:
        ``poll`` must later observe the same ``srvSeq`` in MatchService._ackedSeqs.
        """

        if event_type not in {
            "MATCH_MOVE_RES",
            "MATCH_CARD_USE_RES",
            "MATCH_SKILL_USE_RES",
        }:
            return False
        session = self._session_key
        if (
            session is None
            or snapshot.match_id != session.match_id
            or snapshot.sequence < 0
            or dto_rejection_reasons(snapshot.cells)
        ):
            return False
        candidate = CombatBatchSnapshot(
            snapshot.message_address,
            snapshot.sequence,
            snapshot.board_token_address,
            snapshot.cells,
        )
        identity = self._register(
            candidate, f"ChatMessageDTO.{event_type}.{snapshot.provenance}"
        )
        self._transport_attested.add(identity)
        return True

    def offer_runtime_heap_batch(self, batch: CombatBatchSnapshot) -> bool:
        """Retain a structurally validated batch found by the shared DTO scan.

        The runtime monitor searches for the batch class in bytes it already
        reads for sequence DTOs. ``WsCombatBatch`` contains no MatchId, so this
        offer is diagnostic until the same exact identity is independently tied
        to the current Board owner or current-match transport DTO. ACK equality
        alone cannot bind it because server sequences restart every combat.
        """

        if (
            self._session_key is None
            or batch.sequence < 0
            or dto_rejection_reasons(batch.cells)
            or batch_identity(batch) in self._session_batch_baseline
        ):
            return False
        identity = self._register(batch, "RuntimeSequenceMonitor.WsCombatBatch")
        self._runtime_heap_attested.add(identity)
        return True

    def offer_transient_runtime_batch(
        self, batch: CombatBatchSnapshot, *, source: str
    ) -> bool:
        """Bind a typed batch sampled from an exact current-owner runtime root.

        The high-cadence sampler only retains a batch after stable MatchId and
        owner checks. Publication remains fail-closed until ``poll`` observes
        the exact sequence in ``MatchService._ackedSeqs`` and all normal board
        stability and presentation gates pass.
        """

        if source not in {
            "MatchService.PendingCombat",
            "BoardWsApplier._pendingBatches",
        }:
            return False
        if (
            self._session_key is None
            or batch.sequence < 0
            or dto_rejection_reasons(batch.cells)
            or batch_identity(batch) in self._session_batch_baseline
        ):
            return False
        identity = self._register(batch, source)
        self._owner_attested.add(identity)
        return True

    def capture_transient_batches(self) -> tuple[tuple[int, int, str], ...]:
        """Capture current-owner batches before their transient roots vanish.

        Captures are retained but remain ineligible until their exact sequence
        later appears in MatchService._ackedSeqs. No heap scan, target write or
        target method call occurs here.
        """

        self.metrics.transient_capture_polls += 1
        session = self._session_key
        if session is None or self._current_board is None or not self.target.is_running():
            return ()
        try:
            board = self._resolve_board()
            match_service = self._resolve_match_service()
            if (
                board is None
                or board.board_instance != self._current_board
                or match_service is None
            ):
                return ()
            match_id, _turn, _player, pending, _fusion = self._read_match_state(
                match_service
            )
            if match_id != session.match_id:
                return ()
            self._refresh_type_info()
        except (ExternalReadError, OSError, LayoutValidationError):
            return ()
        if self._batch_class is None:
            return ()

        before = set(self._tracked)

        def retain(candidate: CombatBatchSnapshot, source: str) -> None:
            identity = batch_identity(candidate)
            if (
                identity not in self._session_batch_baseline
                and not dto_rejection_reasons(candidate.cells)
            ):
                self._register(candidate, source)

        if pending is not None:
            try:
                retain(
                    read_combat_batch(
                        self.target.memory,
                        pending,
                        expected_class=int(self._batch_class),
                    ),
                    "MatchService.PendingCombat",
                )
            except (ExternalReadError, OSError, LayoutValidationError):
                pass

        if self._board_ws_class is not None:
            for address in tuple(self._board_ws_addresses):
                try:
                    owner = read_board_ws_candidate(
                        self.target.memory,
                        address,
                        expected_class=int(self._board_ws_class),
                        expected_board=board.board_instance,
                    )
                    if owner.bootstrapped_match_id != match_id:
                        continue
                    queue = read_pending_queue(self.target.memory, owner.queue)
                    for batch_address in queue.batch_addresses:
                        retain(
                            read_combat_batch(
                                self.target.memory,
                                batch_address,
                                expected_class=int(self._batch_class),
                            ),
                            "BoardWsApplier._pendingBatches",
                        )
                except (ExternalReadError, OSError, LayoutValidationError):
                    continue

        captured = tuple(
            sorted(set(self._tracked) - before, key=lambda value: (value[1], value[0]))
        )
        self.metrics.transient_batches_captured += len(captured)
        return captured

    def _read_match_state(
        self, match_service: int | None
    ) -> tuple[str | None, int | None, str | None, int | None, MemoryFusionState | None]:
        if match_service is None:
            return None, None, None, None, None
        match_id_pointer = struct.unpack(
            "<Q",
            self.target.memory.read(
                match_service + MATCH_SERVICE_CURRENT_MATCH_ID_OFFSET, 8
            ),
        )[0]
        match_id = (
            read_il2cpp_string(
                self.target.memory, match_id_pointer, max_length=256
            )
            if is_canonical_user_pointer(match_id_pointer)
            else None
        )
        turn = struct.unpack(
            "<i",
            self.target.memory.read(
                match_service + MATCH_SERVICE_TURN_NUMBER_OFFSET, 4
            ),
        )[0]
        if not 0 <= turn <= 1_000_000:
            raise LayoutValidationError("MatchService.TurnNumber is implausible")
        username_pointer = struct.unpack(
            "<Q",
            self.target.memory.read(
                match_service + MATCH_SERVICE_CURRENT_TURN_PLAYER_OFFSET, 8
            ),
        )[0]
        username = (
            read_il2cpp_string(self.target.memory, username_pointer, max_length=256)
            if is_canonical_user_pointer(username_pointer)
            else None
        )
        pending_raw = struct.unpack(
            "<Q",
            self.target.memory.read(
                match_service + MATCH_SERVICE_PENDING_COMBAT_OFFSET, 8
            ),
        )[0]
        pending = pending_raw if is_canonical_user_pointer(pending_raw) else None
        try:
            fusion = read_fusion_state(self.target.memory, match_service)
        except (ExternalReadError, OSError, LayoutValidationError):
            fusion = None
        return match_id or None, turn, username, pending, fusion

    def _publish_non_board_fusion_transition(
        self,
        *,
        acked_highest: int | None,
        board: Any,
        match_service: int,
        match_id: str,
        turn: int,
        current_turn_player: str | None,
        pending: int | None,
        memory_fusion: MemoryFusionState | None,
        action_before: ActionRuntimeSignals,
        array_before: Any,
        lifecycle: str | None,
        lifecycle_observation: CombatLifecycleObservation,
        session_key: CombatSessionKey,
    ) -> ProviderPoll | None:
        """Publish a double-sampled terminal EVOLVE without inventing a Board DTO."""

        current_all_dots = (
            array_before.elements
            if array_before is not None and array_before.layout_verified
            else None
        )
        sequence = _durable_non_board_fusion_transition(
            acked_highest=acked_highest,
            last_accepted_sequence=self._last_accepted_seq,
            last_accepted_turn=self._last_accepted_turn,
            current_turn=turn,
            last_local_move_sequence=self._last_accepted_local_move_sequence,
            action=action_before,
            previous_fusion=(
                self._last_published_state.fusion
                if self._last_published_state is not None
                else self._last_fusion
            ),
            current_fusion=memory_fusion,
            last_all_dots=self._last_accepted_all_dots,
            current_all_dots=current_all_dots,
            pending_batch=pending,
            current_turn_player=current_turn_player,
            retained_sequence=self._non_board_fusion_sequence,
        )
        if sequence is None or self._last_published_state is None:
            return None

        try:
            board_after = self._resolve_board()
            array_after = (
                observe_rectangular_reference_array(
                    self.target.memory, board_after.all_dots, (8, 8)
                )
                if board_after is not None
                and board_after.board_instance == board.board_instance
                else None
            )
            match_id_after, turn_after, player_after, pending_after, fusion_after = (
                self._read_match_state(match_service)
            )
            action_after = self._read_action_signals(match_service)
            timer = self._read_turn_timer(match_service)
            lifecycle_after = read_combat_lifecycle(
                self.target.resolver,
                board=board_after,
                match_id=match_id_after,
                match_over=action_after.match_over,
                deferred_game_over=action_after.deferred_game_over,
            )
        except (ExternalReadError, OSError, LayoutValidationError):
            return ProviderPoll(
                None,
                False,
                "non_board_fusion_transition_unstable",
                lifecycle,
                fusion_changed=True,
                session_key=session_key,
                combat_lifecycle=lifecycle_observation,
            )

        stable = bool(
            board_after is not None
            and match_id_after == match_id
            and turn_after == turn
            and player_after == current_turn_player
            and pending_after is None
            and fusion_after is not None
            and fusion_after.last_attempt_turn == turn
            and (
                fusion_after.used_successfully
                == memory_fusion.used_successfully
            )
            and action_after == action_before
            and lifecycle_after.state is CombatLifecycleState.ACTIVE
            and array_after is not None
            and array_after.layout_verified
            and array_after.elements == current_all_dots
            and board.is_board_ready
            and board_after.is_board_ready
            and not board.is_cascade_running
            and not board_after.is_cascade_running
            and board.current_state == board_after.current_state == 1
            and not board.has_destroyed_this_turn
            and not board_after.has_destroyed_this_turn
            and not board.is_processing_ui
            and not board_after.is_processing_ui
            and not board.is_game_over
            and not board_after.is_game_over
            and not board.is_mega2_panel_open
            and not board_after.is_mega2_panel_open
            and not board.is_mega1_panel_open
            and not board_after.is_mega1_panel_open
            and not board.is_using_legend_card
            and not board_after.is_using_legend_card
            and not board.is_using_mega
            and not board_after.is_using_mega
            and not board.is_resuming
            and not board_after.is_resuming
        )
        if not stable:
            return ProviderPoll(
                None,
                False,
                "non_board_fusion_transition_unstable",
                lifecycle,
                fusion_changed=True,
                session_key=session_key,
                combat_lifecycle=lifecycle_observation,
            )

        fusion = _canonical_fusion(fusion_after, None)
        if fusion is None:  # pragma: no cover - narrowed by stable
            return None
        participants = self._participants(board.active)
        player = next(
            (
                participant
                for participant in participants
                if participant.is_local is True
            ),
            None,
        )
        opponents = tuple(
            participant
            for participant in participants
            if player is None or participant.actor_number != player.actor_number
        )
        try:
            left_actors = read_left_actor_numbers(
                self.target.memory, board_after.board_instance
            ).actor_numbers
        except (ExternalReadError, OSError, LayoutValidationError):
            return ProviderPoll(
                None,
                False,
                "non_board_fusion_left_actor_set_unstable",
                lifecycle,
                fusion_changed=True,
                session_key=session_key,
                combat_lifecycle=lifecycle_observation,
            )
        local_has_left = (
            player.actor_number in left_actors if player is not None else None
        )
        local_turn = action_after.is_local_turn(current_turn_player)
        modal_open = _blocking_board_modal_open(board_after)
        client_move_allowed = bool(
            not board_after.is_game_over
            and board_after.active is not None
            and bool(match_id)
            and local_has_left is not True
            and not action_after.start_gate_paused
            and not action_after.turn_announcer_blocking
            and local_turn is True
            and not board_after.is_processing_ui
            and not board_after.has_destroyed_this_turn
            and board_after.current_state == 1
        )
        state = replace(
            self._last_published_state,
            timestamp=utc_timestamp(),
            battle=replace(
                self._last_published_state.battle,
                srv_seq=sequence,
                turn_number=turn,
                current_turn_player=current_turn_player,
                acknowledged=True,
                latest=True,
                # The board itself is still the exact previously published
                # ACK-attested DTO; Fusion changed no Dot pointer and both
                # allDots samples matched. Preserve that authoritative board
                # provenance while adding the non-board Fusion witness.
                sources=tuple(
                    dict.fromkeys(
                        self._last_published_state.battle.sources
                        + (
                            "MatchService.LocalFusionAttempt+unchanged_Board.allDots",
                        )
                    )
                ),
                is_board_ready=board_after.is_board_ready,
                is_cascade_running=board_after.is_cascade_running,
                board_current_state=board_after.current_state,
                board_has_destroyed_this_turn=board_after.has_destroyed_this_turn,
                board_is_processing_ui=board_after.is_processing_ui,
                board_is_game_over=board_after.is_game_over,
                board_modal_open=modal_open,
                board_is_using_legend_card=board_after.is_using_legend_card,
                board_is_using_mega=board_after.is_using_mega,
                board_is_mega1_panel_open=board_after.is_mega1_panel_open,
                board_is_mega2_panel_open=board_after.is_mega2_panel_open,
                board_is_resuming=board_after.is_resuming,
                match_over=action_after.match_over,
                deferred_game_over=action_after.deferred_game_over,
                start_gate_paused=action_after.start_gate_paused,
                clock_paused=action_after.clock_paused,
                clock_pause_reason=action_after.clock_pause_reason,
                turn_duration_seconds=timer.duration_seconds,
                turn_time_remaining_seconds=timer.remaining_seconds,
                turn_timer_source=timer.source,
                connection_ready=action_after.connection_ready,
                reconnecting=action_after.reconnecting,
                match_resyncing=action_after.match_resyncing,
                turn_announcer_blocking=action_after.turn_announcer_blocking,
                presentation_busy=action_after.turn_announcer_blocking,
                local_username=action_after.local_username,
                is_local_turn=local_turn,
                local_actor_number=(
                    player.actor_number if player is not None else None
                ),
                local_has_left_match=local_has_left,
                client_move_allowed=client_move_allowed,
                local_move_sequence=action_after.local_move_sequence,
                last_move_from_col=action_after.last_move_from_col,
                last_move_from_row=action_after.last_move_from_row,
                last_move_to_col=action_after.last_move_to_col,
                last_move_to_row=action_after.last_move_to_row,
                last_move_sequence=action_after.last_move_sequence,
            ),
            player=player,
            opponents=opponents,
            participants=participants,
            cards=self._last_cards,
            fusion=fusion,
        )
        if sequence != self._last_accepted_seq:
            self.metrics.server_transitions += 1
            self.metrics.stable_published += 1
        self._last_fusion = fusion
        self._last_accepted_seq = sequence
        self._last_accepted_turn = turn
        self._last_accepted_local_move_sequence = action_after.local_move_sequence
        self._last_accepted_all_dots = current_all_dots
        self._non_board_fusion_sequence = sequence
        self._last_published_state = state
        return ProviderPoll(
            state,
            True,
            "stable_non_board_fusion_transition",
            lifecycle,
            fusion_changed=True,
            confirmations=2,
            session_key=session_key,
            combat_lifecycle=lifecycle_observation,
        )

    def _participants(
        self, active: int | None
    ) -> tuple[ParticipantState, ...]:
        if active is None or self._player_stats_class is None:
            return ()
        try:
            return read_active_participants(
                self.target.memory,
                active,
                expected_class=self._player_stats_class,
                local_actor_number=self._local_actor_number,
            )
        except (ExternalReadError, OSError, LayoutValidationError, ValueError):
            return ()

    def _refresh_local_actor_number(
        self,
        match_service: int,
        local_username: str | None,
    ) -> None:
        """Refresh the exact local actor from MatchService.Players.

        Fusion can add an additional non-boss PlayerStats entry for the pet.
        Counting non-boss entries is therefore insufficient to identify the
        user.  Keep a value only for this lifecycle and only after the same
        game-owned username lookup used by Active has validated it.
        """

        try:
            actor = read_match_local_actor_number(
                self.target.memory,
                match_service,
                local_username,
            )
        except (ExternalReadError, OSError, LayoutValidationError, ValueError):
            return
        if actor is not None:
            self._local_actor_number = actor

    def _postmatch_ui_text(self, board_instance: int) -> str | None:
        """Read Board.txtResultTitle.Text.m_Text as secondary UI audit only."""

        try:
            text_object = self.target.resolver.read_pointer(
                board_instance + BOARD_RESULT_TITLE_OFFSET
            )
            if not is_canonical_user_pointer(text_object):
                return None
            return self._read_string_field(
                text_object, UNITY_UI_TEXT_VALUE_OFFSET, max_length=128
            )
        except (ExternalReadError, OSError, LayoutValidationError):
            return None

    def poll_qte_control(self, expected_session: CombatSessionKey) -> ProviderPoll:
        """Fresh control-plane RPM only while one QTE owns input authority.

        No DTO/board scan, card discovery, geometry, baseline or publication.
        This is NOT a playable board snapshot. The normal poll resumes after
        confirm to read the result/cascade. Never reuse cached lifecycle flags.
        """
        if not self.target.is_running():
            return ProviderPoll(None, False, "qte_control_process_exited")
        if self._lifecycle_tracker.session != expected_session:
            return ProviderPoll(None, False, "qte_control_session_not_owned")
        try:
            board = self._resolve_board()
            match_service = self._resolve_match_service()
            if board is None or not board.accepted or match_service is None:
                raise LayoutValidationError("QTE current owner unavailable")
            match_id = self._read_string_field(match_service, MATCH_SERVICE_CURRENT_MATCH_ID_OFFSET)
            turn = self.target.resolver.read_i32(match_service + MATCH_SERVICE_TURN_NUMBER_OFFSET)
            current_player = self._read_string_field(match_service, MATCH_SERVICE_CURRENT_TURN_PLAYER_OFFSET)
            signals = self._read_action_signals(match_service)
            lifecycle = read_combat_lifecycle(
                self.target.resolver, board=board, match_id=match_id,
                match_over=signals.match_over, deferred_game_over=signals.deferred_game_over,
            )
            # A torn lifecycle read is absence of evidence, not an observed
            # transition.  Do not let CombatSessionTracker.invalidate the
            # already-owned pre-action session before the next clean sample.
            # A clean non-ACTIVE lifecycle still flows through observe() below
            # and invalidates immediately.
            if lifecycle.signals.read_errors:
                raise LayoutValidationError("QTE lifecycle changed or unreadable")
            session = self._lifecycle_tracker.observe(lifecycle.state, board.board_instance, match_id)
            if session != expected_session:
                raise LayoutValidationError("QTE lifecycle changed or unreadable")
            actor = read_match_local_actor_number(self.target.memory, match_service, signals.local_username)
            left = read_left_actor_numbers(self.target.memory, board.board_instance)
            if (actor is None or signals.connection_ready is not True
                    or signals.reconnecting is not False or signals.match_resyncing):
                raise LayoutValidationError("QTE actor/connection unavailable or recovering")
            # Fence the current owner/turn, not merely a cached session key.
            after_board = self._resolve_board()
            if (after_board is None or not after_board.accepted
                    or after_board.board_instance != board.board_instance
                    or after_board.active != board.active
                    or after_board.is_game_over != board.is_game_over
                    or after_board.is_board_ready != board.is_board_ready
                    or self._resolve_match_service() != match_service
                    or self._read_string_field(match_service, MATCH_SERVICE_CURRENT_MATCH_ID_OFFSET) != match_id
                    or self.target.resolver.read_i32(match_service + MATCH_SERVICE_TURN_NUMBER_OFFSET) != turn
                    or self._read_string_field(match_service, MATCH_SERVICE_CURRENT_TURN_PLAYER_OFFSET) != current_player):
                raise LayoutValidationError("QTE control read changed during sample")
            control = BattleState(
                combat_lifecycle=lifecycle.state, session_key=session,
                board_instance=board.board_instance, match_id=match_id,
                turn_number=turn, current_turn_player=current_player,
                local_username=signals.local_username, local_actor_number=actor,
                is_local_turn=signals.is_local_turn(current_player),
                local_has_left_match=actor in left.actor_numbers,
                board_is_game_over=board.is_game_over,
                board_is_using_legend_card=board.is_using_legend_card,
                board_is_using_mega=board.is_using_mega,
                board_is_mega1_panel_open=board.is_mega1_panel_open,
                board_is_mega2_panel_open=board.is_mega2_panel_open,
                match_over=signals.match_over, deferred_game_over=signals.deferred_game_over,
                connection_ready=signals.connection_ready, reconnecting=signals.reconnecting,
                match_resyncing=signals.match_resyncing,
                sources=("QTE_CONTROL_ONLY_NO_BOARD_PUBLICATION",),
                # Already-read control signals, not a playable board snapshot.
                # B4 uses these to fence its second action after QTE cleanup.
                is_board_ready=board.is_board_ready,
                is_cascade_running=board.is_cascade_running,
                board_current_state=board.current_state,
                board_is_processing_ui=board.is_processing_ui,
                board_is_resuming=board.is_resuming,
                turn_announcer_blocking=signals.turn_announcer_blocking,
                presentation_busy=bool(
                    signals.in_flight_batches > 0
                    or signals.turn_announcer_blocking
                ),
                clock_paused=signals.clock_paused,
                start_gate_paused=signals.start_gate_paused,
            )
            return ProviderPoll(None, False, "qte_control_only", session_key=session,
                                combat_lifecycle=lifecycle, control_battle=control)
        except (ExternalReadError, OSError, LayoutValidationError, ValueError) as exc:
            return ProviderPoll(None, False, f"qte_control_rejected:{exc}")

    def read_pet_skill_phase(self, expected_session, *, local_username, local_actor,
                             card_id, source_turn):
        """Observe an exact local phase; this never grants skill/input permission."""
        self._pet_skill_phase_reason = "UNKNOWN"
        if (not self.target.is_running() or self._lifecycle_tracker.session != expected_session
                or expected_session is None):
            self._pet_skill_phase_reason = "phase_session_not_owned"
            return None
        try:
            from .galaxy_skill_phase import read_local_skill_phase
            board = self._resolve_board()
            service = self._resolve_match_service()
            if (board is None or not board.accepted or service is None
                    or board.board_instance != expected_session.board_instance):
                raise LayoutValidationError("skill phase current owner unavailable")
            match_id, turn, current_player, *_ = self._read_match_state(service)
            if (match_id != expected_session.match_id or turn != source_turn
                    or current_player != local_username):
                raise LayoutValidationError("skill phase match/turn/local owner changed")
            phase = read_local_skill_phase(self.target.memory, service, local_username,
                local_actor=local_actor, card_id=card_id)
            after = self._resolve_board()
            after_match, after_turn, after_player, *_ = self._read_match_state(service)
            if (after is None or not after.accepted or after.board_instance != board.board_instance
                    or after.active != board.active or after_match != match_id or after_turn != turn
                    or after_player != current_player or self._resolve_match_service() != service
                    or self._lifecycle_tracker.session != expected_session):
                raise LayoutValidationError("skill phase source changed during observation")
            self._pet_skill_phase_reason = "current_local_phase" if phase is not None else "phase_not_published_for_current_card"
            return phase
        except (ExternalReadError, OSError, LayoutValidationError, ValueError) as exc:
            self._pet_skill_phase_reason = f"phase_read_unavailable:{exc}"
            return None

    def refresh_pet_skill_cards(
        self,
        expected_session: CombatSessionKey,
        *,
        require_fusion_success: bool = True,
    ) -> tuple[CardState, ...]:
        """Refresh the current Pet Skill hand without board/batch discovery.

        Pet Skill actionability is a control-plane concern: exact current
        Board/Match ownership, successful Fusion, native cardsInHand ownership,
        CardUI/CardData/Button identity and live flags are sufficient to expose
        the card to the one-shot QTE harness.  It must not wait for an unrelated
        WsCombatBatch/ACK heap scan or publish a playable board.
        """

        self._last_pet_skill_cards = ()
        if (
            not self.target.is_running()
            or self._lifecycle_tracker.session != expected_session
        ):
            self._native_card_reason = "pet_skill_control_session_not_owned"
            return ()
        try:
            board = self._resolve_board()
            match_service = self._resolve_match_service()
            if (
                board is None
                or not board.accepted
                or board.active is None
                or match_service is None
                or board.board_instance != expected_session.board_instance
            ):
                raise LayoutValidationError("Pet Skill current owner unavailable")
            match_id, _turn, _player, _pending, fusion = self._read_match_state(
                match_service
            )
            if match_id != expected_session.match_id:
                raise LayoutValidationError("Pet Skill current match changed")
            if require_fusion_success and (
                fusion is None or not fusion.used_successfully
            ):
                self._native_card_reason = "pet_skill_not_unlocked_by_fusion"
                return ()
            # Do not use Board.isUsingLegendCard as a current-QTE busy signal.
            # SetLegendMultiplier writes it true; B4 live evidence
            # shows it still true after QTE cleanup and multiple later turns.
            # This read only discovers the current native hand. Input remains
            # gated by proven inactive ActiveDotSkillCard, current CardUI/Button,
            # resources, turn and (for B4 action 2) settled control evidence.
            # See docs/phase3b3_native_card_evidence.md, B4 latched flag addendum.
            if self._card_ui_class is None:
                self._refresh_type_info()
            if self._card_ui_class is None:
                raise LayoutValidationError("CardUI type info unavailable")
            if self._native_card_reader is None:
                self._native_card_reader = NativeCardUiReader(
                    self.target.memory,
                    self.target.resolver.game_assembly_base,
                )
            hand = self._native_card_reader.read_hand(
                board.board_instance,
                int(self._card_ui_class),
            )
            candidates = validate_combat_card_hits(
                self.target.memory,
                hand.card_ui_addresses,
                expected_class=int(self._card_ui_class),
                expected_board=board.board_instance,
                expected_active=board.active,
                card_data_cache=self._card_data_cache,
            )
            for candidate in candidates:
                entry = hand.entry_for_card(candidate.address)
                if entry is None:
                    raise LayoutValidationError(
                        "Pet Skill CardUI has no unique native hand owner"
                    )
                self._native_card_reader.validate_button_owner(
                    candidate.address,
                    candidate.button,
                    entry,
                )
            skill_data = (
                int(fusion.skill_card)
                if fusion is not None
                and fusion.skill_card is not None
                and is_canonical_user_pointer(int(fusion.skill_card))
                else None
            )
            cards = tuple(
                _canonical_card(
                    candidate,
                    ui_slot=hand.slot_for_card(candidate.address),
                    ui_slot_count=len(hand.visible),
                )
                for candidate in candidates
                if candidate.element_type.upper() in PET_SKILL_ELEMENT_TYPES
                and (skill_data is None or candidate.card_data == skill_data)
            )
            after = self._resolve_board()
            after_match, *_ = self._read_match_state(match_service)
            if (
                after is None
                or not after.accepted
                or after.board_instance != board.board_instance
                or after.active != board.active
                or after_match != match_id
                or self._resolve_match_service() != match_service
            ):
                raise LayoutValidationError(
                    "Pet Skill current owner changed during native refresh"
                )
            self._card_addresses = {candidate.address for candidate in candidates}
            self._last_pet_skill_cards = cards
            self._native_card_reason = (
                "pet_skill_control_native_hand_validated"
                if cards
                else "pet_skill_control_card_missing_or_ambiguous"
            )
            return cards
        except NativeGeometryBusyError as exc:
            self._native_card_reason = f"{PET_SKILL_GEOMETRY_BUSY_PREFIX}{exc}"
            return ()
        except (
            ExternalReadError,
            OSError,
            LayoutValidationError,
            ValueError,
        ) as exc:
            self._native_card_reason = f"pet_skill_control_read_error:{exc}"
            return ()

    def poll(self) -> ProviderPoll:
        # U4 diagnosis of slow observation reads: opt-in, session-only, off by default.
        profile = self.__dict__.get("_poll_profile", _PROFILE_UNSET)
        if profile is _PROFILE_UNSET:
            from .provider_poll_profile import attach_poll_profile

            profile = self._poll_profile = attach_poll_profile(self)
        if profile is None:
            return self._poll_impl()
        return profile.measure(self._poll_impl)

    def _poll_impl(self) -> ProviderPoll:
        self.metrics.polls += 1
        if not self.target.is_running():
            return ProviderPoll(None, False, "process_exited", "process_exited")
        try:
            board = self._resolve_board()
        except (ExternalReadError, OSError, LayoutValidationError) as exc:
            self.metrics.read_errors += 1
            return ProviderPoll(None, False, f"board_read_error:{exc}")
        match_service = self._resolve_match_service()
        lifecycle_match_id: str | None = None
        lifecycle_match_over: bool | None = None
        lifecycle_deferred: bool | None = None
        if match_service is not None:
            try:
                lifecycle_match_id = self._read_string_field(
                    match_service, MATCH_SERVICE_CURRENT_MATCH_ID_OFFSET
                )
                lifecycle_match_over = self.target.resolver.read_bool(
                    match_service + MATCH_SERVICE_MATCH_OVER_OFFSET
                )
                lifecycle_deferred = self.target.resolver.read_bool(
                    match_service + MATCH_SERVICE_HAS_DEFERRED_GAME_OVER_OFFSET
                )
            except (ExternalReadError, OSError, LayoutValidationError):
                lifecycle_match_id = None
                lifecycle_match_over = None
                lifecycle_deferred = None
        lifecycle_observation = read_combat_lifecycle(
            self.target.resolver,
            board=board,
            match_id=lifecycle_match_id,
            match_over=lifecycle_match_over,
            deferred_game_over=lifecycle_deferred,
        )
        lifecycle_state = lifecycle_observation.state
        candidate_session = self._lifecycle_tracker.observe(
            lifecycle_state,
            board.board_instance if board is not None else None,
            lifecycle_match_id,
        )

        if lifecycle_state is not CombatLifecycleState.ACTIVE:
            # POSTMATCH may still retain the exact Board -> Active ownership
            # long enough to expose the server-applied terminal PlayerStats.
            # Capture it before _clear_lifecycle() deliberately invalidates all
            # session-scoped pointers.  Empty/ambiguous evidence remains
            # UNKNOWN; never reuse the last ACTIVE stats as a terminal result.
            terminal_participants: tuple[ParticipantState, ...] = ()
            if (
                lifecycle_state is CombatLifecycleState.POSTMATCH
                and board is not None
                and board.active is not None
            ):
                terminal_participants = self._participants(board.active)
            prior_state = self._last_published_state
            prior_session = self._session_key
            terminal_session = prior_session or (
                self._frozen_terminal_snapshot.session_key
                if self._frozen_terminal_snapshot is not None
                else None
            )
            deferred_winner: str | None = None
            if (
                lifecycle_state is CombatLifecycleState.POSTMATCH
                and match_service is not None
                and terminal_session is not None
                and lifecycle_match_id == terminal_session.match_id
            ):
                try:
                    deferred_winner = self._read_string_field(
                        match_service, MATCH_SERVICE_DEFERRED_WINNER_OFFSET
                    )
                except (ExternalReadError, OSError, LayoutValidationError):
                    deferred_winner = None
            ui_text = (
                self._postmatch_ui_text(board.board_instance)
                if lifecycle_state is CombatLifecycleState.POSTMATCH
                and board is not None
                else None
            )
            observed_terminal: TerminalCombatSnapshot | None = None
            if (
                lifecycle_state is CombatLifecycleState.POSTMATCH
                and terminal_session is not None
            ):
                observed_terminal = capture_terminal_snapshot(
                    coop_mode=self.config.coop_mode,
                    session_key=terminal_session,
                    timestamp=utc_timestamp(),
                    active_state=prior_state,
                    terminal_participants=terminal_participants,
                    terminal_event_type=(
                        "MATCH_GAME_OVER" if deferred_winner else None
                    ),
                    terminal_winner=deferred_winner,
                    local_username=(
                        prior_state.battle.local_username
                        if prior_state is not None
                        else None
                    ),
                    ui_text=ui_text,
                    captured_before_cleanup=bool(
                        prior_session is not None
                        or (
                            self._frozen_terminal_snapshot is not None
                            and self._frozen_terminal_snapshot.captured_before_cleanup
                        )
                    ),
                )
                self._frozen_terminal_snapshot = merge_terminal_snapshots(
                    self._frozen_terminal_snapshot, observed_terminal
                )
            terminal_player = next(
                (
                    participant
                    for participant in terminal_participants
                    if participant.is_local is True
                ),
                None,
            )
            terminal_opponents = tuple(
                participant
                for participant in terminal_participants
                if terminal_player is None
                or participant.actor_number != terminal_player.actor_number
            )
            lifecycle = (
                lifecycle_state.value
                if lifecycle_state is not self._last_combat_lifecycle
                else None
            )
            if self._current_board is not None:
                if board is None:
                    self.metrics.board_losses += 1
                self._clear_lifecycle()
            if (
                board is None
                and lifecycle_state in {
                    CombatLifecycleState.LOBBY,
                    CombatLifecycleState.STALE_SERVER_MATCH,
                }
                and self._needs_lobby_baseline
            ):
                self._refresh_type_info()
                self._refresh_lobby_baseline()
            phase = (
                GamePhase.LOBBY
                if lifecycle_state is CombatLifecycleState.LOBBY
                else GamePhase.UNKNOWN
            )
            self._last_phase = phase
            self._last_combat_lifecycle = lifecycle_state
            signals = lifecycle_observation.signals
            return ProviderPoll(
                GameState(
                    phase,
                    utc_timestamp(),
                    battle=BattleState(
                        combat_lifecycle=lifecycle_state,
                        board_instance=signals.board_instance,
                        match_id=signals.match_id,
                        is_board_ready=signals.board_ready,
                        board_is_game_over=signals.board_game_over,
                        match_over=signals.match_over,
                        deferred_game_over=signals.deferred_game_over,
                    ),
                    player=terminal_player,
                    opponents=terminal_opponents,
                    participants=terminal_participants,
                    terminal_snapshot=self._frozen_terminal_snapshot,
                ),
                False,
                lifecycle_observation.reason,
                lifecycle,
                combat_lifecycle=lifecycle_observation,
            )

        if not self._lobby_baseline_ready:
            return ProviderPoll(
                None,
                False,
                "lobby_batch_baseline_unavailable",
                session_key=candidate_session,
                combat_lifecycle=lifecycle_observation,
            )

        if self._card_ui_class is None:
            self._card_ui_class = self.target.resolver.resolve_type_info_class(
                CARD_UI_TYPE_INFO_RVA
            )
        if self._fusion_ui_class is None:
            self._fusion_ui_class = self.target.resolver.resolve_type_info_class(
                FUSION_CARD_UI_TYPE_INFO_RVA
            )
        if self._player_stats_class is None:
            self._player_stats_class = self.target.resolver.resolve_type_info_class(
                ACTIVE_PLAYER_STATS_TYPE_INFO_RVA
            )
        if match_service is None:
            self._gate.observe(("match_service_missing",), False)
            return ProviderPoll(None, False, "match_service_unavailable")
        try:
            match_id, turn, current_turn_player, pending, memory_fusion = (
                self._read_match_state(match_service)
            )
            action_before = self._read_action_signals(match_service)
        except (ExternalReadError, OSError, LayoutValidationError) as exc:
            self.metrics.read_errors += 1
            return ProviderPoll(None, False, f"match_state_read_error:{exc}")
        if match_id is None:
            self._gate.observe(("match_id_missing",), False)
            return ProviderPoll(None, False, "current_match_id_unavailable")

        if match_id != lifecycle_match_id:
            self._lifecycle_tracker.invalidate()
            if self._current_board is not None:
                self._clear_lifecycle()
            return ProviderPoll(
                None,
                False,
                "match_id_changed_during_lifecycle_sample",
                combat_lifecycle=lifecycle_observation,
            )
        session_from_tracker = candidate_session
        if session_from_tracker is None:
            raise AssertionError("ACTIVE lifecycle must issue a combat session")
        lifecycle = None
        if self._session_key != session_from_tracker:
            self._reset_lifecycle(board.board_instance, match_id, session_from_tracker)
            lifecycle = "board_found"
        session_key = self._session_key
        if session_key is None:
            raise AssertionError("combat session must be initialized")
        self._refresh_local_actor_number(
            match_service,
            action_before.local_username,
        )
        previous_memory_fusion = self._last_memory_fusion_state
        self._last_memory_fusion_state = memory_fusion
        fusion_just_succeeded = bool(
            memory_fusion is not None
            and memory_fusion.used_successfully
            and (
                previous_memory_fusion is None
                or not previous_memory_fusion.used_successfully
            )
        )
        if fusion_just_succeeded:
            # Board.RemoveFusionCard can change strip cardinality and may
            # rebuild neighbouring wrappers. Keep still-valid ordinary CardUI
            # addresses for the immediate same-turn SWAP, but reopen bounded
            # owner discovery if validation proves any address disappeared.
            self._fusion_ui_addresses.clear()
            self._learned_regions.pop("fusion_ui", None)
            self._card_owner_anchor_scan_turn = None
            self._card_owner_anchor_scan_attempts = 0
            self._extended_card_scan_turn = None
            self._extended_card_scan_attempts = 0
        self._last_phase = GamePhase.COMBAT
        self._last_combat_lifecycle = CombatLifecycleState.ACTIVE

        try:
            self._refresh_type_info()
        except (ExternalReadError, OSError) as exc:
            self.metrics.read_errors += 1
            return ProviderPoll(
                None,
                False,
                f"type_info_read_error:{exc}",
                lifecycle,
                session_key=session_key,
            )
        opening_snapshot_available = bool(
            self._opening_snapshot is not None
            and self._opening_snapshot.match_id == match_id
        )
        match_start_opening_pending = _match_start_opening_has_priority(
            opening_snapshot_available=opening_snapshot_available,
            turn=int(turn),
            local_move_sequence=action_before.local_move_sequence,
            last_move_sequence=action_before.last_move_sequence,
        )
        type_info_blocker = _combat_type_info_blocker(
            batch_class=self._batch_class,
            board_ws_class=self._board_ws_class,
            opening_snapshot_available=opening_snapshot_available,
            native_opening_fallback_available=bool(
                match_start_opening_pending and self._dot_class is not None
            ),
        )
        if type_info_blocker is not None:
            self._gate.observe(("type_info_unavailable",), False)
            return ProviderPoll(
                None,
                False,
                type_info_blocker,
                lifecycle,
                session_key=session_key,
            )

        try:
            array_before = observe_rectangular_reference_array(
                self.target.memory, board.all_dots, (8, 8)
            )
        except (ExternalReadError, OSError, LayoutValidationError):
            array_before = None

        is_local_turn_hint = action_before.is_local_turn(current_turn_player)
        opening_board_action_priority = _opening_board_action_has_priority(
            is_local_turn=is_local_turn_hint,
            turn=turn,
            local_move_sequence=action_before.local_move_sequence,
            last_move_sequence=action_before.last_move_sequence,
        )

        # Redux 1.7.4 proves both lists are owned directly by the current
        # Board. Read them before any optional UI discovery. Besides giving us
        # the exact strip cardinality/order, selectedCards tells us whether an
        # ordinary Attack card can exist at all. CardData itself is immutable
        # within this combat and is decoded once into the session cache.
        selected_card_data_hint: tuple[int, ...] = ()
        cards_in_hand_hint: tuple[int, ...] = ()
        selected_cards_hint: tuple[CardDataState, ...] | None = None
        if not opening_board_action_priority:
            try:
                selected_card_data_hint = read_selected_card_data_addresses(
                    self.target.memory,
                    board.board_instance,
                )
                selected_cards_hint = tuple(
                    self._card_data_cache.get(address)
                    or read_card_data(self.target.memory, address)
                    for address in selected_card_data_hint
                )
                self._card_data_cache.update(
                    (card.address, card) for card in selected_cards_hint
                )
                cards_in_hand_hint = read_cards_in_hand_anchors(
                    self.target.memory,
                    board.board_instance,
                )
            except (ExternalReadError, OSError, LayoutValidationError, ValueError):
                # These lists are an optimization/ownership hint. Their
                # failure cannot authorize a card and cannot veto authoritative
                # board DTO publication; bounded fallback remains available.
                selected_card_data_hint = ()
                cards_in_hand_hint = ()
                selected_cards_hint = None

        attack_card_ui_discovery_expected = _attack_card_ui_discovery_expected(
            selected_cards_hint,
            preentry_attack_card_count=self._preentry_attack_card_count,
            preentry_sources_agree=self._preentry_card_sources_agree,
        )
        self._last_attack_card_ui_discovery_expected = (
            attack_card_ui_discovery_expected
        )
        self._last_selected_card_count = (
            len(selected_card_data_hint)
            if selected_cards_hint is not None
            else None
        )
        self._last_cards_in_hand_count = (
            len(cards_in_hand_hint)
            if selected_cards_hint is not None
            else None
        )

        # The current BoardWsApplier is a validated, Board/match-owned direct
        # anchor. Once learned, poll it without a heap scan so the short-lived
        # PendingCombat/queue references are sampled at the configured 0.15 s
        # rate. Phase 2B.5 runtime evidence showed 2.1--2.5 s telemetry scans
        # consistently missed every transient owner in three full lifecycles.
        scan_matches: dict[str, tuple[int, ...]] = {
            "board_ws": tuple(self._board_ws_addresses),
            "board": (),
            "card_ui": tuple(self._card_addresses),
            "fusion_ui": tuple(self._fusion_ui_addresses),
        }
        needs_owner_scan = not self._board_ws_addresses
        participants_hint = self._participants(board.active)
        try:
            optional_scan_timer = self._read_turn_timer(match_service)
        except (ExternalReadError, OSError, LayoutValidationError) as exc:
            self.metrics.read_errors += 1
            return ProviderPoll(
                None,
                False,
                f"turn_timer_read_error:{exc}",
                lifecycle,
                session_key=session_key,
            )
        # ``opening_board_action_priority`` below keeps every optional card
        # discovery path out of the mandatory first-turn deadline. Cached
        # candidates remain usable; owner-anchored discovery begins on the
        # following boss turn.
        fusion_ui_discovery_expected = _fusion_ui_discovery_expected(
            memory_fusion
        )
        if selected_cards_hint is not None:
            expected_without_fusion = len(selected_card_data_hint)
            if len(cards_in_hand_hint) == expected_without_fusion:
                fusion_ui_discovery_expected = False
            elif len(cards_in_hand_hint) != expected_without_fusion + 1:
                # An in-flight/variant strip is not strong enough to override
                # MatchService identity. Exact UI validation still fails
                # closed if the current Fusion object is absent.
                fusion_ui_discovery_expected = _fusion_ui_discovery_expected(
                    memory_fusion
                )
        fusion_expected = fusion_ui_discovery_expected
        runtime_pet_skill_data_hint = (
            int(memory_fusion.skill_card)
            if memory_fusion is not None
            and memory_fusion.skill_card is not None
            and is_canonical_user_pointer(int(memory_fusion.skill_card))
            else None
        )
        pet_skill_ui_discovery_expected = _pet_skill_ui_discovery_expected(
            memory_fusion
        )
        # AddFusionSkillCard allocates a NEW CardUI. Its managed wrapper need
        # not share an allocation with Board or the owned GameObject. Follow
        # the verified native component/handle chain instead of spending or
        # exhausting the ordinary-card heap scan budget after evolution.
        native_hand: NativeCardHand | None = None
        native_candidates: tuple[MemoryCardState, ...] = ()
        native_fusion_slot: int | None = None
        native_hand_discovery_expected = bool(
            pet_skill_ui_discovery_expected or fusion_ui_discovery_expected
        )
        if pet_skill_ui_discovery_expected and board.is_using_legend_card:
            self._native_card_reason = "suspended_during_skill_execution"
        if (native_hand_discovery_expected and not opening_board_action_priority
                and not board.is_using_legend_card
                and self._card_ui_class is not None and board.active is not None):
            try:
                if self._native_card_reader is None:
                    self._native_card_reader = NativeCardUiReader(
                        self.target.memory, self.target.resolver.game_assembly_base
                    )
                native_hand = self._native_card_reader.read_hand(
                    board.board_instance, int(self._card_ui_class)
                )
                native_candidates = validate_combat_card_hits(
                    self.target.memory, native_hand.card_ui_addresses,
                    expected_class=int(self._card_ui_class),
                    expected_board=board.board_instance, expected_active=board.active,
                    card_data_cache=self._card_data_cache,
                )
                for candidate in native_candidates:
                    entry = native_hand.entry_for_card(candidate.address)
                    self._native_card_reader.validate_button_owner(
                        candidate.address, candidate.button, entry
                    )
                if fusion_ui_discovery_expected and self._fusion_ui_class is not None:
                    expected_fusion_pet_ids = _expected_fusion_ui_pet_ids(
                        memory_fusion
                    )
                    native_fusion_ui, native_fusion_slot = (
                        _resolve_native_fusion_control(
                            self.target.memory,
                            self._native_card_reader,
                            native_hand,
                            expected_class=int(self._fusion_ui_class),
                            expected_bound_pet_ids=expected_fusion_pet_ids,
                        )
                    )
                    if native_fusion_ui is not None:
                        self._fusion_ui_addresses = {native_fusion_ui.address}
                self._card_addresses = {card.address for card in native_candidates}
                self._native_card_reason = (
                    "current_hand_card_and_fusion_components_validated"
                    if native_fusion_slot is not None
                    else "current_hand_components_handles_validated"
                )
            except (ExternalReadError, OSError, LayoutValidationError, ValueError) as exc:
                native_hand = None
                native_candidates = ()
                self._native_card_reason = str(exc)
        cached_pet_skill_cards = tuple(
            card
            for card in self._last_pet_skill_cards
            if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
            and card.button_address is not None
            and (
                runtime_pet_skill_data_hint is None
                or card.data_address == runtime_pet_skill_data_hint
            )
        )
        pet_skill_ui_resolved = len(cached_pet_skill_cards) == 1
        pet_skill_data_hint = (
            runtime_pet_skill_data_hint
            if runtime_pet_skill_data_hint is not None
            else cached_pet_skill_cards[0].data_address
            if pet_skill_ui_resolved
            else None
        )
        direct_card_layout = RuntimeCardStripLayout(
            False,
            0,
            (),
            None,
            "direct_board_card_lists_unavailable",
        )
        if selected_cards_hint is not None and not (
            pet_skill_ui_discovery_expected and pet_skill_data_hint is None
        ):
            direct_card_layout = resolve_runtime_card_strip(
                selected_card_data_addresses=selected_card_data_hint,
                rendered_card_data_addresses=(),
                cards_in_hand_count=len(cards_in_hand_hint),
                fusion_expected=fusion_expected,
                fusion_skill_card_data_address=(
                    pet_skill_data_hint
                    if pet_skill_ui_discovery_expected and fusion_expected
                    else None
                ),
            )
        direct_card_actions_authorized = direct_card_layout.resolved
        optional_card_action_expected = bool(
            not direct_card_actions_authorized
            and (
                (
                    self._card_ui_class is not None
                    and attack_card_ui_discovery_expected
                )
                or pet_skill_ui_discovery_expected
                or fusion_ui_discovery_expected
            )
        )
        opponent_ui_warmup = _opponent_ui_warmup_required(
            completed=self._session_ui_warmup_completed,
            opening_board_action_priority=opening_board_action_priority,
            is_local_turn=is_local_turn_hint,
            turn=int(turn),
            optional_card_action_expected=optional_card_action_expected,
        )
        if opponent_ui_warmup:
            # Latch before discovery so an unreadable allocation cannot cause
            # an unbounded retry loop on every poll of the same boss turn.
            # The actual discovery below starts from Board.cardsInHand; it no
            # longer performs the former ~1 GiB process-wide UI warm-up.
            self._session_ui_warmup_completed = True
        fusion_scan_turns = tuple(
            value
            for value in (
                self._fusion_owner_anchor_scan_turn,
                self._extended_fusion_scan_turn,
            )
            if value is not None
        )
        fusion_discovery_relevant = bool(
            not opening_board_action_priority
            and not direct_card_actions_authorized
            and self._fusion_ui_class is not None
            and not self._fusion_ui_addresses
            and _extended_fusion_scan_relevant(
                memory_fusion,
                participants_hint,
                is_local_turn=is_local_turn_hint,
                turn=turn,
                last_scanned_turn=(max(fusion_scan_turns) if fusion_scan_turns else None),
                turn_time_remaining_seconds=(
                    optional_scan_timer.remaining_seconds
                ),
            )
        )
        # Cpp2IL proves that FusionCardUI.Spawn returns a GameObject which
        # Board.LoadSelectedCards adds to Board.cardsInHand. Search the small
        # allocation regions selected by those current GameObject references
        # before falling back to the rotating 8--16 MiB heap band. A candidate
        # is still unusable until exact FusionCardUI/native/Button validation.
        needs_fusion_owner_anchor_scan = fusion_discovery_relevant
        needs_extended_fusion_ui_scan = bool(
            fusion_discovery_relevant
            and self.config.extended_fusion_ui_region_mib is not None
        )
        needs_extended_card_ui_scan = bool(
            not pet_skill_ui_discovery_expected
            and
            not opening_board_action_priority
            and not direct_card_actions_authorized
            and self.config.extended_card_ui_region_mib is not None
            and self._card_ui_class is not None
            and (
                (
                    attack_card_ui_discovery_expected
                    and not any(card.is_attack for card in self._last_cards)
                )
                or (
                    pet_skill_ui_discovery_expected
                    and not pet_skill_ui_resolved
                )
            )
            and _extended_card_scan_relevant(
                participants_hint,
                is_local_turn=is_local_turn_hint,
                turn=turn,
                last_scanned_turn=self._extended_card_scan_turn,
                attempts=self._extended_card_scan_attempts,
                turn_time_remaining_seconds=optional_scan_timer.remaining_seconds,
            )
        )
        post_fusion_skill_discovery_needed = bool(
            pet_skill_ui_discovery_expected
            and not pet_skill_ui_resolved
            and self._card_owner_anchor_scan_attempts < 3
        )
        needs_card_owner_anchor_scan = bool(
            not pet_skill_ui_discovery_expected
            and
            not opening_board_action_priority
            and not direct_card_actions_authorized
            and self._card_ui_class is not None
            and board.active is not None
            and (
                (
                    attack_card_ui_discovery_expected
                    and not any(card.is_attack for card in self._last_cards)
                )
                or (
                    pet_skill_ui_discovery_expected
                    and not pet_skill_ui_resolved
                )
            )
            and (
                post_fusion_skill_discovery_needed
                or _extended_card_scan_relevant(
                    participants_hint,
                    is_local_turn=is_local_turn_hint,
                    turn=turn,
                    last_scanned_turn=self._card_owner_anchor_scan_turn,
                    attempts=self._card_owner_anchor_scan_attempts,
                    turn_time_remaining_seconds=optional_scan_timer.remaining_seconds,
                    max_attempts=3,
                )
            )
        )
        if needs_owner_scan:
            try:
                needles = {"board_ws": int(self._board_ws_class)}
                scan = self._scan(
                    needles,
                    force_full=self._force_full_scan,
                )
                self._force_full_scan = False
                for name in needles:
                    scan_matches[name] = scan.matches[name]
            except (ExternalReadError, OSError) as exc:
                self.metrics.read_errors += 1
                return ProviderPoll(
                    None,
                    False,
                    f"candidate_scan_error:{exc}",
                    lifecycle,
                    session_key=session_key,
                )
        attack_card_ui_resolved = bool(
            self._card_addresses
            and any(card.is_attack for card in self._last_cards)
        )
        fusion_ui_resolved = bool(self._fusion_ui_addresses)
        if (
            needs_extended_card_ui_scan or needs_card_owner_anchor_scan
        ) and board.active is not None:
            normal_card_candidates = validate_combat_card_hits(
                self.target.memory,
                set(scan_matches.get("card_ui", ())) | self._card_addresses,
                expected_class=self._card_ui_class,
                expected_board=board.board_instance,
                expected_active=board.active,
                card_data_cache=self._card_data_cache,
            )
            normal_cards = tuple(
                _canonical_card(card) for card in normal_card_candidates
            )
            if normal_card_candidates:
                self._card_addresses = {
                    card.address for card in normal_card_candidates
                }
            attack_card_ui_resolved = any(
                card.is_attack for card in normal_cards
            )
            normal_pet_skill_cards = tuple(
                card
                for card in normal_cards
                if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
                and card.button_address is not None
                and (
                    runtime_pet_skill_data_hint is None
                    or card.data_address == runtime_pet_skill_data_hint
                )
            )
            pet_skill_ui_resolved = len(normal_pet_skill_cards) == 1
            if pet_skill_ui_resolved:
                pet_skill_data_hint = normal_pet_skill_cards[0].data_address
            unresolved_card_target = bool(
                (
                    attack_card_ui_discovery_expected
                    and not attack_card_ui_resolved
                )
                or (
                    pet_skill_ui_discovery_expected
                    and not pet_skill_ui_resolved
                )
            )
            needs_extended_card_ui_scan &= unresolved_card_target
            needs_card_owner_anchor_scan &= unresolved_card_target
        if (
            needs_fusion_owner_anchor_scan or needs_extended_fusion_ui_scan
        ) and self._fusion_ui_class is not None:
            expected_fusion_pet_ids = _expected_fusion_ui_pet_ids(
                memory_fusion
            )
            normal_fusion_candidates = validate_fusion_card_ui_hits(
                self.target.memory,
                set(scan_matches.get("fusion_ui", ()))
                | self._fusion_ui_addresses,
                expected_class=int(self._fusion_ui_class),
                expected_bound_pet_ids=expected_fusion_pet_ids,
            )
            if len(normal_fusion_candidates) == 1:
                self._fusion_ui_addresses = {
                    normal_fusion_candidates[0].address
                }
                fusion_ui_resolved = True
                needs_fusion_owner_anchor_scan = False
                needs_extended_fusion_ui_scan = False
                self._last_fusion_owner_anchor_reason = (
                    "current_fusion_ui_resolved_by_session_warmup"
                )
        # Metadata-110 b3 proves Board.cardsInHand at +0x350. Ordinary card and
        # Fusion GameObjects can occupy different allocations, so scan their
        # exact owner envelopes separately instead of combining them into a
        # larger/incorrect region set.
        expanded_owner_allocation = False
        if needs_card_owner_anchor_scan:
            self._card_owner_anchor_scan_turn = turn
            self._card_owner_anchor_scan_attempts += 1
            self._last_card_owner_anchor_regions = ()
            self._last_card_owner_anchor_reason = None
            try:
                card_game_objects, anchor_regions, anchored = (
                    self._scan_cards_in_hand_regions(
                        board.board_instance,
                        {"card_board_owner": board.board_instance},
                        card_game_objects=(
                            cards_in_hand_hint
                            if selected_cards_hint is not None
                            else None
                        ),
                        selected_card_count=(
                            None
                            if pet_skill_ui_discovery_expected
                            else len(selected_card_data_hint)
                            if selected_cards_hint is not None
                            else None
                        ),
                    )
                )
                expanded_owner_allocation |= (
                    self._last_cards_in_hand_allocation_expanded
                )
                self._last_card_owner_anchor_regions = anchor_regions
                if not card_game_objects:
                    self._last_card_owner_anchor_reason = "cards_in_hand_empty"
                elif not anchor_regions:
                    self._last_card_owner_anchor_reason = (
                        "cards_in_hand_regions_outside_bounded_anchor_envelope"
                    )
                else:
                    if anchored is None:
                        raise AssertionError("anchor regions require a scan result")
                    anchor_bytes = sum(region.size for region in anchor_regions)
                    self.metrics.card_owner_anchor_scans += 1
                    self.metrics.card_owner_anchor_bytes += anchor_bytes
                    owner_candidates = {
                        hit - CARD_UI_BOARD_OFFSET
                        for hit in anchored.matches["card_board_owner"]
                        if hit >= CARD_UI_BOARD_OFFSET
                    }
                    scan_matches["card_ui"] = tuple(
                        sorted(
                            set(scan_matches.get("card_ui", ()))
                            | owner_candidates
                        )
                    )
                    anchored_cards = validate_combat_card_hits(
                        self.target.memory,
                        owner_candidates,
                        expected_class=self._card_ui_class,
                        expected_board=board.board_instance,
                        expected_active=board.active,
                        card_data_cache=self._card_data_cache,
                    )
                    if anchored_cards:
                        self._card_addresses = {
                            card.address for card in anchored_cards
                        }
                    if any(card.is_attack_card for card in anchored_cards):
                        attack_card_ui_resolved = True
                    anchored_pet_skill_cards = tuple(
                        card
                        for card in anchored_cards
                        if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
                        and (
                            runtime_pet_skill_data_hint is None
                            or card.card_data == runtime_pet_skill_data_hint
                        )
                    )
                    pet_skill_ui_resolved = len(anchored_pet_skill_cards) == 1
                    if pet_skill_ui_resolved:
                        pet_skill_data_hint = anchored_pet_skill_cards[0].card_data
                    unresolved_card_target = bool(
                        (
                            attack_card_ui_discovery_expected
                            and not attack_card_ui_resolved
                        )
                        or (
                            pet_skill_ui_discovery_expected
                            and not pet_skill_ui_resolved
                        )
                    )
                    if not unresolved_card_target:
                        needs_extended_card_ui_scan = False
                        self._last_card_owner_anchor_reason = "current_card_targets_resolved"
                    elif pet_skill_ui_discovery_expected and not pet_skill_ui_resolved:
                        self._last_card_owner_anchor_reason = (
                            "current_pet_skill_card_not_resolved"
                        )
                    else:
                        self._last_card_owner_anchor_reason = (
                            "no_current_attack_card_in_anchored_regions"
                        )
            except (
                ExternalReadError,
                OSError,
                LayoutValidationError,
                ValueError,
            ) as exc:
                self._last_card_owner_anchor_reason = f"anchor_read_error:{exc}"

        if needs_fusion_owner_anchor_scan:
            self._fusion_owner_anchor_scan_turn = turn
            self._last_fusion_owner_anchor_regions = ()
            self._last_fusion_owner_anchor_reason = None
            try:
                card_game_objects, anchor_regions, anchored = (
                    self._scan_cards_in_hand_regions(
                        board.board_instance,
                        {"fusion_ui": int(self._fusion_ui_class)},
                        card_game_objects=(
                            cards_in_hand_hint
                            if selected_cards_hint is not None
                            else None
                        ),
                        selected_card_count=(
                            len(selected_card_data_hint)
                            if selected_cards_hint is not None
                            else None
                        ),
                    )
                )
                expanded_owner_allocation |= (
                    self._last_cards_in_hand_allocation_expanded
                )
                self._last_fusion_owner_anchor_regions = anchor_regions
                if not card_game_objects:
                    self._last_fusion_owner_anchor_reason = "cards_in_hand_empty"
                elif not anchor_regions:
                    self._last_fusion_owner_anchor_reason = (
                        "cards_in_hand_regions_outside_bounded_anchor_envelope"
                    )
                else:
                    if anchored is None:
                        raise AssertionError("anchor regions require a scan result")
                    anchor_bytes = sum(region.size for region in anchor_regions)
                    self.metrics.fusion_owner_anchor_scans += 1
                    self.metrics.fusion_owner_anchor_bytes += anchor_bytes
                    anchored_fusion = validate_fusion_card_ui_hits(
                        self.target.memory,
                        anchored.matches["fusion_ui"],
                        expected_class=int(self._fusion_ui_class),
                        expected_bound_pet_ids=expected_fusion_pet_ids,
                    )
                    fusion_addresses = {
                        candidate.address for candidate in anchored_fusion
                    }
                    scan_matches["fusion_ui"] = tuple(
                        sorted(
                            set(scan_matches.get("fusion_ui", ()))
                            | fusion_addresses
                        )
                    )
                    if len(anchored_fusion) == 1:
                        self._fusion_ui_addresses = fusion_addresses
                        fusion_ui_resolved = True
                        needs_extended_fusion_ui_scan = False
                        self._last_fusion_owner_anchor_reason = (
                            "current_fusion_ui_resolved"
                        )
                    elif anchored_fusion:
                        self._last_fusion_owner_anchor_reason = (
                            f"ambiguous_fusion_ui_candidates:{len(anchored_fusion)}"
                        )
                    else:
                        self._last_fusion_owner_anchor_reason = (
                            "no_fusion_ui_in_anchored_regions"
                        )
            except (
                ExternalReadError,
                OSError,
                LayoutValidationError,
                ValueError,
            ) as exc:
                self._last_fusion_owner_anchor_reason = f"anchor_read_error:{exc}"
        self._last_cards_in_hand_allocation_expanded = expanded_owner_allocation

        # If the exact cardsInHand allocation did not contain the component,
        # rotate over only a small <=8 MiB normal-region window. This replaces
        # the old first-opponent-turn full heap scan. The 8--16 MiB fallback
        # below remains the final bounded compatibility path.
        needs_bounded_card_ui_scan = bool(
            needs_card_owner_anchor_scan
            and (
                (attack_card_ui_discovery_expected and not attack_card_ui_resolved)
                or (pet_skill_ui_discovery_expected and not pet_skill_ui_resolved)
            )
            and self._card_ui_class is not None
        )
        needs_bounded_fusion_ui_scan = bool(
            needs_fusion_owner_anchor_scan
            and not fusion_ui_resolved
            and self._fusion_ui_class is not None
        )
        if needs_bounded_card_ui_scan or needs_bounded_fusion_ui_scan:
            try:
                bounded_needles: dict[str, int] = {}
                if needs_bounded_card_ui_scan:
                    bounded_needles["card_ui"] = int(self._card_ui_class)
                if needs_bounded_fusion_ui_scan:
                    bounded_needles["fusion_ui"] = int(self._fusion_ui_class)
                bounded_ui = self._scan(
                    bounded_needles,
                    bounded_fallback=True,
                )
                for name in bounded_needles:
                    scan_matches[name] = tuple(
                        sorted(
                            set(scan_matches.get(name, ()))
                            | set(bounded_ui.matches.get(name, ()))
                        )
                    )
                if needs_bounded_card_ui_scan and board.active is not None:
                    bounded_cards = validate_combat_card_hits(
                        self.target.memory,
                        scan_matches["card_ui"],
                        expected_class=int(self._card_ui_class),
                        expected_board=board.board_instance,
                        expected_active=board.active,
                        card_data_cache=self._card_data_cache,
                    )
                    if bounded_cards:
                        self._card_addresses = {
                            card.address for card in bounded_cards
                        }
                    if any(card.is_attack_card for card in bounded_cards):
                        attack_card_ui_resolved = True
                    bounded_pet_skill_cards = tuple(
                        card
                        for card in bounded_cards
                        if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
                        and (
                            runtime_pet_skill_data_hint is None
                            or card.card_data == runtime_pet_skill_data_hint
                        )
                    )
                    pet_skill_ui_resolved = len(bounded_pet_skill_cards) == 1
                    if pet_skill_ui_resolved:
                        pet_skill_data_hint = bounded_pet_skill_cards[0].card_data
                    if not (
                        (attack_card_ui_discovery_expected and not attack_card_ui_resolved)
                        or (pet_skill_ui_discovery_expected and not pet_skill_ui_resolved)
                    ):
                        needs_extended_card_ui_scan = False
                        self._last_card_owner_anchor_reason = (
                            "current_card_targets_resolved_by_bounded_fallback"
                        )
                if needs_bounded_fusion_ui_scan:
                    bounded_fusion = validate_fusion_card_ui_hits(
                        self.target.memory,
                        scan_matches["fusion_ui"],
                        expected_class=int(self._fusion_ui_class),
                        expected_bound_pet_ids=expected_fusion_pet_ids,
                    )
                    if len(bounded_fusion) == 1:
                        self._fusion_ui_addresses = {
                            bounded_fusion[0].address
                        }
                        fusion_ui_resolved = True
                        needs_extended_fusion_ui_scan = False
                        self._last_fusion_owner_anchor_reason = (
                            "current_fusion_ui_resolved_by_bounded_fallback"
                        )
            except (ExternalReadError, OSError) as exc:
                # Optional card discovery remains fail closed and cannot block
                # an otherwise valid board publication.
                self.metrics.read_errors += 1
                if needs_bounded_card_ui_scan:
                    self._last_card_owner_anchor_reason = (
                        f"bounded_fallback_read_error:{exc}"
                    )
                if needs_bounded_fusion_ui_scan:
                    self._last_fusion_owner_anchor_reason = (
                        f"bounded_fallback_read_error:{exc}"
                    )
        if needs_extended_fusion_ui_scan:
            # Record before scanning so a partially unreadable region cannot
            # produce an unbounded retry loop during the same 14-second turn.
            self._extended_fusion_scan_turn = turn
            try:
                extended_scan = self._scan_extended_fusion_ui()
                scan_matches["fusion_ui"] = tuple(
                    sorted(
                        set(scan_matches.get("fusion_ui", ()))
                        | set(extended_scan.matches.get("fusion_ui", ()))
                    )
                )
            except (ExternalReadError, OSError) as exc:
                self.metrics.read_errors += 1
                return ProviderPoll(
                    None,
                    False,
                    f"extended_fusion_ui_scan_error:{exc}",
                    lifecycle,
                    session_key=session_key,
                )
        if needs_extended_card_ui_scan:
            # Record before scanning so an unreadable region cannot create an
            # unbounded retry loop in the same 14-second turn.
            self._extended_card_scan_turn = turn
            self._extended_card_scan_attempts += 1
            try:
                extended_card_scan = self._scan_extended_card_ui()
                scan_matches["card_ui"] = tuple(
                    sorted(
                        set(scan_matches.get("card_ui", ()))
                        | set(extended_card_scan.matches.get("card_ui", ()))
                    )
                )
            except (ExternalReadError, OSError) as exc:
                self.metrics.read_errors += 1
                return ProviderPoll(
                    None,
                    False,
                    f"extended_card_ui_scan_error:{exc}",
                    lifecycle,
                    session_key=session_key,
                )

        rejection_details: list[str] = []
        active_pending: set[tuple[int, int, str]] = set()
        if pending is not None:
            if self._batch_class is None:
                self._gate.observe(("batch_type_info_unavailable",), False)
                return ProviderPoll(
                    None,
                    False,
                    "combat_batch_type_info_not_initialized",
                    lifecycle,
                    session_key=session_key,
                )
            try:
                candidate = read_combat_batch(
                    self.target.memory, pending, expected_class=int(self._batch_class)
                )
                reasons = dto_rejection_reasons(candidate.cells)
                if reasons:
                    rejection_details.extend(
                        f"PendingCombat:{reason}" for reason in reasons
                    )
                else:
                    active_pending.add(
                        self._register(candidate, "MatchService.PendingCombat")
                    )
            except (ExternalReadError, OSError, LayoutValidationError) as exc:
                rejection_details.append(f"PendingCombat:layout:{exc}")

        valid_owners: list[tuple[BoardWsObservation, QueueObservation]] = []
        queue_active: set[tuple[int, int, str]] = set()
        owner_addresses = set(scan_matches["board_ws"]) | self._board_ws_addresses
        refreshed_owner_addresses: set[int] = set()
        cached_owner_addresses = set(self._board_ws_addresses)
        for address in owner_addresses:
            try:
                owner = read_board_ws_candidate(
                    self.target.memory,
                    address,
                    expected_class=int(self._board_ws_class),
                    expected_board=board.board_instance,
                )
                if owner.bootstrapped_match_id != match_id:
                    continue
                queue = read_pending_queue(self.target.memory, owner.queue)
                refreshed_owner_addresses.add(address)
                self._board_ws_address_misses[address] = 0
                valid_owners.append((owner, queue))
                for batch_address in queue.batch_addresses:
                    try:
                        candidate = read_combat_batch(
                            self.target.memory,
                            batch_address,
                            expected_class=int(self._batch_class),
                        )
                        reasons = dto_rejection_reasons(candidate.cells)
                        if reasons:
                            rejection_details.extend(
                                f"pendingQueue:{reason}" for reason in reasons
                            )
                            continue
                        queue_active.add(
                            self._register(
                                candidate, "BoardWsApplier._pendingBatches"
                            )
                        )
                    except (ExternalReadError, OSError, LayoutValidationError) as exc:
                        rejection_details.append(f"pendingQueue:layout:{exc}")
            except (ExternalReadError, OSError, LayoutValidationError):
                continue
        retained_owner_addresses: set[int] = set()
        for address in cached_owner_addresses - refreshed_owner_addresses:
            misses = self._board_ws_address_misses.get(address, 0) + 1
            self._board_ws_address_misses[address] = misses
            if misses <= OWNER_ADDRESS_MISS_GRACE_POLLS:
                retained_owner_addresses.add(address)
            else:
                self._board_ws_address_misses.pop(address, None)
        self._board_ws_addresses = (
            refreshed_owner_addresses | retained_owner_addresses
        )
        self._retain_validated_learned_regions(
            "board_ws", self._board_ws_addresses
        )
        if len(valid_owners) > 1:
            rejection_details.append(
                f"ambiguous_board_ws_owners:{len(valid_owners)}"
            )

        try:
            acked: AckedSequenceSnapshot = read_acked_sequences(
                self.target.memory, int(match_service)
            )
            self.metrics.ack_reads += 1
            self.metrics.highest_acked_sequence = acked.highest
        except (ExternalReadError, OSError, LayoutValidationError, TypeError) as exc:
            self.metrics.read_errors += 1
            self._gate.observe(("ack_read_error",), False)
            return ProviderPoll(
                None,
                False,
                f"acked_sequence_read_error:{exc}",
                lifecycle,
                session_key=session_key,
            )

        ack_values = set(acked.sequences)
        current_session_strong = {
            identity
            for identity in self._owner_attested | self._transport_attested
            if identity in self._tracked and identity[1] in ack_values
        }
        recovery_baseline = (
            self._recovery_ack_baseline_highest
            if self._recovery_ack_epoch_session == session_key
            else None
        )
        (
            effective_acked_highest,
            recovery_ack_isolated,
            recovery_ack_unsafe_reason,
        ) = _recovered_ack_epoch_view(
            raw_highest=acked.highest,
            stale_baseline_highest=recovery_baseline,
            current_session_sequences={
                identity[1] for identity in current_session_strong
            },
        )
        self._recovery_ack_effective_highest = effective_acked_highest
        self._recovery_ack_isolated = recovery_ack_isolated
        self._recovery_ack_unsafe_reason = recovery_ack_unsafe_reason
        if (
            recovery_baseline is not None
            and not recovery_ack_isolated
            and recovery_ack_unsafe_reason is None
        ):
            # The game finally exposed a clean/new ACK epoch. Normal provider
            # semantics take over permanently for the remainder of this match.
            self._recovery_ack_epoch_session = None
            self._recovery_ack_baseline_highest = None
            self._recovery_ack_baseline_local_sequence = None
        if recovery_ack_unsafe_reason is not None:
            self.metrics.unstable_skips += 1
            self._gate.observe((recovery_ack_unsafe_reason,), False)
            return ProviderPoll(
                None,
                False,
                recovery_ack_unsafe_reason,
                lifecycle,
                session_key=session_key,
            )

        non_board_fusion_poll = self._publish_non_board_fusion_transition(
            acked_highest=effective_acked_highest,
            board=board,
            match_service=int(match_service),
            match_id=match_id,
            turn=int(turn),
            current_turn_player=current_turn_player,
            pending=pending,
            memory_fusion=memory_fusion,
            action_before=action_before,
            array_before=array_before,
            lifecycle=lifecycle,
            lifecycle_observation=lifecycle_observation,
            session_key=session_key,
        )
        if non_board_fusion_poll is not None:
            return non_board_fusion_poll
        for identity in self._transport_attested | self._runtime_heap_attested:
            if (
                identity in self._tracked
                and identity[1] in ack_values
                and _batch_has_current_session_witness(
                    identity,
                    runtime_heap_attested=self._runtime_heap_attested,
                    current_session_strong=current_session_strong,
                )
            ):
                self._ack_attested.add(identity)
                if identity in self._transport_attested:
                    source = _acknowledged_transport_source(
                        self._sources.get(identity, set())
                    )
                else:
                    source = (
                        "RuntimeSequenceMonitor.WsCombatBatch+CurrentSessionWitness+"
                        "MatchService._ackedSeqs"
                    )
                self._sources.setdefault(identity, set()).add(source)
        self._ack_attested.update(
            _owner_batches_confirmed_by_ack(
                self._tracked,
                self._owner_attested,
                ack_values,
            )
        )
        native_board_generation = (
            int(turn),
            int(action_before.local_move_sequence),
        )
        if self.config.active_combat_start and not recovery_ack_isolated:
            # A sparse-ops response may have no full transport DTO. Retain the
            # already validated native board as a current-session witness for
            # the second stability sample. Otherwise the stricter mid-combat
            # intersection forgets it on every poll and waits forever for a DTO.
            # Session cleanup clears these caches; a new turn/move generation
            # or missing ACK cannot inherit this witness. Recovery ACK epoch
            # selection above deliberately keeps its independent transport rule.
            current_session_strong.update(
                identity
                for identity in self._live_board_attested
                if identity in self._tracked
                and identity[1] in ack_values
                and self._live_board_generations.get(identity)
                == native_board_generation
            )
        native_opening_identity: tuple[int, int, str] | None = None
        native_opening_authoritative = False
        pristine_native_opening_ready = (
            _pristine_native_opening_generation_allowed(
                match_start_opening_pending=match_start_opening_pending,
                effective_acked_highest=effective_acked_highest,
                is_local_turn=is_local_turn_hint,
                turn=int(turn),
                local_move_sequence=action_before.local_move_sequence,
                last_move_sequence=action_before.last_move_sequence,
            )
        )
        if effective_acked_highest is not None or pristine_native_opening_ready:
            have_highest = bool(
                effective_acked_highest is not None
                and any(
                    identity[1] == effective_acked_highest
                    and (
                        not recovery_ack_isolated
                        or identity in current_session_strong
                    )
                    and _attested_board_is_current_for_generation(
                        identity,
                        live_board_attested=self._live_board_attested,
                        live_board_generations=self._live_board_generations,
                        current_generation=native_board_generation,
                    )
                    for identity in self._ack_attested
                )
            )
            # The supported build acknowledges every rendered combat response, including
            # responses whose payload contains only incremental ``ops`` and no
            # replacement 8x8 board DTO.  Therefore the largest durable ACK is
            # a presentation watermark, not proof that a same-sequence DTO
            # must exist.  When that DTO is absent, reconstruct the current
            # settled board through the exact Board.allDots ownership chain.
            # This path is bounded to 64 current GameObjects and performs no
            # heap scan or engine call.
            native_dot_ready = bool(
                (
                    not have_highest
                    or self._last_native_board_generation
                    != native_board_generation
                )
                and not recovery_ack_isolated
                and (
                    not opening_board_action_priority
                    or match_start_opening_pending
                )
                and self._dot_class is not None
                and array_before is not None
                and array_before.layout_verified
                and len(array_before.elements) == 64
                and len(valid_owners) == 1
                and not valid_owners[0][0].render_running
                and valid_owners[0][1].size == 0
                and pending is None
                and action_before.in_flight_batches == 0
                and board.is_board_ready
                and not board.is_cascade_running
                and not board.is_processing_ui
            )
            if native_dot_ready:
                self.metrics.native_dot_board_reads += 1
                native_dot_started = time.perf_counter()
                try:
                    if self._native_card_reader is None:
                        self._native_card_reader = NativeCardUiReader(
                            self.target.memory,
                            self.target.resolver.game_assembly_base,
                        )
                    native_board = self._native_card_reader.read_dot_board(
                        board.board_instance,
                        tuple(int(value) for value in array_before.elements),
                        int(self._dot_class),
                        valid_owners[0][0].prefab_by_tag,
                    )
                    native_rejections = dto_rejection_reasons(native_board.cells)
                    if native_rejections:
                        raise LayoutValidationError(
                            "native Dot board rejected: "
                            + "; ".join(native_rejections)
                        )
                    # ACK must remain byte-for-byte stable across the complete
                    # 64-Dot ownership walk. Otherwise the sampled board may
                    # straddle a newly rendered response.
                    acked_after_native = read_acked_sequences(
                        self.target.memory, int(match_service)
                    )
                    self.metrics.ack_reads += 1
                    if acked_after_native != acked:
                        raise LayoutValidationError(
                            "ACK set changed during native Dot board read"
                        )
                    native_opening_authoritative = bool(
                        pristine_native_opening_ready
                        and effective_acked_highest is None
                        and acked_after_native.highest is None
                    )
                    if native_opening_authoritative:
                        native_sequence = 0
                    elif effective_acked_highest is not None:
                        native_sequence = int(effective_acked_highest)
                    else:  # pragma: no cover - narrowed by the predicates
                        raise LayoutValidationError(
                            "native board has neither opening nor ACK authority"
                        )
                    native_source = (
                        PRISTINE_NATIVE_OPENING_BOARD_SOURCE
                        if native_opening_authoritative
                        else ACK_ATTESTED_LIVE_BOARD_SOURCE
                    )
                    live_batch = CombatBatchSnapshot(
                        board.all_dots,
                        native_sequence,
                        board.all_dots,
                        native_board.cells,
                    )
                    live_identity = self._register(
                        live_batch,
                        native_source,
                    )
                    # A stable ACK is a presentation watermark.  Once the
                    # game-owned turn/move generation advances, an older live
                    # reconstruction at that same watermark is no longer a
                    # current board witness and must not win selection again.
                    superseded_live = {
                        identity
                        for identity in self._live_board_attested
                        if identity != live_identity
                        and (
                            identity[1] == effective_acked_highest
                            or (
                                native_opening_authoritative
                                and self._live_board_generations.get(identity)
                                == native_board_generation
                            )
                        )
                    }
                    self._live_board_attested.difference_update(superseded_live)
                    self._ack_attested.difference_update(superseded_live)
                    self._live_board_attested.add(live_identity)
                    self._live_board_generations[live_identity] = (
                        native_board_generation
                    )
                    self._last_native_board_generation = native_board_generation
                    if native_opening_authoritative:
                        native_opening_identity = live_identity
                    else:
                        self._ack_attested.add(live_identity)
                    current_session_strong.add(live_identity)
                    have_highest = True
                    self.metrics.native_dot_boards_accepted += 1
                    self._native_dot_reason = (
                        "pristine_opening_board_owned_and_generation_stable"
                        if native_opening_authoritative
                        else "current_settled_board_owned_and_ack_stable"
                    )
                except (
                    ExternalReadError,
                    OSError,
                    LayoutValidationError,
                    TypeError,
                    ValueError,
                ) as exc:
                    self.metrics.native_dot_board_rejections += 1
                    self._native_dot_reason = str(exc)
                    rejection_details.append(f"nativeDot:{exc}")
                finally:
                    native_dot_seconds = max(
                        0.0,
                        time.perf_counter() - native_dot_started,
                    )
                    self.metrics.native_dot_board_last_seconds = native_dot_seconds
                    self.metrics.native_dot_board_max_seconds = max(
                        self.metrics.native_dot_board_max_seconds,
                        native_dot_seconds,
                    )
            elif not have_highest:
                self._native_dot_reason = "presentation_not_ready_for_native_board"

            if match_start_opening_pending and not have_highest:
                # MATCH_START remains preferred, but its Newtonsoft wrapper is
                # short-lived and is not guaranteed to survive until the Board
                # session binds.  Give the external transport sampler another
                # prompt poll without entering any broad ACK heap scan.  The
                # only alternative accepted above is the bounded, current
                # Board.allDots ownership walk under an unchanged ACK set.
                self.metrics.unstable_skips += 1
                self._gate.observe(
                    ("await_match_start_or_native_opening", session_key), False
                )
                return ProviderPoll(
                    None,
                    False,
                    "awaiting_match_start_opening_dto",
                    lifecycle,
                    session_key=session_key,
                    combat_lifecycle=lifecycle_observation,
                )

            if not have_highest and self._batch_class is None:
                self._gate.observe(("batch_type_info_unavailable",), False)
                return ProviderPoll(
                    None,
                    False,
                    "combat_batch_type_info_not_initialized",
                    lifecycle,
                    session_key=session_key,
                )
            (
                self._direct_owner_grace_seq,
                self._direct_owner_grace_polls,
                defer_heap_scan,
            ) = _next_direct_owner_grace(
                acked_highest=effective_acked_highest,
                have_highest=have_highest,
                valid_owner_count=len(valid_owners),
                previous_sequence=self._direct_owner_grace_seq,
                previous_polls=self._direct_owner_grace_polls,
            )
            if defer_heap_scan:
                self.metrics.unstable_skips += 1
                self._gate.observe(
                    ("await_direct_owner_batch", effective_acked_highest), False
                )
                return ProviderPoll(
                    None,
                    False,
                    "awaiting_direct_owner_batch_capture",
                    lifecycle,
                    session_key=session_key,
                )
            if not have_highest:
                if not self.config.allow_ack_heap_scan:
                    self.metrics.unstable_skips += 1
                    self._gate.observe(
                        ("await_transport_board", effective_acked_highest), False
                    )
                    return ProviderPoll(
                        None,
                        False,
                        "awaiting_transport_board_capture",
                        lifecycle,
                        session_key=session_key,
                    )
                force_batch_full = (
                    self._batch_scan_miss_seq == effective_acked_highest
                )
                try:
                    batch_scan = self._scan_ack_heap(
                        force_full=force_batch_full,
                    )
                    self.metrics.ack_batch_scans += 1
                    prior_scan_was_full = self._last_scan_was_full
                    prior_scan_used_fallback = (
                        self._last_ack_heap_fallback_bounded
                    )
                    batch_hits = set(batch_scan.matches["batch"])
                    heap_batches = validate_combat_batch_hits(
                        self.target.memory,
                        batch_hits | self._batch_addresses,
                        batch_class=int(self._batch_class),
                    )
                except (ExternalReadError, OSError) as exc:
                    self.metrics.read_errors += 1
                    return ProviderPoll(
                        None,
                        False,
                        f"acked_batch_scan_error:{exc}",
                        lifecycle,
                        session_key=session_key,
                    )
                self._batch_addresses = {
                    candidate.address
                    for candidate in heap_batches
                    if batch_identity(candidate) not in self._session_batch_baseline
                }
                for candidate in heap_batches:
                    identity = batch_identity(candidate)
                    if identity in self._session_batch_baseline:
                        continue
                    self.metrics.unowned_batches_seen += 1
                    reasons = dto_rejection_reasons(candidate.cells)
                    if reasons:
                        rejection_details.extend(
                            f"ackedHeap:{reason}" for reason in reasons
                        )
                        continue
                    if candidate.sequence in ack_values:
                        registered = self._register(
                            candidate,
                            "MatchService._ackedSeqs+postLobbyHeap",
                        )
                        self._ack_attested.add(registered)
                if _needs_immediate_full_ack_rescan(
                    acked_highest=effective_acked_highest,
                    ack_attested=self._ack_attested,
                    prior_scan_was_full=(
                        prior_scan_was_full or prior_scan_used_fallback
                    ),
                ):
                    try:
                        full_batch_scan = self._scan_ack_heap(force_full=True)
                        self.metrics.ack_batch_scans += 1
                        full_heap_batches = validate_combat_batch_hits(
                            self.target.memory,
                            set(full_batch_scan.matches["batch"])
                            | self._batch_addresses,
                            batch_class=int(self._batch_class),
                        )
                    except (ExternalReadError, OSError) as exc:
                        self.metrics.read_errors += 1
                        return ProviderPoll(
                            None,
                            False,
                            f"acked_batch_scan_error:{exc}",
                            lifecycle,
                            session_key=session_key,
                        )
                    self._batch_addresses.update(
                        candidate.address
                        for candidate in full_heap_batches
                        if batch_identity(candidate)
                        not in self._session_batch_baseline
                    )
                    for candidate in full_heap_batches:
                        identity = batch_identity(candidate)
                        if identity in self._session_batch_baseline:
                            continue
                        self.metrics.unowned_batches_seen += 1
                        reasons = dto_rejection_reasons(candidate.cells)
                        if reasons:
                            rejection_details.extend(
                                f"ackedHeapFull:{reason}" for reason in reasons
                            )
                            continue
                        if candidate.sequence in ack_values:
                            registered = self._register(
                                candidate,
                                "MatchService._ackedSeqs+postLobbyHeapFull",
                            )
                            self._ack_attested.add(registered)
                if any(
                    identity[1] == effective_acked_highest
                    for identity in self._ack_attested
                ):
                    self._batch_scan_miss_seq = None
                else:
                    self._batch_scan_miss_seq = effective_acked_highest
                self._retain_validated_learned_regions(
                    "batch", self._batch_addresses
                )

        if (
            match_start_opening_pending
            and effective_acked_highest is None
            and not native_opening_authoritative
        ):
            self.metrics.unstable_skips += 1
            self._gate.observe(
                ("await_match_start_or_opening_ack", session_key), False
            )
            return ProviderPoll(
                None,
                False,
                "awaiting_match_start_opening_dto",
                lifecycle,
                session_key=session_key,
                combat_lifecycle=lifecycle_observation,
            )

        card_candidates: tuple[MemoryCardState, ...] = ()
        if self._card_ui_class is not None and board.active is not None:
            card_candidates = validate_combat_card_hits(
                self.target.memory,
                set(scan_matches.get("card_ui", ())) | self._card_addresses,
                expected_class=self._card_ui_class,
                expected_board=board.board_instance,
                expected_active=board.active,
                card_data_cache=self._card_data_cache,
            )
            self._card_addresses = {card.address for card in card_candidates}
            for region in self._last_extended_card_regions:
                if any(
                    region.base <= address < region.base + region.size
                    for address in self._card_addresses
                ):
                    self._extended_card_region_hint_base = region.base
                    break
            self._retain_validated_learned_regions(
                "card_ui", self._card_addresses
            )
        fusion_ui = None
        if self._fusion_ui_class is not None:
            expected_fusion_pet_ids = _expected_fusion_ui_pet_ids(memory_fusion)
            fusion_ui_candidates = (
                validate_fusion_card_ui_hits(
                    self.target.memory,
                    set(scan_matches.get("fusion_ui", ()))
                    | self._fusion_ui_addresses,
                    expected_class=self._fusion_ui_class,
                    expected_bound_pet_ids=expected_fusion_pet_ids,
                )
                if fusion_ui_discovery_expected
                else ()
            )
            # Cache only one uniquely resolved current-pet object. Caching an
            # ambiguous set suppresses every later owner-anchor retry because
            # discovery is intentionally gated by an empty resolved cache.
            self._fusion_ui_addresses = (
                {fusion_ui_candidates[0].address}
                if len(fusion_ui_candidates) == 1
                else set()
            )
            for region in self._last_extended_fusion_regions:
                if any(
                    region.base <= address < region.base + region.size
                    for address in self._fusion_ui_addresses
                ):
                    self._extended_fusion_region_hint_base = region.base
                    break
            self._retain_validated_learned_regions(
                "fusion_ui", self._fusion_ui_addresses
            )
            if fusion_ui_discovery_expected and len(fusion_ui_candidates) == 1:
                fusion_ui = fusion_ui_candidates[0]

        if opening_board_action_priority:
            card_layout = RuntimeCardStripLayout(
                False,
                0,
                (),
                None,
                "opening_board_action_priority",
            )
        else:
            try:
                if selected_cards_hint is None:
                    selected_card_data = read_selected_card_data_addresses(
                        self.target.memory,
                        board.board_instance,
                    )
                    cards_in_hand = read_cards_in_hand_anchors(
                        self.target.memory,
                        board.board_instance,
                    )
                else:
                    selected_card_data = selected_card_data_hint
                    cards_in_hand = cards_in_hand_hint
                current_pet_skill_candidates = tuple(
                    card
                    for card in card_candidates
                    if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
                    and (
                        runtime_pet_skill_data_hint is None
                        or card.card_data == runtime_pet_skill_data_hint
                    )
                )
                current_pet_skill_data = (
                    current_pet_skill_candidates[0].card_data
                    if len(current_pet_skill_candidates) == 1
                    else None
                )
                if pet_skill_ui_discovery_expected and native_hand is not None:
                    # Slots describe CURRENT visible rectangles, never list
                    # insertion order or the previous Fusion slot. The action
                    # harness rereads the exact Button rectangle before input.
                    slots = tuple(
                        (card.card_data, native_hand.slot_for_card(card.address))
                        for card in native_candidates
                    )
                    card_layout = resolve_native_standard_card_strip(
                        selected_card_data_addresses=selected_card_data,
                        native_card_slots=slots,
                        visible_card_count=len(native_hand.visible),
                        pet_skill_card_data_address=current_pet_skill_data,
                    )
                elif pet_skill_ui_discovery_expected:
                    card_layout = RuntimeCardStripLayout(
                        False,
                        len(cards_in_hand),
                        (),
                        None,
                        f"post_fusion_native_card_ui_unavailable:{self._native_card_reason}",
                    )
                else:
                    # A main-pet skill card (e.g. Galaxy Aquar without Fusion) is rendered
                    # in the strip but is not a selected card; like Fusion it takes the
                    # leftmost tile, so the selected cards keep their order after it.
                    main_skill = tuple(
                        card.card_data for card in card_candidates
                        if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
                        and card.card_data not in selected_card_data
                    )
                    main_skill_tile = not fusion_expected and len(main_skill) == 1
                    card_layout = resolve_runtime_card_strip(
                        selected_card_data_addresses=selected_card_data,
                        rendered_card_data_addresses=tuple(
                            card.card_data for card in card_candidates
                            if not (main_skill_tile and card.card_data in main_skill)
                        ),
                        cards_in_hand_count=len(cards_in_hand),
                        fusion_expected=fusion_expected or main_skill_tile,
                        fusion_skill_card_data_address=(
                            current_pet_skill_data
                            if pet_skill_ui_discovery_expected and fusion_expected
                            else None
                        ),
                    )
            except (
                ExternalReadError,
                OSError,
                LayoutValidationError,
                ValueError,
            ) as exc:
                card_layout = RuntimeCardStripLayout(
                    False,
                    0,
                    (),
                    None,
                    f"runtime_card_layout_read_error:{exc}",
                )
        self._last_card_layout = card_layout
        live_cards = tuple(
            _canonical_card(
                card,
                ui_slot=(
                    card_layout.slot_for_card_data(card.card_data)
                    if card_layout.resolved
                    else None
                ),
                ui_slot_count=(
                    card_layout.slot_count if card_layout.resolved else None
                ),
            )
            for card in card_candidates
        )
        pet_skill_cards = tuple(
            card
            for card in live_cards
            if card.element_type.upper() in PET_SKILL_ELEMENT_TYPES
            and card.button_address is not None
            and (
                runtime_pet_skill_data_hint is None
                or card.data_address == runtime_pet_skill_data_hint
            )
        )
        cards_by_data = {card.data_address: card for card in live_cards}
        if card_layout.resolved and selected_cards_hint is not None:
            for selected_card in selected_cards_hint:
                if selected_card.address in cards_by_data:
                    continue
                selected_slot = card_layout.slot_for_card_data(
                    selected_card.address
                )
                if selected_slot is None:
                    continue
                cards_by_data[selected_card.address] = _canonical_direct_card(
                    selected_card,
                    ui_slot=selected_slot,
                    ui_slot_count=card_layout.slot_count,
                )
        cards = tuple(
            cards_by_data[address]
            for address in selected_card_data_hint
            if address in cards_by_data
        ) if selected_cards_hint is not None else live_cards
        fusion = _canonical_fusion(
            memory_fusion,
            fusion_ui,
            ui_slot=(
                native_fusion_slot
                if native_fusion_slot is not None and fusion_ui is not None
                else card_layout.fusion_slot
                if card_layout.resolved
                else None
            ),
            ui_slot_count=(
                len(native_hand.visible)
                if native_fusion_slot is not None
                and native_hand is not None
                and fusion_ui is not None
                else card_layout.slot_count
                if card_layout.resolved
                else None
            ),
        )
        cards_changed = cards != self._last_cards
        fusion_changed = fusion != self._last_fusion
        self._last_cards = cards
        self._last_pet_skill_cards = pet_skill_cards
        self._last_fusion = fusion

        opening_hash = (
            board_state_hash(self._opening_snapshot.cells)
            if self._opening_snapshot is not None
            and self._opening_snapshot.match_id == match_id
            else None
        )
        latest_ack_hashes = {
            identity[2]
            for identity in self._ack_attested
            if effective_acked_highest is not None
            and identity[1] == effective_acked_highest
            and (not recovery_ack_isolated or identity in current_session_strong)
        }
        opening_current_at_latest_ack = bool(
            opening_hash is not None
            and len(latest_ack_hashes) == 1
            and opening_hash in latest_ack_hashes
        )
        opening_authoritative = bool(
            self._opening_snapshot is not None
            and self._opening_snapshot.match_id == match_id
            and action_before.local_move_sequence == 0
            and action_before.last_move_sequence in (None, -1, 0)
            and turn in (0, 1)
            and (
                effective_acked_highest is None
                or opening_current_at_latest_ack
            )
        )
        if opening_authoritative:
            opening = self._opening_snapshot
            if opening is None:  # pragma: no cover - narrowed by the predicate
                raise AssertionError("opening snapshot unexpectedly absent")
            opening_batch = CombatBatchSnapshot(
                opening.message_address,
                opening.sequence,
                opening.board_token_address,
                opening.cells,
            )
            opening_identity = self._register(
                opening_batch,
                "ChatMessageDTO.MATCH_START.matchPayload.board",
            )
            eligible = [opening_identity]
        elif native_opening_authoritative and native_opening_identity is not None:
            eligible = [native_opening_identity]
        else:
            eligible_identities = (
                self._ack_attested & current_session_strong
                if recovery_ack_isolated or self.config.active_combat_start
                else self._ack_attested
            )
            eligible = [
                identity
                for identity in eligible_identities
                if identity[1] in ack_values
                and identity not in self._session_batch_baseline
                and _batch_has_current_session_witness(
                    identity,
                    runtime_heap_attested=self._runtime_heap_attested,
                    current_session_strong=current_session_strong,
                )
                and not dto_rejection_reasons(self._tracked[identity].cells)
            ]
            eligible = _prefer_exact_transport_or_current_live(
                eligible,
                acknowledged_highest=effective_acked_highest,
                transport_attested=self._transport_attested,
                live_board_attested=self._live_board_attested,
                live_board_generations=self._live_board_generations,
                current_generation=native_board_generation,
            )
        if rejection_details:
            self.metrics.dto_rejections += len(rejection_details)
        if not eligible:
            self.metrics.unstable_skips += 1
            self._gate.observe(("missing_owner_batch",), False)
            return ProviderPoll(
                None,
                False,
                "no_current_ack_attested_complete_batch",
                lifecycle,
                cards_changed,
                fusion_changed,
                session_key=session_key,
                dto_rejections=tuple(rejection_details),
            )

        highest = max(identity[1] for identity in eligible)
        if (
            not opening_authoritative
            and not native_opening_authoritative
            and highest != effective_acked_highest
        ):
            self.metrics.unstable_skips += 1
            self._gate.observe(("acked_batch_lag",), False)
            return ProviderPoll(
                None,
                False,
                "latest_acked_batch_not_resolved",
                lifecycle,
                cards_changed,
                fusion_changed,
                session_key=session_key,
                dto_rejections=tuple(rejection_details),
            )
        if (
            recovery_ack_isolated
            and not opening_authoritative
            and any(identity in current_session_strong for identity in eligible)
        ):
            for identity in eligible:
                if identity in current_session_strong:
                    self._sources.setdefault(identity, set()).add(
                        "RecoveredSessionTransport+StablePresentationUnderFrozenAckEpoch"
                    )
        latest = [identity for identity in eligible if identity[1] == highest]
        selected = _select_latest_identity(
            latest,
            # Raw RuntimeSequenceMonitor batches cannot reach this set without
            # an exact current-session witness. Prefer that witness whenever
            # independently bound hashes conflict.
            self._owner_attested
            | self._transport_attested
            | self._live_board_attested,
        )
        if selected is None:
            self.metrics.ambiguous_latest_skips += 1
            self._gate.observe(("ambiguous",), False)
            return ProviderPoll(
                None,
                False,
                "ambiguous_latest_sequence",
                lifecycle,
                cards_changed,
                fusion_changed,
                session_key=session_key,
                dto_rejections=tuple(rejection_details),
            )
        sequence_reason = sequence_rejection_reason(
            self._last_accepted_seq,
            self._last_accepted_hash,
            highest,
            selected[2],
        )
        live_generation_advanced = _same_ack_live_generation_advanced(
            selected=selected,
            live_board_attested=self._live_board_attested,
            live_board_generations=self._live_board_generations,
            current_generation=native_board_generation,
            last_sequence=self._last_accepted_seq,
            current_sequence=highest,
            last_turn=self._last_accepted_turn,
            current_turn=int(turn),
            last_local_move_sequence=self._last_accepted_local_move_sequence,
            current_local_move_sequence=action_before.local_move_sequence,
        )
        if live_generation_advanced and sequence_reason in {
            "duplicate_sequence",
            "sequence_hash_changed",
        }:
            sequence_reason = None
        if sequence_reason == "stale_sequence":
            self.metrics.stale_skips += 1
            self._gate.observe(("stale",), False)
            return ProviderPoll(
                None,
                False,
                "stale_sequence",
                lifecycle,
                cards_changed,
                fusion_changed,
                session_key=session_key,
            )
        if sequence_reason == "sequence_hash_changed":
            self.metrics.ambiguous_latest_skips += 1
            self._gate.observe(("sequence_reused",), False)
            return ProviderPoll(
                None,
                False,
                "sequence_hash_changed",
                lifecycle,
                cards_changed,
                fusion_changed,
                session_key=session_key,
            )
        if self._latest_identity is None or (
            selected[1], selected[2]
        ) != (self._latest_identity[1], self._latest_identity[2]):
            self.metrics.server_transitions += 1
        self._latest_identity = selected
        batch = self._tracked[selected]
        if selected in self._live_board_attested:
            # The selected batch was itself decoded from all 64 exact Dot
            # components. It is already a complete render crosscheck and must
            # not pay for the older allocation-region audit scan.
            self._dot_pointer_hits = {cell.address + 0x48 for cell in batch.cells}
            check = RenderCrosscheck(64, (), (), ())
            self.metrics.dot_complete_polls += 1
        else:
            dots = (
                self._current_dots(
                    board.board_instance,
                    array_before,
                    batch,
                    set(scan_matches.get("board", ())),
                )
                if self._dot_class is not None and self.config.enable_dot_audit
                else DotCandidateResult(
                    0,
                    (),
                    {},
                    tuple((row, col) for row in range(8) for col in range(8)),
                    {},
                )
            )
            self._dot_pointer_hits = {
                candidate.address + 0x48 for candidate in dots.candidates
            }
            check = dot_crosscheck(batch, dots)
            if len(dots.by_coordinate) == 64 and not dots.duplicate_coordinates:
                self.metrics.dot_complete_polls += 1
            else:
                self.metrics.dot_incomplete_polls += 1

        owner_after = None
        queue_after = None
        owner_after_idle = False
        native_ack_stable = selected not in self._live_board_attested
        try:
            board_after = self._resolve_board()
            array_after = (
                observe_rectangular_reference_array(
                    self.target.memory, board_after.all_dots, (8, 8)
                )
                if board_after is not None
                and board_after.board_instance == board.board_instance
                else None
            )
            match_id_after, turn_after, player_after, pending_after, _fusion_after = (
                self._read_match_state(match_service)
            )
            action_after = self._read_action_signals(match_service)
            lifecycle_after = read_combat_lifecycle(
                self.target.resolver,
                board=board_after,
                match_id=match_id_after,
                match_over=action_after.match_over,
                deferred_game_over=action_after.deferred_game_over,
            )
            if len(valid_owners) == 1:
                owner_after = read_board_ws_candidate(
                    self.target.memory,
                    valid_owners[0][0].address,
                    expected_class=int(self._board_ws_class),
                    expected_board=board.board_instance,
                )
                queue_after = read_pending_queue(
                    self.target.memory, owner_after.queue
                )
                owner_after_idle = bool(
                    owner_after.bootstrapped_match_id == match_id
                    and not owner_after.render_running
                    and queue_after.size == 0
                )
            if selected in self._live_board_attested:
                acked_after = read_acked_sequences(
                    self.target.memory, int(match_service)
                )
                self.metrics.ack_reads += 1
                native_ack_stable = bool(
                    acked_after == acked
                    and (
                        acked_after.highest is None
                        if native_opening_authoritative
                        else selected[1] in acked_after.sequences
                    )
                )
        except (ExternalReadError, OSError, LayoutValidationError):
            board_after = None
            array_after = None
            match_id_after = None
            turn_after = None
            player_after = None
            pending_after = None
            action_after = None
            lifecycle_after = None
        owner_idle = bool(
            len(valid_owners) == 1
            and not valid_owners[0][0].render_running
            and valid_owners[0][1].size == 0
            and owner_after_idle
            and selected not in queue_active
            and selected not in active_pending
            and pending_after is None
        )
        presentation_idle = _presentation_idle_for_publication(
            opening_authoritative=opening_authoritative,
            owner_idle=owner_idle,
            pending_before=pending,
            pending_after=pending_after,
            in_flight_before=action_before.in_flight_batches,
            in_flight_after=(
                action_after.in_flight_batches if action_after is not None else None
            ),
        )
        if not presentation_idle:
            owner_before = valid_owners[0][0] if len(valid_owners) == 1 else None
            queue_before = valid_owners[0][1] if len(valid_owners) == 1 else None
            rejection_details.append(
                "presentation:"
                f"owners={len(valid_owners)};"
                f"renderBefore={getattr(owner_before, 'render_running', None)};"
                f"queueBefore={getattr(queue_before, 'size', None)};"
                f"renderAfter={getattr(owner_after, 'render_running', None)};"
                f"queueAfter={getattr(queue_after, 'size', None)};"
                f"selectedQueued={selected in queue_active};"
                f"selectedPending={selected in active_pending};"
                f"pendingBefore={pending is not None};"
                f"pendingAfter={pending_after is not None};"
                f"inFlightBefore={action_before.in_flight_batches};"
                f"inFlightAfter={getattr(action_after, 'in_flight_batches', None)}"
            )
        array_stable = bool(
            array_before is not None
            and array_after is not None
            and array_before.layout_verified
            and array_after.layout_verified
            and array_before.elements == array_after.elements
        )
        flags_stable = bool(
            board_after is not None
            and match_id_after == match_id
            and turn_after == turn
            and player_after == current_turn_player
            and action_after == action_before
            and lifecycle_after is not None
            and lifecycle_after.state is CombatLifecycleState.ACTIVE
            and lifecycle_after.signals.current_rig
            == lifecycle_observation.signals.current_rig
            and board.is_board_ready
            and board_after.is_board_ready
            and not board.is_cascade_running
            and not board_after.is_cascade_running
            and board.current_state == board_after.current_state
            and board.has_destroyed_this_turn
            == board_after.has_destroyed_this_turn
            and board.is_processing_ui == board_after.is_processing_ui
            and board.is_game_over == board_after.is_game_over
            and board.is_mega2_panel_open == board_after.is_mega2_panel_open
            and board.is_mega1_panel_open == board_after.is_mega1_panel_open
            and board.is_using_legend_card == board_after.is_using_legend_card
            and board.is_using_mega == board_after.is_using_mega
            and board.is_resuming == board_after.is_resuming
            and native_ack_stable
        )
        try:
            model = to_board_state(batch.cells)
        except ValueError as exc:
            model = None
            rejection_details.append(f"model:{exc}")
        signals_valid = bool(
            presentation_idle
            and flags_stable
            and array_stable
            and model is not None
        )
        stable, confirmations = self._gate.observe(
            (
                session_key,
                batch.sequence,
                selected[2],
                array_before.elements if array_before is not None else None,
            ),
            signals_valid,
        )
        if not stable or model is None:
            self.metrics.unstable_skips += 1
            if not presentation_idle and len(valid_owners) != 1:
                reason = "presentation_owner_unavailable"
            elif not presentation_idle:
                reason = "presentation_busy_or_batch_pending"
            elif not flags_stable:
                reason = "board_flags_or_session_changed"
            elif not array_stable:
                reason = "all_dots_array_changed"
            else:
                reason = "awaiting_stability_confirmation"
            return ProviderPoll(
                None,
                False,
                reason,
                lifecycle,
                cards_changed,
                fusion_changed,
                check,
                confirmations,
                session_key,
                tuple(rejection_details),
            )

        participants = self._participants(board.active)
        player = next(
            (participant for participant in participants if participant.is_local is True),
            None,
        )
        opponents = tuple(
            participant
            for participant in participants
            if player is None or participant.actor_number != player.actor_number
        )
        try:
            left_actors = read_left_actor_numbers(
                self.target.memory, board.board_instance
            ).actor_numbers
        except (ExternalReadError, OSError, LayoutValidationError) as exc:
            self.metrics.read_errors += 1
            return ProviderPoll(
                None,
                False,
                f"left_actor_set_read_error:{exc}",
                lifecycle,
                cards_changed,
                fusion_changed,
                check,
                confirmations,
                session_key,
                tuple(rejection_details),
                combat_lifecycle=lifecycle_observation,
            )
        local_has_left = (
            player.actor_number in left_actors if player is not None else None
        )
        local_turn = action_before.is_local_turn(current_turn_player)
        modal_open = _blocking_board_modal_open(board)
        client_move_allowed = bool(
            not board.is_game_over
            and board.active is not None
            and bool(match_id)
            and local_has_left is not True
            and not action_before.start_gate_paused
            and not action_before.turn_announcer_blocking
            and local_turn is True
            and not board.is_processing_ui
            and not board.has_destroyed_this_turn
            and board.current_state == 1
        )
        try:
            timer = self._read_turn_timer(match_service)
        except (ExternalReadError, OSError, LayoutValidationError) as exc:
            self.metrics.read_errors += 1
            return ProviderPoll(
                None,
                False,
                f"turn_timer_read_error:{exc}",
                lifecycle,
                cards_changed,
                fusion_changed,
                check,
                confirmations,
                session_key,
                tuple(rejection_details),
            )
        state = GameState(
            phase=GamePhase.COMBAT,
            timestamp=utc_timestamp(),
            board=model,
            battle=BattleState(
                combat_lifecycle=CombatLifecycleState.ACTIVE,
                board_instance=board.board_instance,
                srv_seq=batch.sequence,
                turn_number=turn,
                current_turn_player=current_turn_player,
                stable=True,
                board_hash=selected[2],
                sources=tuple(sorted(self._sources[selected])),
                session_key=session_key,
                match_id=match_id,
                acknowledged=not (
                    opening_authoritative or native_opening_authoritative
                ),
                latest=True,
                is_board_ready=board.is_board_ready,
                is_cascade_running=board.is_cascade_running,
                board_current_state=board.current_state,
                board_has_destroyed_this_turn=board.has_destroyed_this_turn,
                board_is_processing_ui=board.is_processing_ui,
                board_is_game_over=board.is_game_over,
                board_modal_open=modal_open,
                board_is_using_legend_card=board.is_using_legend_card,
                board_is_using_mega=board.is_using_mega,
                board_is_mega1_panel_open=board.is_mega1_panel_open,
                board_is_mega2_panel_open=board.is_mega2_panel_open,
                board_is_resuming=board.is_resuming,
                match_over=action_before.match_over,
                deferred_game_over=action_before.deferred_game_over,
                start_gate_paused=action_before.start_gate_paused,
                clock_paused=action_before.clock_paused,
                clock_pause_reason=action_before.clock_pause_reason,
                turn_duration_seconds=timer.duration_seconds,
                turn_time_remaining_seconds=timer.remaining_seconds,
                turn_timer_source=timer.source,
                # MATCH_AFK_WARN exposes idleCount only in a transient event.
                # No durable game-owned backing field is proven in this build.
                # AFK/idle values are transient server-payload fields.  The
                # provider must not synthesize the commonly observed 3 limit.
                consecutive_passes=None,
                consecutive_pass_threshold=None,
                consecutive_pass_source=None,
                connection_ready=action_before.connection_ready,
                reconnecting=action_before.reconnecting,
                match_resyncing=action_before.match_resyncing,
                turn_announcer_blocking=action_before.turn_announcer_blocking,
                presentation_busy=bool(
                    action_before.in_flight_batches > 0
                    or action_before.turn_announcer_blocking
                ),
                local_username=action_before.local_username,
                is_local_turn=local_turn,
                local_actor_number=(
                    player.actor_number if player is not None else None
                ),
                local_has_left_match=local_has_left,
                client_move_allowed=client_move_allowed,
                local_move_sequence=action_before.local_move_sequence,
                last_move_from_col=(
                    action_before.last_move_from_col
                    if action_before.last_move_sequence is not None
                    and action_before.last_move_sequence > 0
                    else None
                ),
                last_move_from_row=(
                    action_before.last_move_from_row
                    if action_before.last_move_sequence is not None
                    and action_before.last_move_sequence > 0
                    else None
                ),
                last_move_to_col=(
                    action_before.last_move_to_col
                    if action_before.last_move_sequence is not None
                    and action_before.last_move_sequence > 0
                    else None
                ),
                last_move_to_row=(
                    action_before.last_move_to_row
                    if action_before.last_move_sequence is not None
                    and action_before.last_move_sequence > 0
                    else None
                ),
                last_move_sequence=action_before.last_move_sequence,
            ),
            player=player,
            opponents=opponents,
            participants=participants,
            cards=cards,
            fusion=fusion,
        )
        key = state.dedup_key
        if key is None:
            raise AssertionError("stable combat state must have a dedup key")
        if key in self._published:
            self.metrics.duplicate_skips += 1
            return ProviderPoll(
                state,
                False,
                "duplicate_state",
                lifecycle,
                cards_changed,
                fusion_changed,
                check,
                confirmations,
                session_key,
                tuple(rejection_details),
            )
        if (
            self._last_accepted_seq is not None
            and highest <= self._last_accepted_seq
            and not live_generation_advanced
        ):
            self.metrics.duplicate_skips += 1
            return ProviderPoll(
                state,
                False,
                "sequence_not_newer",
                lifecycle,
                cards_changed,
                fusion_changed,
                check,
                confirmations,
                session_key,
            )
        self._published.add(key)
        self._last_accepted_seq = highest
        self._last_accepted_hash = selected[2]
        self._last_accepted_turn = turn
        self._last_accepted_local_move_sequence = action_before.local_move_sequence
        self._last_accepted_all_dots = (
            array_before.elements if array_before is not None else None
        )
        self._non_board_fusion_sequence = None
        self._last_published_state = state
        self.metrics.stable_published += 1
        return ProviderPoll(
            state,
            True,
            (
                "stable_match_start_opening_dto"
                if opening_authoritative
                else "stable_native_opening_board"
                if native_opening_authoritative
                else "stable_ack_attested_dto"
            ),
            lifecycle,
            cards_changed,
            fusion_changed,
            check,
            confirmations,
            session_key,
            tuple(rejection_details),
        )

    def read(self) -> GameState:
        result = self.poll()
        if result.state is None:
            raise StateUnavailableError(result.reason)
        if result.state.phase is GamePhase.COMBAT and not result.publish:
            raise StateUnavailableError(result.reason)
        return result.state

    @property
    def observed_cards(self) -> tuple[CardState, ...]:
        return self._last_cards

    @property
    def observed_pet_skill_cards(self) -> tuple[CardState, ...]:
        """Exact live Pet Skill CardUI/Button views, never BASIC actions."""

        return self._last_pet_skill_cards

    @property
    def last_published_state(self) -> GameState | None:
        """Return the immutable last publication for a bounded handoff check.

        Callers must independently revalidate direct MatchService ownership,
        turn and move-sequence roots. This cache alone never authorizes input.
        """

        return self._last_published_state

    @property
    def transport_region_hints(self) -> tuple[Any, ...]:
        """Raw class-hit regions learned during the boss-turn UI warm-up.

        These are scan hints only. They never authorize a board or action;
        RuntimeSequenceMonitor rebinds them to current VirtualQueryEx regions
        and still validates every current-match ChatMessageDTO/payload and
        every structurally valid WsCombatBatch against the exact ACK.
        """

        hinted = set(self._learned_regions.get("chat_message", ()))
        hinted.update(self._learned_regions.get("batch", ()))
        return tuple(sorted(hinted, key=lambda region: region.base))

    @property
    def chat_message_region_hints(self) -> tuple[Any, ...]:
        """Current allocation regions that actually contained ChatMessageDTO.

        QTE result collection searches for a short-lived ChatMessageDTO, not a
        standalone WsCombatBatch.  Keeping this narrower view separate avoids
        repeatedly traversing batch-only regions while preserving all normal
        message decoding and current-match correlation checks.
        """

        return tuple(
            sorted(
                self._learned_regions.get("chat_message", ()),
                key=lambda region: region.base,
            )
        )

    def set_preentry_card_loadout(
        self,
        cards: tuple[CardDataState, ...],
        *,
        sources_agree: bool | None,
    ) -> None:
        """Cache lobby ``CardData`` only as an expectation for the next match.

        The cache never creates a playable ``CardState`` and never bypasses
        current Board/Active/Button validation.  It lets diagnostics distinguish
        "no equipped attack card" from "equipped card exists but current
        CardUI discovery is incomplete".
        """

        self._preentry_card_identity = tuple(
            sorted(
                (card.data_id, card.card_id, card.element_type.upper())
                for card in cards
            )
        )
        self._preentry_attack_card_count = sum(
            card.element_type.upper() in ATTACK_ELEMENT_TYPES for card in cards
        )
        self._preentry_card_sources_agree = sources_agree

    def read_current_combat_evidence(
        self,
    ) -> tuple[tuple[ParticipantState, ...], tuple[CardState, ...]]:
        """Re-read current owned stats/cards without a heap scan.

        This narrow read is used while a CAST input lock is held.  It resolves
        the exact Board/Active singleton cycle again, reads the structurally
        validated ``Active.playerStatsList`` and revalidates only the already
        discovered CardUI addresses against the current Board and Active.
        Missing or conflicting ownership returns empty evidence; it never
        falls back to a stale published GameState or broadens the scan.
        """

        board = self._resolve_board()
        if (
            board is None
            or self._session_key is None
            or self._current_board is None
            or board.board_instance != self._current_board
            or board.active is None
        ):
            return (), ()
        participants = self._participants(board.active)
        cards: tuple[CardState, ...] = ()
        if self._card_ui_class is not None and self._card_addresses:
            try:
                prior_slots = {
                    card.object_address: (card.ui_slot, card.ui_slot_count)
                    for card in self._last_cards
                }
                candidates = validate_combat_card_hits(
                    self.target.memory,
                    self._card_addresses,
                    expected_class=self._card_ui_class,
                    expected_board=board.board_instance,
                    expected_active=board.active,
                    card_data_cache=self._card_data_cache,
                )
                cards = tuple(
                    _canonical_card(
                        card,
                        ui_slot=prior_slots.get(card.address, (None, None))[0],
                        ui_slot_count=prior_slots.get(
                            card.address, (None, None)
                        )[1],
                    )
                    for card in candidates
                )
            except (ExternalReadError, OSError, LayoutValidationError, ValueError):
                cards = ()
        return participants, cards

    @property
    def observed_fusion(self) -> FusionState | None:
        return self._last_fusion

    @property
    def current_board_instance(self) -> int | None:
        return self._current_board

    @property
    def board_ws_owner_addresses(self) -> tuple[int, ...]:
        """Return only roots already validated and cached by this provider."""

        return tuple(sorted(self._board_ws_addresses))

    @property
    def current_session_key(self) -> CombatSessionKey | None:
        return self._session_key

    @property
    def scan_diagnostics(self) -> dict[str, Any]:
        memory_fusion = self._last_memory_fusion_state
        tracked_batches = []
        for identity, batch in sorted(
            self._tracked.items(), key=lambda item: (item[0][1], item[0][0], item[0][2])
        ):
            tracked_batches.append(
                {
                    "address": batch.address,
                    "srvSeq": batch.sequence,
                    "boardHash": identity[2],
                    "sources": tuple(sorted(self._sources.get(identity, ()))),
                    "ownerAttested": identity in self._owner_attested,
                    "transportAttested": identity in self._transport_attested,
                    "runtimeHeapAttested": identity in self._runtime_heap_attested,
                    "ackAttested": identity in self._ack_attested,
                }
            )
        return {
            "lastScanWasFull": self._last_scan_was_full,
            "forceFullNext": self._force_full_scan,
            "learnedRegions": {
                name: len(regions)
                for name, regions in sorted(self._learned_regions.items())
            },
            "cachedBatchAddresses": len(self._batch_addresses),
            "ownerAttestedBatches": len(self._owner_attested),
            "transportAttestedBatches": len(self._transport_attested),
            "runtimeHeapAttestedBatches": len(self._runtime_heap_attested),
            "liveBoardAttestedBatches": len(self._live_board_attested),
            "lastNativeBoardGeneration": self._last_native_board_generation,
            "ackAttestedBatches": len(self._ack_attested),
            "lobbyBaselineBatches": len(self._lobby_batch_baseline),
            "sessionBaselineBatches": len(self._session_batch_baseline),
            "lobbyBaselineReady": self._lobby_baseline_ready,
            "batchScanMissSeq": self._batch_scan_miss_seq,
            "ackHeapFallbackCursor": self._ack_heap_region_cursor,
            "lastAckHeapFallbackBounded": (
                self._last_ack_heap_fallback_bounded
            ),
            "directOwnerGraceSeq": self._direct_owner_grace_seq,
            "directOwnerGracePolls": self._direct_owner_grace_polls,
            "directOwnerGraceLimit": DIRECT_OWNER_BATCH_GRACE_POLLS,
            "ackHeapEnabled": self.config.allow_ack_heap_scan,
            "dotAuditEnabled": self.config.enable_dot_audit,
            "ackHeapScans": self.metrics.ack_batch_scans,
            "ackHeapRegionMiB": (
                self.config.ack_heap_region_mib
                if self.config.ack_heap_region_mib is not None
                else self.config.max_region_mib
            ),
            "cachedBoardWsOwners": len(self._board_ws_addresses),
            "cachedDotHits": len(self._dot_pointer_hits),
            "localActorNumber": self._local_actor_number,
            "cachedCardAddresses": len(self._card_addresses),
            "cachedCardDataEntries": len(self._card_data_cache),
            "attackCardUiDiscoveryExpected": (
                self._last_attack_card_ui_discovery_expected
            ),
            "selectedCardCount": self._last_selected_card_count,
            "cardsInHandCount": self._last_cards_in_hand_count,
            "preentryCardCount": len(self._preentry_card_identity),
            "preentryAttackCardCount": self._preentry_attack_card_count,
            "preentryCardSourcesAgree": self._preentry_card_sources_agree,
            "preentryCardIdentity": self._preentry_card_identity,
            "liveCardIdentity": tuple(
                sorted(
                    (card.data_id, card.card_id, card.element_type.upper())
                    for card in self._last_cards
                )
            ),
            "directOwnedCardActions": sum(
                card.interaction_authority
                == "BOARD_SELECTED_CARDDATA_CARD_STRIP"
                and card.interactable
                for card in self._last_cards
            ),
            "runtimeCardLayoutResolved": self._last_card_layout.resolved,
            "runtimeCardLayoutSlotCount": self._last_card_layout.slot_count,
            "runtimeCardLayoutFusionSlot": self._last_card_layout.fusion_slot,
            "runtimeCardLayoutPetSkillSlot": self._last_card_layout.pet_skill_slot,
            "runtimeCardLayoutReason": self._last_card_layout.reason,
            "nativeCardDiscoveryReason": self._native_card_reason,
            "nativeDotBoardReason": self._native_dot_reason,
            "nativeDotBoardReads": self.metrics.native_dot_board_reads,
            "nativeDotBoardsAccepted": self.metrics.native_dot_boards_accepted,
            "nativeDotBoardRejections": self.metrics.native_dot_board_rejections,
            "nativeDotBoardLastSeconds": round(
                self.metrics.native_dot_board_last_seconds,
                6,
            ),
            "nativeDotBoardMaxSeconds": round(
                self.metrics.native_dot_board_max_seconds,
                6,
            ),
            **(
                {"pollProfile": self.__dict__["_poll_profile"].plain()}
                if self.__dict__.get("_poll_profile") not in (None, _PROFILE_UNSET)
                else {}
            ),
            "livePetSkillCardIdentity": tuple(
                sorted(
                    (
                        card.data_id,
                        card.card_id,
                        card.element_type.upper(),
                        card.object_address,
                        card.button_address,
                        card.ui_slot,
                        card.ui_slot_count,
                    )
                    for card in self._last_pet_skill_cards
                )
            ),
            "cachedFusionUiAddresses": len(self._fusion_ui_addresses),
            "fusionInteractionAuthority": (
                self._last_fusion.interaction_authority
                if self._last_fusion is not None
                else None
            ),
            "memoryFusionDiscoveryExpected": (
                _fusion_ui_discovery_expected(memory_fusion)
            ),
            "memoryFusionRuntime": (
                {
                    "enabled": memory_fusion.enabled,
                    "usedSuccessfully": memory_fusion.used_successfully,
                    "lockedThisTurn": memory_fusion.locked_this_turn,
                    "lastAttemptTurn": memory_fusion.last_attempt_turn,
                    "manaCost": memory_fusion.mana_cost,
                    "selectedUserPetId": memory_fusion.selected_user_pet_id,
                    "selectedPetId": memory_fusion.selected_pet_id,
                    "skillCardPresent": memory_fusion.skill_card is not None,
                }
                if memory_fusion is not None
                else None
            ),
            "sessionUiWarmupCompleted": self._session_ui_warmup_completed,
            "fusionOwnerAnchorScanTurn": self._fusion_owner_anchor_scan_turn,
            "extendedFusionUiScanTurn": self._extended_fusion_scan_turn,
            "extendedFusionUiScans": self.metrics.extended_fusion_ui_scans,
            "extendedFusionUiBytes": self.metrics.extended_fusion_ui_bytes,
            "extendedCardUiScanTurn": self._extended_card_scan_turn,
            "extendedCardUiScanAttempts": self._extended_card_scan_attempts,
            "extendedCardUiScans": self.metrics.extended_card_ui_scans,
            "extendedCardUiBytes": self.metrics.extended_card_ui_bytes,
            "cardOwnerAnchorScanTurn": self._card_owner_anchor_scan_turn,
            "cardOwnerAnchorScanAttempts": self._card_owner_anchor_scan_attempts,
            "cardOwnerAnchorScans": self.metrics.card_owner_anchor_scans,
            "cardOwnerAnchorBytes": self.metrics.card_owner_anchor_bytes,
            "cardOwnerAnchorRegions": len(self._last_card_owner_anchor_regions),
            "cardOwnerAnchorReason": self._last_card_owner_anchor_reason,
            "fusionOwnerAnchorScans": self.metrics.fusion_owner_anchor_scans,
            "fusionOwnerAnchorBytes": self.metrics.fusion_owner_anchor_bytes,
            "fusionOwnerAnchorRegions": len(
                self._last_fusion_owner_anchor_regions
            ),
            "fusionOwnerAnchorReason": self._last_fusion_owner_anchor_reason,
            "cardsInHandAllocationExpanded": (
                self._last_cards_in_hand_allocation_expanded
            ),
            # Raw acceptance instrumentation only.  These observations expose
            # the milestones already used internally; they do not relax any
            # currentness, ACK or stable-publication gate.
            "trackedBatches": tuple(tracked_batches),
            "highestAckedSequence": self.metrics.highest_acked_sequence,
            "effectiveAckedSequence": self._recovery_ack_effective_highest,
            "recoveryAckEpochSession": self._recovery_ack_epoch_session,
            "recoveryAckBaselineHighest": self._recovery_ack_baseline_highest,
            "recoveryAckBaselineLocalMoveSequence": (
                self._recovery_ack_baseline_local_sequence
            ),
            "recoveryAckEpochIsolated": self._recovery_ack_isolated,
            "recoveryAckEpochUnsafeReason": self._recovery_ack_unsafe_reason,
            "lastAcceptedSeq": self._last_accepted_seq,
            "lastAcceptedHash": self._last_accepted_hash,
            "openingSnapshotAccepted": self._opening_snapshot is not None,
            "sessionKey": self._session_key,
            "dotAnchorRegions": len(self._last_dot_anchor_regions),
            "dotAnchorBytes": self._last_dot_anchor_bytes,
        }

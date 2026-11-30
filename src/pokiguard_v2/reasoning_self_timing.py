"""U8 E4: in-session self-timing admission (user decision 29/11/2026, DECISIONS).

Without a calibrated common profile (always true in the packaged EXE), the first
match of a run plays BASIC while the existing swap-timing collector records each
swap. At the next combat setup the same per-sample rules as the calibration
review are applied to those records joined with this run's own combat log
(file-only, no game read). Enough clean swaps build a run-scoped
CommonNativeAuthority from their maxima; otherwise the run stays BASIC. Nothing
is written as a profile or reused by a later run.
"""
import json
from pathlib import Path
import threading
import time

from .reasoning_settings import AIStatus, FrozenAIIntent
from .reasoning_snapshot import FrozenJSON, digest

SCHEMA = 'pokiguard.reasoning.self_timing.v1'
MIN_SAMPLES = 8
# A short first match keeps measuring in the next ones (same run id and sink) up to this bound.
MAX_MEASURE_MATCHES = 3
# Host root/fresh/final checks: the qualification caps their sum at 30 ms (measured <= 1.5 ms).
SELECTOR_RESERVE_MS = 30.0
HOST_GUARD_MS = 250
READ_SPAN_NS = 100_000_000
VALID_SECONDS = 24 * 60 * 60
# Solo common styles whose BASIC incumbent is the common core's own; Galaxy/G4 keep per-pet
# tactics, Demon keeps its checkpointed authority and Dinosaur its current-combat flow.
STYLES = frozenset(('simple', 'careful', 'skill_rush', 'mega_icarus_spam_skill'))
TIMES = ('observed_ns', 'observation_read_end_ns', 'decision_exit_ns', 'preflight_start_ns',
         'read_end_ns', 'validation_end_ns', 'executor_return_ns')


def review_session_timing(timing_records, combat_rows, *, run_id):
    """Per-sample review of one measured match; returns components or a rejection reason."""
    from .reasoning_calibration_review import PARAMETERS
    from .reasoning_operational import command_wait_ms
    from .reasoning_snapshot import canonical_json
    sent = [row for row in combat_rows if row.get('event') == 'action_sent' and row.get('action') == 'SWAP']
    acks = [row for row in combat_rows if row.get('event') == 'action_result'
            and row.get('result') == 'SWAP_ACKNOWLEDGED']
    H, I, rejections, timed = [], [], {}, set()
    for event in timing_records:
        if event.get('event_type') != 'reasoning.swap_timing':
            continue
        p = event.get('payload') or {}
        source = p.get('autonomous_source')
        if source is not None:
            timed.add(canonical_json(source))
        reasons = []
        if (event.get('correlation') or {}).get('run_id') != run_id:
            reasons.append('WRONG_RUN')
        times = [p.get(key) for key in TIMES]
        if (not all(type(t) is int and t >= 0 for t in times) or times != sorted(times)
                or times[-1] <= times[3] or times[1] - times[0] > READ_SPAN_NS or times[4] - times[3] > READ_SPAN_NS):
            reasons.append('INVALID_INTERVAL_OR_SLOW_READ')
        if not (p.get('status') == 'RETURNED' and p.get('required_input_completed') is True
                and p.get('sent_clicks') == 2 and p.get('click_status') == 'SENT' and p.get('preflight_failure') is None):
            reasons.append('INCOMPLETE_OR_REJECTED')
        if (p.get('input_mode') != 'foreground' or p.get('board_input_mode') != 'two_click'
                or p.get('timer_source') != 'MatchService.server_tick' or p.get('input_parameters') != PARAMETERS):
            reasons.append('WRONG_INPUT_TIMER_COHORT')
        matched_sent = [row for row in sent if source is not None and (row.get('identity') or {}).get('source') == source]
        matched_ack = [row for row in acks if source is not None
                       and ((row.get('action') or {}).get('identity') or {}).get('source') == source]
        if len(matched_sent) != 1 or len(matched_ack) != 1:
            reasons.append('MISSING_OR_AMBIGUOUS_SENT_ACK_JOIN')
        if reasons:
            for reason in reasons:
                rejections[reason] = rejections.get(reason, 0) + 1
            continue
        H.append((times[3] - times[2]) / 1e6)
        I.append((times[-1] - times[3]) / 1e6)
    untimed = sum(1 for row in sent if canonical_json((row.get('identity') or {}).get('source')) not in timed)
    base = dict(schema=SCHEMA, run_id=run_id, samples=len(H), rejections=rejections, untimed_sent_swaps=untimed)
    if untimed:
        return dict(base, status='REJECTED', reason='UI_REASONING_SELF_TIMING_SENT_SWAP_UNTIMED')
    if len(H) < MIN_SAMPLES:
        return dict(base, status='REJECTED', reason='UI_REASONING_SELF_TIMING_TOO_FEW_SAMPLES')
    components = dict(controller_tail_ms=max(H), final_input_ms=max(I), selector_extra_ms=SELECTOR_RESERVE_MS,
                      command_wait_ms=command_wait_ms(**PARAMETERS), host_guard_ms=HOST_GUARD_MS)
    return dict(base, status='ACCEPTED', reason='UI_REASONING_SELF_TIMED', components=components)


def self_timed_authority(config, review, *, paths, game_executable, clock=time.perf_counter_ns):
    """Run-scoped authority from an accepted in-session review; same reserves as a calibrated profile."""
    from .game_location import validate_supported_game_assembly
    from .reasoning_common_native import CommonNativeAuthority
    from .reasoning_component_guard import VERSION
    from .reasoning_operational import host_fingerprint
    from .reasoning_operational_launch import operational_policy_json
    from .reasoning_snapshot import require, strict_json_loads
    from .reasoning_ui_profile import runtime_source_identity
    require(type(review) is dict and review.get('status') == 'ACCEPTED', 'UI_REASONING_SELF_TIMING_REJECTED')
    source, _files, _package = runtime_source_identity(paths)
    exe = Path(game_executable).resolve()
    policy = operational_policy_json(config)
    return CommonNativeAuthority(policy, FrozenJSON.of(review['components']), source,
        validate_supported_game_assembly(exe.parent / 'GameAssembly.dll'), host_fingerprint(), digest(review),
        clock() + VALID_SECONDS * 1_000_000_000, config.ai.budget_ms, review['samples'],
        minimum_ms=max(1000, strict_json_loads(policy)['minimum_turn_time_seconds'] * 1000),
        component_guard_policy=VERSION)


def _read_jsonl(paths):
    rows = []
    for path in paths:
        for raw in Path(path).read_text(encoding='utf-8').splitlines():
            try:
                rows.append(json.loads(raw))
            except ValueError:
                continue
    return rows


class SelfTimedReasoningSession:
    """Measure match 1 with BASIC, then hand later matches to a run-scoped common session."""

    def __init__(self, config, *, paths, game_executable, directory, observer, d_u1_rules=True,
                 sink_factory=None, collector_factory=None):
        self.config = config; self.paths = paths; self.game_executable = game_executable
        self.directory = Path(directory); self.observer = observer; self.d_u1_rules = d_u1_rules is True
        self.intent = FrozenAIIntent.freeze(config)
        self.run_id = 'SELF_TIMING:' + digest(dict(config=self.intent.config_id, started=time.time_ns()))[:24]
        self.sink_factory = sink_factory; self.collector_factory = collector_factory
        self.sink = None; self.collector = None; self.inner = None; self.review = None
        self.farm_directory = None; self.bound = False; self.stopped = False; self.measured_matches = 0
        self.closed = threading.Event(); self.cleanup_ok = True; self.lock = threading.Lock()

    def _publish(self, state, reason):
        try:
            self.observer(AIStatus(state, reason[:160], self.intent.config_id,
                selection_authority=state == 'REASONING'), 'AI_STATUS')
        except Exception:
            pass  # Display never grants input permission.

    def bind_run(self, farm_run_id, directory):
        from .reasoning_diagnostics import BoundedDiagnostics, LogLimits
        if self.bound or self.stopped:
            raise ValueError('self-timed reasoning session already bound/stopped')
        (self.directory / 'measure').mkdir(parents=True, exist_ok=False)
        self.farm_directory = Path(directory)
        (self.directory / 'session.json').write_text(json.dumps(dict(schema=SCHEMA, run_id=self.run_id,
            farm_run_id=farm_run_id, farm_directory=str(self.farm_directory.resolve()),
            config_id=self.intent.config_id, admission='E4_IN_SESSION_SELF_TIMING', min_samples=MIN_SAMPLES,
            input_authority=False), indent=2), encoding='utf-8')
        factory = self.sink_factory or BoundedDiagnostics
        self.sink = factory(self.directory / 'measure', limits=LogLimits(records=432, bytes=6 * 1024 * 1024))
        self.bound = True
        self._publish('WAITING', 'UI_REASONING_SELF_TIMING_MEASURING')

    def _collector(self):
        from .reasoning_swap_timing import SwapTimingCollector
        factory = self.collector_factory or SwapTimingCollector
        return factory(sink=self.sink, run_id=self.run_id)

    def _review(self):
        try:
            self.sink.flush(2.0)
        except Exception:
            pass
        records = _read_jsonl(sorted((self.directory / 'measure').glob('*.jsonl')))
        combats = _read_jsonl(sorted((self.farm_directory / 'matches').glob('*/combat.jsonl')))
        review = review_session_timing(records, combats, run_id=self.run_id)
        (self.directory / 'self_timing_review.json').write_text(json.dumps(review, indent=2), encoding='utf-8')
        return review

    def _start_inner(self):
        from .reasoning_ui_session import UIReasoningSession
        authority = self_timed_authority(self.config, self.review, paths=self.paths,
            game_executable=self.game_executable)
        inner = UIReasoningSession(self.config, authority, directory=self.directory / 'common',
            observer=self.observer)
        inner.d_u1_rules = self.d_u1_rules
        inner.bind_run(self.run_id, self.farm_directory)
        return inner

    def prepare_options(self):
        if self.stopped or not self.bound or not self.lock.acquire(False):
            return {}
        try:
            if self.inner is not None:
                return self.inner.prepare_options()
            if self.review is not None:
                return {}  # rejected: the rest of this run stays BASIC
            if self.collector is None:
                self.collector = self._collector()
                return dict(swap_timing_adapter=self.collector)
            if not getattr(self.collector, 'stopped', True):
                return {}
            review = self._review()
            self.measured_matches += 1
            if (review['reason'] == 'UI_REASONING_SELF_TIMING_TOO_FEW_SAMPLES'
                    and self.measured_matches < MAX_MEASURE_MATCHES):
                sequence = getattr(self.collector, 'sequence', 0)
                self.collector = self._collector()
                try:
                    self.collector.sequence = sequence
                except Exception:
                    pass
                self._publish('WAITING', 'UI_REASONING_SELF_TIMING_MEASURING')
                return dict(swap_timing_adapter=self.collector)
            self.review = review
            if self.review['status'] != 'ACCEPTED':
                self._publish('UNSUPPORTED', self.review['reason'])
                return {}
            self.inner = self._start_inner()
            return self.inner.prepare_options()
        except Exception as exc:
            self.review = self.review or dict(status='REJECTED', reason='UI_REASONING_SELF_TIMING_' + type(exc).__name__)
            self._publish('DEGRADED', 'UI_REASONING_SELF_TIMING_' + type(exc).__name__)
            return {}
        finally:
            self.lock.release()

    def stop(self):
        self.stopped = True
        if self.collector is not None:
            try:
                self.collector.stop()
            except Exception:
                pass
        if self.inner is not None:
            self.inner.stop()
        if self.sink is not None:
            try:
                self.sink.stop()
            except Exception:
                pass
        self.closed.set()

    def wait_closed(self, timeout=5.0):
        if self.inner is not None:
            ok = self.inner.wait_closed(timeout)
        else:
            ok = True
        if self.sink is not None:
            try:
                ok = self.sink.close(min(timeout, 1.3)) and ok
            except Exception:
                ok = False
        self.cleanup_ok = ok
        return self.closed.wait(timeout) and ok

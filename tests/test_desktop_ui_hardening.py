from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest
from unittest.mock import Mock

from pokiguard_v2.basic_policy import Intelligence, PlayStyle
from pokiguard_v2.desktop_control_plane import (
    CheckpointSummary,
    ControlPlaneSnapshot,
    DesktopConfig,
    RuntimeObservation,
    UiSafetyEvidence,
)
from pokiguard_v2.desktop_farm_controller import (
    ControllerCommandResult,
    DesktopControllerSnapshot,
    DesktopControllerState,
)
from pokiguard_v2.desktop_ui import (
    APP_BUILD,
    APP_TITLE,
    APP_VERSION,
    BOARD_INPUT_LABELS,
    CloseChoice,
    CloseIntent,
    CloseTransition,
    DesktopCloseCoordinator,
    DesktopApplication,
    DesktopEventLog,
    DesktopShutdownWorker,
    DESKTOP_TAB_TITLES,
    INITIAL_FOCUS_TARGET,
    INTELLIGENCE_LABELS,
    INPUT_DELIVERY_LABELS,
    PINNED_INPUT_DELIVERY_HELP,
    PREFERENCE_TABLE_ROWS,
    SETTINGS_TABLE_ROWS,
    VISIBLE_RUNTIME_ROWS,
    background_click_clears_entry_focus,
    decimal_digits_or_empty,
    graceful_button_text,
    match_energy_text,
    runtime_lifecycle_text,
    runtime_target_text,
    run_limit_text,
    visible_runtime_values,
)
from pokiguard_v2.pet_configuration import (
    AUDITION_LABELS,
    AuditionMode,
    PLAY_STYLE_LABELS,
)
from pokiguard_v2.win32_input import BoardInputMode


def _snapshot(
    *,
    controller: DesktopControllerSnapshot,
    lifecycle: str = "ACTIVE_COMBAT",
    stale: bool = False,
    health: str = "OK",
) -> ControlPlaneSnapshot:
    return ControlPlaneSnapshot(
        version=1,
        timestamp="2026-08-22T00:00:00.000Z",
        sampled_monotonic=time.monotonic(),
        config=DesktopConfig(),
        runtime=RuntimeObservation(
            True,
            True,
            pid=123,
            architecture="x64",
            lifecycle=lifecycle,
        ),
        checkpoint=CheckpointSummary(False),
        stale=stale,
        health=health,
        last_error=None,
        refresh_attempts=1,
        refresh_successes=1,
        refresh_errors=0,
        read_only=True,
        safety=UiSafetyEvidence(),
        controller=controller,
    )


class _CloseViewModel:
    def __init__(self) -> None:
        self.graceful: list[int] = []
        self.emergency: list[int] = []

    @staticmethod
    def _result(generation: int, reason: str) -> ControllerCommandResult:
        return ControllerCommandResult(
            True,
            reason,
            DesktopControllerState.RUNNING,
            generation,
            "2026-08-22T00:00:00.000Z",
            "run-test",
        )

    def request_graceful_stop(self, generation: int) -> ControllerCommandResult:
        self.graceful.append(generation)
        return self._result(generation, "GRACEFUL_STOP_ACCEPTED")

    def emergency_stop(self, generation: int) -> ControllerCommandResult:
        self.emergency.append(generation)
        return self._result(generation, "EMERGENCY_STOP_ACKNOWLEDGED")


class DesktopCloseCoordinatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vm = _CloseViewModel()
        self.coordinator = DesktopCloseCoordinator(self.vm)
        self.active = DesktopControllerSnapshot(
            generation=7,
            state=DesktopControllerState.RUNNING,
            active=True,
            farm_run_id="run-test",
        )

    def test_active_cancel_sends_no_stop_and_keeps_no_close_intent(self) -> None:
        result = self.coordinator.request(
            CloseChoice.CANCEL, _snapshot(controller=self.active)
        )
        self.assertTrue(result.accepted)
        self.assertEqual([], self.vm.graceful)
        self.assertEqual([], self.vm.emergency)
        self.assertEqual(CloseIntent.NONE, self.coordinator.intent)

    def test_graceful_close_is_exactly_once_and_waits_for_fresh_boss_lobby(self) -> None:
        source = _snapshot(controller=self.active)
        first = self.coordinator.request(CloseChoice.GRACEFUL, source)
        second = self.coordinator.request(CloseChoice.GRACEFUL, source)
        self.assertTrue(first.accepted)
        self.assertTrue(second.accepted)
        self.assertEqual([7], self.vm.graceful)
        self.assertEqual(
            CloseTransition.WAITING,
            self.coordinator.observe(source).transition,
        )
        stopped = replace(
            self.active,
            active=False,
            state=DesktopControllerState.STOPPED,
        )
        stale_lobby = _snapshot(controller=stopped, lifecycle="BOSS_LOBBY", stale=True)
        self.assertEqual(
            CloseTransition.WAITING,
            self.coordinator.observe(stale_lobby).transition,
        )
        fresh_lobby = _snapshot(controller=stopped, lifecycle="BOSS_LOBBY")
        self.assertEqual(
            CloseTransition.READY,
            self.coordinator.observe(fresh_lobby).transition,
        )

    def test_emergency_close_does_not_require_boss_lobby(self) -> None:
        source = _snapshot(controller=self.active)
        self.coordinator.request(CloseChoice.EMERGENCY, source)
        self.assertEqual([7], self.vm.emergency)
        stopped = replace(
            self.active,
            active=False,
            state=DesktopControllerState.STOPPED,
            emergency_stop_acknowledged_at="now",
        )
        combat = _snapshot(controller=stopped, lifecycle="ACTIVE_COMBAT")
        self.assertEqual(
            CloseTransition.READY,
            self.coordinator.observe(combat).transition,
        )

    def test_emergency_escalates_pending_graceful_close(self) -> None:
        source = _snapshot(controller=self.active)
        self.coordinator.request(CloseChoice.GRACEFUL, source)
        self.coordinator.request(CloseChoice.EMERGENCY, source)
        self.assertEqual([7], self.vm.graceful)
        self.assertEqual([7], self.vm.emergency)
        self.assertEqual(
            CloseIntent.AFTER_EMERGENCY_STOP, self.coordinator.intent
        )

    def test_stale_close_intent_cannot_close_new_generation(self) -> None:
        source = _snapshot(controller=self.active)
        self.coordinator.request(CloseChoice.GRACEFUL, source)
        newer = replace(self.active, generation=8, farm_run_id="new-run")
        observation = self.coordinator.observe(_snapshot(controller=newer))
        self.assertEqual(CloseTransition.STALE, observation.transition)
        self.assertEqual(CloseIntent.NONE, self.coordinator.intent)
        self.assertEqual([7], self.vm.graceful)


class DesktopShutdownWorkerTests(unittest.TestCase):
    def test_idle_shutdown_stops_poller_and_closes_plane_off_caller_thread(self) -> None:
        calls: list[tuple[str, str]] = []

        class _Poller:
            def stop(self, *, timeout_seconds: float) -> bool:
                calls.append(("poller", __import__("threading").current_thread().name))
                return timeout_seconds == 30.0

        class _Plane:
            def close(self) -> None:
                calls.append(("plane", __import__("threading").current_thread().name))

        worker = DesktopShutdownWorker(
            SimpleNamespace(poller=_Poller(), control_plane=_Plane())
        )
        self.assertTrue(worker.start())
        self.assertFalse(worker.start())
        deadline = time.monotonic() + 2.0
        while worker.result is None and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertIsNotNone(worker.result)
        assert worker.result is not None
        self.assertTrue(worker.result.poller_stopped)
        self.assertTrue(worker.result.control_plane_closed)
        self.assertEqual(["poller", "plane"], [name for name, _ in calls])
        self.assertTrue(all(thread == "PokiguardDesktopShutdown" for _, thread in calls))


class BoundedOperatorLogTests(unittest.TestCase):
    def test_ring_and_display_snapshot_never_exceed_exact_500_entry_bound(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            log = DesktopEventLog(Path(directory) / "events.jsonl")
            for index in range(1_337):
                log.write("synthetic_operator_event", reason=str(index))
            entries = log.entries()
            stats = log.stats()
            self.assertEqual(500, len(entries))
            self.assertEqual(500, stats["configuredBound"])
            self.assertEqual(500, stats["maxObservedEntries"])
            self.assertEqual(1_337, stats["totalEntries"])
            self.assertEqual("837", entries[0].message.split("=", 1)[1])
            self.assertEqual("1336", entries[-1].message.split("=", 1)[1])
            log.close()


class CompactPresentationContractTests(unittest.TestCase):
    def test_post_mvp_title_uses_semantic_maintenance_version(self) -> None:
        self.assertEqual(0, APP_BUILD)
        self.assertEqual("v1.3.10", APP_VERSION)
        self.assertEqual("Tool PokiguardV2 - v1.3.10", APP_TITLE)

    def test_match_energy_text_counts_each_local_turn_once(self) -> None:
        controller = DesktopControllerSnapshot(
            completed_match_turns=((1, 11), (2, 14), (3, 9)),
            current_match_turns=4,
            total_energy_used=38,
        )
        self.assertEqual(
            "Lượt / năng lượng trận hiện tại: 4\n"
            "Tổng năng lượng tiêu hao: 38",
            match_energy_text(controller),
        )

    def test_runtime_target_hides_internal_id_and_uses_display_metadata(self) -> None:
        runtime = RuntimeObservation(
            True,
            True,
            target_id="1289",
            target_name="Starburst",
            target_level=73,
            target_island="Đảo rồng",
            lobby_branch="CHINH_PHUC_ROOM",
        )

        rendered = runtime_target_text(runtime)

        self.assertEqual("Starburst LV73 - Đảo rồng", rendered)
        self.assertNotIn("1289", rendered)
        self.assertNotIn("PHÒNG CHINH PHỤC", rendered)

    def test_runtime_lifecycle_uses_proven_visible_hub_surface(self) -> None:
        self.assertEqual(
            "SẢNH TRÒ CHƠI",
            runtime_lifecycle_text(
                RuntimeObservation(
                    True,
                    True,
                    lifecycle="LOBBY_OTHER",
                    lobby_branch="GAME_LOBBY",
                )
            ),
        )
        self.assertEqual(
            "DANH SÁCH BOSS THẾ GIỚI",
            runtime_lifecycle_text(
                RuntimeObservation(
                    True,
                    True,
                    lifecycle="BOSS_LOBBY",
                    lobby_branch="WORLD_BOSS_LIST",
                )
            ),
        )
        self.assertEqual(
            "BẢN ĐỒ CHINH PHỤC",
            runtime_lifecycle_text(
                RuntimeObservation(
                    True,
                    True,
                    lifecycle="LOBBY_OTHER",
                    lobby_branch="CHINH_PHUC_MAP",
                )
            ),
        )
        island = RuntimeObservation(
            True,
            True,
            lifecycle="LOBBY_OTHER",
            lobby_branch="CHINH_PHUC_ISLAND",
            target_island="Đảo rồng",
        )
        self.assertEqual("ĐẢO RỒNG", runtime_lifecycle_text(island))
        self.assertEqual("CHƯA CHỌN BOSS", runtime_target_text(island))

    def test_graceful_button_clears_pending_text_after_controller_stops(self) -> None:
        stopping = DesktopControllerSnapshot(
            state=DesktopControllerState.GRACEFUL_STOP_REQUESTED,
            active=True,
            graceful_stop_requested=True,
        )
        stopped = replace(
            stopping,
            state=DesktopControllerState.STOPPED,
            active=False,
        )
        self.assertEqual("Đang chờ dừng sau trận hiện tại...", graceful_button_text(stopping))
        self.assertEqual("Dừng sau trận hiện tại", graceful_button_text(stopped))

    def test_control_preferences_and_diagnostics_tab_order(self) -> None:
        self.assertEqual(
            ("Điều khiển", "Tùy chọn", "AI", "Cài đặt", "Chẩn đoán / Nhật ký"),
            DESKTOP_TAB_TITLES,
        )
        self.assertEqual(
            (
                "Lối chơi", "Chế độ chơi", "Độ thông minh", "Pet của tôi", "Tiến hóa",
                "Thẻ sát thương",
                "Viên mục tiêu",
                "Điều kiện ra skill",
                "Hành động skill", "Cách đi bàn cờ",
                "Chế độ thao tác",
                "Kích thước cửa sổ game",
            ),
            PREFERENCE_TABLE_ROWS,
        )
        self.assertEqual(
            ("Tệp chạy trò chơi", "Âm báo của tool", "Log farm_runs",
             "Random trước nước đi", "Random thêm giữa hai click", "Lệch tọa độ tối đa"),
            SETTINGS_TABLE_ROWS,
        )
        self.assertEqual("notebook", INITIAL_FOCUS_TARGET)

    def test_operator_choice_labels_are_vietnamese_while_values_stay_stable(self) -> None:
        self.assertEqual("Đơn giản", PLAY_STYLE_LABELS[PlayStyle.SIMPLE])
        self.assertEqual("Cẩn trọng", PLAY_STYLE_LABELS[PlayStyle.CAREFUL])
        self.assertEqual("Cơ bản", INTELLIGENCE_LABELS[Intelligence.BASIC])
        self.assertEqual(
            "V3 (2 hướng — mặc định)",
            AUDITION_LABELS[AuditionMode.V3_TWO_DIRECTION],
        )
        self.assertEqual("Hai lần nhấp", BOARD_INPUT_LABELS[BoardInputMode.TWO_CLICK])
        self.assertEqual("Kéo thả", BOARD_INPUT_LABELS[BoardInputMode.DRAG])
        from pokiguard_v2.input_delivery import InputDeliveryMode

        self.assertEqual(
            "Tiền cảnh (mặc định)",
            INPUT_DELIVERY_LABELS[InputDeliveryMode.FOREGROUND],
        )
        self.assertEqual(
            "Ghim game để tự chơi khi dùng máy — Beta",
            INPUT_DELIVERY_LABELS[
                InputDeliveryMode.PINNED_FOREGROUND_LEASE_BETA
            ],
        )
        self.assertIn("luôn hiển thị và ở trên cùng", PINNED_INPUT_DELIVERY_HELP)
        self.assertIn("không hỗ trợ thu nhỏ", PINNED_INPUT_DELIVERY_HELP)
        self.assertIn("tạm giữ chuột", PINNED_INPUT_DELIVERY_HELP)
        self.assertIn("khóa bàn phím trong QTE", PINNED_INPUT_DELIVERY_HELP)
        self.assertIn("khả năng tốt nhất", PINNED_INPUT_DELIVERY_HELP)

    def test_blank_surface_clears_focus_but_controls_keep_their_click(self) -> None:
        for widget_class in ("Tk", "TFrame", "TLabelframe", "TLabel"):
            self.assertTrue(background_click_clears_entry_focus(widget_class))
        for widget_class in ("TEntry", "TCombobox", "TButton", "Text", "TNotebook"):
            self.assertFalse(background_click_clears_entry_focus(widget_class))

    def test_sword_threshold_entry_accepts_ascii_digits_and_temporary_empty_only(self) -> None:
        for value in ("", "0", "10", "256", "448"):
            self.assertTrue(decimal_digits_or_empty(value))
        for value in ("-1", "+10", "10.0", " 10", "10 ", "abc", "１０"):
            self.assertFalse(decimal_digits_or_empty(value))

    def test_run_limit_text_uses_validated_canonical_values(self) -> None:
        config = DesktopConfig(target_completed_matches=25, max_match_attempts=32)
        self.assertEqual(("25", "32"), run_limit_text(config))

    def test_accepted_run_immediately_locks_normalized_limits(self) -> None:
        app = SimpleNamespace(
            _locked_run_limits=None,
            target_matches=Mock(),
            max_attempts=Mock(),
            _set_config_editable=Mock(),
            _display_pet_config=Mock(),
            start_button=Mock(),
            resume_button=Mock(),
            notebook=Mock(),
            event_log=Mock(),
        )
        config = DesktopConfig(target_completed_matches=25, max_match_attempts=32)
        DesktopApplication._lock_accepted_run_config(app, config)
        self.assertEqual(("25", "32"), app._locked_run_limits)
        app.target_matches.set.assert_called_once_with("25")
        app.max_attempts.set.assert_called_once_with("32")
        app._set_config_editable.assert_called_once_with(False)
        app.start_button.configure.assert_called_once_with(state="disabled")
        app.resume_button.configure.assert_called_once_with(state="disabled")
        app.notebook.focus_set.assert_called_once_with()

    def test_control_tab_hides_low_value_runtime_identity_rows(self) -> None:
        self.assertEqual(
            (
                ("Trò chơi", "connection"),
                ("Trạng thái", "lifecycle"),
                ("Mục tiêu hiện tại", "runtime_target"),
            ),
            VISIBLE_RUNTIME_ROWS,
        )
        visible_keys = {key for _, key in VISIBLE_RUNTIME_ROWS}
        self.assertTrue(
            {"attachment", "process", "session", "match_id"}.isdisjoint(visible_keys)
        )

    def test_compact_runtime_render_never_reads_hidden_widget_keys(self) -> None:
        presentation = SimpleNamespace(
            connection="DETECTED",
            lifecycle="BOSS_LOBBY",
            runtime_target="Starburst",
        )
        self.assertEqual(
            (
                ("connection", "DETECTED"),
                ("lifecycle", "BOSS_LOBBY"),
                ("runtime_target", "Starburst"),
            ),
            visible_runtime_values(presentation),
        )


if __name__ == "__main__":
    unittest.main()

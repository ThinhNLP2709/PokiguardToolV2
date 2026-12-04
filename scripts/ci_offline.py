"""Portable focused gates; historical/live acceptance is deliberately separate."""
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
MODULES = (
    'test_tool_updater', 'test_compatibility_migration', 'test_game_update_b19',
    'test_compatibility_semantic', 'test_il2cpp_external',
    'test_native_card_ui', 'test_game_location', 'test_desktop_runtime', 'test_farm_checkpoint',
    'test_app_paths', 'test_windows_packaging', 'test_pinned_board_input', 'test_basic_policy',
    'test_reasoning_drain_resources', 'test_reasoning_post_action_resources',
    'test_reasoning_ui_status', 'test_reasoning_common_native',
    'test_reasoning_common_selection', 'test_reasoning_strategy_intent',
    'test_reasoning_health_branch_log', 'test_damage_uncertainty',
    'test_reasoning_demon_health_prefix', 'test_reasoning_refill_sword',
    'test_galaxy_shadow_sword', 'test_galaxy_shadow_sword_ui',
    'test_boss_threat',
    'test_active_skill_inventory', 'test_active_skill_evidence', 'test_skill_evidence_isolation',
    'test_icarus_core_evidence',
    'test_trex_core_evidence',
    'test_galaxy_core_evidence', 'test_reasoning_u1_bench', 'test_u2_response_evidence', 'test_u4_knowledge_situations', 'test_u4_rules', 'test_u4_tap_projection_reuse', 'test_u4_poll_profile', 'test_u4_learned_region_misses', 'test_u4_pre_evolution', 'test_u4_k4_pass', 'test_u4_g4_early_protection', 'test_u4_g4_common', 'test_u4_galaxy_control', 'test_u3_contribution_export', 'test_u4_galaxy_g2_guard', 'test_u4_g2_measured', 'test_u4_g4_measured', 'test_u4_reasoning_resilience', 'test_u4_server_event_evidence', 'test_u5_effects', 'test_u5_g4_threat', 'test_reasoning_session_tool', 'test_u8_self_timing', 'test_u6_skill_evolution', 'test_u7_model_pack', 'test_u9_boss_entries', 'test_u5_refill', 'test_u4c_schema_v2', 'test_galaxy_burst', 'test_card_library_watcher', 'test_card_effects', 'test_card_strip_order', 'test_diet_the_an', 'test_boss_scope',
    'test_galaxy', 'test_galaxy_glank', 'test_galaxy_pet_reasoning', 'test_galaxy_skill_phase',
    'test_mega_swap_control', 'test_reasoning_calibration_compat_projection',
)
if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(
        ['tests.' + name for name in MODULES]))
    raise SystemExit(not result.wasSuccessful())

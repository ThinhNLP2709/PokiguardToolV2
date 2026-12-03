"""UI opt-in owner for the synchronous per-pet Galaxy tactical branches.

This does not enable or relabel the calibrated common worker. The existing
policy checkpoints rerun G1/G2/G3 or the separate G4 passive combo adviser over
each fresh state before normal input. No G4 active-card identity is invented.
"""
import json
import threading
from pathlib import Path

from .reasoning_settings import AIStatus, FrozenAIIntent


def per_pet_options(intent, *, g4):
    """Options for the synchronous per-pet tactics; no worker or selection adapter."""
    if g4:
        return {"galaxy_reasoning": True, "g4_reasoning_budget_ms": min(250, intent.settings.budget_ms)}
    # D-C1..D-C5: one listed support card per turn. A skipped card now disables every card for
    # that turn, so an unclickable card can no longer stall the turn (live 03/12/2026).
    return {"galaxy_reasoning": True, "support_cards": True}


class GalaxyReasoningSession:
    def __init__(self, config, *, directory, observer, fallback_reason=None):
        self.intent = FrozenAIIntent.freeze(config)
        # Set when a calibrated common profile exists but cannot load: the
        # per-pet tactics still run instead of BASIC, and the cause is kept.
        self.fallback_reason = None if fallback_reason is None else str(fallback_reason)[:160]
        self.directory = Path(directory)
        self.observer = observer
        self.closed = threading.Event()
        self.cleanup_ok = True
        self.bound = False
        self.stopped = False
        self.g4 = config.play_style.value == 'galaxy_shadow_sword'

    def _publish(self, state, reason):
        try:
            self.observer(AIStatus(state, reason, self.intent.config_id,
                selection_authority=not self.stopped), "AI_STATUS")
        except Exception:
            pass  # Display never grants input permission.

    def bind_run(self, farm_run_id, directory):
        if self.bound or self.stopped:
            raise ValueError("Galaxy reasoning session already bound/stopped")
        self.directory.mkdir(parents=True, exist_ok=False)
        (self.directory / "session.json").write_text(json.dumps(dict(
            kind="G4_COMBO_BOARD_TACTICS" if self.g4 else "GALAXY_PER_PET_TACTICS", farm_run_id=farm_run_id,
            farm_directory=str(Path(directory).resolve()), config_id=self.intent.config_id,
            common_worker=False, input_authority=False,
            **({"common_profile_fallback": self.fallback_reason} if self.fallback_reason else {})),
            indent=2), encoding="utf-8")
        self.bound = True
        self._publish("WAITING", "UI_REASONING_G4_WAITING_COMBAT" if self.g4 else "UI_REASONING_GALAXY_WAITING_COMBAT")

    def prepare_options(self):
        if not self.bound or self.stopped:
            return {}
        if self.g4:
            self._publish("REASONING", "UI_REASONING_G4_PER_PET_FALLBACK" if self.fallback_reason
                else "UI_REASONING_G4_READY")
            return per_pet_options(self.intent, g4=True)
        self._publish("REASONING", "UI_REASONING_GALAXY_PER_PET_FALLBACK" if self.fallback_reason
            else "UI_REASONING_GALAXY_PETS_READY")
        return per_pet_options(self.intent, g4=False)

    def stop(self):
        if self.stopped:
            return
        self.stopped = True
        self.closed.set()
        self._publish("STOPPED", "UI_REASONING_G4_STOPPED" if self.g4 else "UI_REASONING_GALAXY_STOPPED")

    def wait_closed(self, timeout=5.0):
        return self.closed.is_set() and self.cleanup_ok

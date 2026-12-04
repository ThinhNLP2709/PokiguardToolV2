# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-folder definition for the Phase 2F.1 Windows package."""

from pathlib import Path
import os
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs


ROOT = Path(SPECPATH).resolve().parent
SRC = ROOT / "src"

datas = [
    (str(SRC / "pokiguard_v2/resources/update_config.json"), "pokiguard_v2/resources"),
    (str(SRC / "pokiguard_v2/resources/compatibility_b19.json"), "pokiguard_v2/resources"),
    (str(SRC / "pokiguard_v2/resources/compatibility_catalog.json"), "pokiguard_v2/resources"),
    # D-C5 card allowlist: the B19 card library the game loads.
    (str(SRC / "pokiguard_v2/resources/card_library_b19.json"), "pokiguard_v2/resources"),
    (
        str(SRC / "pokiguard_v2" / "resources" / "reset_capabilities.json"),
        "pokiguard_v2/resources",
    ),
    (
        str(ROOT / "reference" / "exit_ui_live_calibration.json"),
        "pokiguard_v2/resources/reference",
    ),
    (
        str(ROOT / "reference" / "exit_ui_live_calibration_1280x710.json"),
        "pokiguard_v2/resources/reference",
    ),
]
# Owner-signed reasoning model pack (U7): public key, pack and signature only.
datas.extend((str(SRC / "pokiguard_v2/resources/reasoning_model" / name), "pokiguard_v2/resources/reasoning_model")
             for name in ("pack.json", "pack.sig", "public_key.hex"))
identity = Path(os.environ['POKIGUARD_PACKAGE_IDENTITY']).resolve()
datas.extend((str(identity/name),'pokiguard_v2/resources')
             for name in ('package_build.json','package_probe.json','update_build.json'))

a = Analysis(
    [str(SRC / "pokiguard_v2" / "windows_entry.py")],
    pathex=[str(ROOT), str(SRC)],
    binaries=collect_dynamic_libs("capstone") + collect_dynamic_libs("UnityPy"),
    datas=datas + collect_data_files("UnityPy") + [
        (str(SRC / 'pokiguard_v2/resources/compatibility_ui_b19.json.gz'), 'pokiguard_v2/resources')],
    hiddenimports=[
        "pokiguard_v2.updater.protocol",
        "pokiguard_v2.updater.service",
        "pokiguard_v2.updater.transaction",
        "pokiguard_v2.compatibility.audit",
        "pokiguard_v2.compatibility.service",
        "pokiguard_v2.compatibility.probe",
        "tools.migrate_compatibility",
        "capstone",
        "pefile",
        # Imported inside the UI-owned worker path.  Listing it here makes the
        # frozen contract explicit even if PyInstaller's static scan changes.
        "tools.desktop_ui",
        "tools.farm_run",
        "tools.farm_cycle",
        "tools.basic_auto_bot",
        "tools.dinosaur_run",
        "pokiguard_v2.dinosaur_session",
        "pokiguard_v2.input_randomization",
        "pokiguard_v2.packaged_reasoning",
        "pokiguard_v2.reasoning_ui_scope",
        "pokiguard_v2.reasoning_ui_profile",
        "pokiguard_v2.reasoning_ui_session",
        # Lazily imported reasoning modules added in v1.3.8.
        "pokiguard_v2.reasoning_self_timing",
        "pokiguard_v2.reasoning_effects",
        "pokiguard_v2.reasoning_model",
        "pokiguard_v2.reasoning_refill",
        "pokiguard_v2.server_event_evidence",
        "pokiguard_v2.card_effects",
        "pokiguard_v2.boss_scope",
        "pokiguard_v2.packaged_verification",
        "tools.boss_entry",
        "tools.technical_recovery",
        "pokiguard_v2.input_delivery",
        "pokiguard_v2.pinned_board_input",
        "pokiguard_v2.foreground_lease_transport",
        "pokiguard_v2.foreground_qte_lease_transport",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "cv2",
        "mss",
        "numpy",
        "pytest",
        "pokiguard_auto",
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PokiguardToolV2",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PokiguardToolV2",
)

# PokiguardToolV2 Agent Instructions

## Workspace

### PokiguardToolV2
Primary writable project.

All new V2 code, docs, tools and tests belong here.

This project already contains:
- docs/
- reverse/
- reference/

The Cpp2IL reverse output is already inside `reverse/`.
Do not look for or require a separate `poki_reverse` workspace.

### PokiguardAuto
Reference only.

This is the working Python V1 bot containing:
- OpenCV/template matching
- board recognition
- solver
- scoring
- automation loop
- input executor
- game screenshots/state references

Never modify this folder.

Reuse or adapt the existing solver rather than rewriting working gameplay logic.

### pc
Strictly read only.

This is the real game installation.

Never:
- modify
- patch
- replace
- rename
- delete
- write to game files

Reading and inspection are allowed.

## Target architecture

V1:

screen -> CV -> board -> existing solver -> normal input

V2 target:

game state -> read-only state provider -> existing solver -> normal input

Keep CV available as fallback.

## Current scope

Until explicitly approved:

- no WriteProcessMemory
- no DLL injection
- no remote thread
- no game binary patching
- no direct MatchService.SendMove
- no direct RequestSwap
- no network/packet manipulation
- no HP/damage/reward modification
- no use of game enableAutoMove logic

External memory work begins read-only.

## Reverse engineering

Cpp2IL output is stored under:

`PokiguardToolV2/reverse/`

Use it as evidence.

Do not guess:
- field offsets
- RVAs
- ownership
- pointer chains

Record verified findings in:
- docs/il2cpp_symbols.md
- docs/board_resolution.md

If something cannot be verified, mark it UNKNOWN.

Never hard-code ASLR-dependent absolute runtime addresses.

## Development

- New code only in PokiguardToolV2.
- PokiguardAuto is read-only reference.
- pc is strictly read-only.
- Prefer small testable milestones.
- Log errors clearly.
- Invalid pointers/state must stop or fail closed.
- Keep disposable reasoning scratch files, temporary datasets and source-review
  copies under `temp/reasoning/`, never in `tmp*` folders at the project root.
  Tests should use `tests.reasoning_test_paths.reasoning_temp_root()` as the
  parent of `tempfile.TemporaryDirectory`; keep permanent evidence in docs.
- Stop at the milestone requested by the user.

## Verification

- Offline gate: `python scripts/ci_offline.py` (807 tests on 01/12/2026, about 150 s).
  If the checkout has a local `compatibility/` folder (made by a source-mode B19 migration),
  the checkpoint tests fail with `CHECKPOINT_BUILD_SCOPE_UNKNOWN`; run the gate with
  `POKIGUARD_V2_DATA_ROOT` pointing to an empty folder under `temp/reasoning/`.
  It loads only the modules listed in `scripts/ci_offline.py` (52 of 241). About 23 reasoning
  modules outside it fail on historical source pins, old fixture configs or local logs/artifacts
  that predate 23/11/2026; they are not gate regressions. Put new regression tests in a gated
  module.
- One test module needs `PYTHONPATH=<repo>;<repo>\src`, e.g.
  `python -m unittest tests.test_reasoning_u1_bench`.
- Same-board bench/timing: `python tools/reasoning_u1_bench.py corpus|run|compare|timing|freeze`
  (see `docs/opus/reports/U1_report.md`).
- Any added or changed `.py` under `src/`, `tools/` or `tests/` changes the source fingerprint that
  pins source-mode reasoning profiles; report the new fingerprint.

## Live reasoning session (source mode)

Full recipe: `docs/opus/HANDOFF_20261126.md`. Pitfalls seen on 29/11/2026:

- Launch `tools/desktop_ui.py` with `--preferences <session>/preferences.json`; without it the game
  location is empty and Start is rejected. `--artifacts` must be a new directory.
- Redirect the UI's stdout/stderr to a file. Piping into `head` closes stdout and the controller's
  `print(..., flush=True)` raises `OSError [Errno 22]` at match entry.
- A calibration request is single-use and expires after about 2 hours; create it only when the user
  is ready in the boss room.
- `qualify_common_reasoning.py --assistant-baseline <session dir> --same-source --output-dir <new dir>`.
- Install the whole bundle from `prepare_reasoning_run` (`common.json`, `control_export.json`,
  `qualification.json`, `raw/`) into `<session>/reasoning/data/preferences/reasoning_acceptance/`.
  Copying only `common.json` makes the profile load fail (`UI_REASONING_PROFILE_ValueError`) and the
  whole run silently plays BASIC.
- `prepare_control` writes calibration preferences (1 match, reasoning off). For the reasoning run set
  `target_completed_matches`/`max_match_attempts`, `ai.reasoning_enabled: true`, and keep
  `intelligence: "basic"` (the `reasoning` value is rejected by config validation). Launch with
  `POKIGUARD_V2_DATA_ROOT=<session>/reasoning/data`.
- After the run, check `galaxyReasoningEnabled: true` in every match's `auto_controller_started`
  and `faulted: false` in the UI reasoning session's `watermarks.json`. One bridge exception faults
  the session and every later match falls back to BASIC.

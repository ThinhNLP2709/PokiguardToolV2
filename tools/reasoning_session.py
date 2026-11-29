"""One-command live reasoning session: calibrate -> install -> launch (source mode).

File-only except `launch`, which starts the desktop UI the user then controls.
Encodes the pitfalls recorded in AGENTS.md: explicit --preferences, stdout to a
file (never a pipe), a single-use calibration request, the whole profile
bundle, and reasoning preferences that keep intelligence=basic.

  python tools/reasoning_session.py calibrate --preferences P --name NAME --boss-id ID --boss-name N
  python tools/reasoning_session.py launch --session DIR --mode calibration
  python tools/reasoning_session.py install --session DIR [--attempts 5] [--d-u1] [--u5]
  python tools/reasoning_session.py launch --session DIR --mode reasoning
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
ARTIFACTS = ROOT / 'docs/phase5/artifacts'
GAME = Path(r'D:\pc\PetPuzzle-1.7.4.exe')
BUNDLE = ('common.json', 'control_export.json', 'qualification.json', 'raw')


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _fresh(path):
    path = Path(path)
    if not path.exists():
        return path
    for index in range(2, 100):
        candidate = path.with_name(f'{path.name}{index}')
        if not candidate.exists():
            return candidate
    raise ValueError(f'no free directory name for {path}')


def calibrate(preferences, name, boss_id, boss_name, game=GAME):
    from tools.prepare_mega_control import prepare_control
    session = ARTIFACTS / name
    result = prepare_control(Path(preferences), session, game=Path(game), boss_id=boss_id, boss_name=boss_name)
    print(json.dumps(dict(session=str(session), source_sha256=result['source_sha256'],
        request_sha256=result['request_sha256'], next='launch --mode calibration'), indent=2))
    return session


def _calibration_farm(session):
    binding = json.loads((session / 'ui/basic_calibration/session.json').read_text(encoding='utf-8'))
    return session / 'ui/basic_calibration', Path(binding['farm_directory'])


def reasoning_preferences(raw, attempts):
    """Calibration preferences -> reasoning preferences (cap, reasoning on, intelligence stays basic)."""
    live = json.loads(json.dumps(raw))
    live['config'].update(target_completed_matches=attempts, max_match_attempts=attempts, intelligence='basic')
    live['config']['ai'] = dict(live['config'].get('ai') or {}, reasoning_enabled=True, shadow_enabled=False)
    return live


def install(session, attempts=5, d_u1=True, u5=False, authorization='OPERATOR_LIVE_REASONING_TRIAL'):
    """Export the finished BASIC control, qualify, prepare and install the whole bundle."""
    from tools.basic_calibration import export, write_new
    from tools.prepare_mega_control import prepare_reasoning_run
    from tools.qualify_common_reasoning import qualify
    session = Path(session).resolve()
    prepared = json.loads((session / 'prepared.json').read_text(encoding='utf-8'))
    timing, farm = _calibration_farm(session)
    export_path = session / 'basic_export.json'
    if not export_path.exists():
        data = export(Path(prepared['request']), prepared['request_sha256'], timing, farm)
        if data.get('errors'):
            raise ValueError('calibration export has errors: %s' % data['errors'])
        write_new(export_path, data)
    qualification = session / 'qualification'
    if not (qualification / 'qualification.json').exists():
        code = qualify(qualification, session, same_source=True)
        if code:
            raise ValueError('qualification failed; see %s' % qualification)
    prefs = json.loads((session / 'preferences.json').read_text(encoding='utf-8-sig'))
    style = prefs['config']['play_style']
    reasoning = session / 'reasoning'
    if not (reasoning / 'common.json').exists():
        prepare_reasoning_run(export_path, qualification / 'qualification.json', reasoning,
            attempt_cap=attempts, operator_authorization=authorization, d_u1_rules=d_u1, play_style=style,
            u5_rules=u5)
    target = reasoning / 'data/preferences/reasoning_acceptance'
    target.mkdir(parents=True, exist_ok=True)
    for name in BUNDLE:
        source, destination = reasoning / name, target / name
        if source.is_dir():
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(source, destination)
        else:
            shutil.copy2(source, destination)
    from pokiguard_v2.reasoning_common_native import review_bundle
    profile = json.loads((target / 'common.json').read_text(encoding='utf-8'))
    components, samples = review_bundle(target, profile)
    live = reasoning_preferences(prefs, attempts)
    (reasoning / 'preferences.json').write_text(json.dumps(live, ensure_ascii=False, indent=2), encoding='utf-8')
    from pokiguard_v2.desktop_preferences import DesktopPreferenceStore
    loaded = DesktopPreferenceStore(reasoning / 'preferences.json').load()
    if not loaded.loaded or loaded.warnings or not loaded.config.ai.reasoning_enabled:
        raise ValueError('reasoning preferences do not load: %s' % (loaded.warnings,))
    print(json.dumps(dict(installed=str(target), play_style=style, samples=samples,
        controller_tail_ms=components.get('controller_tail_ms'), source_sha256=profile['source_sha256'],
        d_u1_rules=profile.get('d_u1_rules') is True, u5_rules=profile.get('u5_rules') is True,
        attempts=attempts, next='launch --mode reasoning'), indent=2))


def launch(session, mode):
    """Start the desktop UI for this session; the user presses Start."""
    session = Path(session).resolve()
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT), str(ROOT / 'src'), str(ROOT / 'tools')]))
    if mode == 'calibration':
        prepared = json.loads((session / 'prepared.json').read_text(encoding='utf-8'))
        artifacts = _fresh(session / 'ui')
        args = ['--preferences', str(session / 'preferences.json'), '--artifacts', str(artifacts),
                '--basic-calibration-request', prepared['request'],
                '--basic-calibration-sha256', prepared['request_sha256']]
        env['POKIGUARD_V2_DATA_ROOT'] = str(session / 'data')
    elif mode == 'reasoning':
        artifacts = _fresh(session / 'reasoning/ui')
        args = ['--preferences', str(session / 'reasoning/preferences.json'), '--artifacts', str(artifacts)]
        env['POKIGUARD_V2_DATA_ROOT'] = str(session / 'reasoning/data')
    else:
        raise ValueError('mode must be calibration or reasoning')
    log = artifacts.with_name(artifacts.name + '_stdout.log')
    # Never a pipe: a closed pipe makes the controller's print() raise OSError 22.
    with open(log, 'wb') as stream:
        process = subprocess.Popen([sys.executable, '-X', 'utf8', str(ROOT / 'tools/desktop_ui.py'), *args],
            cwd=str(ROOT), env=env, stdout=stream, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0))
    print(json.dumps(dict(pid=process.pid, artifacts=str(artifacts), stdout=str(log),
        data_root=env['POKIGUARD_V2_DATA_ROOT']), indent=2))
    return process.pid


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('calibrate'); p.add_argument('--preferences', required=True); p.add_argument('--name', required=True)
    p.add_argument('--boss-id', required=True); p.add_argument('--boss-name', required=True)
    p.add_argument('--game', default=str(GAME))
    p = sub.add_parser('install'); p.add_argument('--session', required=True); p.add_argument('--attempts', type=int, default=5)
    p.add_argument('--d-u1', action='store_true'); p.add_argument('--u5', action='store_true')
    p = sub.add_parser('launch'); p.add_argument('--session', required=True)
    p.add_argument('--mode', choices=('calibration', 'reasoning'), required=True)
    args = parser.parse_args()
    if args.command == 'calibrate':
        calibrate(args.preferences, args.name, args.boss_id, args.boss_name, args.game)
    elif args.command == 'install':
        install(args.session, args.attempts, d_u1=args.d_u1, u5=args.u5)
    else:
        launch(args.session, args.mode)


if __name__ == '__main__':
    main()

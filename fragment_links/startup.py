"""Explicit desktop/runtime startup. Never sends chat input or follows return URLs."""
import json
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import time
from urllib.request import build_opener, ProxyHandler

from . import __version__
from .core import DEFAULT_PORT, Store, bridge_status
from .setup import load_settings, cdp_alive, read_cdp_port


def resolver_status(root, port=DEFAULT_PORT):
    """Inspect health and database identity without creating or altering data."""
    db = Path(root) / 'links.sqlite'
    if not db.is_file():
        return {'status': 'not_configured'}
    with closing(sqlite3.connect(db.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
        row = connection.execute("SELECT value FROM metadata WHERE key='store_id'").fetchone()
    try:
        with build_opener(ProxyHandler({})).open(f'http://127.0.0.1:{port}/health', timeout=1) as response:
            health = json.load(response)
    except (OSError, ValueError):
        return {'status': 'not_running'}
    if not row or (health.get('service'), health.get('version'), health.get('store_id')) != (
            'codex-fragment-links', __version__, row[0]):
        return {'status': 'conflict'}
    return {'status': 'running', 'pid': health.get('pid'), 'version': health['version']}


def doctor():
    root = load_settings()
    cdp = cdp_alive()
    resolver = resolver_status(root)
    adapter = bridge_status() if cdp else {'status': 'cdp_unavailable'}
    ready = (resolver['status'] == 'running' and adapter.get('status') == 'connected'
             and adapter.get('inline_clicks', {}).get('active') is True)
    return {'status': 'ready' if ready else 'not_ready', 'cdp_available': cdp,
            'resolver': resolver, 'adapter': adapter, 'navigation_tested': False}


def start_runtime(wait_seconds=45):
    """Launcher and MCP share one owned resolver, even before the first prompt."""
    root = load_settings()
    if not (root / 'service.json').is_file():
        return {'status': 'setup_required', 'reason': 'Run the bundle installer first.'}
    deadline = time.monotonic() + max(0, wait_seconds)
    while not cdp_alive():
        if time.monotonic() >= deadline:
            return {'status': 'setup_required', 'reason': 'CDP is unavailable. Start Codex with the configured launcher; no app was restarted.'}
        time.sleep(.5)
    from .server import ensure_service
    ensure_service(Store(root))
    return {'status': 'runtime_started', 'navigation_tested': False,
            'note': 'Resolver is available. Run doctor to check renderer and click relay readiness.'}


def launch_desktop():
    root = load_settings()
    config = json.loads((root / 'launch.json').read_text(encoding='utf-8-sig'))
    # A running CDP-enabled app needs only the runtime. No second app launch.
    if cdp_alive():
        return start_runtime(0)
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'Launch-Codex.ps1'
    port_file = os.environ['CODEX_FRAGMENT_CDP_PORT_FILE']
    port = read_cdp_port(port_file) if Path(port_file).exists() else config['cdp_port']
    command = ['powershell.exe', '-NoProfile', '-File', str(script),
               '-UserDataPath', config['user_data'], '-CdpPort', str(port), '-CdpPortFile', port_file]
    if config.get('executable'):
        command += ['-Executable', config['executable']]
    else:
        command += ['-Appx', '-PackageName', config['package_name']]
    if os.environ.get('CODEX_HOME'):
        command += ['-CodexHome', os.environ['CODEX_HOME']]
    result = subprocess.run(command, capture_output=True, text=True, timeout=30,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    if result.returncode:
        return {'status': 'launch_failed', 'reason': (result.stderr or result.stdout).strip()[-1800:]}
    return start_runtime(60)


def record_startup(result):
    """One bounded status file, no growing logs or private quotes."""
    root = load_settings()
    root.mkdir(parents=True, exist_ok=True)
    path = root / 'startup-status.json'
    temp = root / ('startup-status.' + str(os.getpid()) + '.tmp')
    temp.write_text(json.dumps({'time': time.time(), **result}, indent=2), encoding='utf-8')
    os.replace(temp, path)

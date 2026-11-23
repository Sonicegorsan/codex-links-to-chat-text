"""Portable settings and read-only launch preparation. Does not restart or alter Codex."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
from urllib.request import build_opener, ProxyHandler

DEFAULT_CDP_PORT = 9230


def read_cdp_port(path):
    lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    if not lines:
        raise ValueError('CDP discovery file is empty')
    line = lines[0]
    if not line.isascii() or not line.isdigit() or not 1 <= int(line) <= 65535:
        raise ValueError('CDP discovery file must start with a port between 1 and 65535')
    return int(line)


def load_settings():
    # The installed MCP manifest supplies this path, so a cache copy uses the
    # same persistent state as the canonical installation.
    root = Path(os.environ.get('CODEX_FRAGMENT_HOME', Path(__file__).resolve().parents[2] / 'data'))
    config = root / 'service.json'
    if config.is_file():
        settings = json.loads(config.read_text(encoding='utf-8-sig'))
        for key in ('CODEX_HOME', 'CODEX_FRAGMENT_NODE', 'CODEX_FRAGMENT_CDP_PORT_FILE'):
            if key in settings:
                os.environ.setdefault(key, settings[key])
    os.environ.setdefault('CODEX_FRAGMENT_HOME', str(root))
    return root


def cdp_alive():
    """Probe only the configured browser endpoint, never a return URL."""
    try:
        from .cdp import configuration
        _, path = configuration()
        port = read_cdp_port(path)
        with build_opener(ProxyHandler({})).open(f'http://127.0.0.1:{port}/json/version', timeout=1) as response:
            data = json.load(response)
        return isinstance(data.get('Browser'), str) and bool(data.get('webSocketDebuggerUrl'))
    except (OSError, ValueError, RuntimeError, IndexError):
        return False


def prepare_launch(executable=None):
    """Return a command to review. Running it is a separate user action."""
    from .cdp import configuration
    result = {'status': 'cdp_ready' if cdp_alive() else 'setup_required',
              'application_modified': False, 'application_restarted': False,
              'automatic_start_menu_replacement': False}
    port_file = None
    try:
        node, port_file = configuration()
        result.update(node=str(node), cdp_port_file=str(port_file))
    except RuntimeError as error:
        result['reason'] = str(error)
    if executable is None and os.name == 'nt':
        # Inspect only executable paths of main Codex/ChatGPT processes. Do not
        # expose full command lines, tokens, or change running instances.
        probe = "Get-CimInstance Win32_Process -Filter \"Name='ChatGPT.exe' OR Name='Codex.exe'\" | Where-Object { $_.CommandLine -notmatch ' --type=' } | Select-Object -ExpandProperty ExecutablePath -Unique | ConvertTo-Json -Compress"
        try:
            output = subprocess.run(['powershell.exe', '-NoProfile', '-Command', probe],
                capture_output=True, text=True, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
            paths = json.loads(output) if output else []
            paths = [paths] if isinstance(paths, str) else paths
            if len(paths) == 1 and Path(paths[0]).is_file():
                executable = paths[0]
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    if executable is None and os.environ.get('CODEX_HOME'):
        # Known portable layout. Prefer its existing executable over guessing
        # Store activation when process paths are unavailable (e.g. elevation).
        app = Path(os.environ['CODEX_HOME']).parent / 'App'
        candidates = [p for p in (app / 'ChatGPT.exe', app / 'Codex.exe') if p.is_file()]
        if len(candidates) == 1:
            executable = str(candidates[0])
    launcher = Path(__file__).resolve().parents[1] / 'scripts' / 'Launch-Codex.ps1'
    quote = lambda value: "'" + str(value).replace("'", "''") + "'"
    command = '& ' + quote(launcher)
    if executable:
        path = Path(executable).resolve()
        if not path.is_file() or path.suffix.lower() != '.exe':
            raise ValueError('Supply the existing Codex/ChatGPT executable')
        command += ' -Executable ' + quote(path)
    else:
        command += ' -Appx'
    if port_file:
        command += ' -UserDataPath ' + quote(Path(port_file).parent)
        # Preserve an explicit fixed-port file, but never turn Chromium's own
        # potentially stale DevToolsActivePort into our fixed-port discovery.
        current = Path(port_file)
        prepared = current.with_name('CDP-Port') if current.name == 'DevToolsActivePort' else current
        try:
            cdp_port = read_cdp_port(prepared) if prepared.exists() else DEFAULT_CDP_PORT
        except (OSError, ValueError, IndexError) as error:
            result.update(status='setup_required', reason=str(error))
            result['note'] = 'Fix the configured discovery file; no launch command was prepared.'
            return result
        command += ' -CdpPort ' + str(cdp_port) + ' -CdpPortFile ' + quote(prepared)
        result.update(prepared_port_file=str(prepared), prepared_cdp_port=cdp_port,
                      configuration_update_required=str(prepared) != str(current))
    else:
        command += ' -CdpPort ' + str(DEFAULT_CDP_PORT)
    if os.environ.get('CODEX_HOME'):
        command += ' -CodexHome ' + quote(os.environ['CODEX_HOME'])
    result['review_command'] = command
    result['note'] = ('Close Codex yourself before running the command. An already running instance may ignore flags. '
                      'Appx argument forwarding is experimental. Pin a launcher only after confirming CDP in doctor. '
                      'Normal Start-menu launches do not inherit these flags automatically. '
                      'CDP permits local code execution in the app; bind only to loopback. '
                      'Do not use port 0: Chromium can set navigator.webdriver=true and affect manual browser login. '
                      'Match CODEX_FRAGMENT_CDP_PORT_FILE to prepared_port_file after a successful launch. '
                      'If no profile is configured, supply -UserDataPath or -CdpPortFile before running the command.')
    return result


def configure(port_file, node=None):
    root = load_settings()
    root.mkdir(parents=True, exist_ok=True)
    node = node or shutil.which('node')
    if not node or not Path(node).is_file():
        raise ValueError('An existing Node.js 22+ executable is required')
    if Path(port_file).is_file():
        read_cdp_port(port_file)
    config = root / 'service.json'
    settings = json.loads(config.read_text(encoding='utf-8-sig')) if config.exists() else {}
    settings.update(CODEX_FRAGMENT_NODE=str(Path(node).resolve()),
                    CODEX_FRAGMENT_CDP_PORT_FILE=str(Path(port_file).resolve()))
    config.write_text(json.dumps(settings, indent=2), encoding='utf-8')
    return {'status': 'configured', 'config': str(config), 'app_files_modified': False}

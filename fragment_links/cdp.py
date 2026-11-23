"""Attach to the existing loopback renderer endpoint; never patch application files."""
import json
import os
from pathlib import Path
import shutil
import subprocess


def configuration():
    profile = os.environ.get("CODEX_ELECTRON_USER_DATA_PATH")
    home = os.environ.get("CODEX_HOME")
    port_file = os.environ.get("CODEX_FRAGMENT_CDP_PORT_FILE")
    if not port_file:
        if profile:
            directory = Path(profile)
            port_file = str(directory / ('CDP-Port' if (directory / 'CDP-Port').is_file() else 'DevToolsActivePort'))
        elif home:
            directory = Path(home).parent / 'Data/Electron'
            port_file = str(directory / ('CDP-Port' if (directory / 'CDP-Port').is_file() else 'DevToolsActivePort'))
        else:
            raise RuntimeError("Configure CODEX_FRAGMENT_CDP_PORT_FILE")
    node = os.environ.get("CODEX_FRAGMENT_NODE") or shutil.which("node")
    if not node:
        raise RuntimeError("Node.js 22+ is required for the CDP adapter")
    return node, port_file


def start_click_watcher(port):
    node, port_file = configuration()
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    return subprocess.Popen([node, str(Path(__file__).with_name('click_watcher.mjs')),
                             port_file, f'http://127.0.0.1:{port}'], stdin=subprocess.PIPE,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options)


def request(command, target=None):
    try:
        node, port_file = configuration()
    except RuntimeError as error:
        return {"status": "bridge_unavailable", "reason": str(error)}
    payload = {"command": command, "port_file": port_file, "target": target}
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    try:
        result = subprocess.run([node, str(Path(__file__).with_name("cdp.mjs"))],
                                input=json.dumps(payload, ensure_ascii=False), encoding="utf-8",
                                capture_output=True, timeout=55, check=True, **options)
        return json.loads(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return {"status": "bridge_unavailable", "reason": str(error)}

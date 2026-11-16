"""Configure an extracted portable bundle; no Windows tasks or app patching."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from fragment_links.setup import configure


def install(root, data, python, node, port_file, codex=None):
    root, data = Path(root).resolve(), Path(data).resolve()
    data.mkdir(parents=True, exist_ok=True)
    import os
    os.environ['CODEX_FRAGMENT_HOME'] = str(data)
    configure(port_file, node)
    # Both modern and legacy hosts execute the canonical installation, not
    # their cached source copy. Preserve the private state across updates.
    entry = str(root / 'fragment_links' / '__main__.py')
    manifest = {'mcpServers': {'codex-links-to-chat-text': {
        'command': str(python), 'args': [entry, 'mcp'], 'cwd': str(root),
        'env': {'PYTHONUTF8': '1', 'CODEX_FRAGMENT_HOME': str(data)}}}}
    for name in ('.mcp.json', 'mcp.json'):
        path = root / name
        original = data / (name.lstrip('.') + '.original')
        if path.exists() and not original.exists():
            shutil.copy2(path, original)
        path.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    if codex:
        prefix = ['powershell.exe', '-NoProfile', '-File', codex] if str(codex).lower().endswith('.ps1') else [codex]
        # Dedicated catalog with a relative source root. No global AGENTS edits.
        market = root / '.agents' / 'plugins' / 'marketplace.json'
        market.parent.mkdir(parents=True, exist_ok=True)
        market.write_text(json.dumps({'name': 'codex-links-to-chat-text-local',
            'interface': {'displayName': 'Codex Links to Chat Text'},
            'plugins': [{'name': 'codex-links-to-chat-text',
                         'source': {'source': 'local', 'path': './'}}]}, indent=2), encoding='utf-8')
        subprocess.run(prefix + ['plugin', 'marketplace', 'add', str(root)], check=True)
        subprocess.run(prefix + ['plugin', 'add', 'codex-links-to-chat-text@codex-links-to-chat-text-local', '--json'], check=True)
    return {'module': str(root), 'data': str(data), 'windows_task_created': False,
            'app_files_modified': False, 'plugin_installed': bool(codex)}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=root.parent / 'data')
    p.add_argument('--node', required=True)
    p.add_argument('--cdp-port-file', required=True)
    p.add_argument('--codex', help='Optional codex CLI executable to register/install this local bundle')
    a = p.parse_args()
    print(json.dumps(install(root, a.data, sys.executable, a.node, a.cdp_port_file, a.codex), indent=2))

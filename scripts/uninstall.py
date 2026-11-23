"""Remove only this plugin and its owned resolver; always preserve data."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from urllib.request import Request, build_opener, ProxyHandler

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from fragment_links.setup import load_settings
from fragment_links.core import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--codex', required=True)
    args = parser.parse_args()
    data = load_settings()
    prefix = ['powershell.exe', '-NoProfile', '-File', args.codex] if args.codex.lower().endswith('.ps1') else [args.codex]
    subprocess.run(prefix + ['plugin', 'remove', 'codex-links-to-chat-text@codex-links-to-chat-text-local', '--json'], check=True)
    stopped = False
    if (data / 'links.sqlite').exists():
        store = Store(data)
        request = Request(f'http://127.0.0.1:{store.port}/control/stop', data=b'',
                          headers={'Authorization': 'Bearer ' + store.control_token}, method='POST')
        try:
            with build_opener(ProxyHandler({})).open(request, timeout=3) as response:
                stopped = response.status == 204
        except OSError:
            pass
    removed = []
    for name in ('Start-Codex.vbs', 'Start-Runtime.vbs'):
        path = root.parent / name
        if path.exists() and 'Codex Links to Chat Text generated launcher' in path.read_text(encoding='utf-16'):
            path.unlink()
            removed.append(name)
    print(json.dumps({'data_preserved': str(data), 'resolver_stop_confirmed': stopped,
                      'removed_launchers': removed}))


if __name__ == '__main__':
    main()

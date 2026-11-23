"""Configure an extracted portable bundle; no Windows tasks or app patching."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from fragment_links.setup import configure, read_cdp_port, DEFAULT_CDP_PORT


def write_launchers(root, data, python, app_exe=None, user_data=None, appx_package=None, port_file=None):
    """Keep user-facing entry points in the bundle, outside disposable cache."""
    bundle = root.parent
    python = Path(python).resolve()
    quiet_python = python.with_name('pythonw.exe')
    if not quiet_python.is_file(): quiet_python = python
    launch_file = data / 'launch.json'
    if app_exe or appx_package:
        if not user_data: raise ValueError('Supply --user-data for the desktop launcher')
        if app_exe and appx_package: raise ValueError('Choose --app-exe or --appx-package')
        if app_exe and not Path(app_exe).is_file(): raise ValueError('Desktop executable does not exist')
        config = {'user_data': str(Path(user_data).resolve()),
                  'cdp_port': read_cdp_port(port_file) if Path(port_file).is_file() else DEFAULT_CDP_PORT}
        if app_exe: config['executable'] = str(Path(app_exe).resolve())
        else: config['package_name'] = appx_package
        launch_file.write_text(json.dumps(config, indent=2), encoding='utf-8')
    def literal(value): return '"' + str(value).replace('"', '""') + '"'
    data_expression = 'root & "\\data"' if data == bundle / 'data' else literal(data)
    module_expression = 'root & "\\' + root.name.replace('"', '""') + '\\fragment_links\\__main__.py"'
    for name, command in [('Start-Runtime.vbs', 'start-runtime'), ('Start-Codex.vbs', 'launch')]:
        if command == 'launch' and not launch_file.exists(): continue
        body = ('Option Explicit\n\' Codex Links to Chat Text generated launcher\nDim shell, fso, root, command, result\n'
                'Set shell = CreateObject("WScript.Shell")\n'
                'Set fso = CreateObject("Scripting.FileSystemObject")\n'
                'root = fso.GetParentFolderName(WScript.ScriptFullName)\n'
                'shell.Environment("PROCESS")("CODEX_FRAGMENT_HOME") = ' + data_expression + '\n'
                'command = Chr(34) & ' + literal(quiet_python) + ' & Chr(34) & " " & Chr(34) & '
                + module_expression + ' & Chr(34) & " ' + command + '"\n'
                'result = shell.Run(command, 0, True)\n')
        if command == 'launch':
            body += 'If result <> 0 Then MsgBox "Launch incomplete. See data/startup-status.json or ask Codex to run doctor. A running app was not restarted.", 48, "Codex Links to Chat Text"\n'
        body += 'WScript.Quit result\n'
        (bundle / name).write_bytes(body.replace('\n', '\r\n').encode('utf-16'))


def install(root, data, python, node, port_file, codex=None, app_exe=None, user_data=None, appx_package=None):
    root, data = Path(root).resolve(), Path(data).resolve()
    data.mkdir(parents=True, exist_ok=True)
    import os
    os.environ['CODEX_FRAGMENT_HOME'] = str(data)
    configure(port_file, node)
    write_launchers(root, data, python, app_exe, user_data, appx_package, port_file)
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
        output = json.loads(json.dumps(manifest))
        if name == 'mcp.json':
            output['$schema'] = 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json'
            server = output['mcpServers']['codex-links-to-chat-text']
            server['type'] = 'stdio'
            server['cwd'] = '${PLUGIN_ROOT}'
            # Agent Plugins reject absolute executable paths. A bare shell
            # launches the selected interpreter via data, never interpolated code.
            if os.name == 'nt':
                server['command'] = 'powershell.exe'
                server['args'] = ['-NoLogo', '-NoProfile', '-NonInteractive', '-Command',
                    '& $env:CODEX_LINKS_PYTHON $env:CODEX_LINKS_ENTRY mcp; exit $LASTEXITCODE']
                server['env'].update(CODEX_LINKS_PYTHON=str(python), CODEX_LINKS_ENTRY=entry)
            else:
                server['command'] = Path(python).name
                server['env']['PATH'] = str(Path(python).parent) + os.pathsep + os.environ.get('PATH', '')
        path.write_text(json.dumps(output, indent=2), encoding='utf-8')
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
    p.add_argument('--cdp-port-file', required=True, help='Use the fixed-port launcher CDP-Port file; DevToolsActivePort may be stale')
    p.add_argument('--codex', help='Optional codex CLI executable to register/install this local bundle')
    p.add_argument('--app-exe', help='Desktop executable for the generated Start-Codex.vbs')
    p.add_argument('--appx-package', help='Exact Store package name (experimental argument forwarding)')
    p.add_argument('--user-data', help='Existing desktop profile; never create a second unrelated profile')
    a = p.parse_args()
    print(json.dumps(install(root, a.data, sys.executable, a.node, a.cdp_port_file, a.codex,
                            a.app_exe, a.user_data, a.appx_package), indent=2))

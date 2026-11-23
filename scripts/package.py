"""Build and verify a reproducible source/plugin ZIP. Never includes local data."""
import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit
import zipfile


def validate_links(entries):
    """Check relative documentation links against the actual archive contents."""
    broken = []
    for name, data in entries.items():
        if not name.endswith(('.md', '/llms.txt')): continue
        text = re.sub(chr(96)*3 + '.*?' + chr(96)*3, '', data.decode('utf-8'), flags=re.S)
        for match in re.finditer(r'\[[^\]\n]*\]\((<[^>]+>|[^\s)]+)(?:\s+"[^"]*")?\)', text):
            target = match.group(1).strip('<>')
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path: continue
            resolved = posixpath.normpath(posixpath.join(str(PurePosixPath(name).parent), unquote(parsed.path)))
            if resolved not in entries: broken.append(f'{name}: {target}')
    if broken: raise ValueError('Documentation links missing from ZIP: ' + '; '.join(broken))


def collect(root):
    files = [root / name for name in ['README.md', 'REPAIR.md', 'AGENTS.md', 'COMPATIBILITY.md',
             'LICENSE', 'CHANGELOG.md', 'llms.txt', '.gitignore', 'plugin.json', 'mcp.json',
             '.mcp.json', '.codex-plugin/plugin.json', 'assets/chat-links.png']]
    for directory, suffixes in [('fragment_links', {'.py', '.js', '.mjs'}), ('tests', {'.py', '.cjs'}),
                               ('skills', {'.md'}), ('docs', {'.md'}), ('scripts', {'.py', '.ps1'})]:
        files.extend(p for p in (root / directory).rglob('*')
                     if p.is_file() and p.suffix in suffixes and '__pycache__' not in p.parts)
    entries = {}
    for path in sorted(set(files)):
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Archive source escapes the repository: ' + str(path))
        data = path.read_bytes()
        if path.name in {'mcp.json', '.mcp.json'}:
            modern = path.name == 'mcp.json'
            server = {'command': 'python',
                      'args': ['${PLUGIN_ROOT}/fragment_links/__main__.py' if modern else './fragment_links/__main__.py', 'mcp'],
                      'cwd': '${PLUGIN_ROOT}' if modern else '.', 'env': {'PYTHONUTF8': '1'}}
            manifest = {'mcpServers': {'codex-links-to-chat-text': server}}
            if modern:
                server['type'] = 'stdio'
                manifest['$schema'] = 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json'
            data = (json.dumps(manifest, indent=2) + '\n').encode()
        if path.suffix != '.png':
            data = data.replace(b'\r\n', b'\n')
        entries['module/' + path.relative_to(root).as_posix()] = data
    versions = [json.loads(entries[n])['version'] for n in
                ['module/plugin.json', 'module/.codex-plugin/plugin.json']]
    module = ast.parse(entries['module/fragment_links/__init__.py'])
    versions.append(next(ast.literal_eval(n.value) for n in module.body if isinstance(n, ast.Assign)
                         and any(isinstance(t, ast.Name) and t.id == '__version__' for t in n.targets)))
    if len(set(versions)) != 1: raise ValueError('Package and runtime versions differ')
    validate_links(entries)
    return entries


def package(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.is_relative_to(root): raise ValueError('Write the archive outside the repository')
    entries = collect(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            item = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(output.suffix + '.sha256').write_text(digest + '  ' + output.name + '\n', encoding='ascii')
    return {'archive': str(output), 'files': len(entries), 'bytes': output.stat().st_size,
            'sha256': digest, 'documentation_links': 'verified'}


if __name__ == '__main__':
    print(json.dumps(package(Path(__file__).resolve().parent.parent, Path(sys.argv[1]))))

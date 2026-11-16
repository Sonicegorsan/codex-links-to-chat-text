"""Build a small reproducible source/plugin ZIP without local app or link data."""
import json
from pathlib import Path
import sys
import zipfile

root = Path(__file__).resolve().parent.parent
output = Path(sys.argv[1]).resolve()
if root == output.parent or root in output.parents:
    raise SystemExit("Write the archive outside the repository")
files = [root / name for name in ["README.md", "REPAIR.md", "AGENTS.md", "COMPATIBILITY.md", "LICENSE", "CHANGELOG.md",
                                  ".gitignore", "plugin.json", "mcp.json", ".mcp.json", ".codex-plugin/plugin.json"]]
for directory, suffixes in [("fragment_links", {".py", ".js", ".mjs"}), ("tests", {".py", ".cjs"}),
                            ("skills", {".md"}), ("scripts", {".py", ".ps1"})]:
    files.extend(p for p in (root / directory).rglob("*") if p.is_file() and p.suffix in suffixes and "__pycache__" not in p.parts)
for name in ["plugin.json", "mcp.json", ".mcp.json", ".codex-plugin/plugin.json"]:
    json.loads((root / name).read_text(encoding="utf-8"))
output.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(output, "x", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(set(files)):
        data = path.read_bytes()
        # Installation materializes absolute paths locally. Release manifests
        # must always be portable, even when packaged from an installed bundle.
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
        data = data.replace(b'\r\n', b'\n')
        item = zipfile.ZipInfo("module/"+path.relative_to(root).as_posix(), (2026, 1, 1, 0, 0, 0))
        item.compress_type = zipfile.ZIP_DEFLATED
        item.external_attr = 0o100644 << 16
        archive.writestr(item, data)
print(json.dumps({"archive": str(output), "files": len(set(files)), "bytes": output.stat().st_size}))

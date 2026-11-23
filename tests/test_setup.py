import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from types import SimpleNamespace
from urllib.request import build_opener, ProxyHandler
from fragment_links.setup import load_settings, prepare_launch


class SetupTests(unittest.TestCase):
    def test_settings_are_loaded_without_replacing_explicit_environment(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}, clear=True):
            Path(tmp, 'service.json').write_text(json.dumps({'CODEX_FRAGMENT_NODE': 'configured-node',
                'CODEX_FRAGMENT_CDP_PORT_FILE': 'configured-port'}))
            load_settings()
            self.assertEqual(os.environ['CODEX_FRAGMENT_CDP_PORT_FILE'], 'configured-port')
            os.environ['CODEX_FRAGMENT_NODE'] = 'explicit-node'
            load_settings()
            self.assertEqual(os.environ['CODEX_FRAGMENT_NODE'], 'explicit-node')

    def test_prepare_is_a_stub_without_cdp_and_does_not_launch_anything(self):
        with patch('fragment_links.setup.cdp_alive', return_value=False), \
                patch('fragment_links.cdp.configuration', side_effect=RuntimeError('Configure CDP')), \
                patch('subprocess.run', return_value=SimpleNamespace(stdout='')), \
                patch('subprocess.Popen') as spawn:
            result = prepare_launch()
            self.assertEqual(result['status'], 'setup_required')
            self.assertIn('-Appx', result['review_command'])
            self.assertFalse(result['application_modified'])
            spawn.assert_not_called()

    def test_install_preserves_existing_data_and_generates_one_canonical_entry(self):
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'install.py'
        spec = importlib.util.spec_from_file_location('bundle_install', script)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            root = Path(tmp, 'module'); root.mkdir()
            data = Path(tmp, 'data'); data.mkdir()
            (data / 'links.sqlite').write_bytes(b'preserve-me')
            node = Path(tmp, 'node.exe'); node.touch()
            module.install(root, data, sys.executable, str(node), str(Path(tmp, 'DevToolsActivePort')))
            manifest = json.loads((root / '.mcp.json').read_text())
            config = manifest['mcpServers']['codex-links-to-chat-text']
            modern = json.loads((root / 'mcp.json').read_text())
            self.assertEqual(modern['$schema'], 'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json')
            self.assertEqual(modern['mcpServers']['codex-links-to-chat-text']['type'], 'stdio')
            modern_server = modern['mcpServers']['codex-links-to-chat-text']
            self.assertEqual(modern_server['cwd'], '${PLUGIN_ROOT}')
            self.assertNotRegex(modern_server['command'], r'[\\/:]')
            if os.name == 'nt':
                self.assertEqual(modern_server['command'], 'powershell.exe')
                self.assertEqual(modern_server['env']['CODEX_LINKS_PYTHON'], sys.executable)
                self.assertEqual(modern_server['env']['CODEX_LINKS_ENTRY'], config['args'][0])
            self.assertNotIn('$schema', manifest)
            self.assertEqual(config['args'][0], str(root.resolve() / 'fragment_links' / '__main__.py'))
            self.assertEqual(config['env']['CODEX_FRAGMENT_HOME'], str(data.resolve()))
            self.assertEqual((data / 'links.sqlite').read_bytes(), b'preserve-me')

    def test_runtime_survives_tool_disconnect_but_exits_after_desktop_endpoint_closes(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                data = json.dumps({'Browser': 'test', 'webSocketDebuggerUrl': 'ws://127.0.0.1/test'}).encode()
                self.send_response(200); self.end_headers(); self.wfile.write(data)
        browser = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=browser.serve_forever, daemon=True); thread.start()
        opener = build_opener(ProxyHandler({}))
        with tempfile.TemporaryDirectory() as tmp:
            port_file = Path(tmp, 'DevToolsActivePort'); port_file.write_text(str(browser.server_port))
            with socket.socket() as probe:
                probe.bind(('127.0.0.1', 0)); port = probe.getsockname()[1]
            env = {**os.environ, 'CODEX_FRAGMENT_HOME': tmp,
                   'CODEX_FRAGMENT_CDP_PORT_FILE': str(port_file),
                   'CODEX_FRAGMENT_NODE': str(Path(tmp, 'missing-node.exe')),
                   'CODEX_LINKS_DISCONNECT_GRACE': '2', 'PYTHONUTF8': '1'}
            code = 'from fragment_links.core import Store;from fragment_links.server import ensure_service;ensure_service(Store(port='+str(port)+'))'
            child = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, timeout=10)
            self.assertEqual(child.returncode, 0, child.stderr)
            url = f'http://127.0.0.1:{port}/health'
            with opener.open(url, timeout=1) as response:
                self.assertEqual(json.load(response)['version'], __import__('fragment_links').__version__)
            browser.shutdown(); browser.server_close(); thread.join(2)
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                try:
                    with opener.open(url, timeout=.3): pass
                except OSError: break
                time.sleep(.2)
            else: self.fail('Runtime stayed alive after the desktop endpoint closed')

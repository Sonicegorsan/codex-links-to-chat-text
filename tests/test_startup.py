import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from fragment_links.core import Store
from fragment_links.server import http_server, mcp_request
from fragment_links.startup import doctor, resolver_status, start_runtime, launch_desktop


class StartupTests(unittest.TestCase):
    def test_missing_cdp_does_not_spawn_or_claim_ready(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}), \
                patch('fragment_links.startup.cdp_alive', return_value=False), \
                patch('fragment_links.server.ensure_service') as start:
            Path(tmp, 'service.json').write_text('{}')
            self.assertEqual(start_runtime(0)['status'], 'setup_required')
            start.assert_not_called()
            self.assertFalse(Path(tmp, 'links.sqlite').exists())

    def test_cold_start_reuses_store_and_waits_for_cdp(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}), \
                patch('fragment_links.startup.cdp_alive', side_effect=[False, True]), \
                patch('fragment_links.startup.time.sleep'), \
                patch('fragment_links.server.ensure_service') as start:
            Path(tmp, 'service.json').write_text('{}')
            original = Store(tmp).identity
            self.assertEqual(start_runtime(10)['status'], 'runtime_started')
            self.assertEqual(start.call_args.args[0].identity, original)

    def test_doctor_requires_resolver_and_relay_not_just_cdp(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}), \
                patch('fragment_links.startup.cdp_alive', return_value=True), \
                patch('fragment_links.startup.resolver_status', return_value={'status':'not_running'}), \
                patch('fragment_links.startup.bridge_status', return_value={'status':'connected','inline_clicks':{'active':True}}):
            self.assertEqual(doctor()['status'], 'not_ready')
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}), \
                patch('fragment_links.startup.cdp_alive', return_value=True), \
                patch('fragment_links.startup.resolver_status', return_value={'status':'running'}), \
                patch('fragment_links.startup.bridge_status', return_value={'status':'connected','inline_clicks':{'active':False}}):
            self.assertEqual(doctor()['status'], 'not_ready')

    def test_health_refuses_another_database_and_never_navigates(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Store(Path(tmp)/'a'), Store(Path(tmp)/'b')
            def forbidden(*args): raise AssertionError('Navigation must not be called')
            server = http_server(a, 0, forbidden)
            thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
            try:
                self.assertEqual(resolver_status(a.root, server.server_port)['status'], 'running')
                self.assertEqual(resolver_status(b.root, server.server_port)['status'], 'conflict')
            finally:
                server.shutdown(); server.server_close(); thread.join()

    def test_mcp_advertises_retrieval_rules_before_any_tool_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = mcp_request({'id':1,'method':'initialize'}, Store(tmp))['result']
            self.assertIn('recover earlier discussion', result['instructions'])
            self.assertIn('even if no link was requested', result['instructions'])
            self.assertIn('Reuse an available verified link', result['instructions'])
            self.assertIn('Only the user clicks', result['instructions'])

    def test_existing_desktop_only_starts_runtime(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}), \
                patch('fragment_links.startup.cdp_alive', return_value=True), \
                patch('fragment_links.startup.start_runtime', return_value={'status':'runtime_started'}), \
                patch('fragment_links.startup.subprocess.run') as launch:
            Path(tmp, 'launch.json').write_text('{}')
            self.assertEqual(launch_desktop()['status'], 'runtime_started')
            launch.assert_not_called()

    def test_move_reinstall_preserves_link_id_and_rebinds_paths(self):
        script = Path(__file__).resolve().parents[1]/'scripts/install.py'
        spec = importlib.util.spec_from_file_location('install_move',script)
        installer = importlib.util.module_from_spec(spec); spec.loader.exec_module(installer)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            base = Path(tmp); old = base/'old'; module = old/'module'; module.mkdir(parents=True)
            node = base/'node.exe'; node.touch()
            app = base/'ChatGPT.exe'; app.touch()
            port = base/'CDP-Port'; port.write_text('9223')
            installer.install(module, old/'data', sys.executable, node, port,
                              app_exe=app, user_data=base/'profile space')
            store = Store(old/'data')
            saved = store.put({'thread_id':'11111111-1111-4111-8111-111111111111',
                               'message_id':'msg_example','quote':'Example quote'})
            identity = store.identity
            new = base/'moved bundle'; shutil.move(str(old),str(new))
            installer.install(new/'module', new/'data', sys.executable, node, port)
            moved = Store(new/'data')
            self.assertEqual(moved.identity,identity)
            self.assertEqual(moved.get(saved['id'])['quote'],'Example quote')
            manifest = json.loads((new/'module/.mcp.json').read_text())
            self.assertEqual(manifest['mcpServers']['codex-links-to-chat-text']['cwd'],str((new/'module').resolve()))
            launcher = (new/'Start-Codex.vbs').read_text(encoding='utf-16')
            self.assertIn('root & "\\data"',launcher)
            self.assertNotIn(str(old),launcher)

    @unittest.skipUnless(os.name == 'nt', 'Windows launcher')
    def test_generated_vbs_runs_bundle_entry_with_correct_data_without_an_app(self):
        script = Path(__file__).resolve().parents[1]/'scripts/install.py'
        spec = importlib.util.spec_from_file_location('install_vbs',script)
        installer = importlib.util.module_from_spec(spec); spec.loader.exec_module(installer)
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp).resolve()/'bundle space'; module = bundle/'module'; data = bundle/'data'
            (module/'fragment_links').mkdir(parents=True); data.mkdir()
            (module/'fragment_links/__main__.py').write_text(
                "import json,os,sys\nfrom pathlib import Path\n"
                "Path(os.environ['CODEX_FRAGMENT_HOME'],'called.json').write_text(json.dumps(sys.argv[1:]))\n")
            installer.write_launchers(module,data,sys.executable)
            result = subprocess.run(['cscript.exe','//nologo',str(bundle/'Start-Runtime.vbs')],
                                    capture_output=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(json.loads((data/'called.json').read_text()),['start-runtime'])


if __name__ == '__main__': unittest.main()

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from fragment_links.cdp import configuration
from fragment_links.setup import configure, prepare_launch, read_cdp_port


class FixedCdpTests(unittest.TestCase):
    def test_discovery_rejects_zero_and_preserves_explicit_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            root = Path(tmp)
            fixed = root / 'CDP-Port'; fixed.write_text('9230\n')
            legacy = root / 'DevToolsActivePort'; legacy.write_text('54321\n/browser-id\n')
            os.environ.update(CODEX_ELECTRON_USER_DATA_PATH=tmp, CODEX_FRAGMENT_NODE='node')
            self.assertEqual(configuration()[1], str(fixed))
            os.environ['CODEX_FRAGMENT_CDP_PORT_FILE'] = str(legacy)
            self.assertEqual(configuration()[1], str(legacy))
            for text in ['0\n', '65536', '-1', 'abc', '']:
                fixed.write_text(text)
                with self.assertRaises(ValueError): read_cdp_port(fixed)

    def test_prepare_preserves_fixed_port_and_does_not_write(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            root = Path(tmp); port = root / 'CDP-Port'; port.write_text('9223\n')
            exe = root / 'ChatGPT.exe'; exe.touch()
            with patch('fragment_links.setup.cdp_alive', return_value=True), \
                    patch('fragment_links.cdp.configuration', return_value=('node', str(port))):
                result = prepare_launch(str(exe))
            self.assertEqual(result['prepared_cdp_port'], 9223)
            self.assertFalse(result['configuration_update_required'])
            self.assertIn('-CdpPort 9223', result['review_command'])
            self.assertIn('-CdpPortFile', result['review_command'])
            self.assertEqual(port.read_text(), '9223\n')

    def test_prepare_migrates_legacy_discovery_in_proposal_only(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            root = Path(tmp); legacy = root / 'DevToolsActivePort'; legacy.write_text('54321\n')
            exe = root / 'ChatGPT.exe'; exe.touch()
            with patch('fragment_links.setup.cdp_alive', return_value=False), \
                    patch('fragment_links.cdp.configuration', return_value=('node', str(legacy))):
                result = prepare_launch(str(exe))
            self.assertEqual(result['prepared_cdp_port'], 9230)
            self.assertTrue(result['configuration_update_required'])
            self.assertEqual(Path(result['prepared_port_file']).name, 'CDP-Port')
            self.assertFalse((root / 'CDP-Port').exists())
            self.assertEqual(legacy.read_text(), '54321\n')

    def test_configure_does_not_save_invalid_fixed_port(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'CODEX_FRAGMENT_HOME': tmp}, clear=True):
            root = Path(tmp); node = root / 'node.exe'; node.touch()
            port = root / 'CDP-Port'; port.write_text('0\n')
            with self.assertRaises(ValueError): configure(str(port), str(node))
            self.assertFalse((root / 'service.json').exists())

    @unittest.skipUnless(os.name == 'nt' and shutil.which('powershell.exe'), 'Windows launcher checks')
    def test_busy_port_fails_before_any_launch_or_discovery_write(self):
        launcher = Path(__file__).resolve().parents[1] / 'scripts' / 'Launch-Codex.ps1'
        with tempfile.TemporaryDirectory() as tmp, socket.socket() as blocker:
            blocker.bind(('127.0.0.1', 0)); blocker.listen()
            port = blocker.getsockname()[1]; root = Path(tmp)
            harness = root / 'check.ps1'
            harness.write_text("param($Launcher,$File,[int]$Port)\nfunction Get-Process {}\n& $Launcher -Executable 'absent.exe' -CdpPort $Port -CdpPortFile $File\n", encoding='utf-8')
            result = subprocess.run(['powershell.exe', '-NoProfile', '-File', str(harness),
                str(launcher), str(root / 'CDP-Port'), str(port)], capture_output=True, timeout=15)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'unavailable', result.stderr)
            self.assertFalse((root / 'CDP-Port').exists())

    @unittest.skipUnless(os.name == 'nt' and shutil.which('powershell.exe'), 'Windows launcher checks')
    def test_isolated_port_writer_matches_python_discovery_without_starting_app(self):
        launcher = Path(__file__).resolve().parents[1] / 'scripts' / 'Launch-Codex.ps1'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); harness = root / 'write.ps1'; target = root / 'profile space' / 'CDP-Port'
            harness.write_text('''param($Launcher,$CdpPortFile,[int]$CdpPort)
$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile($Launcher,[ref]$null,[ref]$errors)
if($errors){throw 'Launcher syntax error'}
$writer=$ast.Find({param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Save-CdpPort'},$true)
Invoke-Expression $writer.Extent.Text
Save-CdpPort
''', encoding='utf-8')
            result = subprocess.run(['powershell.exe', '-NoProfile', '-File', str(harness),
                str(launcher), str(target), '9230'], capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(target.read_bytes(), b'9230\n')
            self.assertEqual(read_cdp_port(target), 9230)

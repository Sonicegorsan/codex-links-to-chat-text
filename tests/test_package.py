import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('release_package', Path(__file__).resolve().parents[1] / 'scripts/package.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PackageTests(unittest.TestCase):
    def test_missing_document_fails_even_if_readme_is_present(self):
        with self.assertRaisesRegex(ValueError, 'missing.md'):
            module.validate_links({'module/README.md': b'[Guide](docs/missing.md)'})

    def test_nested_encoded_links_and_external_links(self):
        module.validate_links({'module/docs/Guide.md': b'[Home](../README.md#install) [Space](<Space File.md>) [Web](https://example.org/) [Encoded](Space%20File.md)',
                               'module/README.md': b'# Install', 'module/docs/Space File.md': b'Example'})

    def test_current_release_reproduces_and_has_only_portable_manifests(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'a.zip', Path(tmp)/'b.zip'
            first, second = module.package(root, a), module.package(root, b)
            self.assertEqual(first['sha256'], second['sha256'])
            entries = module.collect(root)
            portable = json.loads(entries['module/plugin.json'])['extensions']['com.openai']['interface']
            legacy = json.loads(entries['module/.codex-plugin/plugin.json'])['interface']
            for manifest in (portable, legacy):
                for field in ('logo', 'composerIcon'):
                    icon = Path(manifest[field])
                    self.assertEqual(entries['module/' + icon.as_posix()], (root / icon).read_bytes())
            self.assertIn(b'${PLUGIN_ROOT}', entries['module/mcp.json'])
            self.assertIn('module/llms.txt', entries)
            self.assertFalse(any(n.startswith('module/data/') for n in entries))
            self.assertIn(first['sha256'], a.with_suffix('.zip.sha256').read_text())

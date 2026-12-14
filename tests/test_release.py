import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import build_release as release


class ReleaseSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.source = ROOT/'candidates/wahoo_main_traditional'
        self.lock = json.loads((ROOT/'release.json').read_text(encoding='utf-8'))

    def test_versioning_preserves_payload_and_all_source_line_numbers(self):
        for package, name in [('wahoo_main_traditional', 'wahoo_traditional'),
                              ('wahoo_main', 'wahoo_main')]:
            text = (ROOT/'candidates'/package/(package+'.dict.yaml')).read_text(encoding='utf-8')
            output = release.version_dictionary(text, name, self.lock['version'])
            self.assertEqual(text.split('\n...\n', 1)[1], output.split('\n...\n', 1)[1])
            self.assertEqual(len(text.split('\n...\n')[0].splitlines()),
                             len(output.split('\n...\n')[0].splitlines()))
        rows = csv.DictReader(io.StringIO((self.source/'provenance.tsv').read_text(encoding='utf-8')), delimiter='\t')
        output = release.version_dictionary((self.source/'wahoo_main_traditional.dict.yaml').read_text(encoding='utf-8'),
                                            'wahoo_traditional', self.lock['version']).splitlines()
        for row in rows:
            fields = output[int(row['output_line'])-1].split('\t')
            self.assertEqual(fields[:2], [row['output_text'], row['code']])
            self.assertEqual(fields[2] if len(fields)>2 else '', row['selected_weight'])

    def test_changed_snapshot_rejected_before_copy(self):
        lock = json.loads(json.dumps(self.lock))
        lock['inputs']['candidates/wahoo_main_traditional/manifest.json'] = '0'*64
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                release.copy_traditional(Path(tmp), lock)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_changed_artifact_rejected_before_copy(self):
        original = release.trial.check_file
        def changed(root, name, digest):
            if name == 'essay.txt':
                raise ValueError('Simulated changed essay')
            return original(root, name, digest)
        with tempfile.TemporaryDirectory() as tmp, patch.object(release.trial, 'check_file', side_effect=changed):
            with self.assertRaises(ValueError):
                release.copy_traditional(Path(tmp), self.lock)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_traditional_package_contains_only_expected_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            release.copy_traditional(folder, self.lock)
            expected = {'metadata/wahoo_main_traditional/'+n for n in release.TRADITIONAL_METADATA}
            expected.update(release.TRADITIONAL_LICENSES)
            expected.update(['LICENSE', 'rime/essay.txt', 'rime/wahoo_traditional.dict.yaml', 'metadata/sources.lock.json'])
            self.assertEqual({p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}, expected)
            self.assertEqual((folder/'rime/essay.txt').read_bytes(), (self.source/'essay.txt').read_bytes())
            release.check_payloads(folder, ['luna'], self.lock)


if __name__ == '__main__':
    unittest.main()

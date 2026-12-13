import csv
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).parents[1]/'tools'))
import build_ice_clover_extra as builder
from analyze_candidates import rows


class Converter:
    def convert(self, text):
        return text.replace('綠', '绿').replace('詞', '词').replace('舊', '旧').replace('檵', '𪲛')


class ThirdBatchTests(unittest.TestCase):
    def fixture(self, root, name, body):
        path = root/name
        path.write_text('---\nname: test\n...\n'+body, encoding='utf-8')
        return path

    def test_key_exclusion_from_both_batches_preserves_ice_and_scope(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ice = self.fixture(root, 'ice.yaml', '綠色\tlv se\t12\n绿色\tlu se\t17\n舊词\tjiu ci\t8\n旧詞\tjiu zi\t9\n新词\txin ci\t99\n新詞\txin ci\t25\n新词\txin zi\t5\n檵木\tji mu\t3\n独有\tdu you\t7\n')
            base = self.fixture(root, 'base.yaml', '绿色\twrong\t99999\n旧词\twrong\t10s\n新词\t不合法\tbad\n')
            extra = self.fixture(root, 'extra.yaml', '新詞\twrong\t3\n𪲛木\t𪲛 mu\t100\n')
            first = self.fixture(root, 'first.yaml', '绿色\tlv se\t1\n')
            second = self.fixture(root, 'second.yaml', '旧词\tjiu ci\t2\n')
            baseline = self.fixture(root, 'baseline.yaml', '新词\txin ci\t100%\n')
            output = root/'out'
            stats = builder.extract([('ice.yaml',ice)], [('base.yaml',base,'base_phrase'),('extra.yaml',extra,'additional_default')], [first,second], baseline, Converter(), output)
            self.assertEqual([r[1:] for r in rows(output/(builder.PACKAGE+'.dict.yaml'))], [('新词','xin ci','99'),('新詞','xin ci','25'),('新词','xin zi','5'),('檵木','ji mu','3')])
            self.assertEqual(stats['prior_batches_overlap_keys'], 0)
            self.assertEqual(stats['intersection_rows_skipped_for_prior_batches'], 4)
            self.assertEqual(stats['selected_keys_by_comparison_scope'], {'base_phrase':1,'additional_default_only':1})
            self.assertEqual(stats['row_partition_against_luna'], {'exact_text_code_duplicate':1,'same_key_code_different_form':1,'existing_key_new_code_review':1,'new_text_key':1})
            with (output/(builder.PACKAGE+'.provenance.tsv')).open(encoding='utf-8') as stream:
                provenance = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual([r['comparison_scope'] for r in provenance], ['base_phrase']*3+['additional_default_only'])
            self.assertEqual([r['source_line'] for r in provenance], ['8','9','10','11'])
            self.assertTrue(all(r['source_path']=='ice.yaml' for r in provenance))

    def test_empty_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ice = self.fixture(root,'ice.yaml','綠色\tlv se\t1\n')
            comparison = self.fixture(root,'comparison.yaml','绿色\twrong\tbad\n')
            prior = self.fixture(root,'prior.yaml','绿色\tlv se\t2\n')
            empty = self.fixture(root,'empty.yaml','')
            stats = builder.extract([('ice.yaml',ice)],[('comparison.yaml',comparison,'base_phrase')],[empty,prior],empty,Converter(),root/'out')
            self.assertEqual(stats['selected_rows'],0)
            self.assertEqual(list(rows(root/'out'/(builder.PACKAGE+'.dict.yaml'))),[])

    def archive_fixture(self):
        content = b'---\nname: test\n...\nword\tcode\t1\n'
        entry = b'name: clover\nimport_tables:\n  - clover.base\n'
        stream = io.BytesIO()
        with zipfile.ZipFile(stream,'w') as bundle:
            bundle.writestr('clover.dict.yaml',entry)
            bundle.writestr('clover.base.dict.yaml',content)
            bundle.writestr('../ignored.txt',b'ignored')
        data = stream.getvalue()
        sha = lambda b: hashlib.sha256(b).hexdigest()
        lock = {'comparison_archive':{'sha256':sha(data),'entry_path':'clover.dict.yaml','entry_sha256':sha(entry),'url':'https://example.invalid/clover.zip'},'files':[{'source':'clover','path':'clover.base.dict.yaml','cache_path':'clover/clover.base.dict.yaml','sha256':sha(content)}]}
        return data, lock, content

    def test_archive_verifies_archive_entry_members_and_import_scope(self):
        data, lock, content = self.archive_fixture()
        self.assertEqual(builder.archive_inputs(data,lock),{'clover/clover.base.dict.yaml':content})
        with self.assertRaisesRegex(ValueError,'Checksum mismatch'):
            builder.archive_inputs(data+b'corrupt',lock)
        lock['comparison_archive']['entry_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError,'Clover default entry'):
            builder.archive_inputs(data,lock)
        data, lock, _ = self.archive_fixture()
        lock['files'][0]['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError,'clover.base.dict.yaml'):
            builder.archive_inputs(data,lock)
        data, lock, _ = self.archive_fixture()
        lock['files'] = []
        with self.assertRaisesRegex(ValueError,'default imports'):
            builder.archive_inputs(data,lock)

    def test_fetch_writes_only_locked_inputs_and_never_overwrites_corruption(self):
        data, lock, content = self.archive_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError,'Missing input'):
                builder.prepare_inputs(root,lock,False)
            with patch.object(builder,'download',return_value=data) as download:
                builder.prepare_inputs(root,lock,True)
                download.assert_called_once()
            target = root/'clover/clover.base.dict.yaml'
            self.assertEqual(target.read_bytes(),content)
            self.assertEqual([p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()],['clover/clover.base.dict.yaml'])
            target.write_bytes(b'changed')
            with patch.object(builder,'download') as download:
                with self.assertRaisesRegex(ValueError,'Altered cached input'):
                    builder.prepare_inputs(root,lock,True)
                download.assert_not_called()
            self.assertEqual(target.read_bytes(),b'changed')


if __name__=='__main__':
    unittest.main()

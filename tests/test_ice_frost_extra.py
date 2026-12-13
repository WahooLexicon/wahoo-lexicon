from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parents[1]/'tools'))
import build_ice_frost_extra as builder
from analyze_candidates import rows


class Converter:
    def convert(self, text):
        return text.replace('綠', '绿').replace('詞', '词')


class SecondBatchTests(unittest.TestCase):
    def fixture(self, root, relative, body):
        p = root/relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('---\nname: test\n...\n'+body, encoding='utf-8')
        return p

    def test_excludes_all_first_batch_forms_and_readings_and_uses_ice_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ice = self.fixture(root, 'ice/base.yaml', '綠色\tlv se\t12\n绿色\tlu se\t17\n新词\txin ci\t99\n新詞\txin ci\t25\n新词\txin zi\t5\n独有\tdu you\t7\n')
            frost = self.fixture(root, 'frost/base.yaml', '绿色\tinvalid/pinyin\t99999\n新词\twrong\t10s\n')
            first = self.fixture(root, 'first.yaml', '绿色\tlv se\t1\n')
            baseline = self.fixture(root, 'baseline.yaml', '新词\txin ci\t100%\n')
            output = root/'out'
            stats = builder.extract([('base.yaml',ice)],[('base.yaml',frost)],first,baseline,Converter(),output)
            entries = [r[1:] for r in rows(output/(builder.PACKAGE+'.dict.yaml'))]
            self.assertEqual(entries,[('新词','xin ci','99'),('新詞','xin ci','25'),('新词','xin zi','5')])
            self.assertEqual(stats['first_batch_overlap_keys'],0)
            self.assertEqual(stats['intersection_rows_skipped_for_first_batch'],2)
            self.assertEqual(stats['selected_comparison_keys'],1)
            self.assertEqual(stats['row_partition_against_luna'],{'exact_text_code_duplicate':1,'same_key_code_different_form':1,'existing_key_new_code_review':1})
            self.assertEqual(stats['scanned_rows_by_source_file'],{'frost/base.yaml':2,'ice/base.yaml':6})
            provenance=(output/(builder.PACKAGE+'.provenance.tsv')).read_text('utf-8')
            self.assertIn('base.yaml\t6\t新词\txin ci\t99',provenance)
            self.assertNotIn('99999',provenance)
            self.assertNotIn('wrong',provenance)

    def test_all_intersection_keys_can_be_excluded(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            ice=self.fixture(root,'ice.yaml','綠色\tlv se\t10\n')
            frost=self.fixture(root,'frost.yaml','绿色\twrong\t1\n')
            first=self.fixture(root,'first.yaml','绿色\tlv se\t5\n')
            baseline=self.fixture(root,'baseline.yaml','新词\txin ci\t10\n')
            stats=builder.extract([('base.yaml',ice)],[('base.yaml',frost)],first,baseline,Converter(),root/'out')
            self.assertEqual(stats['selected_rows'],0)
            self.assertEqual(stats['selected_comparison_keys'],0)
            self.assertEqual(list(rows(root/'out'/(builder.PACKAGE+'.dict.yaml'))),[])


if __name__=='__main__':
    unittest.main()

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

TOOLS = Path(__file__).parents[1]/'tools'
sys.path.insert(0, str(TOOLS))
import build_ice_common as builder
from analyze_candidates import rows


class Converter:
    def convert(self, text):
        return text.replace('綠', '绿').replace('詞', '词')


class IceCommonTests(unittest.TestCase):
    def test_membership_only_preserves_ice_readings_weights_and_forms(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def write(name, body):
                p = root/name
                p.write_text('---\nname: test\n...\n'+body, encoding='utf-8')
                return p
            ice = write('ice.yaml', '綠色\tlv se\t12\n绿色\tlu se\t17\n新词\txin ci\t99\n独有\tdu you\t20\n')
            compare = write('compare.yaml', '绿色\tthis-is-not-pinyin\t99999\n新詞\tother data\t10s\n')
            baseline = write('baseline.yaml', '綠色\tlv se\t100%\n')
            essay = root/'essay.txt'; essay.write_text('新词\t10\n', encoding='utf-8')
            output = root/'out'
            stats = builder.extract([('ice.yaml', ice)], [('compare.yaml', compare)], baseline, essay, Converter(), output)
            data = [r[1:] for r in rows(output/'wahoo_ice_common.dict.yaml')]
            self.assertEqual(data, [('綠色','lv se','12'),('绿色','lu se','17'),('新词','xin ci','99')])
            self.assertEqual(stats['selected_comparison_keys'],2)
            self.assertEqual(stats['new_text_keys_against_luna'],1)
            self.assertEqual(stats['new_text_keys_absent_from_luna_and_essay'],0)
            self.assertEqual(stats['row_partition_against_luna'], {'exact_text_code_duplicate':1,'existing_key_new_code_review':1,'new_text_key':1})
            provenance=(output/'wahoo_ice_common.provenance.tsv').read_text('utf-8')
            self.assertIn('ice.yaml\t4\t綠色\tlv se\t12',provenance)
            self.assertNotIn('99999',provenance)
            self.assertNotIn('compare.yaml',provenance)
    def test_baseline_relations_do_not_collapse_forms(self):
        baseline={'绿色':'lv se'}
        exact={('綠色','lv se')}
        self.assertEqual(builder.baseline_relation('绿色','lv se','绿色',baseline,exact),'same_key_code_different_form')
        self.assertEqual(builder.baseline_relation('綠色','lv se','绿色',baseline,exact),'exact_text_code_duplicate')
        self.assertEqual(builder.baseline_relation('綠色','lu se','绿色',baseline,exact),'existing_key_new_code_review')
    def test_check_detects_modified_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); stage=root/'stage'; stage.mkdir(); target=root/'out'
            (stage/'file.txt').write_text('expected',encoding='utf-8')
            builder.publish(stage,target,False)
            builder.publish(stage,target,True)
            (target/'file.txt').write_text('changed',encoding='utf-8')
            with self.assertRaises(ValueError): builder.publish(stage,target,True)


if __name__ == '__main__':
    unittest.main()

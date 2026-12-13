import importlib.util
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('analyze',Path(__file__).parents[1]/'tools/analyze_candidates.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

class CandidateTests(unittest.TestCase):
    def test_diaeresis_survives_tone_removal(self):
        self.assertEqual(a.normalize_code('lǜ nǚ lü lu:'),'lv nv lv lv')
        self.assertNotEqual(a.normalize_code('lǜ'),a.normalize_code('lù'))
    def test_syllabic_nasal_and_neutral(self):
        self.assertEqual(a.normalize_code('ń ň ǹ ḿ de'),'n n n m de')
    def test_reject_unknown_code_not_silent_repair(self):
        for code in ['lu4','lu/ lv','',"xi'an"]:
            with self.assertRaises(ValueError): a.normalize_code(code)
    def test_keep_alternative_readings(self):
        m={};a.add_code(m,'长大','zhang da');a.add_code(m,'长大','chang da');a.add_code(m,'长大','zhang da')
        self.assertEqual(a.codes(m['长大']),{'zhang da','chang da'})
    def test_header_comments_and_weight(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.yaml';p.write_text('# x\n---\nname: test\n...\n# ignored\n绿色\tlǜ sè\t12 # note\n\n',encoding='utf8')
            result=list(a.rows(p));self.assertEqual(result[0][1:],('绿色','lǜ sè','12'))
    def test_word_flags_are_not_deletion_rules(self):
        self.assertTrue(a.han_only('〇中文'))
        self.assertTrue(a.han_only('𠀀'))
        self.assertFalse(a.han_only('3D打印'))
    def test_preserve_bad_weight_for_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.yaml';p.write_text('---\nname: test\n...\n词\tci\t10s\n',encoding='utf8')
            self.assertEqual(list(a.rows(p))[0][-1],'10s')
    def test_excluded_codes_do_not_inflate_conversion_collisions(self):
        class Converter:
            def convert(self, text):
                return {'綠色': '绿色'}.get(text, text)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.yaml'
            p.write_text('---\nname: test\n...\n綠色\tlǜ sè\t10\n绿色\tlv se\t10\n异常\tyi4 chang2\t10s\n缺权重\tque quan zhong\n', encoding='utf8')
            mapping, stats=a.analyze_source('test', [p], (Converter(),)*4)
            self.assertEqual(stats['raw_records'],4)
            self.assertEqual(stats['raw_texts_with_no_supported_code'],1)
            self.assertEqual(stats['collapsed_text_count'],1)
            self.assertEqual(stats['normalized_unique_texts'],2)
            self.assertEqual(stats['review_flags']['invalid_weight_rows'],1)
            self.assertEqual(stats['review_flags']['rows_without_weight'],1)
            self.assertEqual(a.codes(mapping['绿色']), {'lv se'})
    def test_reject_missing_header(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'test.yaml';p.write_text('词\tci\n',encoding='utf8')
            with self.assertRaises(ValueError): list(a.rows(p))

if __name__=='__main__': unittest.main()

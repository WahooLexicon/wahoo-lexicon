from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).parents[1]/'tools'))
import scan_quality as scanner

ROOT = Path(__file__).parents[1]
RULES = json.loads((ROOT/'quality/rules-v1.json').read_text('utf-8'))


class Converter:
    def __init__(self, mapping=None):
        self.mapping = mapping or {}

    def convert(self, text):
        return self.mapping.get(text,text)


def converters():
    return (Converter({'羅列':'罗列','綠色':'绿色'}),Converter({'罗列':'羅列','绿色':'綠色'}),Converter({'罗列':'羅列','绿色':'綠色'}),Converter({'罗列':'羅列','绿色':'綠色'}))


def record(text, code, weight='1', source='ice', package='wahoo_ice_common', line=4):
    return {'package':package,'source':source,'input_line':line,'upstream_path':'base.yaml',
            'upstream_line':line,'text':text,'code':code,'weight':weight,'comparison_scope':''}


def enriched(r):
    code, flags, bucket = scanner.record_signals(r,RULES)
    return {**r,'normalized_code':code,'row_flags':json.dumps(flags),'weight_bucket':bucket}


class QualityScanTests(unittest.TestCase):
    def test_doubtful_records_are_preserved_and_not_silently_repaired(self):
        r = record('异常','yi4 chang','bad')
        code, flags, bucket = scanner.record_signals(r,RULES)
        self.assertIsNone(code)
        self.assertEqual(set(flags),{'invalid_code_format','invalid_weight_format'})
        self.assertEqual(bucket,'invalid')
        self.assertEqual(r['code'],'yi4 chang')
        self.assertEqual(r['weight'],'bad')
        code, flags, _ = scanner.record_signals(record('绿色','lǜ sè'),RULES)
        self.assertEqual(code,'lv se')
        self.assertNotIn('invalid_code_format',flags)

    def test_low_weight_long_text_and_non_han_are_not_rejection_rules(self):
        r = record('3D打印','san di da yin','0')
        group = scanner.classify_group('3D打印',[enriched(r)],converters(),RULES)
        self.assertEqual(group['decision'],'pending')
        self.assertEqual(group['flags'],['non_han_text'])
        self.assertEqual(group['priority'],'P2')
        _, flags, bucket = scanner.record_signals(record('词','ci','0'),RULES)
        self.assertEqual(flags,[])
        self.assertEqual(bucket,'numeric_low')
        _, flags, _ = scanner.record_signals(record('长'*13,' '.join(['chang']*13)),RULES)
        self.assertEqual(flags,['long_text'])

    def test_format_and_length_flags_have_precise_scope(self):
        _, flags, _ = scanner.record_signals(record('花儿','hua'),RULES)
        self.assertIn('syllable_count_mismatch',flags)
        _, flags, _ = scanner.record_signals(record('不\u200b可见','bu ke jian'),RULES)
        self.assertIn('suspicious_unicode',flags)
        _, flags, _ = scanner.record_signals(record('词','ci',''),RULES)
        self.assertEqual(flags,['missing_weight'])
        _, flags, bucket = scanner.record_signals(record('词','ci','',source='luna',package='luna'),RULES)
        self.assertEqual(flags,[])
        self.assertEqual(bucket,'missing')

    def test_cross_source_conflict_keeps_forms_and_both_readings(self):
        records=[enriched(record('羅列','luo lie','100%','luna','luna')),enriched(record('罗列','luo li'))]
        group=scanner.classify_group('罗列',records,converters(),RULES)
        self.assertEqual(group['priority'],'P1')
        self.assertIn('source_readings_disjoint',group['flags'])
        self.assertIn('form_readings_disjoint',group['flags'])
        self.assertIn('form_collision',group['flags'])
        self.assertEqual(group['forms'],['罗列','羅列'])
        self.assertEqual(group['readings_by_source'],{'ice':['luo li'],'luna':['luo lie']})
        self.assertEqual(group['decision'],'pending')

    def test_batches_do_not_count_as_independent_reading_sources(self):
        records=[enriched(record('长大','zhang da',package='one')),enriched(record('长大','chang da',package='two'))]
        group=scanner.classify_group('长大',records,converters(),RULES)
        self.assertEqual(list(group['readings_by_source']),['ice'])
        self.assertNotIn('source_readings_disjoint',group['flags'])
        self.assertIn('multiple_readings',group['flags'])

    def test_regional_and_roundtrip_proxies_do_not_approve_forms(self):
        conv=(Converter({'參照':'别词'}),Converter({'原词':'參照'}),Converter({'原词':'台形'}),Converter({'原词':'港形'}))
        group=scanner.classify_group('原词',[enriched(record('原词','yuan ci'))],conv,RULES)
        self.assertIn('roundtrip_changed',group['flags'])
        self.assertIn('regional_forms_differ',group['flags'])
        self.assertEqual(group['decision'],'pending')
        self.assertEqual(group['forms'],['原词'])

    def test_output_cannot_escape_local_reports_or_overwrite_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            self.assertEqual(scanner.output_path(root,root/'reports/new'),(root/'reports/new').resolve())
            for invalid in [root/'dist',root/'reports',root/'reports/../docs']:
                with self.assertRaises(ValueError):scanner.output_path(root,invalid)
            (root/'reports/existing').mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'already exists'):
                scanner.output_path(root,root/'reports/existing')

    def test_sampler_is_deterministic_and_order_independent(self):
        a=scanner.Sampler(3,'seed'); b=scanner.Sampler(3,'seed')
        for n in range(100):a.add('bucket',str(n))
        for n in reversed(range(100)):b.add('bucket',str(n))
        self.assertEqual(a.selections(),b.selections())
        self.assertEqual(len(a.selections()),3)

    def test_scan_reconciles_queues_database_samples_and_all_pending(self):
        inputs=[{'package':'luna'},{'package':'wahoo_ice_common'}]
        data={'luna':[record('羅列','luo lie','100%','luna','luna')],
              'wahoo_ice_common':[record('罗列','luo li',line=4),record('新词','xin ci',line=5),record('异常','yi4 chang','bad',line=6),record('3D打印','san di da yin',line=7),record('字','zi',line=8)]}
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            stats=scanner.scan(output,inputs,lambda item:iter(data[item['package']]),converters(),RULES)
            self.assertEqual(stats['records'],6)
            self.assertEqual(stats['comparison_groups'],5)
            self.assertEqual(stats['groups_by_priority'],{'P0':1,'P1':1,'P2':1,'NONE':2})
            self.assertEqual(stats['decision_counts'],{'pending':5,'core':0,'extension':0,'reject':0})
            self.assertEqual(stats['groups_by_unit_scope']['character'],1)
            with closing(sqlite3.connect(output/'review.sqlite3')) as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM records').fetchone()[0],6)
                self.assertEqual(db.execute('SELECT code,weight FROM records WHERE text=?',('异常',)).fetchone(),('yi4 chang','bad'))
            for p in ['p0','p1','p2']:
                lines=(output/(p+'-queue.jsonl')).read_text('utf-8').splitlines()
                self.assertEqual(len(lines),1)
                group=json.loads(lines[0])
                self.assertEqual(group['priority'],p.upper())
                self.assertEqual(group['record_count'],len(group['records']))
            samples=[json.loads(line) for line in (output/'review-start.jsonl').read_text('utf-8').splitlines()]
            self.assertEqual(len(samples),5)
            self.assertTrue(any(s['priority']=='NONE' for s in samples))

    def test_source_rows_fail_on_mismatched_original_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            (root/'dict.yaml').write_text('---\nname: test\n...\n词\tci\t1\n',encoding='utf-8')
            (root/'provenance.tsv').write_text('record\tsource_path\tsource_line\ttext\tcode\tweight\tcomparison_key\n1\tbase.yaml\t2\t词\tci\t1\t词\n',encoding='utf-8')
            item={'source':'ice','package':'wahoo_ice_common','dictionary':'dict.yaml','provenance':'provenance.tsv'}
            result=list(scanner.source_rows(root,item,{'base.yaml':['# header','词\tci\t1']},Converter()))
            self.assertEqual(result[0]['upstream_line'],2)
            with self.assertRaisesRegex(ValueError,'original fields differ'):
                list(scanner.source_rows(root,item,{'base.yaml':['# header','词\tci\t2']},Converter()))

    def test_scan_rejects_overlap_between_ice_batches(self):
        inputs=[{'package':'one'},{'package':'two'}]
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'overlap'):
                scanner.scan(Path(directory),inputs,lambda i:iter([record('词','ci',package=i['package'])]),converters(),RULES)


if __name__=='__main__':
    unittest.main()

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).parents[1]/'tools'))
import scan_baselines as split
import scan_quality as scanner

ROOT=Path(__file__).parents[1]
RULES=json.loads((ROOT/'quality/rules-v1.json').read_text(encoding='utf-8'))


class Identity:
    def convert(self,text):return text


def record(source,text,code,line):
    package='luna' if source=='luna' else 'wahoo_ice_common'
    return {'package':package,'source':source,'input_line':line,'upstream_path':'source.yaml',
            'upstream_line':line,'text':text,'code':code,'weight':'' if source=='luna' else '10','comparison_scope':''}


class BaselineScanTests(unittest.TestCase):
    def test_same_key_different_readings_have_independent_priorities_and_ids(self):
        rows={'luna':[record('luna','甲','jia',5),record('luna','乙','yi',6),record('luna','乙','ni',7)],
              'wahoo_ice_common':[record('ice','甲','ge',5),record('ice','丙','bing',6)]}
        inputs=[{'package':'luna','source':'luna'},{'package':'wahoo_ice_common','source':'ice'}]
        action={'id':'example','baseline':'traditional','record_id':'luna:5','operation':'replace_code',
                'scope':'test only','new_code':'xia'}
        parent=ROOT/'reports';parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as temporary:
            folder=Path(temporary)
            stats=split.scan_separate(folder,inputs,lambda i:iter(rows[i['package']]),(Identity(),)*4,RULES,[action])
            self.assertEqual(stats['records'],5)
            self.assertEqual(stats['shared_comparison_keys'],1)
            self.assertEqual(stats['unique_comparison_keys_across_baselines'],3)
            self.assertEqual(stats['cross_baseline_reading_relations'],{'disjoint':1})
            groups=[]
            for baseline,source in split.BASELINES.items():
                with closing(sqlite3.connect(folder/baseline/'review.sqlite3')) as db:
                    groups.append(json.loads(db.execute('SELECT detail FROM groups WHERE comparison_key=?',('甲',)).fetchone()[0]))
                    self.assertEqual(db.execute('SELECT DISTINCT source FROM records').fetchall(),[(source,)])
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM groups WHERE decision!='pending'").fetchone()[0],0)
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM flags WHERE flag LIKE 'source_readings_%'").fetchone()[0],0)
            self.assertEqual([g['priority'] for g in groups],['NONE','NONE'])
            self.assertNotEqual(groups[0]['group_id'],groups[1]['group_id'])
            self.assertEqual(groups[0]['legacy_comparison_group_id'],groups[1]['legacy_comparison_group_id'])
            self.assertEqual(stats['baselines']['traditional']['groups_by_priority']['P2'],1)
            sample=[json.loads(x) for x in (folder/'traditional/review-start.jsonl').read_text(encoding='utf-8').splitlines()]
            entry=next(g for g in sample if g['comparison_key']=='甲')
            self.assertEqual(entry['records'][0]['code'],'jia')
            self.assertEqual(entry['records'][0]['existing_trial_action']['new_code'],'xia')
            self.assertEqual(entry['records'][0]['existing_trial_action']['state'],'active_in_trial')
            link=json.loads((folder/'cross-baseline-links.jsonl').read_text(encoding='utf-8'))
            self.assertNotIn('priority',link)
            self.assertFalse(link['edit_authorized'])
            self.assertEqual(link['lexical_equivalence'],'unreviewed')

    def test_wrong_source_or_package_cannot_enter_baseline(self):
        parent=ROOT/'reports';parent.mkdir(exist_ok=True)
        inputs=[{'package':'luna','source':'luna'},{'package':'wahoo_ice_common','source':'ice'}]
        with tempfile.TemporaryDirectory(dir=parent) as temporary:
            with self.assertRaisesRegex(ValueError,'different baseline'):
                split.scan_separate(Path(temporary),inputs,lambda i:iter([record('ice','甲','jia',5)]),(Identity(),)*4,RULES)

    def test_unknown_or_missing_baseline_is_rejected(self):
        with self.assertRaises(ValueError):
            split.scan_separate(Path('.'),[{'package':'luna','source':'luna'}],None,None,RULES)
        with self.assertRaises(ValueError):
            split.scan_separate(Path('.'),[{'package':'other','source':'clover'}],None,None,RULES)

    def test_namespace_does_not_change_original_record_findings(self):
        r=record('luna','乙','yi',6)
        normalized,flags,bucket=scanner.record_signals(r,RULES)
        enriched={**r,'normalized_code':normalized,'row_flags':json.dumps(flags),'weight_bucket':bucket}
        plain=scanner.classify_group('乙',[enriched],(Identity(),)*4,RULES)
        scoped=scanner.classify_group('乙',[enriched],(Identity(),)*4,{**RULES,'review_namespace':'traditional'})
        self.assertEqual(plain['group_id'],scoped['legacy_comparison_group_id'])
        for key in ('forms','readings_by_source','flags','priority','record_count','decision'):
            self.assertEqual(plain[key],scoped[key])


if __name__=='__main__':unittest.main()

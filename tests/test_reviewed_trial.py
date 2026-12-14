import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).parents[1]/'tools'))
import build_reviewed_trial as trial

TEXT='---\nname: source\nsort: by_weight\n...\n活着\thuo zhao\n活着\thuo zhe\n乘馬\tcheng ma\n乘馬\tsheng ma\n古句\tgu ju\t12\n'


def route():
    return {'id':'test-route','package':'luna','record_id':'luna:5','input_line':5,
            'expected':{'text':'活着','code':'huo zhao','weight':''},
            'operation':'route_to_extension_pending','retained_record_ids':['luna:6'],
            'baseline':'traditional','review':{'status':'accepted_for_local_trial'},'evidence':[{'url':'example','supports_baselines':['traditional']}],
            'scope':'存活义默认码','upstream_path':'source.yaml','upstream_line':5}


def replace():
    return {**route(),'id':'test-replace','record_id':'luna:9','input_line':9,
            'expected':{'text':'古句','code':'gu ju','weight':'12'},
            'operation':'replace_code','new_code':'gu qu','retained_record_ids':[], 'upstream_line':9}


class TrialTests(unittest.TestCase):
    def test_routing_preserves_alternative_senses_and_original_record(self):
        output,mapping,parked,events,count=trial.transform(TEXT,'luna',[route()])
        self.assertNotIn('活着\thuo zhao',output)
        self.assertIn('活着\thuo zhe',output)
        self.assertIn('乘馬\tcheng ma\n乘馬\tsheng ma',output)
        self.assertEqual(parked[0]['before'],route()['expected'])
        self.assertEqual(count,len(mapping)+len(parked))
        self.assertEqual([m[1] for m in mapping],['luna:6','luna:7','luna:8','luna:9'])
        self.assertIsNone(events[0]['output_line'])
        for line,rid,_ in mapping:
            self.assertEqual(output.splitlines()[line-1],TEXT.splitlines()[int(rid.split(':')[1])-1])

    def test_replacement_preserves_text_weight_and_mapping(self):
        output,mapping,parked,events,_=trial.transform(TEXT,'luna',[replace()])
        self.assertIn('古句\tgu qu\t12\n',output)
        self.assertEqual(events[0]['before']['code'],'gu ju')
        self.assertEqual(events[0]['after']['weight'],'12')
        self.assertEqual(output.splitlines()[events[0]['output_line']-1],'古句\tgu qu\t12')
        self.assertEqual(parked,[])

    def test_wrong_line_or_old_value_cannot_apply(self):
        for field,value in [('input_line',6),('record_id','luna:6')]:
            c=route();c[field]=value
            with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[c])
        c=route();c['expected']['weight']='99'
        with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[c])

    def test_duplicate_or_unreviewed_changes_rejected(self):
        with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[route(),route()])
        c=route();c['review']['status']='pending'
        with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[c])
        c=route();c['operation']='delete_all'
        with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[c])

    def test_silent_duplicate_creation_and_missing_retained_reading_rejected(self):
        c=route();c.update(operation='replace_code',new_code='huo zhe')
        with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[c])
        c=route();c['retained_record_ids']=['luna:7']
        with self.assertRaises(ValueError):trial.transform(TEXT,'luna',[c])

    def test_suspect_form_quarantine_requires_exact_same_package_retained_record(self):
        text='---\nname: source\n...\n干安县\tgan an xian\t10\n乾安县\tqian an xian\t20\n'
        c={**route(),'package':'ice_test','baseline':'simplified',
           'record_id':'ice_test:4','input_line':4,'upstream_line':4,
           'expected':{'text':'干安县','code':'gan an xian','weight':'10'},
           'operation':'quarantine_suspect_form',
           'retained_records':[{'record_id':'ice_test:5',
               'expected':{'text':'乾安县','code':'qian an xian','weight':'20'}}]}
        c.pop('retained_record_ids')
        output,mapping,parked,events,count=trial.transform(text,'ice_test',[c])
        self.assertNotIn('干安县\t',output)
        self.assertIn('乾安县\tqian an xian\t20',output)
        self.assertEqual(parked[0]['before'],c['expected'])
        self.assertEqual(count,len(mapping)+len(parked))
        c['review']={**c['review'],'finding':'confirmed_error'}
        self.assertEqual(trial.transform(text,'ice_test',[c])[2][0]['status'],'confirmed_error')
        for field,value in [('record_id','other:5'),('expected',{'text':'乾安县','code':'gan an xian','weight':'20'})]:
            bad=copy.deepcopy(c);bad['retained_records'][0][field]=value
            with self.assertRaises(ValueError):trial.transform(text,'ice_test',[bad])
        bad=copy.deepcopy(c);bad['retained_records']=[]
        with self.assertRaises(ValueError):trial.transform(text,'ice_test',[bad])
        bad=copy.deepcopy(c);bad['retained_record_ids']=['ice_test:5']
        with self.assertRaises(ValueError):trial.transform(text,'ice_test',[bad])

    def test_full_build_requires_no_review_report_and_is_reproducible(self):
        # Put test scratch on the workspace drive; no dependence on the user's C: temp.
        parent=Path(__file__).parents[1]/'reports'
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as temporary:
            root=Path(temporary)
            source=root/'source.yaml';source.write_text(TEXT,encoding='utf-8')
            config={'schema_version':2,'version':'test','baseline_policy':dict(trial.BASELINE_POLICY),'inputs':[{'package':'luna','source':'luna','baseline':'traditional',
                'dictionary':'source.yaml','sha256':trial.sha(source),'upstream':[]}],'changes':[route(),replace()]}
            overrides=root/'overrides.json';trial.write_json(overrides,config)
            first=trial.build(root,overrides,root/'reports/one')
            second=trial.build(root,overrides,root/'reports/two')
            self.assertEqual(first,second)
            self.assertEqual(first['applied_changes'],2)
            self.assertEqual(first['outputs'][0]['output_records'],4)
            self.assertEqual(source.read_text(encoding='utf-8'),TEXT)
            with self.assertRaises(ValueError):trial.build(root,overrides,root/'reports/one')
            with self.assertRaises(ValueError):trial.build(root,overrides,root/'dist')
            source.write_text(TEXT+'额外\te wai\n',encoding='utf-8')
            with self.assertRaises(ValueError):trial.build(root,overrides,root/'reports/three')
            self.assertFalse((root/'reports/three').exists())

    def test_repository_policy_has_precise_scope_and_user_decision(self):
        root=Path(__file__).parents[1]
        config=trial.read_json(root/'quality/wahoo-overrides-v2.json')
        c=next(x for x in config['changes'] if x['expected']['text']=='活着')
        self.assertTrue(c['review']['user_confirmed_scope'])
        self.assertEqual(c['operation'],'route_to_extension_pending')
        self.assertEqual(c['expected']['code'],'huo zhao')
        self.assertTrue(all('reports/' not in x['dictionary'] for x in config['inputs']))
        self.assertTrue(all(x['source'] in ('luna','ice') for x in config['inputs']))


    def test_baselines_cannot_be_swapped_or_cross_replaced(self):
        root=Path(__file__).parents[1]
        config=trial.read_json(root/'quality/wahoo-overrides-v2.json')
        trial.validate_baselines(config)
        bad=copy.deepcopy(config)
        bad['inputs'][0]['baseline']='simplified'
        with self.assertRaises(ValueError):trial.validate_baselines(bad)
        bad=copy.deepcopy(config)
        bad['baseline_policy']['cross_baseline_replacement']=True
        with self.assertRaises(ValueError):trial.validate_baselines(bad)

    def test_wrong_baseline_evidence_and_target_rejected(self):
        root=Path(__file__).parents[1]
        config=trial.read_json(root/'quality/wahoo-overrides-v2.json')
        bad=copy.deepcopy(config)
        c=bad['changes'][0]
        other='simplified' if c['baseline']=='traditional' else 'traditional'
        for e in c['evidence']:e['supports_baselines']=[other]
        with self.assertRaises(ValueError):trial.validate_baselines(bad)
        bad=copy.deepcopy(config)
        bad['changes'][0]['baseline']=other
        with self.assertRaises(ValueError):trial.validate_baselines(bad)

    def test_deferred_ice_readings_restore_original_without_cross_baseline_copy(self):
        root=Path(__file__).parents[1]
        config=trial.read_json(root/'quality/wahoo-overrides-v2.json')
        self.assertEqual({x['expected']['text'] for x in config['deferred_changes']},{'傍若无人','秘而不露','纸扎'})
        active={c['record_id'] for c in config['changes']}
        self.assertTrue({'wahoo_ice_common:219248','wahoo_ice_common:179192'}<=active)
        self.assertFalse(active.intersection(c['record_id'] for c in config['deferred_changes']))
        bad=copy.deepcopy(config)
        bad['deferred_changes'].append(copy.deepcopy(bad['changes'][0]))
        with self.assertRaises(ValueError):trial.validate_baselines(bad)

    def test_superseded_policy_cannot_be_built(self):
        root=Path(__file__).parents[1]
        config=trial.read_json(root/'quality/wahoo-overrides-v1.json')
        with self.assertRaises(ValueError):trial.validate_baselines(config)


class UserExclusionTests(unittest.TestCase):
    def test_exact_id_deletion_keeps_other_readings_and_remaps_lines(self):
        text, mapping, _, _, _ = trial.transform(TEXT, 'luna', [])
        change = {'record_id':'luna:5', 'expected':route()['expected']}
        output, remapped = trial.exclude_user_records(text, mapping, [change])
        self.assertNotIn('活着\thuo zhao', output)
        self.assertIn('活着\thuo zhe', output)
        self.assertEqual(len(remapped), len(mapping)-1)
        for n, rid, _ in remapped:
            self.assertEqual(output.splitlines()[n-1], TEXT.splitlines()[int(rid.split(':')[1])-1])
        bad = copy.deepcopy(change); bad['expected']['weight']='99'
        with self.assertRaises(ValueError): trial.exclude_user_records(text, mapping, [bad])
        with self.assertRaises(ValueError): trial.exclude_user_records(output, remapped, [change])

    def test_inherited_malformed_operation_requires_its_review(self):
        change = route()
        change.update(operation='quarantine_confirmed_malformed', verified_reference_form='核实全名')
        with self.assertRaises(ValueError): trial.transform(TEXT, 'luna', [change])
        change['review']['finding']='confirmed_error'
        output, _, parked, _, _ = trial.transform(TEXT, 'luna', [change])
        self.assertNotIn('活着\thuo zhao', output)
        self.assertEqual(parked[0]['status'], 'confirmed_error')
        change.pop('verified_reference_form')
        with self.assertRaises(ValueError): trial.transform(TEXT, 'luna', [change])

    def test_default_exclusions_build_and_fail_closed(self):
        parent = Path(__file__).parents[1]/'reports'
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root=Path(tmp); (root/'quality').mkdir()
            source=root/'source.yaml'; source.write_text(TEXT,encoding='utf8')
            config={'schema_version':2,'version':'test','baseline_policy':dict(trial.BASELINE_POLICY),
                'inputs':[{'package':'luna','source':'luna','baseline':'traditional','dictionary':'source.yaml',
                           'sha256':trial.sha(source)}], 'changes':[]}
            override=root/'overrides.json'; trial.write_json(override,config)
            change={'record_id':'luna:5','package':'luna','baseline':'traditional','source':'luna',
                'source_dictionary':'source.yaml','source_dictionary_sha256':trial.sha(source),
                'source_line':5,'expected':route()['expected'],'operation':'exclude_by_user_decision'}
            policy={'schema':'wahoo-exact-user-exclusions-v1','authorization':{'instruction':'delete'},'changes':[change]}
            path=root/'quality/wahoo-user-exclusions-v1.json'; trial.write_json(path,policy)
            built=trial.build(root,override,root/'reports/result')
            self.assertEqual(built['outputs'][0]['output_records'],4)
            self.assertEqual(built['outputs'][0]['excluded_records'],1)
            self.assertEqual(trial.read_json(root/'reports/result/excluded-records.json'),[change])
            for key,value in [('baseline','simplified'),('source_dictionary_sha256','bad'),
                              ('operation','unknown'),('source_line',6)]:
                bad=copy.deepcopy(policy); bad['changes'][0][key]=value
                with self.assertRaises(ValueError): trial.validate_user_exclusions(root,config,bad)
            bad=copy.deepcopy(policy); bad['changes'].append(copy.deepcopy(change))
            with self.assertRaises(ValueError): trial.validate_user_exclusions(root,config,bad)
            overlap=copy.deepcopy(config); overlap['changes']=[route()]
            with self.assertRaises(ValueError): trial.validate_user_exclusions(root,overlap,policy)
            source.write_text(TEXT+'新增\txin zeng\n',encoding='utf8')
            with self.assertRaises(ValueError): trial.build(root,override,root/'reports/rejected')
            self.assertFalse((root/'reports/rejected').exists())


if __name__=='__main__':unittest.main()

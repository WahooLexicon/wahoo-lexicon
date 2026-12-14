import csv
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import build_ice_8105 as chars


class StandardCharacterTests(unittest.TestCase):
    def setUp(self):
        self.lock = json.loads((ROOT/'sources-8105.lock.json').read_text(encoding='utf-8'))
        self.mapping_text = (ROOT/self.lock['membership']['file']).read_text(encoding='utf-8')
        self.indices = chars.membership(self.mapping_text)
        self.ice = (ROOT/self.lock['pronunciations']['file']).read_text(encoding='utf-8')
        self.phrases = (ROOT/self.lock['supplement']['file']).read_text(encoding='utf-8')

    def test_exact_standard_set_levels_and_no_extra_characters(self):
        rows = chars.select(self.ice, self.phrases, self.indices, self.lock['supplement'])
        self.assertEqual({line.split('\t')[0] for _, line, _, _ in rows}, set(self.indices))
        self.assertEqual(len(rows), 8677)
        self.assertEqual([sum(low <= n <= high for n in self.indices.values())
                          for low, high in [(1,3500),(3501,6500),(6501,8105)]], [3500,3000,1605])
        self.assertNotIn('冇', {line.split('\t')[0] for _, line, _, _ in rows})

    def test_each_output_maps_to_original_code_weight_and_line(self):
        output = chars.render()
        dictionary = output['wahoo_ice_8105.dict.yaml'].decode('utf-8').splitlines()
        provenance = list(csv.DictReader(io.StringIO(output['provenance.tsv'].decode('utf-8')), delimiter='\t'))
        for row in provenance:
            source = self.ice if row['source_path']=='cn_dicts/8105.dict.yaml' else self.phrases
            self.assertEqual(dictionary[int(row['output_line'])-1], source.splitlines()[int(row['source_line'])-1])
        mu = [r for r in provenance if r['text']=='呣']
        self.assertEqual(len(mu),1)
        self.assertEqual((mu[0]['code'],mu[0]['weight'],mu[0]['operation']),('m','','custom_phrase_to_script_dictionary'))

    def test_incomplete_or_duplicate_standard_mapping_rejected(self):
        rows = [line for line in self.mapping_text.splitlines() if not line.startswith('#')]
        for bad in ['\n'.join(rows[:-1]), '\n'.join(rows+[rows[0]]), '\n'.join(rows).replace('2013:8105','2013:8104')]:
            with self.assertRaises(ValueError):chars.membership(bad)

    def test_changed_supplement_or_unexpected_missing_character_rejected(self):
        with self.assertRaises(ValueError):chars.select(self.ice,self.phrases.replace('呣\tm','呣\tmu'),self.indices,self.lock['supplement'])
        altered='\n'.join(line for line in self.ice.splitlines() if not line.startswith('一\t'))
        with self.assertRaises(ValueError):chars.select(altered,self.phrases,self.indices,self.lock['supplement'])

    def test_duplicate_reading_rejected_and_generated_package_reproducible(self):
        row=next(line for line in self.ice.splitlines() if line.startswith('一\t'))
        with self.assertRaises(ValueError):chars.select(self.ice+'\n'+row+'\n',self.phrases,self.indices,self.lock['supplement'])
        chars.build(check=True)


if __name__=='__main__':unittest.main()

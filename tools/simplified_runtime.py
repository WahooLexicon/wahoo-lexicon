"""本体系混合词的独立运行配置与精确分流接口。"""
import mixed_runtime
import re
from collections import defaultdict

ROUTING_METADATA = 'metadata/mixed-code-routing-compaction-20261221.json'
MIXED_NAME = 'wahoo_simplified_mixed'


def split_dictionary(text, routing, version):
    return mixed_runtime.split_dictionary(text, routing, version, 'simplified', 'wahoo_main', ROUTING_METADATA)


def restore_source_body(main_body, mixed_body, routing):
    return mixed_runtime.restore_source_body(main_body, mixed_body, routing, 'simplified', 'wahoo_main')


def mixed_schema(version, routing):
    # 只派生源记录中的中文音节；DeepSeek等整段英文不缩成单字母。
    syllables = set()
    for row in routing['records']:
        text, code = row['source_record'].split('\t')[:2]
        text = re.sub(r'[^A-Za-z\u3400-\u9fff]', '', text)
        remaining = text.lower()
        for token in code.split():
            if not remaining:
                raise ValueError('简体混合词中英文音节未对齐：' + text)
            if remaining[0].isascii():
                if not remaining.startswith(token):
                    raise ValueError('简体英文编码与词形未对齐：' + text)
                remaining = remaining[len(token):]
            else:
                if len(token) > 1:
                    syllables.add(token)
                remaining = remaining[1:]
        if remaining:
            raise ValueError('简体混合词中英文音节未对齐：' + text)
    initials = defaultdict(set)
    for syllable in sorted(syllables):
        initials[syllable[0]].add(syllable)
        if syllable[:2] in ('zh', 'ch', 'sh'):
            initials[syllable[:2]].add(syllable)
    algebra = ''.join('    - derive/^(?:' + '|'.join(sorted(values)) + ')$/' + initial + '/\n'
                      for initial, values in sorted(initials.items()))
    return f'''schema:
  schema_id: {MIXED_NAME}
  name: 万豪简体混合词编码
  version: "{version}"
speller:
  alphabet: abcdefghijklmnopqrstuvwxyz
  delimiter: " '"
  algebra:
{algebra}translator:
  dictionary: {MIXED_NAME}
'''

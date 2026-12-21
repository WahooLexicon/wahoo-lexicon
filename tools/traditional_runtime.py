"""本体系混合词的独立运行配置与精确分流接口。"""
import mixed_runtime

ROUTING_METADATA = 'metadata/mixed-code-routing-shan-reading-20261221.json'
MIXED_NAME = 'wahoo_traditional_mixed'


def split_dictionary(text, routing, version):
    return mixed_runtime.split_dictionary(text, routing, version, 'traditional', 'wahoo_traditional', ROUTING_METADATA)


def restore_source_body(main_body, mixed_body, routing):
    return mixed_runtime.restore_source_body(main_body, mixed_body, routing, 'traditional', 'wahoo_traditional')


def mixed_schema(version):
    # 只在本体系的混合词 prism 中派生拼写，中文 prism 仍使用普通简拼。
    return f'''schema:
  schema_id: {MIXED_NAME}
  name: 萬豪繁體混合詞編碼
  version: "{version}"
speller:
  alphabet: abcdefghijklmnopqrstuvwxyz
  delimiter: " '"
  algebra:
    - derive/^([a-z]).+$/$1/
    - derive/^([zcs]h).+$/$1/
translator:
  dictionary: {MIXED_NAME}
'''

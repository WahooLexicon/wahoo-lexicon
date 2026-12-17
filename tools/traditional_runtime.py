"""按精确来源记录分流繁体英文／混合词，不改写完整主表或基础词频。"""
import hashlib
import re

ROUTING_METADATA = 'metadata/mixed-code-routing-20261217.json'
MIXED_NAME = 'wahoo_traditional_mixed'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def mixed_schema(version):
    # 独立 prism 是必要的：不能把单字母编码导回中文拼音音节表。
    return f'''schema:
  schema_id: {MIXED_NAME}
  name: 萬豪繁體混合詞編碼
  version: "{version}"
speller:
  alphabet: abcdefghijklmnopqrstuvwxyz
  delimiter: " '"
  algebra:
    - abbrev/^([a-z]).+$/$1/
    - abbrev/^([zcs]h).+$/$1/
translator:
  dictionary: {MIXED_NAME}
'''


def split_dictionary(text, routing, version):
    """返回两个运行时词典；中文表用空行保留未分流记录的来源行号。"""
    if sha(text.encode('utf-8')) != routing['source_dictionary_sha256']:
        raise ValueError('繁体分流来源快照已变更，须重新核对精确记录')
    header, body = text.split('\n...\n', 1)
    lines = body.splitlines(keepends=True)
    header_lines = len(header.splitlines()) + 1
    selected = {}
    for row in routing['records']:
        index = row['source_line'] - header_lines - 1
        if (index in selected or not 0 <= index < len(lines)
                or row['source_body_line'] != index + 1):
            raise ValueError('繁体分流来源行号重复或越界')
        if lines[index] != row['source_record'] + '\n':
            raise ValueError('繁体分流来源记录不匹配')
        fields = row['source_record'].split('\t')
        if (len(fields) not in (2, 3) or not re.search('[A-Za-z]', fields[0])
                or not re.fullmatch('[a-z]+(?: [a-z]+)*', fields[1])
                or (len(fields) == 3 and fields[2])):
            raise ValueError('混合词记录超出已审核的空权重编码范围')
        selected[index] = row['source_record']
    expected = {i for i, line in enumerate(lines)
                if line.strip() and not line.startswith('#')
                and re.search('[A-Za-z]', line.split('\t', 1)[0])}
    if set(selected) != expected:
        raise ValueError('英文／混合词与精确分流清单不一致')
    mixed_body = ''.join(selected[i] + '\n' for i in sorted(selected))
    for index in selected:
        lines[index] = '\n'
    main_body = ''.join(lines)
    payloads = {'wahoo_traditional': main_body, MIXED_NAME: mixed_body}
    for name, payload in payloads.items():
        if sha(payload.encode('utf-8')) != routing['runtime_payload_sha256'][name]:
            raise ValueError('繁体运行时正文与分流锁不一致：' + name)
    mixed = (f'# Wahoo Lexicon · 繁体英文与混合词独立编码\n'
             f'# 精确来源与加载分流：{ROUTING_METADATA}\n'
             f'---\nname: {MIXED_NAME}\nversion: "{version}"\n'
             'sort: by_weight\nuse_preset_vocabulary: true\n'
             'vocabulary: wahoo_traditional_essay\n...\n' + mixed_body)
    return header + '\n...\n' + main_body, mixed


def restore_source_body(main_body, mixed_body, routing):
    """验证两个运行时正文并重建完整源正文，用于保持历史哈希检查。"""
    for name, payload in [('wahoo_traditional', main_body), (MIXED_NAME, mixed_body)]:
        if sha(payload) != routing['runtime_payload_sha256'][name]:
            raise ValueError('繁体运行时正文校验失败：' + name)
    rows = sorted(routing['records'], key=lambda row: row['source_line'])
    expected = ''.join(row['source_record'] + '\n' for row in rows).encode('utf-8')
    if mixed_body != expected:
        raise ValueError('混合词正文与精确分流记录不一致')
    lines = main_body.splitlines(keepends=True)
    for row in rows:
        index = row['source_body_line'] - 1
        if not 0 <= index < len(lines) or lines[index] != b'\n':
            raise ValueError('分流占位行不正确')
        lines[index] = (row['source_record'] + '\n').encode('utf-8')
    return b''.join(lines)

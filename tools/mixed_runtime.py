"""按各自精确来源锁无损分流混合词；不转换字形、编码或基础词频。"""
import hashlib
import re


def sha(data):
    return hashlib.sha256(data).hexdigest()


def split_dictionary(text, routing, version, baseline, main_name, metadata):
    """返回两表；中文表用空行保留未分流记录的来源行号。"""
    if routing["baseline"] != baseline:
        raise ValueError("分流来源锁与基线不一致")
    mixed_name = "wahoo_" + baseline + "_mixed"
    if sha(text.encode('utf-8')) != routing['source_dictionary_sha256']:
        raise ValueError('混合词分流来源快照已变更，须重新核对精确记录')
    header, body = text.split('\n...\n', 1)
    lines = body.splitlines(keepends=True)
    header_lines = len(header.splitlines()) + 1
    selected = {}
    for row in routing['records']:
        index = row['source_line'] - header_lines - 1
        if (index in selected or not 0 <= index < len(lines)
                or row['source_body_line'] != index + 1):
            raise ValueError('混合词分流来源行号重复或越界')
        if lines[index] != row['source_record'] + '\n':
            raise ValueError('混合词分流来源记录不匹配')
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
    ordered = sorted(routing['records'], key=lambda row: row['source_line'])
    for position, row in enumerate(ordered, 1):
        if row['runtime_dictionary'] != mixed_name or row['runtime_body_line'] != position:
            raise ValueError('混合词运行时行号或词典名不正确')
    mixed_body = ''.join(selected[i] + '\n' for i in sorted(selected))
    for index in selected:
        lines[index] = '\n'
    main_body = ''.join(lines)
    payloads = {main_name: main_body, mixed_name: mixed_body}
    for name, payload in payloads.items():
        if sha(payload.encode('utf-8')) != routing['runtime_payload_sha256'][name]:
            raise ValueError('混合词运行时正文与分流锁不一致：' + name)
    mixed = (f'# Wahoo Lexicon · 英文与混合词独立编码\n'
             f'# 精确来源与加载分流：{metadata}\n'
             f'---\nname: {mixed_name}\nversion: "{version}"\n'
             'sort: by_weight\n'
             f'vocabulary: wahoo_{baseline}_essay\n...\n' + mixed_body)
    return header + '\n...\n' + main_body, mixed


def restore_source_body(main_body, mixed_body, routing, baseline, main_name):
    """验证两表正文并无损重建完整源正文。"""
    if routing["baseline"] != baseline:
        raise ValueError("分流来源锁与基线不一致")
    mixed_name = "wahoo_" + baseline + "_mixed"
    for name, payload in [(main_name, main_body), (mixed_name, mixed_body)]:
        if sha(payload) != routing['runtime_payload_sha256'][name]:
            raise ValueError('混合词运行时正文校验失败：' + name)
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

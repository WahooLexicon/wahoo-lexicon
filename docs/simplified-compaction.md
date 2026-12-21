# 简体精简主表的维护

v0.10.0的当前主表包含136,679条显式记录，基础词频表仍包含614,966个文本。另有480,478条读音记录在RIME编译时由本体系单音节编码和词频表生成，不是删除这些词。主表与入口必须保留`vocabulary: wahoo_simplified_essay`，且须随库提供完整词频文件。

单音节编码、需要特定读音权重的词、英文／混合词、自动生成会增音或漏音的词继续显式保留。部分同权重词及共享前三音节的长词还保留显式行以维持内部顺序，不能只按完整拼音分组排序后随意删除。普通词权重仍留空，原百分比含义和呣的未赋值例外不变。

`candidates/wahoo_main/metadata/equivalent-compaction-20261221/records.tsv.gz`是精确修订与来源映射：

- `parent_line`：精简前主表行号，对应历史`provenance.tsv.gz`的`output_line`。
- `current_line`：当前显式主表行号，自动生成记录留空。
- `text`、`code`、`weight`：保留原词形、完整编码及原权重字段。
- `storage`：`explicit`表示仍在主表，`preset`表示本次改由词频生成。

历史`provenance.tsv.gz`和`changes.json.gz`保持原字节，不能直接用其中旧行号索引精简后的主表。`source.lock.json`固定输入输出和逐条映射；`tools/simplified_compaction.py`核验全部记录并恢复精简前字节，继续交给原有来源锁校验。精简没有改变来源归属和许可。

新增词、改音、删词和调频仍须同步本体系来源与精确修订。尤其修改单字读音或百分比后，必须重查所有依赖自动编码的词，防止5%筛音改变或增加非预期组合。不是每个词只要留在词频表就能生成正确读音；不确定时保留显式整词编码。更新映射与锁之前须先完成全量编译比较；单次结构校验不能代替实际候选、简拼、实选和残余输入验证。

发布构建会把405条英文／混合词继续分流至独立翻译器和prism；当前分流清单为`metadata/mixed-code-routing-compaction-20261221.json`。新旧源行号由该清单和精简映射关联，中文和混合运行正文应能无损恢复当前显式源表。

公开构建包含精简映射和来源锁，不依赖本地实验文件。仅验证目录且不生成ZIP可运行：

```sh
python tools/build_release.py --output-dir reports/compaction-check --no-archives
```

当前已验证的两套librime为1.13.1与1.18.0。词频自动生成没有减少编译后的记录数量；不承诺内存占用更少或输入更快。旧发行标签和附件不追溯修改。

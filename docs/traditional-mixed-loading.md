# 繁体英文与混合词加载

完整源主表 `candidates/wahoo_main_traditional/wahoo_main_traditional.dict.yaml` 继续保存全部词条、原编码和来源。运行 `python tools/build_release.py --output-dir reports/release-build` 构建后，繁体包的中文拼音表为 `wahoo_traditional.dict.yaml`，英文与中英混合词表为 `wahoo_traditional_mixed.dict.yaml`；两者均使用 `wahoo_traditional_essay.txt`，普通词条权重留空。

必须完整复制包内 `rime/` 文件。当前源码的主方案通过 `lua_translator@*wahoo_mixed` 自动加载 `lua/wahoo_mixed.lua`，由模块以 `mixed_words` 命名空间创建独立 `script_translator` 加载混合词表，并指定独立 `prism: wahoo_traditional_mixed`，由同名依赖方案生成。不能把混合词表加入中文主表的 `import_tables`，也不能复用中文 prism。否则单字母编码可能再次影响中文简拼。

随包最小方案对两表配置基本简拼，并关闭用户学习和补全。产品方案如启用模糊音、纠错、补全或用户词典，需要分别配置、独立验证；混合词依赖方案的拼写规则应与该产品预期一致。Lua 模块仅拦截该混合翻译器输出的 `sentence` 候选，保留正常词条和部分匹配；中文翻译器不受影响。模块不会阻止底层组句计算，也不限制人工逐段选择。匹配优先级为 `initial_quality: 1`；该值属于翻译器配置，不是词频估值，也不改写 essay。既有个人用户词典的迁移与学习效果需另行验收。

原来的逐字母编码保留，例如 `Uber` 的 `u b e r`、`API閘道器` 的 `a p i zha dao qi`；连打输入仍为 `uber`、`apizhadaoqi`，不臆造汉语读音。完整源主表用于维护与构建，不应与生成的两表重复加载。

当前精确分流元数据位于 `metadata/mixed-code-routing-compaction-20261221.json`，旧清单保留。其中记录完整源文件哈希、来源行、原记录、混合表正文行号及两个运行时正文哈希。中文表以空行保留未分流记录的来源行号；合并核验可以恢复完整源正文并与原哈希逐字节比较。此规则只针对已核对的繁体记录，不更改简体词库或跨基线转移词条。

2026年12月20日按用户授权，将原简体279条英文／混合词转换并核对后新增143词，当前繁体分流406条。新增词的英文编码逐字母分隔，中文读音继承简体来源；已有繁体编码保留。基础词频只写独立词频表。精确来源与转换记录见 `../candidates/wahoo_main_traditional/metadata/mixed-admission-from-simplified-20261220/`；此前分流元数据保留为历史记录。

v0.9.0 在混合词专用 prism 中使用 `derive` 派生首字母及 zh/ch/sh 拼写，避免已有单字母编码使普通 `abbrev` 路径失效。中文 prism 仍使用 `abbrev`，不导入混合词音节。例：`cw` → C位、`esgbg` → ESG報告、`ipjj` → IP經濟、`steamjy` → STEAM教育；完整编码、词形与基础词频保持原样。该调整只影响方案拼写解析，不增加字典别名或默认固定权重。

当前源码构建的最小方案依赖支持模块自动加载及 `Component.ScriptTranslator` 的 `librime-lua`，部署时须包含 `rime/lua/wahoo_mixed.lua`，无需改写已有 `rime.lua`。该实现已在本机固定的 librime 1.13.1、1.18.0（均有Lua扩展）验证，不据此承诺任意旧版本兼容。此前 `script_translator` 下的 `enable_sentence: false` 不会阻止组句，不再将其作为实现依据。此修订自v0.10.0起随包提供，旧v0.9.0附件保持原样。

主表精简后的来源行号通过 `metadata/equivalent-compaction-20261221/records.tsv.gz` 与历史 `provenance.tsv` 关联；不能直接用历史来源行号索引当前主表。原406条混合词全部保持显式，见[繁体精简维护说明](traditional-compaction.md)。

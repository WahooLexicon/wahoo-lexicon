# 繁体英文与混合词加载

完整源主表 `candidates/wahoo_main_traditional/wahoo_main_traditional.dict.yaml` 继续保存全部词条、原编码和来源。运行 `python tools/build_release.py --output-dir reports/release-build` 构建后，繁体包的中文拼音表为 `wahoo_traditional.dict.yaml`，英文与中英混合词表为 `wahoo_traditional_mixed.dict.yaml`；两者均使用 `wahoo_traditional_essay.txt`，普通词条权重留空。

必须完整复制包内 `rime/` 文件。主方案通过 `script_translator@mixed_words` 加载混合词表，并指定独立 `prism: wahoo_traditional_mixed`，由同名依赖方案生成。不能把混合词表加入中文主表的 `import_tables`，也不能复用中文 prism。否则单字母编码可能再次影响中文简拼。

随包最小方案对两表配置基本简拼，并关闭用户学习和补全。产品方案如启用模糊音、纠错、补全或用户词典，需要分别配置、独立验证；混合词依赖方案的拼写规则应与该产品预期一致。混合词翻译器关闭自动造句，匹配优先级为 `initial_quality: 1`；该值属于翻译器配置，不是词频估值，也不改写 essay。既有个人用户词典的迁移与学习效果需另行验收。

原来的逐字母编码保留，例如 `Uber` 的 `u b e r`、`API閘道器` 的 `a p i zha dao qi`；连打输入仍为 `uber`、`apizhadaoqi`，不臆造汉语读音。完整源主表用于维护与构建，不应与生成的两表重复加载。

精确分流元数据位于 `metadata/mixed-code-routing-20261217.json`。其中记录完整源文件哈希、来源行、原记录、混合表正文行号及两个运行时正文哈希。中文表以空行保留未分流记录的来源行号；合并核验可以恢复完整源正文并与原哈希逐字节比较。此规则只针对已核对的繁体记录，不更改简体词库或跨基线转移词条。

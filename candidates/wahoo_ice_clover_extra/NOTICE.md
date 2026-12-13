# Wahoo Ice Clover Extra 来源说明

这是第三批独立候选成果，尚未合入正式dist或接入万豪输入法。

词条、原始字形、拼音和权重唯一来源为iDvel/rime-ice固定版本的base/ext。筛选规则：保留NFC＋OpenCC 1.4.2 t2s文本键存在于四叶草1.1.4全部默认导入词典中的雾凇记录，再排除前两批wahoo_ice_common与wahoo_ice_frost_extra已有的全部文本键。排除覆盖该键所有读音和原始形式；剩余雾凇记录按原顺序保留，不根据四叶草读音或权重改写、删除。

四叶草仅提供文本存在性筛选条件，包括clover.base、clover.phrase、默认THUOCL系列及sogou_new_words。四叶草读音不可解析的文本仍参与比较，不将其读音或权重加入本包。逐条来源表的comparison_scope标记base_phrase或additional_default_only；同时出现在两组的键标记为base_phrase。该字段仅说明筛选范围，全部词典数据来源仍为雾凇。

来源版本、输入角色、发布归档及其默认入口哈希、前两批排除文件哈希和构建材料见manifest.json及analysis/ice-clover.lock.json。逐条雾凇文件路径、行号和原始字段见wahoo_ice_clover_extra.provenance.tsv。

本候选数据沿用雾凇GPL-3.0-only声明，随附LICENSE全文及完整上游词典头部，原著作权归上游作者；本项目新增筛选、字典头和追溯说明。项目根LGPL声明不替代本包数据许可。第三方来源和最终发行方式仍在发布前审核范围中。

与朙月重合或读音不一致的内容仅在来源表标注，不覆盖朙月原词、读音或权重。权重保留雾凇原值，尚未完成简繁、排序和输入效果验收。use_preset_vocabulary为false，本包不是完整输入方案。

在仓库根目录安装requirements-analysis.txt后运行python tools/build_ice_clover_extra.py --fetch。前两批词典需与锁定哈希一致。--check在临时目录重建并比较所有产物；分析统计仅写入本地reports/，不提交或上传GitHub。

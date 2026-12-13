# Wahoo Ice Frost Extra 来源说明

这是第二批独立候选成果，尚未合入正式dist或接入万豪输入法。

词条、原始字形、拼音和权重唯一来源为iDvel/rime-ice固定版本的base/ext。筛选规则：保留NFC＋OpenCC t2s文本键存在于白霜base/ext中的雾凇记录，再排除第一批wahoo_ice_common已有的全部文本键。排除按文本键执行，不仅仅去除相同的词语／读音组合。剩余雾凇多读音及原始形式全部保留，不根据白霜读音或权重改写。

白霜只提供文本存在性筛选条件；第一批候选只提供排除条件。两者均不向本词典或逐条来源表提供词形、拼音或权重。来源版本、输入角色、第一批排除文件哈希和构建材料见manifest.json及analysis/ice-frost.lock.json。逐条来源见wahoo_ice_frost_extra.provenance.tsv。

本候选数据沿用雾凇GPL-3.0-only声明，随附LICENSE全文及完整上游词典头部，原著作权归上游作者；本项目新增筛选、字典头和追溯说明。项目根LGPL声明不替代本包数据许可。第三方来源和最终发行方式仍在发布前审核范围中。

与朙月重合或读音不一致的内容仅在来源表标注，不覆盖朙月原词、读音或权重。权重保留雾凇原值，尚未完成简繁、排序和输入效果验收。use_preset_vocabulary为false，本包不是完整输入方案。

在仓库根目录安装requirements-analysis.txt后运行python tools/build_ice_frost_extra.py --fetch。第一批词典需与锁定哈希一致。--check在临时目录重建并比较所有产物；分析统计仅写入本地reports/，不提交或上传GitHub。

# Wahoo Ice Common 来源说明

这是独立的本地候选包，尚未合入正式词库或接入万豪输入法。

词条、拼音和权重唯一提取来源：iDvel/rime-ice 的 base/ext，固定提交及SHA-256见manifest.json。保留原始文本、读音和权重值，按base、ext原顺序筛选；词典入口及说明由Wahoo Lexicon新增。每条输出对应的源文件和行号见wahoo_ice_common.provenance.tsv。

雾凇声明GPL-3.0-only，本候选数据沿用该声明，随附LICENSE全文。上游著作权归其作者；完整原词典头部保存在upstream_*_header.txt，包含组成来源、致谢及修订说明。本项目根LGPL声明不替代本候选数据的适用许可。第三方组成来源和最终发行方式仍待发布前审核。

万象仅用于文本存在性筛选，不向词典或逐条来源表提供词形、拼音或权重。manifest.json保留比较输入的仓库、固定版本及其许可线索，以便复现实验；这不表示万象成为词典记录来源。

仅完成格式及来源校验，未审核所有读音、简繁对应或输入体验。原始权重没有与朙月权重校准；use_preset_vocabulary设为false以避免隐式带入essay，该配置不意味着本包是完整输入方案。不要用本包替换现有字表或直接覆盖正式核心词库。

复现：在仓库根目录安装requirements-analysis.txt，缓存analysis/candidates.lock.json所列文件，再运行python tools/build_ice_common.py。使用--check在临时目录重建并逐文件比较。原始数据下载地址和校验值均在manifest.json中。

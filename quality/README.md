# 质量维护与精确修正记录

朙月繁体和雾凇简体分别审校、构建和加载，不跨体系替换、合并权重或去重。自动标记只是复核线索，不能代替逐词依据。

内部扫描程序、扫描规则、测试和审核报告仅保留在维护者本地。公开仓库保留精确记录修正和复现这些修正所需的工具，不要求下载者具备内部审核环境。

## 公开修正配置

- [历史修正配置 v1](wahoo-overrides-v1.json)：已被 v2 取代，只用于历史追溯。
- [修正配置 v2](wahoo-overrides-v2.json)：锁定输入、原行号和字段，以及适用基线和审校依据。
- [用户排除配置](wahoo-user-exclusions-v1.json)：精确记录的收录决定，不表示已经证明词条错误。
- [发布修正配置](wahoo-release-overrides-v0.2.0.json)：由版本锁引用的公开修正元数据。

历史试验构建支持仍公开：安装候选构建所需依赖、准备固定候选输入后，可运行 `python tools/build_reviewed_trial.py --output-dir reports/reviewed-trial-local`。该命令生成历史原始候选的试验结果，不替代当前正式主词库；输出仅保存在本地。

## 当前发布构建

使用 Python 3.12 运行 `python tools/build_release.py --output-dir reports/release-build`。输出目录必须不存在。构建读取固定主词库、8105 字表及版本锁，校验逐记录元数据和文件哈希，分别生成简体、繁体包。无需内部测试、质量扫描、CI 或历史报告。

来源锁、逐条来源、精确修改和构建清单属于公开元数据。报告、抽样、队列、网页快照及日志不是发布内容。完整边界见[公开范围规范](../docs/public-source-policy.md)。

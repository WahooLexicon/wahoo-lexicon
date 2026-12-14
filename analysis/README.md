# 候选数据构建与分析工具

来源版本、文件路径、角色和预期行数由[candidates.lock.json](candidates.lock.json)固定。数据结构约定见[核心数据标准](../docs/core-data-standard-v0.1.md)。

## 环境与命令

使用Python 3.12，在仓库根目录运行：

```sh
python -m pip install -r requirements-analysis.txt
python -m unittest discover -s tests -v
python tools/analyze_candidates.py --fetch
python tools/build_ice_common.py
python tools/build_ice_common.py --check
python tools/build.py --check
```

`--fetch`下载缺失输入到忽略目录`.cache/candidates/`，校验SHA-256，不覆盖校验失败的文件。OpenCC固定为1.4.2；完整分析包含百万级转换。已有锁定缓存时可直接构建候选包。

## 数据边界

`build_ice_common.py`仅从雾凇base/ext提取词形、拼音和权重；万象jichu/duoyin只用于文本存在性筛选。候选词典、逐条来源表、许可声明和构建清单保存到`candidates/wahoo_ice_common/`。该工具不会修改正式dist。

分析和增量统计仅输出到本地`reports/`，不得提交或上传GitHub。构建清单保存输入及输出的追溯元数据，不包含分析统计。`--check`在临时目录重建候选并比较文件，不要求本地报告存在。

默认CI只运行小型规则测试及朙月基线校验，不下载全量候选，不上传报告。

## 第二批候选构建

`python tools/build_ice_frost_extra.py --fetch`从[ice-frost.lock.json](ice-frost.lock.json)锁定的雾凇与白霜输入构建第二批。仅输出雾凇记录，并按NFC＋t2s文本键排除锁定的第一批词典内容。不会从白霜复制词形、拼音或权重。修改第一批词典后必须显式审核并更新排除文件哈希。

输出为candidates/wahoo_ice_frost_extra中的词典、逐条来源、许可和构建清单。`--check`重建比较全部产物；统计仅写入忽略目录reports/，CI不依赖报告文件。

## 第三批候选构建

`python tools/build_ice_clover_extra.py --fetch`从[ice-clover.lock.json](ice-clover.lock.json)锁定的雾凇base/ext和四叶草1.1.4全部默认词典构建第三批。四叶草包含clover.base、clover.phrase、默认THUOCL系列及sogou_new_words；仅使用文本存在性，不根据四叶草读音合法性过滤，也不复制其读音或权重。

按NFC＋OpenCC 1.4.2 t2s文本键排除前两批所有已有键，保留剩余雾凇原始记录。前两批词典和朙月基线均验证哈希，修改排除输入后必须显式审核并更新锁。来源表comparison_scope取base_phrase或additional_default_only；同时匹配两组时标为base_phrase。

缺少四叶草缓存时，`--fetch`下载锁定发布归档，核验归档、默认入口及各词典哈希，仅读取指定文件。已有缓存校验失败时不会覆盖。输出为candidates/wahoo_ice_clover_extra中的词典、逐条来源、许可和构建清单；`--check`重建比较全部产物。统计只在本地reports/生成，不提交GitHub，CI不依赖报告。

## 候选质量扫描

安装分析依赖并缓存锁定雾凇base/ext后，运行`python tools/scan_quality.py`检查朙月及三批候选。工具逐条验证雾凇原始字段与来源行号，生成P0/P1/P2复核队列及未标记组的分层样本；全部输出只在本地reports/下。规则和数据结构见[质量扫描说明](../quality/README.md)。扫描不批准或删除词条，不调整权重，也不修改正式dist。

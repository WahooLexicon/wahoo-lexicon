# 历史朙月基线：来源、许可与修改说明

本目录是初始朙月基线产物，不是当前万豪简体或繁体主词库。当前主库及版本包请从项目仓库获取。

## 许可与作者

本目录朙月词典和配套 essay 沿用锁定上游的 LGPL 第3版声明，全文见 LICENSE。
LGPL 引用的 GPL 第3版全文另附于 licenses/GPL-3.0.txt；随附 GPL 全文不表示将本目录数据改为 GPL-only。
上游作者及其记录的数据来源分别见 AUTHORS.luna-pinyin.txt 和 AUTHORS.essay.txt，均逐字节保留。
词典文件头的致谢继续保留；第三方材料的原有许可及署名不因本说明而改变。

## 修改记录

2026-12-13：Wahoo Lexicon 将词典名称从 luna_pinyin 改为 wahoo_core，增加项目来源和修改说明，统一文本行尾为 LF；词条、读音、权重及原始致谢保留。essay.txt 与锁定上游原件逐字节一致。
2026-12-20：补齐本目录的许可、作者声明、来源锁及本说明；两个数据文件内容不变。

## 来源与获取方式

- **luna-pinyin**：https://github.com/rime/rime-luna-pinyin；固定提交 `84685a7e7793e43278ca29368977b79d74d37a03`；原文件 SHA-256：`a44e6061c776cdf5cd79be76613c7b3b6393c96d6897f4d03a6d247384a918b0`。原件：https://github.com/rime/rime-luna-pinyin/blob/84685a7e7793e43278ca29368977b79d74d37a03/luna_pinyin.dict.yaml
- **essay**：https://github.com/rime/rime-essay；固定提交 `d66bbe56e9a48dc54032fc6bbb514fb9a805b603`；原文件 SHA-256：`4a98ecb5eb6e1ca4d8fdb13c13610679f6993af0fbc02e98e1a05b4e8b7653b8`。原件：https://github.com/rime/rime-essay/blob/d66bbe56e9a48dc54032fc6bbb514fb9a805b603/essay.txt

sources.lock.json 是仓库初始朙月基线来源锁的原样副本，用于核对上游提交、原始文件路径和哈希。它不是当前全部主库来源的总表，其中 data/upstream/ 路径相对于完整仓库根目录。

项目源码及构建支持：https://github.com/WahooLexicon/wahoo-lexicon 。获取完整仓库后，在根目录使用 Python 3.12 运行 `python tools/build.py`，或运行 `python tools/build.py --check` 核验数据和随附材料；无需第三方 Python 依赖。构建脚本位于 tools/build.py，原始输入位于 data/upstream/luna-pinyin/ 和 data/upstream/essay/。

分发本目录时，请连同这些许可和来源材料一起提供。安装输入法时仅需按方案配置复制两个数据文件。

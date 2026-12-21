# 来源与许可声明

Wahoo Lexicon 的初始版本创建于 2026-12-13。

## 当前发行内容的许可范围

本仓库包含不同许可的组成部分。根目录 `LICENSE` 为 LGPL 第 3 版，不代表简体词库也按 LGPL 发布。

- **简体主词库及配套词频采用 GPL-3.0-only（仅 GNU GPL 第 3 版）。** 简体基线来自 iDvel/rime-ice（雾凇拼音），其词条、读音及继承权重经过筛选、审校、单字合并、词频迁移和运行时分流后，相关衍生词典及 `wahoo_simplified_essay.txt` 仍按 GPL-3.0-only 发布。该范围包含正式简体主库，不限于历史候选包。许可全文见 `candidates/wahoo_main/LICENSE`，具体来源与修改见 `candidates/wahoo_main/NOTICE.md`；简体发行包根目录随附 GPL 全文。
- **繁体朙月基线词库及配套词频沿用 LGPL 第 3 版。** 其来源为 rime/rime-luna-pinyin 与 rime/rime-essay，原始作者及许可声明继续保留。
- 本项目原创工具、说明及朙月基线修改适用根目录 LGPL 第 3 版声明；不得以此替代雾凇衍生数据的 GPL-3.0-only。其他第三方材料保留各自许可，例如规范单字映射的 Unicode License V3。
- 独立补充词的来源与修改记录继续保留，不将这些补充词冒称为雾凇或朙月上游原始记录。

2026-12-20 补充以上范围说明，明确正式简体主库与词频的既有 GPL-3.0-only 许可，不改变第三方授权或已发布版本的许可。

## 后续版本的修改记录

v0.8.0 起的逐项来源与修改记录见[简体主库声明](candidates/wahoo_main/NOTICE.md)、[繁体主库声明](candidates/wahoo_main_traditional/NOTICE.md)及各版本 Release 说明。v0.10.0 的显式主表精简保留可逆来源映射，原来源归属和数据许可不变。

随包 `rime/lua/wahoo_mixed.lua` 为本项目原创模块，采用 GNU LGPL 第3版；来源与许可见 [runtime/NOTICE.md](runtime/NOTICE.md)。两个发行包均提供 `licenses/wahoo-runtime/LICENSE`、`licenses/wahoo-runtime/NOTICE.md` 和模块源码，简体包根 GPL 文本仍用于简体数据。

## 上游数据

| 内容 | 上游 | 固定提交 | 上游根许可 |
| --- | --- | --- | --- |
| luna_pinyin.dict.yaml | https://github.com/rime/rime-luna-pinyin | 84685a7e7793e43278ca29368977b79d74d37a03 | LGPL 第 3 版 |
| essay.txt | https://github.com/rime/rime-essay | d66bbe56e9a48dc54032fc6bbb514fb9a805b603 | LGPL 第 3 版 |

上游文件以原始字节保存于 data/upstream/，同目录包含原始 AUTHORS 和 LICENSE。上游提交号及文件 SHA-256 存放于 sources.lock.json。

上游 AUTHORS 说明包含来自 Chewing、OpenCC、Android Pinyin IME、萌典等来源的数据；词典文件头还列有 CC-CEDICT、三拼简繁词库等致谢。我们完整保留这些声明，不对其中任一来源进行重新授权。essay 的 AUTHORS 还记录了 rime-ice 和 rime-frost 的启发来源。后续新增来源必须逐项核实，不能用仓库的统一标签覆盖单独条款。

## 本项目的修改

- 原始词典、essay.txt、上游 AUTHORS 和 LICENSE 均未修改。
- dist/wahoo_core.dict.yaml 在生成时仅增加项目来源说明、把词典 name 改为 wahoo_core，并统一行尾为 LF；词条、读音和权重保持不变。
- dist/essay.txt 与锁定的上游文件逐字节一致。
- 初始版本新增构建、校验及文档支持；当前公开发布构建方式见 README，所需构建支持随源码提供。

本项目原创工具、说明及朙月基线修改按根 LICENSE 中的 LGPL 第 3 版发布；第三方候选数据另依其适用许可，不受此统一声明替代。LGPL 引用的 GPL 第 3 版全文随附于 licenses/GPL-3.0.txt。分发导出词库时应同时提供本文件、许可文件、上游作者声明，以及对应源数据和构建材料的获取方式；本仓库公开提供这些材料。此说明不替代完整许可条款。

Copyright (c) 2026 Wahoo Lexicon contributors, for original contributions only.
上游著作权仍属于原作者，详见各 AUTHORS 及原始文件声明。

## 雾凇交集候选数据

candidates/wahoo_ice_common中的词典记录和逐条来源表仅提取自iDvel/rime-ice，沿用其GPL-3.0-only声明。候选目录随附GPL全文、完整上游词典头部、来源与修改说明。详见[candidates/wahoo_ice_common/NOTICE.md](candidates/wahoo_ice_common/NOTICE.md)。该包没有合入dist。

万象仅作为文本存在性比较输入；未将其词条、读音或权重加入候选词典。比较输入版本及角色保存在候选manifest.json中。

## 第二批雾凇候选数据

candidates/wahoo_ice_frost_extra中的词典记录及逐条来源仅来自固定版本雾凇base/ext，沿用GPL-3.0-only声明并随附许可全文和完整上游词典头部。白霜仅提供文本存在性比较，第一批候选提供排除文本键；两者均不提供第二批词典字段。固定输入和排除版本见analysis/ice-frost.lock.json；修改说明见[第二批NOTICE](candidates/wahoo_ice_frost_extra/NOTICE.md)。本包未合入正式dist。

## 第三批雾凇候选数据

candidates/wahoo_ice_clover_extra中的词典记录及逐条来源仅来自固定版本雾凇base/ext，沿用GPL-3.0-only声明并随附许可全文及完整上游词典头部。四叶草1.1.4全部默认词典仅提供文本存在性比较，前两批候选提供排除文本键；均不提供本批词典字段。固定输入、发布归档和排除版本见analysis/ice-clover.lock.json；修改说明见[第三批NOTICE](candidates/wahoo_ice_clover_extra/NOTICE.md)。本包未合入正式dist。


## v0.2.0 版本包

两个版本包分别输出朙月繁体与雾凇简体。精确修改、隔离与用户不收录操作由quality/wahoo-release-overrides-v0.2.0.json及quality/wahoo-user-exclusions-v1.json定义；权重不变。发布词典仅调整版本及名称头部，并随附逐条来源映射、原作者声明及许可全文。旧dist及原始候选文件保留；版本构建不加入可选补充草案、不进行繁简转换或跨体系合并。


## v0.3.0 简体规范单字

新增wahoo_ice_8105独立单字表。拼音与原权重唯一来源为固定提交的雾凇cn_dicts/8105.dict.yaml及custom_phrase.txt中的呣m。字集和规范序号取Unicode 17.0.0 Unihan的kTGH，仅作成员筛选，映射沿用随附Unicode License V3；不提供词库拼音。原始来源声明、GPL全文及Unicode许可均随简体包保留。两套基线仍独立，朙月词典及essay数据不变。

## v0.3.0 万豪主词库

简体包使用 `wahoo_main`。词语来自雾凇，保留逐条审校和筛选记录。部分权重按用户提供的对比表调整，部分异读沿用同词权重。主词库的来源、变更和对应许可见 `candidates/wahoo_main/`。朙月繁体包及 essay 独立构建。

## v0.4.0 繁体工作副本

繁体包改用 `candidates/wahoo_main_traditional/` 中已整理并审校的固定副本。词典及 essay 的文本字段经过 OpenCC 1.4.2 s2t 转换，应用精确字形例外并在繁体体系内去重；词典接入历史读音修正和不收录决定。逐条原始来源、所选权重、转换及审校记录随包保留。原始上游文件和旧 dist 保持原样。发布构建不重新转换，也不跨简繁体系去重或转移权重；简体词典正文沿用 v0.3.0 的固定内容。

## v0.6.0 简体新词补充

简体主词库接入用户整理的新词及初始权重，新增记录独立署名，不视为雾凇上游原始数据。新增词汇由豆包大模型从公开网页资料分批收集整理，经人工审核、整理，并由 CODEX 协助添加词条、调整权重。精确来源、读音修正和赋权记录见 candidates/wahoo_main/metadata/doubao-simplified-20261215/。既有简体词条、繁体主词库及 essay 保持不变，各自许可和作者声明继续保留。

## v0.7.0 繁体词频修订

普通补充词的字典固定权重改为空白，基础词频统一取自配套 essay。原 essay 记录和值全部保留，缺失词追加有逐词依据的分档初始估值，不称为语料实测频次。原百分比权重及固定零权重例外保留，词形、拼音和简体词典正文不变。精确修正及依据见 candidates/wahoo_main_traditional/metadata/frequency-policy-20261216/。原始上游数据、历史收录元数据和已发布资产不变。

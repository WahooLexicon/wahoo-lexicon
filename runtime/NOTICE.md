# 混合词运行模块的来源与许可

`lua/wahoo_mixed.lua` 是 Wahoo Lexicon 项目原创的混合词候选过滤模块，采用 GNU LGPL 第3版，沿用仓库根 `LICENSE` 的许可声明。

Copyright (c) 2026 Wahoo Lexicon contributors.

发行包中的对应源码为 `rime/lua/wahoo_mixed.lua`，本声明与 LGPL 全文位于 `licenses/wahoo-runtime/NOTICE.md` 和 `licenses/wahoo-runtime/LICENSE`；LGPL 引用的 GPL 第3版全文位于 `licenses/GPL-3.0.txt`。源码仓库路径为 `runtime/lua/wahoo_mixed.lua`，正式发行源码可通过相应 Git 标签取得：https://github.com/WahooLexicon/wahoo-lexicon 。

模块使用独立的 `script_translator`，过滤其 `sentence` 候选，保留其他混合词候选和中文翻译器的行为。运行需要支持模块自动加载及 `Component.ScriptTranslator` 的 librime-lua；本词库发行包不包含 librime 或 librime-lua 的二进制程序。

本模块与词库数据分别标注许可：简体词库及配套词频仍采用 GPL-3.0-only，繁体词库及配套词频沿用朙月的 LGPL 第3版声明；模块许可不替代各词库数据和第三方材料的许可。

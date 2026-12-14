# Wahoo 简体规范单字表

按Unicode 17.0.0 Unihan kTGH（2013年通用规范汉字表序号）限定8105个汉字。kTGH仅用于字表成员和序号，不提供拼音或词频；其数据沿用Unicode License V3。

字音和权重来自固定版本雾凇cn_dicts/8105.dict.yaml，逐条保留原字段、顺序和多音记录；表外字不收入此包。呣m来自同提交custom_phrase.txt第27行，原始权重字段为空，转入普通词典时仍为空。此迁移不继承custom_phrase翻译器的置顶优先级，不声称运行排序与上游短语方案相同。

词典数据沿用雾凇GPL-3.0-only声明，随附LICENSE。上游拼音及字频出处见原始文件头，完整保存于upstream_8105_header.txt及upstream_custom_phrase_header.txt；不以本项目许可替换第三方声明。Unicode映射单独随附UNICODE-LICENSE。未借用朙月字音、权重或繁简转换。

provenance.tsv记录输出行、字音权重、规范序号和层级、雾凇原文件及行号。sources-8105.lock.json固定输入。此包证明标准字集覆盖，不表示全部多音读法、轻声或排序体验已逐一审校。

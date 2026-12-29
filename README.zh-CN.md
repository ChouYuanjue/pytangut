# pytangut · 西夏文计算语言学与文献校读工具包

纯 Python 3.10+ 实现、零外部运行时依赖（无需 Node.js），支持完全离线运行。

## 核心能力

- **多来源查词与同音检索**：整合 TangutData（24,266 词形）、中英文维基词典与 OpenCC 繁简折叠；支持西夏字形、`U+` 码位、李范文号（`L0001`）、龚勋拟音、中英文释义、外挂 TangutIDS 部件表、Rime 明文词库与自定义 JSON 词典。
- **平行语料与句法分析**：内置 UD Tangut–MiCA 503 句平行语料（文言/现代汉语/英语），支持全文检索、KWIC 语境索引、IDF 加权 n-gram 文献共现检索（`concordance`）、UD 句法模式查询（`syntax`）与 CoNLL-U 导出。
- **分词、标注与逐词释义**：命中树库原文时返回金标准标注，新文本采用词典+频次动态规划切分（保留候选切分与未登录字位置），支持 Leipzig 风格行间对译（`gloss`）。
- **西夏文数词解析**：依据 Unicode UAX #60（`kTGT_Numeric`）实现 1–9999 西夏文/中文/英文/阿拉伯数字双向解析与生成。
- **文献批量校读**：支持 TXT 与 OCR JSONL 批量标注、TSV 修订回导（SHA-256 防过期校验）以及轻量离线 HTML 校读页。

## 快速上手

```bash
pip install pytangut
# 或 conda install -c conda-forge pytangut

pytangut stats --pretty
pytangut lookup L0001 --pretty
pytangut numeral 2026 --pretty
pytangut gloss 𗴺𘆝𗅋𗍰。 --plain
pytangut concordance 𗯨𗙏𘝯𘋢𗥤 --limit 3 --pretty
```

完整英文文档与数据许可溯源见 [README.md](README.md) 与 [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md)。

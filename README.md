# pytangut

**A pure-Python computational linguistics and philology toolkit for the Tangut language.**

`pytangut` is a self-contained, zero-dependency Python library and CLI for researching Tangut (Western Xia / Xixia) texts. It brings together multi-source bilingual dictionaries, the Universal Dependencies Tangut–MiCA treebank, Unicode script utilities, cardinal numeral conversion, dynamic-programming segmentation, interlinear glossing, IDF-weighted manuscript concordance retrieval, and a philological collation workflow.

## Features

- **Zero runtime dependencies**: Pure Python 3.10+ standard library only (`noarch: python`), completely offline.
- **Multi-source Lexicon (`lookup`, `homophones`)**: 24,266 Tangut forms combining TangutData, Chinese/English Wiktionary, and OpenCC Traditional–Simplified folding. Supports querying by Tangut glyph, Unicode code point (`U+18797`), Li Fanwen number (`L0001`), Gong Xun reconstruction, Chinese/English glosses, plus external IDS (`TangutIDS.txt`), Rime (`*.dict.yaml`), and custom JSON dictionaries.
- **Parallel Corpus & Morphosyntax (`search`, `kwic`, `concordance`, `syntax`, `conllu`)**: 503 parallel passages from UD Tangut–MiCA with Classical Chinese, Modern Chinese, and English readings; KWIC with aligned UPOS tags; IDF-weighted n-gram manuscript concordance; attested UD syntactic patterns; and CoNLL-U export.
- **Segmentation & Interlinear Glossing (`annotate`, `gloss`)**: Exact gold alignment for attested MiCA passages and frequency-aware dynamic-programming dictionary segmentation with alternative spans, unknown character offsets, and Leipzig-style interlinear gloss output.
- **Tangut Numerals (`numeral`)**: Bidirectional parsing and rendering of Tangut cardinal numerals (1–9,999) following Unicode UAX #60 (`kTGT_Numeric`) across Tangut, Chinese, English, and Arabic digits.
- **Optional Phonology Adapter (`phonology`)**: Explicit orthography parsing (`GX202411` → IPA, `GX202404`, `GHC` → machine orthography) via optional `tgtortho`.
- **Philological Collation (`batch`, `sheet`)**: Batch-annotate TXT/OCR JSONL manuscripts, export review TSVs, verify SHA-256 integrity on edit re-import, and generate lightweight offline HTML collation sheets.

## Installation

```bash
pip install pytangut
```

Or with conda-forge:

```bash
conda install -c conda-forge pytangut
```

For local development:

```bash
pip install -e ".[dev]"
```

## Quickstart

### Command Line

```bash
pytangut --version
pytangut stats --pretty
pytangut lookup L0001 --pretty
pytangut lookup swə1 --by gx
pytangut homophones 𘞗
pytangut numeral 1234 --pretty
pytangut search lotus_sutra_0001 --pretty
pytangut kwic 𗴺 --width 8
pytangut concordance 𗯨𗙏𘝯𘋢𗥤 --limit 3 --pretty
pytangut syntax 𗗙 --pretty
pytangut annotate 𗴺𘆝𗅋𗍰。 --pretty
pytangut gloss 𗴺𘆝𗅋𗍰。 --plain
pytangut conllu lotus_sutra_0001
```

### Batch Collation Workflow

```bash
pytangut batch examples/page.jsonl --review first.tsv > draft.jsonl
pytangut sheet draft.jsonl reading.html
pytangut batch examples/page.jsonl --edits edits.tsv > revised.jsonl
```

### Python API

```python
from pytangut import TangutReader, format_numeral, parse_numeral

reader = TangutReader()

print(reader.lookup("L0001")[0]["form"])
print(reader.annotate("𗴺𘆝𗅋𗍰。"))
print(reader.gloss("𗴺𘆝𗅋𗍰。", lang="en")["interlinear"])
print(reader.kwic("𗴺", width=6)[:2])
print(reader.concordance("𗯨𗙏𘝯𘋢𗥤", limit=3))
print(reader.syntax("𗗙"))

print(format_numeral(2026))
print(parse_numeral("𗍫𗡞𗍫𗰗𗤁"))
```

### Optional Phonology Analysis (TgtOrtho)

```bash
pip install pyfoma>=1.0
pip install "tgtortho @ git+https://github.com/semakosa/tangut-tools.git@2baee38c110d371e69c6a0352e5841f131eb06fb#subdirectory=tgtortho"
pytangut phonology tśhə¹ --system GX202411 --pretty
```

## Data Provenance & Licensing

`pytangut` code is licensed under the **MIT License**. Bundled open linguistic datasets retain their original upstream licenses and full attributions (see [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) and `licenses/`):

- **Code (`src/pytangut`)**: MIT License ([LICENSE](LICENSE))
- **TangutData lexical entries (`entries.gz`)**: MIT License ([licenses/TANGUTDATA-MIT.txt](licenses/TANGUTDATA-MIT.txt))
- **UD Tangut–MiCA & Wiktionary adapted datasets (`mica.gz`, `passages.json`, `mica-syntax.json`, `lexicon.json`, `english-lexicon.json`, `readings.json`, `english-readings.json`)**: CC BY-SA 4.0 ([licenses/CC-BY-SA-4.0.txt](licenses/CC-BY-SA-4.0.txt))
- **OpenCC Traditional→Simplified fold table (`search-fold.json`)**: Apache-2.0 ([licenses/OPENCC-APACHE-2.0.txt](licenses/OPENCC-APACHE-2.0.txt))

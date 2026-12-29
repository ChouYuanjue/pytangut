# Data Sources and Licensing

All bundled linguistic resources in `src/pytangut/data/` preserve their upstream attributions and open licenses:

1. **`entries.gz`** — Derived from [tinbreaker/tangutdata](https://github.com/tinbreaker/tangutdata), licensed under the **MIT License** (`licenses/TANGUTDATA-MIT.txt`).
2. **`mica.gz`, `passages.json`, `mica-syntax.json`** — Adapted from [UniversalDependencies/UD_Tangut-MiCA](https://github.com/UniversalDependencies/UD_Tangut-MiCA/tree/fa3c722fd7cb740038ec6607a3393e6b027572b9) (by Wenjie Hua, Chia-Wei Lin, Yuxi Zheng, Yue Ji, Longyu Zhang, Zhengshi Jiang, and Amir Zeldes), licensed under **CC BY-SA 4.0** (`licenses/CC-BY-SA-4.0.txt`). Includes `text`, `text_lzh`, `sent_id`, token forms, lemmas, UPOS, morphological features, heads, and dependency relations; does not redistribute MISC glosses, pronunciations, or third-party published English editions.
3. **`lexicon.json`** — Tangut entries from Chinese Wiktionary contributors (pinned revision IDs preserved in each row), licensed under **CC BY-SA 4.0**.
4. **`english-lexicon.json`** — Tangut entries from English Wiktionary contributors via Kaikki/Wiktextract, licensed under **CC BY-SA 4.0**.
5. **`english-readings.json` & `readings.json`** — Editorial working English and modern Chinese paraphrases of selected MiCA passages, licensed under **CC BY-SA 4.0**.
6. **`search-fold.json`** — First Traditional→Simplified character mapping derived from [BYVoid/OpenCC](https://github.com/BYVoid/OpenCC/tree/f1b731286914cacc4cd0c3ce636feaa8f186929a) `TSCharacters`, licensed under **Apache-2.0** (`licenses/OPENCC-APACHE-2.0.txt`).

Optional third-party data files (such as `TangutIDS.txt`, Rime dictionaries, or third-party pronunciation databases with redistribution restrictions) are **not** bundled and may be supplied locally by users at runtime.
